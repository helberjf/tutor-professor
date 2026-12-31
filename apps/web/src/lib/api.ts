import { requireDailyReadingGoalSupport, DailyReadingGoalUnavailableError } from '@/lib/daily-reading-goal';
import {
  clearSavedApiBaseUrl,
  getApiBaseUrl,
  resolveApiBaseUrl,
  resolveApiBaseUrlAfterOfflineFailure,
} from '@/lib/api-config';
import { choosePreferredActiveChildId, clearActiveChildId, getStoredActiveChildId, isStoredActiveChildExplicit, saveActiveChildId } from '@/lib/active-child';
import { runObjectiveAnalysis, type ObjectiveAnalysisJob, type ObjectiveAnalysisProgress } from '@/lib/objective-analysis-workflow';

// ─────────────────────────────────────────────────────────────────────────────
// Autenticação por token (resolve o login em celular/iPhone)
//
// O front (Vercel) e o backend (tunnel) ficam em domínios diferentes. O iOS
// bloqueia o cookie de sessão nesse cenário cross-site, então o login "voltava"
// para a tela de login. Com o token enviado no header Authorization, isso deixa
// de depender de cookie e passa a funcionar em qualquer celular.
//
// REVERTER PARA O COMPORTAMENTO ANTIGO (só cookie): troque a linha abaixo para
//   const USE_TOKEN_AUTH = false;
// O backend continua setando o cookie normalmente, então nada mais precisa mudar.
const USE_TOKEN_AUTH = true;

const SESSION_TOKEN_STORAGE_KEY = 'english-kids-tutor.session-token';
let preferredChildSyncPromise: Promise<void> | null = null;
let preferredChildSyncKey: string | null = null;

function getSessionToken(): string | null {
  if (typeof window === 'undefined') return null;
  return window.localStorage.getItem(SESSION_TOKEN_STORAGE_KEY);
}

function setSessionToken(token: string) {
  if (typeof window === 'undefined') return;
  window.localStorage.setItem(SESSION_TOKEN_STORAGE_KEY, token);
  preferredChildSyncKey = null;
  invalidateUserMeCache();
}

/** Whether this browser has signed in before. A hint for the first paint, never proof. */
export function hasStoredSession(): boolean {
  return !USE_TOKEN_AUTH || getSessionToken() !== null;
}

function clearSessionToken() {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(SESSION_TOKEN_STORAGE_KEY);
  preferredChildSyncKey = null;
  invalidateUserMeCache();
}

// The auth gate, the navbar and useRequireAuth each ask for the profile on every
// page render, so a single navigation fired three identical /api/auth/me calls.
// Share one in-flight request and reuse the answer briefly.
const USER_ME_CACHE_MS = 30_000;
let userMeCache: { at: number; promise: Promise<UserProfile> } | null = null;

// That cache lives in module memory, so a reload starts empty and every screen
// waited a full round trip on /api/auth/me before it could even ask for its own
// data — the profile gates the render, and the render is what fires the fetches.
// Keeping the last answer on disk lets the screen start from it and ask again at
// the same time, instead of one after the other. It is never authorization: the
// backend still refuses every call without a valid session, and a revalidation
// that comes back "not you" reaches the gate through the subscription below.
const USER_ME_SNAPSHOT_STORAGE_KEY = 'english-kids-tutor.user-profile.v1';
const USER_ME_SNAPSHOT_MS = 24 * 60 * 60_000;
const USER_PROFILE_CHANGE_EVENT = 'english-kids-tutor:user-profile';

interface UserMeSnapshot {
  at: number;
  /** Ties the snapshot to the session that produced it, so a new login never reads the old profile. */
  session: string;
  profile: UserProfile;
}

export interface UserProfileRevalidation {
  profile: UserProfile | null;
  error: unknown;
}

/**
 * Se o erro de uma conferência em segundo plano significa "esta sessão acabou".
 *
 * Só isso fecha uma tela que já estava aberta. Uma queda de rede ou um 500 do
 * backend não são resposta sobre quem a pessoa é, e mandar para o login por
 * causa deles tiraria do ar uma sessão perfeitamente válida.
 */
export function isSessionRejection(error: unknown) {
  return error instanceof ApiError && (error.status === 401 || error.status === 403);
}

let lastUserProfileRevalidation: UserProfileRevalidation | null = null;

/** Short, non-reversible: it only has to change when the token changes. */
function fingerprintSession(token: string | null) {
  const value = token || 'cookie';
  let hash = 0;
  for (let index = 0; index < value.length; index += 1) {
    hash = (hash * 31 + value.charCodeAt(index)) | 0;
  }
  return String(hash);
}

function readUserMeSnapshot(): UserProfile | null {
  if (typeof window === 'undefined') return null;

  try {
    const rawValue = window.localStorage.getItem(USER_ME_SNAPSHOT_STORAGE_KEY);
    if (!rawValue) return null;

    const snapshot = JSON.parse(rawValue) as UserMeSnapshot;
    if (snapshot.session !== fingerprintSession(USE_TOKEN_AUTH ? getSessionToken() : null)) return null;
    if (!snapshot.profile || Date.now() - snapshot.at > USER_ME_SNAPSHOT_MS) return null;

    return snapshot.profile;
  } catch {
    return null;
  }
}

function writeUserMeSnapshot(profile: UserProfile) {
  if (typeof window === 'undefined') return;

  try {
    const snapshot: UserMeSnapshot = {
      at: Date.now(),
      session: fingerprintSession(USE_TOKEN_AUTH ? getSessionToken() : null),
      profile,
    };
    window.localStorage.setItem(USER_ME_SNAPSHOT_STORAGE_KEY, JSON.stringify(snapshot));
  } catch {
    /* modo privado sem storage: o app só perde o adiantamento */
  }
}

function clearUserMeSnapshot() {
  if (typeof window === 'undefined') return;

  try {
    window.localStorage.removeItem(USER_ME_SNAPSHOT_STORAGE_KEY);
  } catch {
    /* idem */
  }
}

function publishUserProfileRevalidation(result: UserProfileRevalidation) {
  lastUserProfileRevalidation = result;
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new Event(USER_PROFILE_CHANGE_EVENT));
}

/**
 * Avisa quando a conferência em segundo plano do perfil termina.
 *
 * É por aqui que uma sessão que caiu chega às telas que já tinham sido
 * desenhadas a partir do perfil guardado.
 */
export function subscribeToUserProfileRevalidation(
  listener: (result: UserProfileRevalidation) => void,
) {
  if (typeof window === 'undefined') return () => undefined;

  const notify = () => {
    if (lastUserProfileRevalidation) listener(lastUserProfileRevalidation);
  };

  window.addEventListener(USER_PROFILE_CHANGE_EVENT, notify);
  return () => window.removeEventListener(USER_PROFILE_CHANGE_EVENT, notify);
}

let userMeRevalidation: Promise<UserProfile | null> | null = null;

function revalidateUserMeInBackground() {
  if (userMeRevalidation) return userMeRevalidation;

  userMeRevalidation = fetchAPI<UserProfile>('/api/auth/me')
    .then((profile) => {
      writeUserMeSnapshot(profile);
      userMeCache = { at: Date.now(), promise: Promise.resolve(profile) };
      publishUserProfileRevalidation({ profile, error: null });
      return profile;
    })
    .catch((error: unknown) => {
      // Uma sessão recusada não pode continuar valendo pela cópia guardada.
      if (isSessionRejection(error)) {
        invalidateUserMeCache();
      }
      publishUserProfileRevalidation({ profile: null, error });
      return null;
    })
    .finally(() => {
      userMeRevalidation = null;
    });

  return userMeRevalidation;
}

function invalidateUserMeCache() {
  userMeCache = null;
  lastUserProfileRevalidation = null;
  clearUserMeSnapshot();
}

function shouldSyncPreferredChild(endpoint: string, options: RequestInit) {
  if (typeof window === 'undefined') return false;

  const method = (options.method || 'GET').toUpperCase();
  if (method !== 'GET' && method !== 'HEAD') return false;

  return (
    !endpoint.startsWith('/api/auth/') &&
    !endpoint.startsWith('/api/parent/') &&
    endpoint !== '/api/health' &&
    endpoint !== '/health'
  );
}

async function syncPreferredChild(apiBaseUrl: string) {
  const sessionToken = USE_TOKEN_AUTH ? getSessionToken() : null;
  const syncKey = `${apiBaseUrl}|${sessionToken || 'cookie'}|${getStoredActiveChildId() ?? 'none'}`;
  if (preferredChildSyncKey === syncKey) {
    return;
  }
  if (preferredChildSyncPromise) {
    await preferredChildSyncPromise;
    return;
  }

  preferredChildSyncPromise = (async () => {
    const headers = {
      'Content-Type': 'application/json',
      ...(sessionToken ? { Authorization: `Bearer ${sessionToken}` } : {}),
    };
    const [childrenResponse, progressResponse] = await Promise.all([
      fetch(`${apiBaseUrl}/api/parent/children`, {
        credentials: 'include',
        headers,
        cache: 'no-store',
      }),
      fetch(`${apiBaseUrl}/api/parent/progress`, {
        credentials: 'include',
        headers,
        cache: 'no-store',
      }),
    ]);

    if (!childrenResponse.ok || !progressResponse.ok) {
      return;
    }

    const [children, progressSummaries] = await Promise.all([
      childrenResponse.json() as Promise<ChildProfile[]>,
      progressResponse.json() as Promise<ChildProgressSummary[]>,
    ]);
    const preferredChildId = choosePreferredActiveChildId({
      storedActiveChildId: getStoredActiveChildId(),
      storedChoiceIsExplicit: isStoredActiveChildExplicit(),
      children,
      progressSummaries,
      fallbackChildId: children[0]?.id ?? null,
    });

    if (preferredChildId) {
      saveActiveChildId(preferredChildId);
    } else {
      clearActiveChildId();
    }
    preferredChildSyncKey = `${apiBaseUrl}|${sessionToken || 'cookie'}|${getStoredActiveChildId() ?? 'none'}`;
  })().finally(() => {
    preferredChildSyncPromise = null;
  });

  await preferredChildSyncPromise;
}

export interface LessonItem {
  word_en: string;
  word_pt: string;
  example_sentence_en: string;
  example_sentence_pt: string;
}

export interface WordByWordPair {
  en: string;
  pt: string;
}

export interface PhraseBreakdown {
  phrase_en: string;
  phrase_pt: string;
  word_by_word: WordByWordPair[];
}

export interface LessonContent extends Record<string, unknown> {
  daily_goal?: string;
  phrase_breakdowns?: PhraseBreakdown[];
}

export interface LessonQuestion {
  id: number;
  lesson_id: number;
  target_language: string;
  question_type: string;
  front: string;
  back: string;
  supporting_example: string | null;
  front_translation: string | null;
  supporting_example_translation: string | null;
  native_front?: string | null;
  created_at: string;
}

export interface Lesson {
  id: number;
  title: string;
  theme: string;
  objective: string;
  content: LessonContent;
  items: LessonItem[];
  questions: LessonQuestion[];
  is_completed: boolean;
}

export interface LessonSummary {
  id: number;
  title: string;
  theme: string;
  objective: string;
  is_completed: boolean;
  completed_at: string | null;
}

export interface Progress {
  themes_completed: number;
  streak_count: number;
  vocabulary_learned: number;
  last_activity: string | null;
  current_level: number;
  difficult_words: string[];
}

export interface StudyDay {
  id: number | null;
  study_date: string;
  plan_text: string;
  studied_text: string;
  distractions: string[];
  is_study_day: boolean;
  /** The day closed because the child studied, not because somebody typed. */
  closed_by_activity: boolean;
  activity_count: number;
  pomodoro_count: number;
  created_at: string | null;
  updated_at: string | null;
}

/** One card of the study queue. Four kinds share the shape; `kind` picks the UI. */
export interface StudyQueueItem {
  kind: 'lesson_item' | 'vocabulary' | 'lesson_question' | 'study_question';
  ref_id: number;
  source_label: string;
  topic_title: string;
  prompt: string;
  answer: string;
  options: string[];
  correct_option: string | null;
  explanation: string | null;
  example: string | null;
  example_translation: string | null;
  supporting_example: string | null;
  prompt_translation: string | null;
  audio_text: string | null;
  lesson_id: number | null;
  /** Vocabulary cards only: the pair the review endpoint expects back. */
  word_en: string | null;
  word_pt: string | null;
}

export interface StudySession {
  id: number;
  /** active | completed | empty — "empty" means there was nothing owed. */
  status: string;
  session_date: string;
  position: number;
  total: number;
  answered_count: number;
  correct_count: number;
  items: StudyQueueItem[];
  created_at: string | null;
  updated_at: string | null;
}

/** What the home screen needs to choose between starting and continuing. */
export interface StudySessionState {
  has_session: boolean;
  session_id: number | null;
  position: number;
  total: number;
  remaining: number;
  answered_count: number;
  correct_count: number;
  session_date: string | null;
  updated_at: string | null;
  next_label: string;
  due_review: number;
  pending_questions: number;
  lesson_pending: boolean;
}

export type StudyResumeKind =
  | 'guided_session'
  | 'language_lesson'
  | 'language_review'
  | 'coding_subject'
  | 'coding_topic'
  | 'coding_flashcards'
  | 'coding_questions'
  | 'diverse_subject'
  | 'diverse_lesson';

/** The subject the student opened last and how much of it is studied. */
export interface StudyLastSubject {
  id: number;
  name: string;
  href: string;
  topics_total: number;
  topics_done: number;
}

export interface StudyResume {
  has_resume: boolean;
  kind: StudyResumeKind | null;
  href: string;
  label: string;
  updated_at: string | null;
  last_subject?: StudyLastSubject | null;
}

export interface StudyResumeUpdatePayload {
  kind: StudyResumeKind;
  subject_id?: number | string | null;
  topic_id?: number | string | null;
  lesson_id?: number | string | null;
  study_date?: string | null;
  mode?: 'reading' | 'flashcards' | 'questions' | null;
}

export interface StudySessionFinishResult {
  session_id: number;
  answered_count: number;
  correct_count: number;
  day_closed: boolean;
  study_date: string;
}

export interface PrefetchQuestionsResult {
  task_id?: string | null;
  scheduled: boolean;
  pending: number;
  reason: string;
}

export interface PlacementQuestion {
  level: number;
  question: string;
  options: string[];
  correct_option: string;
}

export interface OnboardingState {
  completed: boolean;
  child_count: number;
  child_name: string;
  birth_date: string | null;
  target_language: string;
  base_language: string;
  placement_available: boolean;
  /** Missing on an API from before the terms were recorded. */
  terms_accepted?: boolean;
}

export interface OnboardingResult {
  child_id: number;
  child_name: string;
  level: number;
  level_pinned: boolean;
  target_language: string;
  age_group: string;
  requires_adult_supervision: boolean;
}

export interface StudyDashboard {
  today: StudyDay;
  recent_days: StudyDay[];
  study_streak_count: number;
  last_study_date: string | null;
  question_metrics: QuestionSubjectMetrics[];
}

export interface StudyExamCountdown {
  subject_id: number;
  subject_name: string;
  exam_date: string;
  days_left: number;
  topics_total: number;
  topics_done: number;
  topics_per_day: number;
}

export interface StudyHeatmapDay {
  date: string;
  activities: number;
  reading_parts: number;
}

export interface StudyWeek {
  start: string;
  study_days: number;
  reading_parts: number;
  activities: number;
  pomodoros: number;
  focus_sessions: number;
  focus_goals_met: number;
  focus_leaves: number;
}

export interface StudyReadiness {
  subject_id: number;
  subject_name: string;
  study_tab: string;
  score: number;
  coverage_percent: number;
  practice_accuracy_percent: number | null;
  practice_answers: number;
  exam_name: string | null;
  passing_percent: number | null;
  last_exam_score: number | null;
  exam_attempts: number;
  domains: Array<{ name: string; correct: number; total: number; percent: number }>;
  next_topics: Array<{ topic_id: number; title: string; status: string; attempts: number; accuracy_percent: number | null }>;
}

export interface FocusSession {
  id: number;
  study_date: string;
  goal: string;
  planned_seconds: number;
  started_at: string;
  ended_at: string | null;
  leave_count: number;
  away_seconds: number;
  outcome: 'done' | 'partial' | 'not' | null;
  thoughts: string[];
}

export interface StudyMotivationSubject {
  id: number;
  name: string;
  exam_date: string | null;
  // Where the study area opens it and how much was studied. Absent on an older backend.
  study_tab?: string;
  /** When it was last opened to study; missing on an older API. */
  last_used_at?: string | null;
  discipline_id?: number | null;
  topics_total?: number;
  topics_done?: number;
}

export interface StudyMotivation {
  today: string;
  study_streak_count: number;
  streak_frozen_days: string[];
  freeze_available_this_week: boolean;
  this_week: StudyWeek | null;
  last_week: StudyWeek | null;
  readiness: StudyReadiness[];
  studied_today: boolean;
  reading_parts_today: number;
  daily_reading_goal: number | null;
  daily_reading_goal_unit: 'parts' | 'topics';
  topics_completed_today: number;
  goal_met_today: boolean;
  exams: StudyExamCountdown[];
  subjects: StudyMotivationSubject[];
  heatmap: StudyHeatmapDay[];
}

export interface QuestionSubjectMetrics {
  subject_id: number;
  subject_name: string;
  resolved_count: number;
  correct_count: number;
  error_count: number;
  accuracy_percent: number;
}

export interface StudyDayUpdatePayload {
  plan_text?: string;
  studied_text?: string;
  distractions?: string[];
  pomodoro_count?: number;
}

export interface DailyActivity {
  id: number;
  child_id: number;
  activity_date: string;
  activity_type: string;
  activity_title: string;
  activity_id: number | null;
  result_score: number | null;
  result_details: Record<string, unknown> | null;
  duration_seconds: number | null;
  created_at: string;
}

export interface DailyActivityCreatePayload {
  activity_type: string;
  activity_title: string;
  activity_id?: number | null;
  result_score?: number | null;
  result_details?: Record<string, unknown> | null;
  duration_seconds?: number | null;
}

export interface DailyActivitySummarySchema {
  activity_date: string;
  total_activities: number;
  activities_by_type: Record<string, number>;
  activities: DailyActivity[];
  total_duration_seconds: number;
  average_score: number | null;
  first_activity_at: string | null;
  last_activity_at: string | null;
  questions_answered: number;
  topics_studied: number;
  subjects_studied: number;
  subject_names: string[];
  topic_names: string[];
  /** Pomodoros of that day, so older calendars can draw them too. */
  pomodoro_count: number;
}

export type ActivityPeriod = 'day' | 'month' | 'year' | 'all';

export interface ActivityPeriodSummary {
  period: ActivityPeriod;
  start_date: string | null;
  end_date: string;
  total_activities: number;
  questions_answered: number;
  topics_studied: number;
  subjects_studied: number;
  subject_names: string[];
  topic_names: string[];
  activities_by_type: Record<string, number>;
  total_duration_seconds: number;
}

export type DiverseRating = 'knew' | 'partial' | 'unknown';

export interface CodingTopic {
  id: string;
  topic: string;
  done: boolean;
  answer?: string;
  code_example?: string | null;
  /** Spaced-repetition state for the "Diverso" study mode */
  last_rating?: DiverseRating | null;
  review_count?: number;
  last_reviewed?: string | null;
}

export interface DiverseLessonBlock {
  id: string;
  title: string;
  topic_ids: string[];
  created_at?: string | null;
}

export interface DiverseSubject {
  id: string;
  name: string;
  topics: CodingTopic[];
  lessons?: DiverseLessonBlock[];
}

export interface ChildProgressSummary {
  child: ChildProfile;
  progress: Progress;
}

export interface QuizQuestion {
  id: number;
  question: string;
  options: string[];
  correct_option: string;
  explanation: string;
}

export interface Quiz {
  id: number;
  lesson_id: number;
  questions: QuizQuestion[];
}

export interface QuizSubmitResponse {
  status: string;
  encouragement: string;
}

export interface VocabularyReviewCard {
  card_type: 'vocabulary';
  review_item_id: number;
  word_en: string;
  word_pt: string;
  prompt: string;
  answer: string;
  options: string[];
  difficulty_score: number;
  error_count: number;
  /** Marked by the student to come up more often. */
  is_hard: boolean;
}

export interface VocabularyWord {
  id: number;
  word_en: string;
  word_pt: string;
  status: 'new' | 'learning' | 'learned';
  /** Right answers in a row; `learned_streak` of them make the word learned. */
  streak: number;
  error_count: number;
  is_hard: boolean;
  /** Added by the student, who can edit and delete it. */
  is_custom: boolean;
}

export interface VocabularyLanguage {
  language: string;
  total: number;
  learned: number;
  hard: number;
}

export type VocabularyFilter = 'all' | 'hard' | 'learning' | 'learned' | 'custom';

export interface Vocabulary {
  /** The language of `items`. */
  language: string;
  /** The language the reviews ask about now. */
  study_language: string;
  learned_streak: number;
  languages: VocabularyLanguage[];
  items: VocabularyWord[];
  /** Words that match the filter, not only the ones in `items`. */
  total: number;
  has_more: boolean;
}

export interface LessonQuestionReviewCard {
  card_type: 'lesson_question';
  lesson_question_id: number;
  lesson_id: number;
  prompt: string;
  answer: string;
  question_type: string;
  supporting_example: string | null;
  prompt_translation: string | null;
  supporting_example_translation: string | null;
  difficulty_score: number;
  error_count: number;
}

export type ReviewCard = VocabularyReviewCard | LessonQuestionReviewCard;

export interface ReviewSession<TCard extends ReviewCard = ReviewCard> {
  total_due: number;
  items: TCard[];
}

export interface ReviewSessionOptions {
  /** Restrict the response to cards supported by vocabulary-only review screens. */
  vocabularyOnly?: boolean;
}

export interface ReviewAttemptResult {
  card_type: 'vocabulary' | 'lesson_question';
  card_id: number;
  difficulty_score: number;
  next_review: string;
  error_count: number;
  correct_count: number;
}

export type ReviewAttemptPayload =
  | {
      card_type: 'vocabulary';
      review_item_id?: number;
      word_en: string;
      word_pt: string;
      correct: boolean;
    }
  | {
      card_type: 'lesson_question';
      lesson_question_id: number;
      correct: boolean;
    };

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface ChatResponse {
  response: string;
  audio_url: string | null;
}

export interface SpeakResponse {
  audio_url: string | null;
  fallback_text?: string | null;
  /** BCP-47 tag of the spoken language ("fr-FR"), for the browser fallback. */
  lang?: string | null;
}

export interface ParentSettings {
  id: number;
  name: string;
  /** Derived from birth_date when the profile has one. */
  age_group: string;
  birth_date: string | null;
  age: number | null;
  requires_adult_supervision: boolean;
  supervision_notice: string | null;
  base_language: string;
  current_level: number;
  streak_count: number;
  last_activity: string | null;
  voice_preference: string;
  auto_audio: boolean;
  target_language: string;
}

export interface ChildProfile {
  id: number;
  name: string;
  /** Derived from birth_date when the profile has one. */
  age_group: string;
  birth_date: string | null;
  age: number | null;
  /** True for a profile under 18; the notice is the clause the terms state. */
  requires_adult_supervision: boolean;
  supervision_notice: string | null;
  base_language: string;
  current_level: number;
  streak_count: number;
  last_activity: string | null;
  voice_preference: string;
  auto_audio: boolean;
  target_language: string;
}

export interface ParentSettingsUpdatePayload {
  child_name?: string;
  age_group?: string;
  /** ISO date. Sending it also updates the age band derived from it. */
  birth_date?: string | null;
  voice_preference?: string;
  auto_audio?: boolean;
  target_language?: string;
  /** Language lessons are explained in. */
  base_language?: string;
}

export interface GenerateLessonPayload {
  topic?: string;
  quantity?: number;
}

export interface CreateChildPayload {
  name: string;
  age_group?: string;
  birth_date?: string | null;
  voice_preference?: string;
  auto_audio?: boolean;
  target_language?: string;
  /** Language lessons are explained in. */
  base_language?: string;
}

export interface GenerateLessonResponse {
  status: string;
  lesson: Lesson;
  lessons: Lesson[];
  message: string;
}

export interface LevelLabel {
  level: number;
  label: string;
}

export interface LevelAnalysis {
  level: number;
  label: string;
  vocabulary_learned: number;
  quiz_accuracy: number;
  avg_review_difficulty: number;
  /** Questions answered needed to reach the next level. 0 when already at the top. */
  next_level_at: number;
  target_language: string;
  questions_answered: number;
  /** True when the level was pinned by hand instead of following the automatic ladder. */
  is_manual_level: boolean;
  min_level: number;
  max_level: number;
  level_labels: LevelLabel[];
}

export interface BookPage {
  id: number;
  page_number: number;
  text_en: string;
  text_pt: string;
  vocabulary: string[];
}

export interface Book {
  id: number;
  title: string;
  theme: string;
  level: number;
  num_pages: number;
  created_at: string;
  pages: BookPage[];
}

export interface BookSummary {
  id: number;
  title: string;
  theme: string;
  level: number;
  num_pages: number;
  created_at: string;
}

export interface BookOutlinePage {
  page_number: number;
  scene: string;
  key_vocabulary: string[];
}

export interface BookOutline {
  title: string;
  theme: string;
  synopsis: string;
  characters: string[];
  page_outlines: BookOutlinePage[];
  level: number;
  num_pages: number;
  target_language: string;
}

export interface GenerateBookOutlinePayload {
  level?: number;
  num_pages: number;
  theme: string;
}

export interface StartBookPayload {
  title: string;
  theme: string;
  level: number;
  num_pages: number;
  target_language?: string;
}

export interface GeneratePagePayload {
  outline: BookOutline;
  page_number: number;
  context_pages: Array<{ page_number: number; text_en: string; text_pt: string; vocabulary: string[] }>;
}

// Uma conta nova fica em "pending" ate o administrador aprovar.
export type AccountStatus = 'pending' | 'approved' | 'rejected';

export interface UserProfile {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  created_at: string;
  status: AccountStatus;
  is_admin: boolean;
  // A "Try the demo" account: sample data, most changes refused.
  is_demo?: boolean;
  // Which optional modules this account switched on. Absent on an older backend,
  // in which case the UI falls back to showing everything it always showed.
  modules?: Record<string, boolean>;
  // What this account sees before everybody else. Absent on an older backend.
  experiments?: string[];
  // The terms changed since this account accepted them.
  terms_outdated?: boolean;
}

export interface BillingPlan {
  code: string;
  name: string;
  description: string;
  price_cents: number;
  currency: string;
  interval: string;
  // -1 means unlimited, in both fields.
  max_children: number;
  monthly_ai_generations: number;
  daily_ai_generations?: number;
  trial_days: number;
}

export interface BillingSubscription {
  plan: BillingPlan;
  status: string;
  trial_ends_at: string | null;
  current_period_end: string | null;
  cancel_at_period_end: boolean;
  children_used: number;
  generations_used: number;
  generations_remaining: number;
  provider: string;
  daily_ai_limit?: number;
  payments_enabled?: boolean;
  can_cancel?: boolean;
  checkout_pending?: boolean;
  trial_available?: boolean;
}

export interface ModuleInfo {
  id: string;
  label: string;
  description: string;
  enabled: boolean;
  locked: boolean;
}

export interface ModuleSettings {
  modules: ModuleInfo[];
}

export interface UserRegisterPayload {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  /** Recorded by the API with the date and the version of the text. */
  accept_terms: boolean;
}

/** What the API of this deployment offers, readable without an account. */
export interface PublicConfig {
  google_login: boolean;
  demo: boolean;
  signup_mode: 'manual' | 'open';
  email: boolean;
  payments: boolean;
  terms_version: string;
}

// Admin Learn types
export interface AdminModule {
  slug: string;
  title: string;
  category: string;
  description: string;
  total_sections: number;
  total_quiz: number;
}

export interface AdminModuleSection {
  title: string;
  body: string;
  code_example?: string;
}

export interface AdminModuleQuizQuestion {
  id: number;
  question: string;
  options: string[];
  correct_option: string;
  explanation: string;
}

export interface AdminModulePracticeCase {
  input: string;
  expected: string;
}

export interface AdminModulePractice {
  id: number;
  title: string;
  difficulty: 'easy' | 'medium' | 'hard' | string;
  prompt: string;
  starter_code: string;
  solution: string;
  explanation: string;
  test_cases: AdminModulePracticeCase[];
}

export interface AdminModuleDetail {
  slug: string;
  title: string;
  category: string;
  description: string;
  sections: AdminModuleSection[];
  practice?: AdminModulePractice[];
  quiz: AdminModuleQuizQuestion[];
}

export interface AdminFlashcard {
  id: number;
  front: string;
  back: string;
  category: string;
  code_example: string | null;
  created_at: string;
}

export interface AdminFlashcardPayload {
  front: string;
  back: string;
  category: string;
  code_example?: string;
}

export interface GeneratedFlashcard {
  topic: string;
  answer: string;
  code_example?: string | null;
}

export interface UserAISettings {
  provider: string;
  model: string;
  base_url: string | null;
  has_api_key: boolean;
  api_key_preview: string | null;
  use_global_key: boolean;
}

export interface AIProvider {
  id: string;
  label: string;
  default_model: string;
  requires_base_url: boolean;
  is_default: boolean;
}

export interface UserAISettingsPayload {
  provider: string;
  api_key?: string;
  model?: string;
  base_url?: string;
  use_global_key?: boolean;
}

export interface AICredits {
  credits: number;
  used: number;
  total_used: number;
  daily_limit: number;
  unlimited: boolean;
  /** False for the admin and for anyone on their own key: nothing to meter. */
  metered: boolean;
}

export interface AdminUser {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  auth_provider: string;
  created_at: string;
  status: AccountStatus;
  is_admin: boolean;
  reviewed_at: string | null;
  review_note: string | null;
  ai_settings: UserAISettings;
  ai_credits: AICredits;
}

export interface AdminStudyStreak {
  profile_id: number;
  profile_name: string;
  streak_days: number;
  last_study_date: string | null;
}

export interface AdminProfileMetrics {
  profile_id: number;
  profile_name: string;
  study_days: number;
  study_days_last_7: number;
  study_days_last_30: number;
  first_study_date: string | null;
  last_study_date: string | null;
  study_seconds: number;
  activities: number;
  questions_answered: number;
  questions_correct: number;
  lessons_completed: number;
  topics_studied: number;
  subjects_studied: number;
  exams_finished: number;
  pomodoros: number;
}

export interface AdminUserMetrics {
  last_seen_at: string | null;
  profiles: AdminProfileMetrics[];
}

export type AdminNotificationType =
  | 'account_approval_requested'
  | 'account_approved'
  | 'account_rejected';

export interface AdminNotification {
  id: string;
  type: AdminNotificationType;
  user_id: number;
  user_name: string;
  user_email: string;
  status: AccountStatus;
  occurred_at: string;
}

export interface AdminSystemHealth {
  status: string;
  database: string;
  timestamp: string;
  // "ok" or "off". Absent on an older backend.
  email?: string;
  google_login?: string;
  payments?: string;
  payment_notifications?: string;
  signup_mode?: string;
}

export interface AdminOverview {
  total_users: number;
  pending_users: number;
  approved_users: number;
  rejected_users: number;
  signups_last_7_days: number;
  children: number;
  ai_authorized_users: number;
  out_of_credit_users: number;
  ai_credits_spent: number;
  recent_notifications: AdminNotification[];
}

// ── Coding Curriculum ──────────────────────────────────────────────────────

export interface ProgrammingSubject {
  id: number;
  child_id: number;
  name: string;
  description: string | null;
  context: string | null;
  icon_emoji: string | null;
  relevance: number;
  last_used_at: string | null;
  /** Which list the subject belongs to: programming or "Outras disciplinas". */
  track?: 'programming' | 'general';
  /** The discipline (Francês, Direito...) of a general subject. */
  discipline_id?: number | null;
  created_at: string;
  topic_count: number;
  studied_count: number;
  due_review_count: number;
}

/** A ready subject of the shared collection: adding it copies its lessons and uses no AI. */
export interface SharedCourse {
  id: number;
  discipline_name: string;
  discipline_emoji: string | null;
  subject_name: string;
  description: string | null;
  icon_emoji: string | null;
  topic_count: number;
  question_count: number;
  flashcard_count: number;
  added: boolean;
}

/** A discipline of "Outras disciplinas": holds subjects the way programming does. */
export interface StudyDiscipline {
  id: number;
  name: string;
  description: string | null;
  icon_emoji: string | null;
  subject_count: number;
  created_at: string;
  // Absent on an older backend, which has no public disciplines.
  is_public?: boolean;
  is_blocked?: boolean;
  can_publish?: boolean;
}

export interface RepositoryDiscipline {
  id: number;
  name: string;
  description: string | null;
  icon_emoji: string | null;
  use_count: number;
  subjects: { id: number; name: string; icon_emoji: string | null; lesson_count: number; added: boolean }[];
}

/** Disciplines other students published. A minor's profile neither browses nor publishes. */
export interface Repository {
  can_browse: boolean;
  can_publish: boolean;
  items: RepositoryDiscipline[];
  page: number;
  total: number;
  total_pages: number;
}

export interface RepositoryOutline {
  id: number;
  name: string;
  lessons: { title: string; text: string }[];
}

export type ContentReportReason = 'wrong' | 'offensive' | 'personal_data' | 'copyright' | 'other';

export interface ContentReport {
  id: number;
  kind: 'discipline' | 'course';
  target_id: number;
  target_name: string;
  reason: ContentReportReason;
  details: string | null;
  status: 'open' | 'dismissed' | 'removed';
  created_at: string;
  hidden: boolean;
}

/**
 * Limits of the "Controle de estudos", mirroring StudyLogEntry*Schema in
 * apps/api/schemas/schemas.py, so a long paste is stopped in the form instead
 * of being thrown away by a 422. scripts/test_study_log.py fails if either side
 * moves without the other.
 */
export const STUDY_LOG_LIMITS = {
  content: 100_000,
  title: 200,
  discipline: 100,
  subject: 100,
  summary: 12_000,
  minutes: 1440,
} as const;

/** Where an entry came from: written, uploaded, or picked up from the app. */
export type StudyLogSource = 'manual' | 'file' | 'topic' | 'lesson' | 'day_note';

/** One line of the "Controle de estudos" — everything but the long texts. */
export interface StudyLogEntryItem {
  id: number;
  studied_on: string;
  title: string;
  /** True while nobody typed the title: the AI may still replace it. */
  title_is_auto: boolean;
  discipline: string;
  subject: string | null;
  /** Set when the subject is one of the curriculum's. */
  subject_id: number | null;
  /** True when the AI chose the subject. */
  subject_is_auto: boolean;
  source: StudyLogSource;
  source_id: number | null;
  source_filename: string | null;
  duration_minutes: number | null;
  has_content: boolean;
  has_summary: boolean;
  last_reviewed_at: string | null;
  review_count: number;
  /** Share of the sheet's questions known last time, 0-100. */
  last_review_score: number | null;
  created_at: string;
  updated_at: string;
}

export interface StudyLogEntry extends StudyLogEntryItem {
  content: string | null;
  /** The study sheet, in Markdown. */
  summary: string | null;
  summary_updated_at: string | null;
  /** Where the topic or lesson opens again; null when it is gone. */
  open_href: string | null;
  /** Whether there is anything to write a sheet from. */
  can_summarize: boolean;
}

export interface StudyLogSubjectOption {
  name: string;
  subject_id: number | null;
}

export interface StudyLogDisciplineOption {
  name: string;
  kind: 'programming' | 'discipline' | 'language' | 'log';
  subjects: StudyLogSubjectOption[];
}

export interface StudyLogOptions {
  disciplines: StudyLogDisciplineOption[];
  /** Whether a sheet can be written at all (a key of one's own, or credit). */
  ai_available: boolean;
}

export interface CreateStudyLogPayload {
  discipline: string;
  /** Empty: the AI picks one of the discipline's subjects, or names one. */
  subject?: string | null;
  /** Empty: a provisional title until the AI writes one. */
  title?: string | null;
  content?: string | null;
  source_filename?: string | null;
  duration_minutes?: number | null;
  studied_on?: string | null;
}

export interface StudyLogSearchResult {
  id: number;
  /** The stretch of text around the first word found; null when only the title matched. */
  snippet: string | null;
  field: 'content' | 'summary' | 'title';
}

export interface StudyLogRenameResult {
  updated: number;
  name: string | null;
}

export interface StudyLogNotebook {
  title: string;
  discipline: string;
  subject: string | null;
  /** The sheets joined, in Markdown. */
  content: string;
  entry_count: number;
  summarized_count: number;
  pending: Array<{ id: number; title: string; can_summarize: boolean }>;
}

export interface StudyLogReviewItem {
  id: number;
  title: string;
  discipline: string;
  subject: string | null;
  studied_on: string;
  last_reviewed_at: string | null;
  review_count: number;
  last_review_score: number | null;
  questions: Array<{ question: string; answer: string }>;
}

/** The numbers of a period of the log, computed by the API (never by the AI). */
export interface StudyLogPeriodStats {
  start: string;
  end: string;
  days: number;
  /** Only the time the learner typed; entries picked up on their own carry none. */
  total_minutes: number;
  entry_count: number;
  study_days: number;
  longest_streak: number;
  longest_gap: number;
  average_minutes_per_study_day: number;
  /** The period of the same length right before. */
  previous: { start: string; end: string; total_minutes: number; entry_count: number; study_days: number };
  daily: Array<{ date: string; minutes: number; entries: number }>;
  /** Monday first. */
  weekdays: Array<{ minutes: number; entries: number }>;
  disciplines: Array<{
    name: string;
    minutes: number;
    entries: number;
    subjects: Array<{ name: string | null; minutes: number; entries: number }>;
  }>;
  sheets: { with_sheet: number; without_sheet: number };
  reviews: {
    /** Reviews done in the period, whatever day the entries were studied. */
    sessions: number;
    questions: number;
    known: number;
    score: number | null;
    never_reviewed: number;
    weak: Array<{ title: string; discipline: string; subject: string | null; score: number }>;
  };
}

export interface StudyLogAnalysisItem {
  id: number;
  period_start: string;
  period_end: string;
  title: string;
  created_at: string;
  updated_at: string;
}

/** The AI's analysis of a period, with the numbers it was written from. */
export interface StudyLogAnalysis extends StudyLogAnalysisItem {
  content: string;
  stats: StudyLogPeriodStats | null;
}

export interface UpdateStudyLogPayload {
  discipline?: string;
  /** "" clears the subject and hands the choice back to the AI. */
  subject?: string;
  title?: string;
  content?: string;
  /** 0 clears the time. */
  duration_minutes?: number;
  studied_on?: string;
  summary?: string;
}

/** The AI's proposal for the next subject. Nothing is saved until it is created. */
export interface SuggestedSubject {
  name: string;
  description: string;
  icon_emoji: string | null;
  reason: string;
}

export type CodingSubjectSort = 'last_used' | 'created_at' | 'alphabetical' | 'relevance';

export interface ProgrammingSubjectPage {
  items: ProgrammingSubject[];
  page: number;
  page_size: 10;
  total: number;
  total_pages: number;
  /** Every subject, also the ones a search leaves out. */
  subject_count: number;
  topic_count: number;
  studied_count: number;
  due_review_count: number;
}

export interface AISectionContent {
  title: string;
  body: string;
  code_example?: string | null;
}

export interface AIQuizQuestion {
  id: number;
  question: string;
  options: string[];
  correct_option: string;
  explanation: string;
}

export interface TopicAIContent {
  sections: AISectionContent[];
  quiz: AIQuizQuestion[];
  flashcards: { front: string; back: string; code_example?: string | null }[];
}

export interface ProgrammingTopic {
  id: number;
  subject_id: number;
  title: string;
  order_index: number;
  status: 'not_started' | 'studied' | 'mastered';
  ai_content: TopicAIContent | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  flashcard_count: number;
  has_summary?: boolean;
  /** Where the reader stopped and which steps they starred, by step index. */
  reading_progress?: TopicReadingProgress | null;
}

export interface TopicReadingProgress {
  step_index: number;
  favorites: number[];
  /** Furthest part reached; the server keeps its own copy for the daily goal. */
  max_step?: number | null;
}

export interface ProgrammingFlashcard {
  id: number;
  topic_id: number;
  subject_id: number;
  front: string;
  back: string;
  code_example: string | null;
  created_at: string;
}

export interface ProgrammingQuestion {
  id: number;
  topic_id: number;
  subject_id: number;
  question: string;
  options: string[];
  correct_option: string;
  explanation: string;
  attempt_count: number;
  correct_count: number;
  error_count: number;
  last_selected_option: string | null;
  next_review?: string | null;
  last_answered_at: string | null;
  created_at: string;
}

export interface GenerateProgrammingQuestionsPayload {
  context?: string;
}

export interface ProgrammingQuestionAttemptResult {
  question_id: number;
  correct: boolean;
  attempt_count: number;
  correct_count: number;
  error_count: number;
  last_selected_option: string;
  next_review?: string | null;
  last_answered_at: string;
}

// ── Exam simulado ─────────────────────────────────────────────────────────────

export interface ExamDomain {
  name: string;
  weight: number;
}

export interface Exam {
  id: number;
  code: string;
  name: string;
  subject_id: number | null;
  question_count: number;
  duration_minutes: number;
  passing_percent: number;
  /** Empty for a general simulado: no per-domain blueprint, just the pool. */
  domains: ExamDomain[];
  created_at: string;
}

export interface ExamPoolDomain extends ExamDomain {
  available: number;
  target: number;
}

export interface ExamOverview {
  active_mode: 'standard' | 'competition' | null;
  active_paper_id: number | null;
  mistakes_count: number;
  error_history: { attempt_id: number; mode: 'standard' | 'competition'; finished_at: string; total: number; errors: number; error_percent: number }[];
  exam: Exam;
  pool_size: number;
  pool_by_domain: ExamPoolDomain[];
  best_score_percent: number | null;
  attempts_count: number;
  /** Set while a sitting is open, so the list offers to continue it. */
  active_attempt_id: number | null;
  active_seconds_remaining: number | null;
}

/** What the client may see while a sitting is open: no answer key, no explanation. */
export interface ExamAttemptQuestion {
  id: number;
  order_index: number;
  domain: string;
  question: string;
  options: string[];
  response_type: 'single' | 'multiple';
}

export interface ExamAttempt {
  mode?: 'standard' | 'competition';
  paper_id?: number | null;
  duration_minutes?: number | null;
  id: number;
  exam_id: number;
  status: 'in_progress' | 'finished' | 'expired';
  started_at: string;
  finished_at: string | null;
  duration_seconds: number | null;
  question_count: number;
  correct_count: number;
  score_percent: number | null;
  passed: boolean | null;
  domain_breakdown: Record<string, { total: number; correct: number }>;
}

export interface ExamAttemptAnswerState {
  exam_question_id: number;
  selected_options: string[];
}

export interface ExamAttemptStart {
  attempt: ExamAttempt;
  exam: Exam;
  questions: ExamAttemptQuestion[];
  /** What was already marked, so a resumed sitting comes back filled in. */
  answers: ExamAttemptAnswerState[];
  /** Counted from when the attempt started, not from when the screen opened. */
  seconds_remaining: number;
  resumed: boolean;
}

export interface ExamQuestionFull {
  option_explanations: Record<string, string>;
  source_excerpt: string | null;
  id: number;
  exam_id: number;
  domain: string;
  question: string;
  options: string[];
  correct_options: string[];
  response_type: 'single' | 'multiple';
  explanation: string;
  reference_url: string | null;
  difficulty: string;
  created_at: string;
}

export interface ExamAttemptReviewItem {
  question: ExamQuestionFull;
  selected_options: string[];
  correct: boolean;
}

export interface ExamAttemptResult {
  attempt: ExamAttempt;
  exam: Exam;
  review: ExamAttemptReviewItem[];
}

export interface ExamPaper {
  id: number;
  exam_id: number;
  status: 'planned' | 'incomplete' | 'ready';
  question_count: number;
  duration_minutes: number;
  generated_count: number;
  plan: { domain: string; count: number; source_label: string }[];
  error: string | null;
  created_at: string;
}

/** Where a simulado's questions can come from: any subject that already has some. */
export type ExamSourceArea = 'coding' | 'general' | 'diverse' | 'english';

export interface ExamSource {
  area: ExamSourceArea;
  /** Programming subjects only; the other areas are identified by name. */
  subject_id: number | null;
  subject_name: string;
  question_count: number;
  /** The simulado already built from this subject, if any. */
  exam_id: number | null;
}

export interface ExamFromSubjectResult {
  exam: Exam;
  imported: number;
  skipped: number;
  pool_size: number;
}

/** Study areas outside the programming curriculum that support the simulado. */
export type StudyQuestionArea = 'diverse' | 'english';

export interface StudyQuestion {
  id: number;
  area: StudyQuestionArea;
  subject_name: string;
  topic_key: string;
  topic_title: string;
  question: string;
  options: string[];
  correct_option: string;
  explanation: string;
  attempt_count: number;
  correct_count: number;
  error_count: number;
  last_selected_option: string | null;
  next_review?: string | null;
  last_answered_at: string | null;
  created_at: string;
}

export interface StudyQuestionTarget {
  area: StudyQuestionArea;
  subject_name: string;
  topic_key: string;
  topic_title: string;
}

export interface StudyQuestionAttemptResult {
  question_id: number;
  correct: boolean;
  attempt_count: number;
  correct_count: number;
  error_count: number;
  last_selected_option: string;
  next_review?: string | null;
  last_answered_at: string;
}

export interface DeepenCodingReadingPayload {
  step_type: 'section' | 'quiz';
  title?: string;
  body?: string;
  code_example?: string | null;
  question?: string;
  options?: string[];
  correct_option?: string;
  explanation?: string;
  user_question?: string;
}

export interface DeepenCodingReadingResponse {
  content: string;
}

export interface TopicSummary {
  topic_id: number;
  title: string;
  content: string;
  /** When the stored sheet was last written; null while it has never been saved. */
  updated_at: string | null;
}

export interface PendingSummaryTopic {
  topic_id: number;
  title: string;
}

export interface CodingSubjectSummary {
  content: string;
  topic_count: number;
  summarized_count: number;
  pending: PendingSummaryTopic[];
  estimated_credits: number;
}

export interface CodingReviewCard {
  review_item_id: number;
  flashcard_id: number;
  subject_id: number;
  front: string;
  back: string;
  code_example: string | null;
  difficulty_score: number;
  error_count: number;
}

export interface CodingReviewSession {
  total_due: number;
  items: CodingReviewCard[];
}

export interface CodingReviewAttemptResult {
  review_item_id: number;
  difficulty_score: number;
  next_review: string;
  error_count: number;
  correct_count: number;
}

export type ReviewRating = 'knew' | 'partial' | 'unknown';

// ── Flashcard deck (Anki-style) ────────────────────────────────────────────
export type DeckRating = 'again' | 'hard' | 'good' | 'easy';
export type DeckCardStateName = 'new' | 'learning' | 'review' | 'relearning';

export interface DeckConfig {
  new_per_day: number;
  max_reviews_per_day: number;
  learning_steps: string;
  relearning_steps: string;
  graduating_interval: number;
  easy_interval: number;
  desired_retention: number;
  maximum_interval: number;
  insertion_order: 'sequential' | 'random';
  new_cards_ignore_review_limit: boolean;
  leech_threshold: number;
  leech_action: 'tag' | 'suspend';
  fsrs_parameters: string;
}

export interface DeckStats {
  total: number;
  new: number;
  learning: number;
  review_due: number;
  new_left_today: number;
  reviews_left_today: number;
}

export interface DeckCard {
  review_item_id: number;
  flashcard_id: number;
  topic_id: number;
  topic_title: string;
  front: string;
  back: string;
  code_example: string | null;
  state: DeckCardStateName;
  due: string;
  interval_label: string;
  reps: number;
  lapses: number;
  suspended: boolean;
  is_leech: boolean;
}

export interface DeckOverview {
  subject_id: number;
  subject_name: string;
  config: DeckConfig;
  stats: DeckStats;
  cards: DeckCard[];
}

export interface DeckStudyCard {
  review_item_id: number;
  flashcard_id: number;
  topic_title: string;
  front: string;
  back: string;
  code_example: string | null;
  state: DeckCardStateName;
  previews: Record<DeckRating, string>;
}

export interface DeckStudySession {
  stats: DeckStats;
  items: DeckStudyCard[];
}

export interface DeckAttemptResult {
  review_item_id: number;
  state: DeckCardStateName;
  next_review: string;
  interval_label: string;
  stats: DeckStats;
}

export interface LeetCodeMethod {
  id: number;
  name: string;
  category: string | null;
  language: string;
  explanation: string;
  code_example: string;
  example_output: string;
  complexity_time: string | null;
  complexity_space: string | null;
  order_index: number;
  created_at: string;
}

export class ApiError extends Error {
  readonly status?: number;
  readonly detail?: string;
  readonly code: 'offline' | 'http' | 'parse' | 'unconfigured';

  constructor(
    message: string,
    options: {
      status?: number;
      detail?: string;
      code?: 'offline' | 'http' | 'parse' | 'unconfigured';
    } = {},
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = options.status;
    this.detail = options.detail;
    this.code = options.code ?? 'http';
  }

  get isOffline() {
    return this.code === 'offline';
  }

  get isUnconfigured() {
    return this.code === 'unconfigured';
  }
}

async function parseError(response: Response): Promise<ApiError> {
  const contentType = response.headers.get('content-type') || '';
  let detail = response.statusText;

  if (contentType.includes('application/json')) {
    try {
      const data = (await response.json()) as { detail?: string };
      detail = data.detail || detail;
    } catch {
      detail = response.statusText;
    }
  } else {
    try {
      detail = await response.text();
    } catch {
      detail = response.statusText;
    }
  }

  return new ApiError(detail || 'Algo deu errado.', {
    status: response.status,
    detail,
  });
}

function isSafeRetryRequest(options: RequestInit) {
  const method = (options.method || 'GET').toUpperCase();
  return method === 'GET' || method === 'HEAD';
}

async function performApiFetch(url: string, options: RequestInit) {
  const activeChildId = getStoredActiveChildId();
  const sessionToken = USE_TOKEN_AUTH ? getSessionToken() : null;

  return fetch(url, {
    ...options,
    // Mantem o cookie para o fluxo same-site (desktop); o token cobre o celular.
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...(activeChildId ? { 'X-Child-ID': String(activeChildId) } : {}),
      // A lingua em que a pessoa esta lendo o app. O servidor usa isso para
      // escrever as traducoes das licoes na mesma lingua da interface. Vem do
      // <html lang>, que o LocaleScript grava antes da primeira pintura, em vez
      // de um import: este modulo e carregado isolado pelos testes e nao deve
      // depender da camada de UI.
      ...(typeof document === 'undefined'
        ? {}
        : { 'X-App-Locale': document.documentElement.lang || 'pt-BR' }),
      ...(sessionToken ? { Authorization: `Bearer ${sessionToken}` } : {}),
      ...options.headers,
    },
    cache: 'no-store',
  });
}

export async function fetchAPI<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const apiBaseUrl = await resolveApiBaseUrl();
  if (!apiBaseUrl) {
    throw new ApiError('Este aparelho ainda não está conectado a um backend. Rode o launcher com o tunnel ativo ou abra a página de conexão e salve a URL atual do tunnel.', {
      code: 'unconfigured',
    });
  }
  if (shouldSyncPreferredChild(endpoint, options)) {
    // Without a child chosen there is no X-Child-ID to send, so the answer would
    // come back for whichever child the backend picks: that first sync has to
    // finish first. Once one is stored the header is already right, and
    // re-deciding the preference ahead of the request only spends two round
    // trips before anything at all can appear on the screen — so from then on it
    // runs alongside the request instead of in front of it.
    if (getStoredActiveChildId() === null) {
      await syncPreferredChild(apiBaseUrl);
    } else {
      void syncPreferredChild(apiBaseUrl).catch(() => {
        /* a revalidação em segundo plano não pode derrubar a chamada real */
      });
    }
  }

  let response: Response;
  try {
    response = await performApiFetch(`${apiBaseUrl}${endpoint}`, options);
  } catch (error) {
    console.error('API call failed:', error);
    if (isSafeRetryRequest(options)) {
      const fallbackBaseUrl = await resolveApiBaseUrlAfterOfflineFailure(apiBaseUrl);
      if (fallbackBaseUrl) {
        try {
          if (shouldSyncPreferredChild(endpoint, options)) {
            await syncPreferredChild(fallbackBaseUrl);
          }
          response = await performApiFetch(`${fallbackBaseUrl}${endpoint}`, options);
          clearSavedApiBaseUrl();
        } catch (fallbackError) {
          console.error('API fallback call failed:', fallbackError);
          throw new ApiError('O tutor não conseguiu acessar o backend.', {
            code: 'offline',
          });
        }
      } else {
        throw new ApiError('O tutor não conseguiu acessar o backend.', {
          code: 'offline',
        });
      }
    } else {
      throw new ApiError('O tutor não conseguiu acessar o backend.', {
        code: 'offline',
      });
    }
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  // A 204 has no body by definition, so asking for JSON would fail on a call
  // that actually succeeded — which is what every DELETE here answers with.
  if (response.status === 204) {
    return undefined as T;
  }

  try {
    return (await response.json()) as T;
  } catch (error) {
    console.error('API parse failed:', error);
    throw new ApiError('O tutor respondeu, mas não foi possível ler a resposta.', {
      code: 'parse',
    });
  }
}
function getReviewSession(
  limit: number,
  options: { vocabularyOnly: true },
): Promise<ReviewSession<VocabularyReviewCard>>;
function getReviewSession(limit?: number, options?: ReviewSessionOptions): Promise<ReviewSession>;
function getReviewSession(
  limit = 5,
  { vocabularyOnly = false }: ReviewSessionOptions = {},
): Promise<ReviewSession> {
  return fetchAPI<ReviewSession>(
    `/api/review?limit=${limit}${vocabularyOnly ? '&vocabulary_only=true' : ''}`,
  );
}

// ── Objetivos ────────────────────────────────────────────────────────────────
// Um objetivo carrega a lista do que precisa ser estudado e a porcentagem que
// essa lista já alcançou. Toda escrita devolve o objetivo inteiro e recalculado,
// então a tela nunca precisa refazer a conta do backend.

export type ObjectiveArea = 'free' | 'language' | 'coding' | 'diverse' | 'exam';

export interface ObjectiveStudyTarget {
  key: string;
  title: string;
  subject: string | null;
  topic_id: number | null;
  subject_id: number | null;
  available: boolean;
}

export interface ObjectiveStudyScope {
  discipline_key: string;
  discipline: string;
  targets: ObjectiveStudyTarget[];
  available: boolean;
}

export interface ObjectiveStudyScopeInput {
  discipline_key: string;
  target_keys: string[];
}

export interface ObjectiveStudyOptions {
  disciplines: Array<{ key: string; name: string; targets: ObjectiveStudyTarget[] }>;
  ai_available: boolean;
  ai_unavailable_reason: string | null;
}

export interface ObjectiveStudyAnalysis {
  progress_percent: number | null;
  remaining_percent: number | null;
  confidence: 'low' | 'medium' | 'high';
  summary: string;
  studied: string[];
  gaps: string[];
  next_steps: string[];
  evidence_count: number;
  evidence_refs: string[];
  context_truncated: boolean;
  generated_at: string;
  stale: boolean;
}

export interface ObjectiveItem {
  id: number;
  objective_id: number;
  title: string;
  notes: string | null;
  area: ObjectiveArea;
  weight: number;
  done: boolean;
  completed_at: string | null;
  /** True when studying checked this off rather than the learner. */
  auto_completed: boolean;
  order_index: number;
  created_at: string;
}

export interface Objective {
  id: number;
  child_id: number;
  title: string;
  description: string | null;
  icon_emoji: string | null;
  target_date: string | null;
  status: 'active' | 'archived';
  achieved_at: string | null;
  order_index: number;
  plan_id: number | null;
  plan_order: number | null;
  created_at: string;
  updated_at: string;
  items: ObjectiveItem[];
  item_count: number;
  done_count: number;
  total_weight: number;
  done_weight: number;
  progress_percent: number;
  days_remaining: number | null;
  study_scope?: ObjectiveStudyScope | null;
  study_analysis?: ObjectiveStudyAnalysis | null;
  study_analysis_pending?: boolean;
}

export interface ObjectivesSummary {
  active_count: number;
  achieved_count: number;
  archived_count: number;
  total_items: number;
  done_items: number;
  average_progress_percent: number;
  objectives: Objective[];
}

export interface CreateObjectiveItemPayload {
  title: string;
  notes?: string | null;
  area?: ObjectiveArea;
  weight?: number;
}

export interface CreateObjectivePayload {
  title: string;
  description?: string | null;
  icon_emoji?: string | null;
  target_date?: string | null;
  items?: CreateObjectiveItemPayload[];
  study_scope?: ObjectiveStudyScopeInput | null;
}

export interface UpdateObjectivePayload {
  title?: string;
  description?: string | null;
  icon_emoji?: string | null;
  target_date?: string | null;
  clear_target_date?: boolean;
  status?: 'active' | 'archived';
  study_scope?: ObjectiveStudyScopeInput | null;
}

export interface UpdateObjectiveItemPayload {
  title?: string;
  notes?: string | null;
  area?: ObjectiveArea;
  weight?: number;
  done?: boolean;
}

// ── Planos de estudo ─────────────────────────────────────────────────────────
// "Criar plano" monta um rascunho (pela IA ou a partir de um modelo pronto) que
// só vira objetivos depois de revisado. Cada prioridade aceita é um objetivo
// comum ligado ao plano, então a porcentagem vem das mesmas checklists.

export interface PlanItemDraft {
  title: string;
  notes?: string | null;
  area: ObjectiveArea;
  weight: number;
}

export interface PlanPriorityDraft {
  title: string;
  why?: string | null;
  icon_emoji?: string | null;
  items: PlanItemDraft[];
  /** Só na revisão: o objetivo que esta prioridade continua. */
  objective_id?: number | null;
}

export interface PlanAvoid {
  title: string;
  reason?: string | null;
}

export interface PlanDraft {
  title: string;
  diagnosis: string;
  focus?: string | null;
  priorities: PlanPriorityDraft[];
  avoid: PlanAvoid[];
  shortest_path: string[];
  source: string;
  /** Só na revisão: o plano revisado e as prioridades que a revisão deixou de fora. */
  plan_id?: number | null;
  dropped_objective_ids: number[];
}

export interface PlanForm {
  goal: string;
  profile?: string | null;
  weekly_hours?: number | null;
  target_date?: string | null;
}

export interface GeneratePlanPayload extends PlanForm {
  include_app_history: boolean;
  plan_id?: number | null;
}

export interface StudyPlan {
  id: number;
  child_id: number;
  title: string;
  goal: string;
  profile: string | null;
  weekly_hours: number | null;
  target_date: string | null;
  diagnosis: string;
  focus: string | null;
  avoid: PlanAvoid[];
  shortest_path: string[];
  source: string;
  status: 'active' | 'archived';
  revision: number;
  created_at: string;
  updated_at: string;
  revised_at: string | null;
  objectives: Objective[];
  progress_percent: number;
  active_count: number;
  achieved_count: number;
  next_objective_id: number | null;
}

export interface PlanTemplateSummary {
  slug: string;
  title: string;
  summary: string;
  priority_count: number;
}

export interface PlanContext {
  ai_available: boolean;
  ai_unavailable_reason: 'no_config' | 'no_credits' | null;
  snapshot: string[];
  last_form: PlanForm | null;
}

/**
 * The curriculum calls — subjects, topics, lessons, flashcards, questions,
 * review and summaries. Programming and "Outras matérias" are studied the same
 * way and answer on the same handlers, only under different prefixes:
 * `/api/coding` (programming module) and `/api/general` (other disciplines).
 * A general list is one discipline — Francês, Direito — so its calls carry the
 * discipline id; programming is a discipline of its own and never does.
 */
export type CurriculumTrack = 'programming' | 'general';

type JobOptions<T> = {
  progress?: (value: T) => void;
  detached?: () => boolean;
  stop?: () => boolean;
  previous?: T;
};

async function queuedFetch<T>(endpoint: string, init: RequestInit, options: JobOptions<T> = {}): Promise<T> {
  // Older deployments still return their synchronous response.
  const first = await fetchAPI<T | { task_id: string }>(endpoint + '?background=1', init);
  if (!first || typeof first !== 'object' || !('task_id' in first)) return first as T;
  const path = '/api/jobs/' + encodeURIComponent(first.task_id);
  let last = options.previous;
  let stopping = false;
  let readFailures = 0;
  for (let attempt = 0; attempt < 600; attempt++) {
    if (options.stop?.() && !stopping) {
      await fetchAPI(path + '/stop', { method: 'POST' });
      stopping = true;
    }
    if (options.detached?.() && last) return last;
    await new Promise(resolve => setTimeout(resolve, attempt < 5 ? 1500 : 4000));
    // Polls never submit more work or retry a paid POST.
    let job: { state: string; result: T | null };
    try {
      job = await fetchAPI<typeof job>(path);
      readFailures = 0;
    } catch (error) {
      if (error instanceof ApiError && (error.code === 'offline' || error.code === 'parse')
          && ++readFailures <= 3) continue;
      throw error;
    }
    if (job.result !== null) {
      last = job.result;
      options.progress?.(job.result);
    }
    if (job.state === 'done' && last !== undefined) return last;
    if (job.state === 'cancelled' && last !== undefined) return last;
    if (job.state !== 'running' && job.state !== 'pending') break;
  }
  throw new Error('O acompanhamento terminou. Confira o progresso salvo antes de tentar novamente.');
}

export function curriculumBase(track: CurriculumTrack): string {
  return track === 'general' ? '/api/general' : '/api/coding';
}

export function createCurriculumApi(base: string, disciplineId: number | null = null) {
  // Only the calls that pick or add to a list need the discipline; a subject,
  // topic or card is already reached by its own id.
  const scoped = (path: string) =>
    disciplineId ? `${path}${path.includes('?') ? '&' : '?'}discipline_id=${disciplineId}` : path;
  return {
    getCodingSubjects: () =>
      fetchAPI<ProgrammingSubject[]>(scoped(`${base}/subjects`)),
    getCodingSubjectPage: (page = 1, sort: CodingSubjectSort = 'last_used', search = '') =>
      fetchAPI<ProgrammingSubjectPage>(scoped(`${base}/subjects/page?page=${page}&sort=${sort}${search ? `&search=${encodeURIComponent(search)}` : ''}`)),
    getCodingSubject: (id: number) =>
      fetchAPI<ProgrammingSubject>(`${base}/subjects/${id}`),
    markCodingSubjectUsed: (id: number) =>
      fetchAPI<ProgrammingSubject>(`${base}/subjects/${id}/use`, { method: 'POST' }),
    createCodingSubject: (payload: { name: string; description?: string; context?: string; icon_emoji?: string }) =>
      fetchAPI<ProgrammingSubject>(scoped(`${base}/subjects`), { method: 'POST', body: JSON.stringify(payload) }),
    updateCodingSubject: (id: number, payload: { name?: string; description?: string; context?: string; icon_emoji?: string; relevance?: number }) =>
      fetchAPI<ProgrammingSubject>(`${base}/subjects/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
    deleteCodingSubject: (id: number) =>
      fetchAPI<void>(`${base}/subjects/${id}`, { method: 'DELETE' }),
    getSharedCourses: () =>
      fetchAPI<SharedCourse[]>(`${base}/shared-courses`),
    addSharedCourse: (id: number) =>
      fetchAPI<ProgrammingSubject>(`${base}/shared-courses/${id}/use`, { method: 'POST' }),
    getCodingTopics: (subjectId: number) =>
      fetchAPI<ProgrammingTopic[]>(`${base}/subjects/${subjectId}/topics`),
    createCodingTopic: (subjectId: number, payload: { title: string; order_index?: number; generate_ai?: boolean; context?: string }) =>
      fetchAPI<ProgrammingTopic>(`${base}/subjects/${subjectId}/topics`, { method: 'POST', body: JSON.stringify(payload) }),
    generateCodingTopic: (subjectId: number) =>
      fetchAPI<ProgrammingTopic>(`${base}/subjects/${subjectId}/topics/generate`, { method: 'POST' }),
    updateCodingTopic: (id: number, payload: { title?: string; order_index?: number; status?: string; notes?: string; ai_content?: object; reading_progress?: TopicReadingProgress; reading_completed?: boolean }) =>
      fetchAPI<ProgrammingTopic>(`${base}/topics/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
    deleteCodingTopic: (id: number) =>
      fetchAPI<void>(`${base}/topics/${id}`, { method: 'DELETE' }),
    generateCodingTopicContent: (id: number, payload?: { context?: string }) => {
      const contextText = payload?.context?.trim();
      return fetchAPI<ProgrammingTopic>(`${base}/topics/${id}/generate`, {
        method: 'POST',
        ...(contextText ? { body: JSON.stringify({ context: contextText }) } : {}),
      });
    },
    deepenCodingReadingStep: (topicId: number, payload: DeepenCodingReadingPayload) =>
      fetchAPI<DeepenCodingReadingResponse>(`${base}/topics/${topicId}/reading/deepen`, {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    getTopicFlashcards: (topicId: number) =>
      fetchAPI<ProgrammingFlashcard[]>(`${base}/topics/${topicId}/flashcards`),
    generateAdditionalCodingFlashcards: (topicId: number, context?: string) =>
      fetchAPI<ProgrammingFlashcard[]>(`${base}/topics/${topicId}/flashcards/generate`, {
        method: 'POST',
        body: JSON.stringify({ context: context?.trim() || null }),
      }),
    getTopicQuestions: (topicId: number) =>
      fetchAPI<ProgrammingQuestion[]>(`${base}/topics/${topicId}/questions`),
    getSubjectMistakes: (subjectId: number) =>
      fetchAPI<ProgrammingQuestion[]>(`${base}/subjects/${subjectId}/questions/mistakes`),
    /** The exam-focused sheet of one topic. Reuses the stored one unless regenerating. */
    generateTopicSummary: (topicId: number, regenerate = false) =>
      fetchAPI<TopicSummary>(`${base}/topics/${topicId}/summary?regenerate=${regenerate}`, {
        method: 'POST',
      }),
    saveTopicSummary: (topicId: number, content: string) =>
      fetchAPI<TopicSummary>(`${base}/topics/${topicId}/summary`, {
        method: 'PUT',
        body: JSON.stringify({ content }),
      }),
    /** The topic sheets joined in study order, plus the topics still missing one. */
    getSubjectSummary: (subjectId: number) =>
      fetchAPI<CodingSubjectSummary>(`${base}/subjects/${subjectId}/summary`),
    generateCodingTopicQuestions: (topicId: number, payload: GenerateProgrammingQuestionsPayload = {}) =>
      fetchAPI<ProgrammingQuestion[]>(`${base}/topics/${topicId}/questions/generate`, {
        method: 'POST',
        body: JSON.stringify({ context: payload.context?.trim() || null }),
      }),
    submitCodingTopicQuestionAttempt: (questionId: number, payload: { selected_option: string }) =>
      fetchAPI<ProgrammingQuestionAttemptResult>(`${base}/questions/${questionId}/attempt`, {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    createTopicFlashcard: (topicId: number, payload: { front: string; back: string; code_example?: string }) =>
      fetchAPI<ProgrammingFlashcard>(`${base}/topics/${topicId}/flashcards`, { method: 'POST', body: JSON.stringify(payload) }),
    updateCodingFlashcard: (id: number, payload: { front?: string; back?: string; code_example?: string }) =>
      fetchAPI<ProgrammingFlashcard>(`${base}/flashcards/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
    deleteCodingFlashcard: (id: number) =>
      fetchAPI<void>(`${base}/flashcards/${id}`, { method: 'DELETE' }),
    getCodingReview: (subjectId?: number, limit = 20) =>
      fetchAPI<CodingReviewSession>(
        subjectId ? `${base}/review?limit=${limit}&subject_id=${subjectId}` : scoped(`${base}/review?limit=${limit}`),
      ),
    submitCodingReviewAttempt: (payload: { review_item_id: number; rating: ReviewRating }) =>
      fetchAPI<CodingReviewAttemptResult>(`${base}/review/attempt`, { method: 'POST', body: JSON.stringify(payload) }),
    getDeckOverview: (subjectId: number) =>
      fetchAPI<DeckOverview>(`${base}/subjects/${subjectId}/deck`),
    updateDeckConfig: (subjectId: number, payload: Partial<DeckConfig>) =>
      fetchAPI<DeckConfig>(`${base}/subjects/${subjectId}/deck/config`, { method: 'PUT', body: JSON.stringify(payload) }),
    getDeckStudy: (subjectId: number, limit = 50) =>
      fetchAPI<DeckStudySession>(`${base}/subjects/${subjectId}/deck/study?limit=${limit}`),
    submitDeckAttempt: (payload: { review_item_id: number; rating: DeckRating }) =>
      fetchAPI<DeckAttemptResult>(`${base}/deck/attempt`, { method: 'POST', body: JSON.stringify(payload) }),
    createDeckCard: (subjectId: number, payload: { front: string; back: string; code_example?: string; topic_id?: number }) =>
      fetchAPI<ProgrammingFlashcard>(`${base}/subjects/${subjectId}/deck/cards`, { method: 'POST', body: JSON.stringify(payload) }),
    /** Adds the next lessons of the subject as a course, in study order; content comes when each is opened. */
    generateCourseOutline: (subjectId: number, payload: { count?: number; context?: string } = {}) =>
      queuedFetch<ProgrammingTopic[]>(`${base}/subjects/${subjectId}/topics/generate-outline`, {
        method: 'POST',
        body: JSON.stringify({ count: payload.count, context: payload.context?.trim() || null }),
      }),
    /** Proposes the next subject for this list, in a logical study order. Saves nothing. */
    suggestSubject: (payload: { context?: string } = {}) =>
      fetchAPI<SuggestedSubject>(scoped(`${base}/subjects/suggest`), { method: 'POST', body: JSON.stringify(payload) }),
  };
}

export type CurriculumApi = ReturnType<typeof createCurriculumApi>;


export interface DailyCard {
  kind: 'topic' | 'study' | 'exam' | 'deck' | 'vocabulary' | 'lesson_question';
  id: number;
  subject: string;
  prompt: string;
  due: string;
  track: CurriculumTrack | '';
  answer?: string;
  options?: string[];
  choose?: number;
  correct?: string[];
  explanation?: string;
}

export interface DailyReviews {
  today: number;
  overdue: number;
  later: number;
  available: number;
  upcoming: string | null;
  forecast: { date: string; count: number }[];
  retention: { subject: string; percent: number; count: number }[];
  hardest: { subject: string; prompt: string; difficulty: number }[];
  cards: DailyCard[];
}

export const api = {
  dailyReviews: (practice = false) =>
    fetchAPI<DailyReviews>(`/api/study/daily-reviews?practice=${practice}`),
  reviewExam: (exam_question_id: number, selected_options: string[]) =>
    fetchAPI<{ correct: string[]; explanation: string; next_review: string }>('/api/exams/review', {
      method: 'POST', body: JSON.stringify({ exam_question_id, selected_options }),
    }),
  request: fetchAPI,
  getNextLesson: () => fetchAPI<Lesson>('/api/lesson/next'),
  getTodayLesson: () => fetchAPI<Lesson>('/api/lesson/today'),
  getAllLessons: () => fetchAPI<LessonSummary[]>('/api/lessons'),
  getLessonById: (id: number) => fetchAPI<Lesson>(`/api/lesson/${id}`),
  generateLessonQuestions: (lessonId: number, context?: string) =>
    fetchAPI<LessonQuestion[]>(`/api/lessons/${lessonId}/questions/generate`, {
      method: 'POST',
      body: JSON.stringify({ context: context?.trim() || null }),
    }),
  completeLesson: (id: number) =>
    fetchAPI<{ status: string }>(`/api/lesson/complete?lesson_id=${id}`, {
      method: 'POST',
    }),
  getProgress: () => fetchAPI<Progress & { study_streak_count: number }>('/api/progress'),
  /** Words of one language, newest first. `limit: 0` brings only the counts. */
  getVocabulary: (query: {
    language?: string; filter?: VocabularyFilter; q?: string; before_id?: number; limit?: number;
  } = {}) => {
    const params = new URLSearchParams();
    for (const [name, value] of Object.entries(query)) {
      if (value !== undefined && value !== '') params.set(name, String(value));
    }
    return fetchAPI<Vocabulary>(`/api/vocabulary?${params}`);
  },
  addWord: (word: { word_en: string; word_pt: string; language: string; is_hard: boolean }) =>
    fetchAPI<VocabularyWord>('/api/vocabulary', { method: 'POST', body: JSON.stringify(word) }),
  updateWord: (id: number, change: { word_en?: string; word_pt?: string; is_hard?: boolean }) =>
    fetchAPI<VocabularyWord>(`/api/vocabulary/${id}`, { method: 'PATCH', body: JSON.stringify(change) }),
  deleteWord: (id: number) => fetchAPI<void>(`/api/vocabulary/${id}`, { method: 'DELETE' }),
  getChildLevel: () => fetchAPI<LevelAnalysis>('/api/child/level'),
  /** Pin the level by hand, or pass null to follow the automatic ladder again. */
  setChildLevel: (level: number | null) =>
    fetchAPI<LevelAnalysis>('/api/child/level', {
      method: 'PUT',
      body: JSON.stringify({ level }),
    }),
  getStudyDashboard: () => fetchAPI<StudyDashboard>('/api/study/dashboard'),
  // ── What keeps the student going: exam countdown, daily goal, heatmap ──────
  getStudyMotivation: async () => requireDailyReadingGoalSupport(await fetchAPI<StudyMotivation>('/api/study/motivation')),
  setDailyTopicGoal: async (topics: number | null) => {
    requireDailyReadingGoalSupport(await fetchAPI<StudyMotivation>('/api/study/motivation'));
    const saved = await fetchAPI<StudyMotivation>('/api/study/motivation/goal', {
      method: 'PUT',
      body: JSON.stringify({ daily_reading_goal: topics, daily_reading_goal_unit: 'topics' }),
    });
    try {
      requireDailyReadingGoalSupport(saved);
      if (saved.daily_reading_goal !== topics || saved.daily_reading_goal_unit !== 'topics') {
        throw new DailyReadingGoalUnavailableError();
      }
    } catch {
      throw new DailyReadingGoalUnavailableError('O servidor não confirmou a meta escolhida. Recarregue a página e confira a configuração.');
    }
    return saved;
  },
  createFocusSession: (goal: string, plannedSeconds: number) =>
    fetchAPI<FocusSession>('/api/study/focus-sessions', {
      method: 'POST',
      body: JSON.stringify({ goal, planned_seconds: plannedSeconds }),
    }),
  updateFocusSession: (
    id: number,
    payload: { leave_count?: number; away_seconds?: number; thoughts?: string[]; outcome?: 'done' | 'partial' | 'not'; ended?: boolean },
  ) =>
    fetchAPI<FocusSession>(`/api/study/focus-sessions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  setSubjectExamDate: (subjectId: number, examDate: string | null) =>
    fetchAPI<StudyMotivation>(`/api/study/subjects/${subjectId}/exam-date`, {
      method: 'PUT',
      body: JSON.stringify({ exam_date: examDate }),
    }),
  // ── One study queue, resumable ─────────────────────────────────────────────
  getStudyResume: (scope?: 'curriculum') =>
    fetchAPI<StudyResume>(`/api/study/resume${scope ? `?scope=${scope}` : ''}`),
  saveStudyResume: (payload: StudyResumeUpdatePayload) =>
    fetchAPI<StudyResume>('/api/study/resume', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  /** Reads the queue state. Creates nothing, so it is safe on page load. */
  getStudySessionState: () => fetchAPI<StudySessionState>('/api/study/session'),
  /** Resumes the open session, or builds a new queue when there is none. */
  startStudySession: (options: { restart?: boolean; limit?: number } = {}) => {
    const params = new URLSearchParams();
    if (options.restart) params.set('restart', 'true');
    if (options.limit) params.set('limit', String(options.limit));
    const query = params.toString();
    return fetchAPI<StudySession>(`/api/study/session/start${query ? `?${query}` : ''}`, {
      method: 'POST',
    });
  },
  saveStudySessionProgress: (
    sessionId: number,
    payload: { position: number; answered_count?: number; correct_count?: number },
  ) =>
    fetchAPI<StudySession>(`/api/study/session/${sessionId}/progress`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  finishStudySession: (
    sessionId: number,
    payload: { answered_count?: number; correct_count?: number } = {},
  ) =>
    fetchAPI<StudySessionFinishResult>(`/api/study/session/${sessionId}/finish`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  // ── Guided first run ───────────────────────────────────────────────────────
  getOnboardingState: () => fetchAPI<OnboardingState>('/api/onboarding/state'),
  getPlacementQuestions: (targetLanguage = 'English') =>
    fetchAPI<PlacementQuestion[]>(
      `/api/onboarding/placement?target_language=${encodeURIComponent(targetLanguage)}`,
    ),
  completeOnboarding: (payload: {
    child_name: string;
    age_group?: string;
    birth_date?: string | null;
    target_language: string;
    base_language?: string;
    correct_levels: number[];
    skipped_placement?: boolean;
    accept_terms?: boolean;
    accept_supervision?: boolean;
  }) =>
    fetchAPI<OnboardingResult>('/api/onboarding/complete', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getStudyDay: (studyDate: string) => fetchAPI<StudyDay>(`/api/study/day/${studyDate}`),
  saveStudyDay: (studyDate: string, payload: StudyDayUpdatePayload) =>
    fetchAPI<StudyDay>(`/api/study/day/${studyDate}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  generateDiverseQuestions: (payload: {
    study_date: string;
    subject_index: number;
    lesson_id: string;
    context?: string;
  }) => fetchAPI<CodingTopic[]>('/api/study/diverse/questions/generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  getTodayQuiz: (lessonId?: number) =>
    fetchAPI<Quiz>(lessonId ? `/api/quiz/today?lesson_id=${lessonId}` : '/api/quiz/today'),
  submitQuiz: (payload: {
    lesson_id: number;
    score: number;
    total_questions: number;
    answers?: Array<{
      question_number: number;
      question: string;
      selected_option: string;
      correct: boolean;
    }>;
  }) =>
    fetchAPI<QuizSubmitResponse>('/api/quiz/submit', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getReviewSession,
  submitReviewAttempt: (payload: ReviewAttemptPayload) =>
    fetchAPI<ReviewAttemptResult>('/api/review/attempt', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  chat: (message: string, history: ChatMessage[]) =>
    fetchAPI<ChatResponse>('/api/chat', {
      method: 'POST',
      body: JSON.stringify({ message, history }),
    }),
  /** `language` defaults, on the server, to the language the child studies. */
  speak: (text: string, language?: string, nextText?: string) =>
    fetchAPI<SpeakResponse>('/api/audio/speak', {
      method: 'POST',
      body: JSON.stringify({ text, language, next_text: nextText?.slice(0, 300) }),
    }),
  userRegister: (payload: UserRegisterPayload) =>
    fetchAPI<UserProfile>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  userLogin: async (email: string, password: string) => {
    const result = await fetchAPI<{
      status: string;
      name: string;
      token?: string;
      account_status: AccountStatus;
    }>(
      '/api/auth/login',
      {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      },
    );
    if (USE_TOKEN_AUTH && result.token) {
      setSessionToken(result.token);
      clearActiveChildId();
      const apiBaseUrl = await resolveApiBaseUrl();
      if (apiBaseUrl) {
        await syncPreferredChild(apiBaseUrl);
      }
    }
    return result;
  },
  getDemoStatus: () => fetchAPI<{ enabled: boolean }>('/api/auth/demo'),
  demoLogin: async () => {
    const result = await fetchAPI<{ status: string; token?: string }>('/api/auth/demo', { method: 'POST' });
    invalidateUserMeCache();
    if (USE_TOKEN_AUTH && result.token) {
      setSessionToken(result.token);
      clearActiveChildId();
      const apiBaseUrl = await resolveApiBaseUrl();
      if (apiBaseUrl) {
        await syncPreferredChild(apiBaseUrl);
      }
    }
    return result;
  },
  getUserMe: () => {
    const now = Date.now();
    if (userMeCache && now - userMeCache.at < USER_ME_CACHE_MS) return userMeCache.promise;

    // O perfil da última visita responde na hora e a conferência sai junto, para
    // a tela poder buscar os dados dela em vez de esperar a vez. Quem escuta
    // subscribeToUserProfileRevalidation recebe o resultado quando ele chegar.
    const snapshot = readUserMeSnapshot();
    if (snapshot) {
      const promise = Promise.resolve(snapshot);
      userMeCache = { at: now, promise };
      void revalidateUserMeInBackground();
      return promise;
    }

    const promise = fetchAPI<UserProfile>('/api/auth/me');
    userMeCache = { at: now, promise };
    promise.then(writeUserMeSnapshot).catch(() => {
      // A rejected profile must not be cached, or a transient blip locks the user out
      // for the whole TTL.
      if (userMeCache?.promise === promise) invalidateUserMeCache();
    });
    return promise;
  },
  // Skips the short /api/auth/me cache: used by the "aguardando aprovação"
  // screen, where the whole point is to see a status that just changed.
  refreshUserMe: () => {
    invalidateUserMeCache();
    const promise = fetchAPI<UserProfile>('/api/auth/me');
    userMeCache = { at: Date.now(), promise };
    promise.then(writeUserMeSnapshot).catch(() => {
      if (userMeCache?.promise === promise) invalidateUserMeCache();
    });
    return promise;
  },
  forgotPassword: (email: string) =>
    fetchAPI<{ detail: string }>('/api/auth/password/forgot', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),
  resetPassword: (token: string, password: string) =>
    fetchAPI<void>('/api/auth/password/reset', {
      method: 'POST',
      body: JSON.stringify({ token, password }),
    }),
  verifyEmail: (token: string) =>
    fetchAPI<UserProfile>('/api/auth/email/verify', {
      method: 'POST',
      body: JSON.stringify({ token }),
    }),
  resendVerificationEmail: (email: string) =>
    fetchAPI<{ detail: string }>('/api/auth/email/resend', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),
  changeOwnPassword: (currentPassword: string, newPassword: string) =>
    fetchAPI<void>('/api/account/password', {
      method: 'POST',
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    }),
  revokeOwnSessions: () =>
    fetchAPI<void>('/api/account/sessions/revoke', { method: 'POST' }),
  exportOwnAccount: () => fetchAPI<Record<string, unknown>>('/api/account/export'),
  deleteOwnAccount: (password: string) =>
    fetchAPI<{ status: string; removed: Record<string, number> }>('/api/account/delete', {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),
  listBillingPlans: () => fetchAPI<BillingPlan[]>('/api/billing/plans'),
  getMySubscription: () => fetchAPI<BillingSubscription>('/api/billing/subscription'),
  cancelSubscription: () =>
    fetchAPI<BillingSubscription>('/api/billing/cancel', { method: 'POST' }),
  startCheckout: (planCode: string, payerEmail?: string) =>
    fetchAPI<{ checkout_url: string | null; detail: string }>('/api/billing/checkout', {
      method: 'POST',
      body: JSON.stringify({ plan_code: planCode, payer_email: payerEmail || undefined }),
    }),
  getAccountModules: () => fetchAPI<ModuleSettings>('/api/account/modules'),
  updateAccountModules: async (modules: Record<string, boolean>) => {
    const result = await fetchAPI<ModuleSettings>('/api/account/modules', {
      method: 'PUT',
      body: JSON.stringify({ modules }),
    });
    // The navigation reads the switches from /api/auth/me, so the cached copy
    // would keep hiding a module the user just switched on.
    invalidateUserMeCache();
    return result;
  },
  userLogout: async () => {
    try {
      return await fetchAPI<{ status: string }>('/api/auth/logout', {
        method: 'POST',
      });
    } finally {
      clearSessionToken();
    }
  },
  /** Best effort: a report that fails must never add a second error. */
  reportClientError: (payload: { message: string; path: string; digest?: string }) =>
    fetchAPI<void>('/api/client-errors', { method: 'POST', body: JSON.stringify(payload) }).catch(() => undefined),
  getPublicConfig: () => fetchAPI<PublicConfig>('/api/auth/config'),
  getGoogleLoginUrl: async (next: string, challenge: string) => {
    const apiBaseUrl = await resolveApiBaseUrl();
    if (!apiBaseUrl) {
      throw new ApiError('Este aparelho ainda não está conectado a um backend.', {
        code: 'unconfigured',
      });
    }
    return `${apiBaseUrl}/api/auth/google/start?${new URLSearchParams({ next, challenge })}`;
  },
  exchangeGoogleLogin: async (code: string, verifier: string) => {
    const result = await fetchAPI<{ status: string; token?: string; account_status: AccountStatus }>(
      '/api/auth/google/exchange',
      { method: 'POST', body: JSON.stringify({ code, verifier }) },
    );
    if (USE_TOKEN_AUTH && result.token) {
      setSessionToken(result.token);
      clearActiveChildId();
    }
    return result;
  },
  getParentSettings: () => fetchAPI<ParentSettings>('/api/parent/settings'),
  listParentChildren: () => fetchAPI<ChildProfile[]>('/api/parent/children'),
  getParentProgress: () => fetchAPI<ChildProgressSummary[]>('/api/parent/progress'),
  createParentChild: (payload: CreateChildPayload) =>
    fetchAPI<ChildProfile>('/api/parent/children', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateParentSettings: (payload: ParentSettingsUpdatePayload) =>
    fetchAPI<ParentSettings>('/api/parent/settings', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  generateMorePhrases: (payload: GenerateLessonPayload = {}) =>
    fetchAPI<GenerateLessonResponse>('/api/parent/generate-lesson', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  // Books
  listBooks: () => fetchAPI<BookSummary[]>('/api/books'),
  getBook: (bookId: number) => fetchAPI<Book>(`/api/books/${bookId}`),
  generateBookOutline: (payload: GenerateBookOutlinePayload) =>
    fetchAPI<BookOutline>('/api/books/outline', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  startBook: (payload: StartBookPayload) =>
    fetchAPI<Book>('/api/books/start', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  generateBookPage: (bookId: number, payload: GeneratePagePayload) =>
    queuedFetch<BookPage>(`/api/books/${bookId}/pages`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getAudioUrl: (url: string) => {
    if (url.startsWith('http')) {
      return url;
    }

    const apiBaseUrl = getApiBaseUrl();
    return apiBaseUrl ? `${apiBaseUrl}${url}` : url;
  },
  // Admin Learn
  adminCheck: () => fetchAPI<{ is_admin: boolean; email: string }>('/api/admin/check'),
  adminSystemHealth: () =>
    fetchAPI<AdminSystemHealth>('/api/admin/health'),
  adminListUserStudyStreaks: (userId: number) =>
    fetchAPI<AdminStudyStreak[]>(`/api/admin/users/${userId}/study-streaks`),

  adminGetUserMetrics: (userId: number) =>
    fetchAPI<AdminUserMetrics>(`/api/admin/users/${userId}/metrics`),

  adminListUsers: (status?: AccountStatus) =>
    fetchAPI<AdminUser[]>(status ? `/api/admin/users?status=${status}` : '/api/admin/users'),
  adminOverview: () => fetchAPI<AdminOverview>('/api/admin/overview'),
  adminApproveUser: (userId: number, note?: string) =>
    fetchAPI<AdminUser>(`/api/admin/users/${userId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ note: note ?? null }),
    }),
  adminRejectUser: (userId: number, note?: string) =>
    fetchAPI<AdminUser>(`/api/admin/users/${userId}/reject`, {
      method: 'POST',
      body: JSON.stringify({ note: note ?? null }),
    }),
  adminDeleteUser: (userId: number) =>
    fetchAPI<{ status: string; removed: Record<string, number> }>(`/api/admin/users/${userId}`, {
      method: 'DELETE',
    }),
  adminSaveUserAISettings: (userId: number, payload: UserAISettingsPayload) =>
    fetchAPI<UserAISettings>(`/api/admin/users/${userId}/ai-settings`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  getMyAICredits: () => fetchAPI<AICredits>('/api/ai/credits'),
  adminSetUserAICredits: (
    userId: number,
    payload: { credits?: number; add?: number; daily_limit?: number; unlimited?: boolean },
  ) =>
    fetchAPI<AdminUser>(`/api/admin/users/${userId}/ai-credits`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adminRevokeUserAI: (userId: number) =>
    fetchAPI<UserAISettings>(`/api/admin/users/${userId}/ai-settings`, { method: 'DELETE' }),
  adminListModules: () => fetchAPI<AdminModule[]>('/api/admin/learn/modules'),
  adminGetModule: (slug: string) => fetchAPI<AdminModuleDetail>(`/api/admin/learn/modules/${slug}`),
  adminListFlashcards: () => fetchAPI<AdminFlashcard[]>('/api/admin/learn/flashcards'),
  adminCreateFlashcard: (payload: AdminFlashcardPayload) =>
    fetchAPI<AdminFlashcard>('/api/admin/learn/flashcards', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adminDeleteFlashcard: (id: number) =>
    fetchAPI<void>(`/api/admin/learn/flashcards/${id}`, { method: 'DELETE' }),
  getAIProviders: () => fetchAPI<AIProvider[]>('/api/ai/providers'),
  getUserAISettings: () => fetchAPI<UserAISettings>('/api/ai/settings'),
  saveUserAISettings: (payload: UserAISettingsPayload) =>
    fetchAPI<UserAISettings>('/api/ai/settings', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  // Programming curriculum; "Outras matérias" use createCurriculumApi('/api/general').
  ...createCurriculumApi('/api/coding'),
  getExams: () => fetchAPI<ExamOverview[]>('/api/exams'),
  getExamPapers: (examId: number) => fetchAPI<ExamPaper[]>(`/api/exams/${examId}/papers`),
  createExamPaper: (examId: number, payload: { count: number; context: string }) =>
    fetchAPI<ExamPaper>(`/api/exams/${examId}/papers`, { method: 'POST', body: JSON.stringify(payload) }),
  advanceExamPaper: (examId: number, paperId: number, options?: JobOptions<ExamPaper>) =>
    queuedFetch<ExamPaper>(`/api/exams/${examId}/papers/${paperId}/advance`, { method: 'POST' }, options),
  startExamPaper: (examId: number, paperId: number) =>
    fetchAPI<ExamAttemptStart>(`/api/exams/${examId}/papers/${paperId}/attempts`, { method: 'POST' }),
  generateExamQuestions: (examId: number, payload: { mode: 'new' | 'mistakes'; count: number; context: string; attempt_id?: number }) =>
    fetchAPI<{ created: number; pool_size: number }>(`/api/exams/${examId}/questions/generate`, { method: 'POST', body: JSON.stringify(payload) }),
  getExamSources: () => fetchAPI<ExamSource[]>('/api/exams/sources'),
  /** Creates the subject's simulado, or adds its new questions to the existing one. */
  createExamFromSubject: (payload: {
    area: ExamSourceArea;
    subject_id?: number | null;
    subject_name?: string;
    question_count?: number;
    passing_percent?: number;
  }) =>
    fetchAPI<ExamFromSubjectResult>('/api/exams/from-subject', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  startExamAttempt: (examId: number) =>
    fetchAPI<ExamAttemptStart>(`/api/exams/${examId}/attempts`, { method: 'POST' }),
  recordExamAnswer: (attemptId: number, payload: { exam_question_id: number; selected_options: string[] }) =>
    fetchAPI<void>(`/api/exams/attempts/${attemptId}/answers`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  finishExamAttempt: (attemptId: number) =>
    fetchAPI<ExamAttemptResult>(`/api/exams/attempts/${attemptId}/finish`, { method: 'POST' }),
  getStudyQuestions: (target: StudyQuestionTarget) =>
    fetchAPI<StudyQuestion[]>(
      `/api/study/questions?area=${encodeURIComponent(target.area)}` +
        `&subject_name=${encodeURIComponent(target.subject_name)}` +
        `&topic_key=${encodeURIComponent(target.topic_key)}`,
    ),
  /** Fills a topic's bank from the lesson itself — no provider, no credit. */
  ensureStudyQuestions: (target: StudyQuestionTarget) =>
    fetchAPI<StudyQuestion[]>('/api/study/questions/ensure', {
      method: 'POST',
      body: JSON.stringify(target),
    }),
  /** Tops a topic up in the background so nobody waits on a spinner. */
  getJobState: (id: string) => fetchAPI<{ state: string }>('/api/jobs/' + encodeURIComponent(id)),
  prefetchStudyQuestions: (target: StudyQuestionTarget, threshold = 3) =>
    fetchAPI<PrefetchQuestionsResult>('/api/study/questions/prefetch', {
      method: 'POST',
      body: JSON.stringify({ ...target, threshold }),
    }),
  generateStudyQuestions: (target: StudyQuestionTarget, context?: string) =>
    fetchAPI<StudyQuestion[]>('/api/study/questions/generate', {
      method: 'POST',
      body: JSON.stringify({ ...target, context: context?.trim() || null }),
    }),
  submitStudyQuestionAttempt: (questionId: number, payload: { selected_option: string }) =>
    fetchAPI<StudyQuestionAttemptResult>(`/api/study/questions/${questionId}/attempt`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  // Disciplines of "Outras disciplinas" (programming is the built-in one)
  getStudyDisciplines: () => fetchAPI<StudyDiscipline[]>('/api/general/disciplines'),
  createStudyDiscipline: (payload: { name: string; description?: string; icon_emoji?: string; is_public?: boolean }) =>
    fetchAPI<StudyDiscipline>('/api/general/disciplines', { method: 'POST', body: JSON.stringify(payload) }),
  setDisciplineVisibility: (id: number, isPublic: boolean) =>
    fetchAPI<{ discipline: StudyDiscipline; withheld_lessons: number }>(`/api/general/disciplines/${id}/visibility`, {
      method: 'PUT',
      body: JSON.stringify({ is_public: isPublic }),
    }),
  getRepository: (query = '', page = 1) =>
    fetchAPI<Repository>(`/api/general/repository?q=${encodeURIComponent(query.trim())}&page=${page}`),
  getRepositoryDiscipline: (id: number) => fetchAPI<RepositoryOutline[]>(`/api/general/repository/${id}`),
  addRepositorySubject: (disciplineId: number, subjectId: number) =>
    fetchAPI<ProgrammingSubject>(`/api/general/repository/${disciplineId}/subjects/${subjectId}/use`, { method: 'POST' }),
  reportContent: (payload: { kind: 'discipline' | 'course'; target_id: number; reason: ContentReportReason; details?: string }) =>
    fetchAPI<{ detail: string }>('/api/general/repository/reports', { method: 'POST', body: JSON.stringify(payload) }),
  adminReports: (status: 'open' | 'resolved') => fetchAPI<ContentReport[]>(`/api/admin/reports?status=${status}`),
  adminReportContent: (id: number) => fetchAPI<RepositoryOutline[]>(`/api/admin/reports/${id}/content`),
  adminResolveReport: (id: number, action: 'remove' | 'keep') =>
    fetchAPI<void>(`/api/admin/reports/${id}/resolve`, { method: 'POST', body: JSON.stringify({ action }) }),
  acceptTerms: () => fetchAPI<void>('/api/account/terms', { method: 'POST' }),
  deleteStudyDiscipline: (id: number) =>
    fetchAPI<void>(`/api/general/disciplines/${id}`, { method: 'DELETE' }),
  // Controle de estudos
  getStudyLogOptions: () => fetchAPI<StudyLogOptions>('/api/study-log/options'),
  getStudyLog: (range: { start?: string; end?: string } = {}) => {
    const params = new URLSearchParams();
    if (range.start) params.set('start', range.start);
    if (range.end) params.set('end', range.end);
    const query = params.toString();
    return fetchAPI<StudyLogEntryItem[]>(`/api/study-log${query ? `?${query}` : ''}`);
  },
  getStudyLogEntry: (id: number) => fetchAPI<StudyLogEntry>(`/api/study-log/${id}`),
  createStudyLogEntry: (payload: CreateStudyLogPayload) =>
    fetchAPI<StudyLogEntry>('/api/study-log', { method: 'POST', body: JSON.stringify(payload) }),
  updateStudyLogEntry: (id: number, payload: UpdateStudyLogPayload) =>
    fetchAPI<StudyLogEntry>(`/api/study-log/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteStudyLogEntry: (id: number) =>
    fetchAPI<void>(`/api/study-log/${id}`, { method: 'DELETE' }),
  /** Entries whose title, discipline, subject, text or sheet hold every word, accents aside. */
  searchStudyLog: (query: string) =>
    fetchAPI<StudyLogSearchResult[]>(`/api/study-log/search?${new URLSearchParams({ q: query }).toString()}`),
  /** A name already in use merges the two groups. Only the log changes. */
  renameStudyLogDiscipline: (fromName: string, toName: string) =>
    fetchAPI<StudyLogRenameResult>('/api/study-log/disciplines/rename', {
      method: 'POST',
      body: JSON.stringify({ from_name: fromName, to_name: toName }),
    }),
  /** fromName "" files the entries without a subject; toName "" takes the subject away. */
  renameStudyLogSubject: (discipline: string, fromName: string, toName: string) =>
    fetchAPI<StudyLogRenameResult>('/api/study-log/subjects/rename', {
      method: 'POST',
      body: JSON.stringify({ discipline, from_name: fromName, to_name: toName }),
    }),
  getStudyLogNotebook: (discipline: string, subject?: string | null) => {
    const params = new URLSearchParams({ discipline });
    if (subject !== undefined && subject !== null) params.set('subject', subject);
    return fetchAPI<StudyLogNotebook>(`/api/study-log/notebook?${params.toString()}`);
  },
  /** The questions of the sheets that went longest without a review. */
  getStudyLogReview: (scope: { discipline?: string; subject?: string | null; entryId?: number; limit?: number } = {}) => {
    const params = new URLSearchParams();
    if (scope.entryId !== undefined) params.set('entry_id', String(scope.entryId));
    if (scope.discipline) params.set('discipline', scope.discipline);
    if (scope.subject !== undefined && scope.subject !== null) params.set('subject', scope.subject);
    if (scope.limit !== undefined) params.set('limit', String(scope.limit));
    const query = params.toString();
    return fetchAPI<StudyLogReviewItem[]>(`/api/study-log/review${query ? `?${query}` : ''}`);
  },
  submitStudyLogReview: (id: number, result: { known: number; total: number }) =>
    fetchAPI<StudyLogEntry>(`/api/study-log/${id}/review`, { method: 'POST', body: JSON.stringify(result) }),
  getStudyLogPeriod: (start: string, end: string) =>
    fetchAPI<StudyLogPeriodStats>(`/api/study-log/period?${new URLSearchParams({ start, end }).toString()}`),
  getStudyLogAnalyses: () => fetchAPI<StudyLogAnalysisItem[]>('/api/study-log/analyses'),
  getStudyLogAnalysis: (id: number) => fetchAPI<StudyLogAnalysis>(`/api/study-log/analyses/${id}`),
  /** The AI reads the period's numbers and entries; the same period again replaces the analysis. */
  createStudyLogAnalysis: (start: string, end: string) =>
    queuedFetch<StudyLogAnalysis>('/api/study-log/analyses', { method: 'POST', body: JSON.stringify({ start, end }) }),
  deleteStudyLogAnalysis: (id: number) =>
    fetchAPI<void>(`/api/study-log/analyses/${id}`, { method: 'DELETE' }),
  /** Writes the sheet (and the title and subject nobody chose); a stored one comes back as it is. */
  summarizeStudyLogEntry: (id: number, options: { regenerate?: boolean } = {}) =>
    fetchAPI<StudyLogEntry>(`/api/study-log/${id}/summary${options.regenerate ? '?regenerate=true' : ''}`, {
      method: 'POST',
    }),
  // LeetCode trainer (programming only)
  getLeetCodeMethods: () =>
    fetchAPI<LeetCodeMethod[]>('/api/coding/leetcode'),
  generateLeetCodeMethod: (payload: { hint?: string; language?: string }) =>
    fetchAPI<LeetCodeMethod>('/api/coding/leetcode/generate', { method: 'POST', body: JSON.stringify(payload) }),
  deleteLeetCodeMethod: (id: number) =>
    fetchAPI<void>(`/api/coding/leetcode/${id}`, { method: 'DELETE' }),
  // Objetivos
  getObjectiveStudyOptions: () => fetchAPI<ObjectiveStudyOptions>('/api/objectives/study-options'),
  analyzeObjective: (id: number, onProgress?: (progress: ObjectiveAnalysisProgress) => void) =>
    runObjectiveAnalysis<Objective>({
      // A failed poll must never resubmit an analysis that could already be billed.
      retryStart: false,
      start: () => queuedFetch<ObjectiveAnalysisJob<Objective>>(
        `/api/objectives/${id}/analysis-job`, { method: 'POST' }, { progress: onProgress },
      ),
      step: (jobId) => fetchAPI<ObjectiveAnalysisJob<Objective>>(`/api/objectives/${id}/analysis-job/${encodeURIComponent(jobId)}/step`, { method: 'POST' }),
    }, onProgress),
  getObjectives: (options: { includeArchived?: boolean } = {}) =>
    fetchAPI<Objective[]>(`/api/objectives${options.includeArchived ? '?include_archived=true' : ''}`),
  getObjectivesSummary: () => fetchAPI<ObjectivesSummary>('/api/objectives/summary'),
  createObjective: (payload: CreateObjectivePayload) =>
    fetchAPI<Objective>('/api/objectives', { method: 'POST', body: JSON.stringify(payload) }),
  updateObjective: (id: number, payload: UpdateObjectivePayload) =>
    fetchAPI<Objective>(`/api/objectives/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteObjective: (id: number) =>
    fetchAPI<void>(`/api/objectives/${id}`, { method: 'DELETE' }),
  addObjectiveItem: (objectiveId: number, payload: CreateObjectiveItemPayload) =>
    fetchAPI<Objective>(`/api/objectives/${objectiveId}/items`, { method: 'POST', body: JSON.stringify(payload) }),
  updateObjectiveItem: (itemId: number, payload: UpdateObjectiveItemPayload) =>
    fetchAPI<Objective>(`/api/objectives/items/${itemId}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteObjectiveItem: (itemId: number) =>
    fetchAPI<Objective>(`/api/objectives/items/${itemId}`, { method: 'DELETE' }),
  // Planos de estudo
  getPlanContext: () => fetchAPI<PlanContext>('/api/objectives/plan/context'),
  getPlanTemplates: () => fetchAPI<PlanTemplateSummary[]>('/api/objectives/plan/templates'),
  getPlanTemplateDraft: (slug: string) =>
    fetchAPI<PlanDraft>(`/api/objectives/plan/templates/${encodeURIComponent(slug)}`),
  generatePlanDraft: (payload: GeneratePlanPayload) =>
    fetchAPI<PlanDraft>('/api/objectives/plan/generate', { method: 'POST', body: JSON.stringify(payload) }),
  getPlans: (options: { includeArchived?: boolean } = {}) =>
    fetchAPI<StudyPlan[]>(`/api/objectives/plans${options.includeArchived ? '?include_archived=true' : ''}`),
  createPlan: (form: PlanForm, draft: PlanDraft) =>
    fetchAPI<StudyPlan>('/api/objectives/plans', { method: 'POST', body: JSON.stringify({ ...form, draft }) }),
  updatePlan: (id: number, payload: { title?: string; status?: 'active' | 'archived' }) =>
    fetchAPI<StudyPlan>(`/api/objectives/plans/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deletePlan: (id: number, options: { deleteObjectives?: boolean } = {}) =>
    fetchAPI<void>(`/api/objectives/plans/${id}${options.deleteObjectives ? '?delete_objectives=true' : ''}`, {
      method: 'DELETE',
    }),
  revisePlan: (id: number, payload: { draft: PlanDraft; archive_objective_ids: number[]; form?: PlanForm }) =>
    fetchAPI<StudyPlan>(`/api/objectives/plans/${id}/revise`, { method: 'POST', body: JSON.stringify(payload) }),
  // Daily Activity Tracking
  logActivity: (payload: DailyActivityCreatePayload) =>
    fetchAPI<DailyActivity>('/api/activity/log', { method: 'POST', body: JSON.stringify(payload) }),
  getTodayActivities: () =>
    fetchAPI<DailyActivitySummarySchema>('/api/activity/today'),
  getDayActivities: (date: string) =>
    fetchAPI<DailyActivitySummarySchema>(`/api/activity/day/${date}`),
  getWeekActivities: () =>
    fetchAPI<DailyActivitySummarySchema[]>('/api/activity/week'),
  // `endDate` walks the 30-day window back through the history; omitting it
  // ends the window today.
  getActivityMonth: (endDate?: string) =>
    fetchAPI<DailyActivitySummarySchema[]>(
      endDate ? `/api/activity/month?end_date=${endDate}` : '/api/activity/month',
    ),
  getActivitySummary: (period: ActivityPeriod = 'year') =>
    fetchAPI<ActivityPeriodSummary>(`/api/activity/summary?period=${period}`),
};
