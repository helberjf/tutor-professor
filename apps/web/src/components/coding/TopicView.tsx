'use client';

import { CreditCostNote } from '@/components/ai-credits';
import { createPortal } from 'react-dom';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useStudyContentScroll } from '@/hooks/use-study-content-scroll';
import { ArrowLeft, BookOpen, Check, CheckCircle2, ChevronLeft, ChevronRight, ClipboardList, Copy, FileText, Loader2, Plus, RotateCcw, Sparkles, Star, Trash2, Upload, Volume2, X } from 'lucide-react';
import { type AIQuizQuestion, type ProgrammingFlashcard, type ProgrammingQuestion, type ProgrammingQuestionAttemptResult, type ProgrammingTopic, type TopicReadingProgress, type TopicSummary } from '@/lib/api';
import { speakWithBrowserVoice, stopBrowserSpeech } from '@/lib/browser-speech';
import { PracticeQuestionsModal } from '@/components/questions/PracticeQuestionsModal';
import { buildPracticeQueue } from '@/lib/question-queue';
import { MistakeReview } from '@/components/questions/MistakeReview';
import { DeepeningMarkdown } from './DeepeningMarkdown';
import { GuidedReadingArrow, GuidedReadingBar, GuidedReadingStart, useGuidedReading } from './GuidedReading';
import { ReadingFontControls, useReadingFontSize } from './ReadingFontControls';
import { SummarySheetModal } from './SummarySheetModal';
import { SyntaxCodeBlock } from './SyntaxCodeBlock';
import { isReadingGuideKey, readingStepKey, splitReadingSentences } from './reading-guide';
import { buildCopyableQuestion, buildCopyableSection, buildCopyableTopic } from './topic-copy';
import { appendGeneratedFlashcards, syncTopicFlashcardCount } from './topic-flashcard-state';
import { t, tf } from '@/lib/i18n';
import { LONG_QUESTION_CHARS } from '@/lib/question-format';
import { PomodoroCorner } from '@/components/pomodoro-corner';
import { ReadingGoalBadge, useReadingGoal } from './reading-goal';
import { ReadingStepCount } from './reading-step-count';
import { useCurriculumApi, useCurriculumTrack } from './curriculum-context';

interface Props {
  topic: ProgrammingTopic;
  subjectName: string;
  initialQuestionPracticeOpen?: boolean;
  onBack: () => void;
  onTopicUpdated: (topic: ProgrammingTopic) => void;
  /** Keeps the caller's copy of the topic current without a full reload. */
  onReadingProgressChange?: (topicId: number, progress: TopicReadingProgress) => void;
  /** The following lesson in the subject, or null on the last one. */
  nextTopicTitle?: string | null;
  onOpenNextTopic?: () => void;
}

type QuizState = { answered: boolean; selected: string; correct: boolean }[];
type FlashcardDraft = { front: string; back: string; code_example?: string };
type TopicAIContent = NonNullable<ProgrammingTopic['ai_content']>;
type ReadingSection = TopicAIContent['sections'][number];
type ReadingStudyStep =
  | { type: 'section'; section: ReadingSection; sectionIndex: number }
  | { type: 'quiz'; question: AIQuizQuestion; quizIndex: number };

// Turning pages quickly should cost one request, not one per click.
const READING_PROGRESS_SAVE_DELAY_MS = 800;

function normalizeReadingProgress(progress: TopicReadingProgress | null | undefined, total: number): TopicReadingProgress {
  const stepIndex = progress?.step_index ?? 0;
  const normalizedStep = Number.isInteger(stepIndex) && stepIndex > 0 && stepIndex < total ? stepIndex : 0;
  const maxStep = progress?.max_step ?? stepIndex;
  return {
    // Content can be shorter than when the position was saved; start over then.
    step_index: normalizedStep,
    favorites: [...new Set(progress?.favorites ?? [])]
      .filter((index) => Number.isInteger(index) && index >= 0 && index < total)
      .sort((a, b) => a - b),
    max_step: Math.max(Number.isInteger(maxStep) ? maxStep : 0, normalizedStep),
  };
}

function readingStepLabel(step: ReadingStudyStep): string {
  return step.type === 'section'
    ? `${t("Parte")} ${step.sectionIndex + 1}: ${step.section.title}`
    : `${t("Questão")} ${step.quizIndex + 1}: ${step.question.question}`;
}

function buildCopyableReadingText(step: ReadingStudyStep, language: string): string {
  return step.type === 'section'
    ? buildCopyableSection(step.section, language)
    : buildCopyableQuestion(step.question);
}

// The topic title is already on screen, so the audio starts straight at the
// part being read instead of repeating it before every step.
function buildSpeakableReadingText(step: ReadingStudyStep): string {
  if (step.type === 'section') {
    return [
      `Parte ${step.sectionIndex + 1}: ${step.section.title}`,
      step.section.body,
    ].join('. ');
  }

  return [
    `Questão ${step.quizIndex + 1}: ${step.question.question}`,
    `Alternativas: ${step.question.options.join('; ')}`,
    `Resposta correta: ${step.question.correct_option}`,
    step.question.explanation,
  ].join('. ');
}

function buildDeepeningPayload(step: ReadingStudyStep, userQuestion: string) {
  if (step.type === 'section') {
    return {
      step_type: 'section' as const,
      title: step.section.title,
      body: step.section.body,
      code_example: step.section.code_example || null,
      user_question: userQuestion.trim() || undefined,
    };
  }

  return {
    step_type: 'quiz' as const,
    question: step.question.question,
    options: step.question.options,
    correct_option: step.question.correct_option,
    explanation: step.question.explanation,
    user_question: userQuestion.trim() || undefined,
  };
}

function pickTextField(record: Record<string, unknown>, keys: string[]) {
  for (const key of keys) {
    const value = record[key];
    if (typeof value === 'string' && value.trim()) return value.trim();
    if (typeof value === 'number') return String(value);
  }
  return '';
}

function normalizeFlashcardDraft(item: unknown): FlashcardDraft | null {
  if (!item || typeof item !== 'object') return null;
  const record = item as Record<string, unknown>;
  const front = pickTextField(record, ['front', 'question', 'pergunta', 'term', 'conceito']).slice(0, 500);
  const back = pickTextField(record, ['back', 'answer', 'resposta', 'definition', 'explicação']).slice(0, 2000);
  const code = pickTextField(record, ['code_example', 'code', 'código', 'example']).slice(0, 3000);
  if (!front || !back) return null;
  return { front, back, ...(code ? { code_example: code } : {}) };
}

function parseTextFlashcards(text: string): FlashcardDraft[] {
  return text
    .split(/\n\s*\n/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block) => {
      const separator = ['=>', '|', '\t', '::'].find((item) => block.includes(item));
      if (separator) {
        const [front, ...backParts] = block.split(separator);
        return normalizeFlashcardDraft({ front, back: backParts.join(separator) });
      }
      const [front, ...backParts] = block.split(/\r?\n/);
      return normalizeFlashcardDraft({ front, back: backParts.join('\n') });
    })
    .filter((draft): draft is FlashcardDraft => Boolean(draft))
    .slice(0, 50);
}

function parseFlashcardImport(raw: string): FlashcardDraft[] {
  const text = raw.trim();
  if (!text) return [];

  try {
    const parsed = JSON.parse(text) as unknown;
    const items = Array.isArray(parsed) ? parsed : [parsed];
    const drafts = items
      .map(normalizeFlashcardDraft)
      .filter((draft): draft is FlashcardDraft => Boolean(draft))
      .slice(0, 50);
    if (drafts.length > 0) return drafts;
    throw new Error(t("JSON sem campos front/back ou question/answer."));
  } catch (err) {
    if (!(err instanceof SyntaxError)) throw err;
    // Plain text import is handled below.
  }

  const drafts = parseTextFlashcards(text);
  if (drafts.length === 0) {
    throw new Error(t("Cole JSON válido ou texto no formato Frente | Verso."));
  }
  return drafts;
}

export function TopicView({ topic: initialTopic, subjectName, initialQuestionPracticeOpen = false, onBack, onTopicUpdated, onReadingProgressChange, nextTopicTitle = null, onOpenNextTopic }: Props) {
  const curriculum = useCurriculumApi();
  const general = useCurriculumTrack() === 'general';
  const [topic, setTopic] = useState(initialTopic);
  const [flashcards, setFlashcards] = useState<ProgrammingFlashcard[]>([]);
  const [loadingFc, setLoadingFc] = useState(true);
  const [loadedFlashcardTopicId, setLoadedFlashcardTopicId] = useState<number | null>(null);
  const [flashcardsLoadError, setFlashcardsLoadError] = useState('');
  const flashcardLoadRequestId = useRef(0);
  const [questions, setQuestions] = useState<ProgrammingQuestion[]>([]);
  const [loadingQuestions, setLoadingQuestions] = useState(true);
  const [loadedQuestionTopicId, setLoadedQuestionTopicId] = useState<number | null>(null);
  const [questionLoadError, setQuestionLoadError] = useState('');
  const questionLoadRequestId = useRef(0);
  const [generating, setGenerating] = useState(false);
  const [genError, setGenError] = useState('');
  const [showRegenerateContext, setShowRegenerateContext] = useState(false);
  const [regenerateContext, setRegenerateContext] = useState('');
  const [notes, setNotes] = useState(topic.notes ?? '');
  const [savingNotes, setSavingNotes] = useState(false);
  const [quizState, setQuizState] = useState<QuizState>([]);
  const [showAddFc, setShowAddFc] = useState(false);
  const [addFcFront, setAddFcFront] = useState('');
  const [addFcBack, setAddFcBack] = useState('');
  const [addFcCode, setAddFcCode] = useState('');
  const [addingFc, setAddingFc] = useState(false);
  const [showImportFc, setShowImportFc] = useState(false);
  const [importFcText, setImportFcText] = useState('');
  const [importFcError, setImportFcError] = useState('');
  const [importingFc, setImportingFc] = useState(false);
  const [copyMessage, setCopyMessage] = useState('');
  const [topicCopy, setTopicCopy] = useState<'idle' | 'copied' | 'failed'>('idle');
  const [showAdditionalFlashcardForm, setShowAdditionalFlashcardForm] = useState(false);
  const [additionalFlashcardContext, setAdditionalFlashcardContext] = useState('');
  const [generatingAdditionalFlashcards, setGeneratingAdditionalFlashcards] = useState(false);
  const [additionalFlashcardError, setAdditionalFlashcardError] = useState('');
  const [additionalFlashcardSuccess, setAdditionalFlashcardSuccess] = useState('');
  const [showReadingStudy, setShowReadingStudy] = useState(false);
  const [completingReading, setCompletingReading] = useState(false);
  const [readingCompletionError, setReadingCompletionError] = useState('');
  const [readingStepIndex, setReadingStepIndex] = useState(0);
  // Kept apart from `topic`: a status or notes response must not roll back a
  // page turn that is still waiting to be saved.
  const [readingProgress, setReadingProgress] = useState<TopicReadingProgress>({ step_index: 0, favorites: [] });
  const pendingReadingProgress = useRef<{ topicId: number; progress: TopicReadingProgress } | null>(null);
  const readingProgressTimer = useRef<number | null>(null);
  const [questionPracticeOpen, setQuestionPracticeOpen] = useState(initialQuestionPracticeOpen);
  const [showQuestionGenerationForm, setShowQuestionGenerationForm] = useState(false);
  const [questionGenerationContext, setQuestionGenerationContext] = useState('');
  const [generatingQuestions, setGeneratingQuestions] = useState(false);
  const [questionGenerationError, setQuestionGenerationError] = useState('');
  const [questionGenerationSuccess, setQuestionGenerationSuccess] = useState('');
  // Revision sheet for this topic. It is stored, so the subject sheet can join
  // it later without paying for the same topic twice. Closing the modal only
  // hides it — the sheet stays here so reopening costs no round trip at all.
  const [summary, setSummary] = useState<TopicSummary | null>(null);
  const [summaryOpen, setSummaryOpen] = useState(false);
  const [loadingSummary, setLoadingSummary] = useState(false);
  // Only true when the AI is definitely running, so the button never claims to
  // be summarising while it is just fetching a sheet that already exists.
  const [regeneratingSummary, setRegeneratingSummary] = useState(false);
  const [summaryError, setSummaryError] = useState('');

  // The page has tabs and a timer above the lesson. Land at the actual header
  // with “Iniciar estudo”, including when this view loads dynamically.
  const headerRef = useStudyContentScroll<HTMLDivElement>(
    `${initialTopic.id}:${initialQuestionPracticeOpen ? 'questions' : 'reading'}`,
  );

  // A different topic must not show the previous topic's sheet.
  useEffect(() => {
    setSummary(null);
    setSummaryOpen(false);
    setSummaryError('');
  }, [topic.id]);

  async function openTopicSummary(regenerate = false) {
    // Already loaded in this view: just show it again, no request.
    if (summary && !regenerate) {
      setSummaryError('');
      setSummaryOpen(true);
      return;
    }

    setLoadingSummary(true);
    setRegeneratingSummary(regenerate);
    setSummaryError('');
    try {
      setSummary(await curriculum.generateTopicSummary(topic.id, regenerate));
      setSummaryOpen(true);
    } catch (err) {
      // Keep any sheet already on screen: a failed re-run should not throw away
      // the summary the reader is looking at.
      setSummaryError(err instanceof Error ? err.message : t("Não foi possível gerar o resumo."));
    } finally {
      setLoadingSummary(false);
      setRegeneratingSummary(false);
    }
  }

  async function handleSaveTopicSummary(content: string) {
    setSummaryError('');
    try {
      setSummary(await curriculum.saveTopicSummary(topic.id, content));
    } catch (err) {
      setSummaryError(err instanceof Error ? err.message : t("Não foi possível salvar o resumo."));
    }
  }

  const readingStudySteps = useMemo<ReadingStudyStep[]>(() => {
    if (!topic.ai_content) return [];
    return [
      ...topic.ai_content.sections.map((section, sectionIndex) => ({
        type: 'section' as const,
        section,
        sectionIndex,
      })),
      ...topic.ai_content.quiz.map((question, quizIndex) => ({
        type: 'quiz' as const,
        question,
        quizIndex,
      })),
    ];
  }, [topic.ai_content]);

  const flushReadingProgress = useCallback(() => {
    if (readingProgressTimer.current !== null) {
      window.clearTimeout(readingProgressTimer.current);
      readingProgressTimer.current = null;
    }
    const pending = pendingReadingProgress.current;
    if (!pending) return;
    pendingReadingProgress.current = null;
    // Losing a bookmark is never worth interrupting the lesson for.
    void curriculum.updateCodingTopic(pending.topicId, { reading_progress: pending.progress }).catch(() => undefined);
  }, [curriculum]);

  const saveReadingProgress = useCallback((progress: TopicReadingProgress, immediately = false) => {
    setReadingProgress(progress);
    onReadingProgressChange?.(topic.id, progress);
    pendingReadingProgress.current = { topicId: topic.id, progress };
    if (readingProgressTimer.current !== null) window.clearTimeout(readingProgressTimer.current);
    if (immediately) flushReadingProgress();
    else readingProgressTimer.current = window.setTimeout(flushReadingProgress, READING_PROGRESS_SAVE_DELAY_MS);
  }, [flushReadingProgress, onReadingProgressChange, topic.id]);

  // Leaving the topic mid-lesson still saves the page being read.
  useEffect(() => flushReadingProgress, [flushReadingProgress]);

  function handleReadingStepChange(index: number) {
    if (completingReading) return;
    setReadingStepIndex(index);
    saveReadingProgress({ ...readingProgress, step_index: index, max_step: Math.max(readingProgress.max_step ?? 0, index) });
  }

  function toggleReadingFavorite(index: number) {
    if (completingReading) return;
    const favorites = readingProgress.favorites.includes(index)
      ? readingProgress.favorites.filter((item) => item !== index)
      : [...readingProgress.favorites, index].sort((a, b) => a - b);
    saveReadingProgress({ ...readingProgress, favorites }, true);
  }

  const loadTopicFlashcards = useCallback(async (topicId: number): Promise<boolean> => {
    const requestId = ++flashcardLoadRequestId.current;
    setLoadingFc(true);
    setFlashcardsLoadError('');
    setLoadedFlashcardTopicId(null);
    try {
      const loadedFlashcards = await curriculum.getTopicFlashcards(topicId);
      if (requestId !== flashcardLoadRequestId.current) return false;
      setFlashcards(loadedFlashcards);
      setLoadedFlashcardTopicId(topicId);
      return true;
    } catch (err) {
      if (requestId !== flashcardLoadRequestId.current) return false;
      setFlashcardsLoadError(err instanceof Error ? err.message : t("Não foi possível carregar os flashcards."));
      return false;
    } finally {
      if (requestId === flashcardLoadRequestId.current) setLoadingFc(false);
    }
  }, [curriculum]);

  const loadTopicQuestions = useCallback(async (topicId: number): Promise<boolean> => {
    const requestId = ++questionLoadRequestId.current;
    setLoadingQuestions(true);
    setQuestionLoadError('');
    setLoadedQuestionTopicId(null);
    try {
      const loadedQuestions = await curriculum.getTopicQuestions(topicId);
      if (requestId !== questionLoadRequestId.current) return false;
      setQuestions(loadedQuestions);
      setLoadedQuestionTopicId(topicId);
      return true;
    } catch (err) {
      if (requestId !== questionLoadRequestId.current) return false;
      setQuestionLoadError(err instanceof Error ? err.message : t("Não foi possível carregar as questões."));
      return false;
    } finally {
      if (requestId === questionLoadRequestId.current) setLoadingQuestions(false);
    }
  }, [curriculum]);

  useEffect(() => {
    void loadTopicFlashcards(topic.id);
    return () => {
      flashcardLoadRequestId.current += 1;
    };
  }, [loadTopicFlashcards, topic.id]);

  useEffect(() => {
    void loadTopicQuestions(topic.id);
    return () => {
      questionLoadRequestId.current += 1;
    };
  }, [loadTopicQuestions, topic.id]);

  useEffect(() => {
    if (loadingFc || loadedFlashcardTopicId !== topic.id) return;
    const syncedTopic = syncTopicFlashcardCount(topic, flashcards.length);
    if (syncedTopic === topic) return;
    setTopic(syncedTopic);
    onTopicUpdated(syncedTopic);
  }, [flashcards.length, loadedFlashcardTopicId, loadingFc, onTopicUpdated, topic]);

  useEffect(() => {
    if (topic.ai_content?.quiz) {
      setQuizState(topic.ai_content.quiz.map(() => ({ answered: false, selected: '', correct: false })));
    }
  }, [topic.ai_content]);

  useEffect(() => {
    setTopicCopy('idle');
  }, [topic.id]);

  useEffect(() => {
    if (topicCopy !== 'copied') return;
    const timer = window.setTimeout(() => setTopicCopy('idle'), 2500);
    return () => window.clearTimeout(timer);
  }, [topicCopy]);

  useEffect(() => {
    setReadingStepIndex(0);
    setReadingProgress(normalizeReadingProgress(topic.reading_progress, readingStudySteps.length));
    setShowReadingStudy(false);
    setQuestionPracticeOpen(initialQuestionPracticeOpen);
    setShowQuestionGenerationForm(false);
    setQuestionGenerationContext('');
    setQuestionGenerationError('');
    setQuestionGenerationSuccess('');
    // The saved position is read once per topic; later responses carrying it
    // must not overwrite page turns made since.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQuestionPracticeOpen, topic.id]);

  async function handleGenerate(context?: string) {
    if (generating || generatingAdditionalFlashcards || generatingQuestions) return;
    if (loadingFc) return;
    setGenerating(true);
    setGenError('');
    setLoadingFc(true);
    setFlashcardsLoadError('');
    setLoadedFlashcardTopicId(null);
    try {
      const contextText = context?.trim();
      const updated = contextText
        ? await curriculum.generateCodingTopicContent(topic.id, { context: contextText })
        : await curriculum.generateCodingTopicContent(topic.id);
      setTopic(updated);
      onTopicUpdated(updated);
      // New content has new steps; the server already dropped the old bookmark.
      pendingReadingProgress.current = null;
      setReadingProgress({ step_index: 0, favorites: [] });
      await loadTopicFlashcards(topic.id);
      setShowRegenerateContext(false);
      setRegenerateContext('');
    } catch (err: unknown) {
      setLoadedFlashcardTopicId(topic.id);
      setGenError(err instanceof Error ? err.message : t("Erro ao gerar conteúdo."));
    } finally {
      setLoadingFc(false);
      setGenerating(false);
    }
  }

  async function handleSaveNotes() {
    setSavingNotes(true);
    try {
      const updated = await curriculum.updateCodingTopic(topic.id, { notes });
      setTopic(updated);
      onTopicUpdated(updated);
    } finally {
      setSavingNotes(false);
    }
  }

  async function handleSetStatus(status: 'studied' | 'mastered') {
    const updated = await curriculum.updateCodingTopic(topic.id, { status });
    setTopic(updated);
    onTopicUpdated(updated);
  }

  async function handleAddFlashcard(e: React.FormEvent) {
    e.preventDefault();
    if (generating || generatingAdditionalFlashcards || generatingQuestions || !addFcFront.trim() || !addFcBack.trim()) return;
    if (loadingFc || loadedFlashcardTopicId !== topic.id) return;
    setAddingFc(true);
    try {
      const fc = await curriculum.createTopicFlashcard(topic.id, {
        front: addFcFront.trim(),
        back: addFcBack.trim(),
        code_example: addFcCode.trim() || undefined,
      });
      setFlashcards((prev) => [...prev, fc]);
      setAddFcFront('');
      setAddFcBack('');
      setAddFcCode('');
      setShowAddFc(false);
    } finally {
      setAddingFc(false);
    }
  }

  async function handleGenerateAdditionalFlashcards(e: React.FormEvent) {
    e.preventDefault();
    if (generating || generatingAdditionalFlashcards || generatingQuestions || addingFc || importingFc) return;
    if (loadingFc || loadedFlashcardTopicId !== topic.id) return;
    setGeneratingAdditionalFlashcards(true);
    setAdditionalFlashcardError('');
    setAdditionalFlashcardSuccess('');
    try {
      const created = await curriculum.generateAdditionalCodingFlashcards(topic.id, additionalFlashcardContext);
      setFlashcards((current) => appendGeneratedFlashcards(current, created));
      setAdditionalFlashcardSuccess(t("5 novas questões foram criadas com IA."));
      setShowAdditionalFlashcardForm(false);
      setAdditionalFlashcardContext('');
    } catch (err) {
      setAdditionalFlashcardError(err instanceof Error ? err.message : t("Não foi possível criar mais questões."));
    } finally {
      setGeneratingAdditionalFlashcards(false);
    }
  }

  async function handleGenerateMoreQuestions(e: React.FormEvent) {
    e.preventDefault();
    if (generating || generatingAdditionalFlashcards || generatingQuestions || addingFc || importingFc) return;
    if (loadingQuestions || loadedQuestionTopicId !== topic.id) return;
    setGeneratingQuestions(true);
    setQuestionGenerationError('');
    setQuestionGenerationSuccess('');
    try {
      const created = await curriculum.generateCodingTopicQuestions(topic.id, { context: questionGenerationContext });
      setQuestions((current) => [...current, ...created]);
      setQuestionGenerationSuccess(t("5 novas questões foram criadas. Questões criadas não se repetem neste tópico."));
      setShowQuestionGenerationForm(false);
      setQuestionGenerationContext('');
    } catch (err) {
      setQuestionGenerationError(err instanceof Error ? err.message : t("Não foi possível gerar mais questões."));
    } finally {
      setGeneratingQuestions(false);
    }
  }

  async function handleQuestionAttempt(questionId: number, selectedOption: string): Promise<ProgrammingQuestionAttemptResult> {
    const result = await curriculum.submitCodingTopicQuestionAttempt(questionId, { selected_option: selectedOption });
    setQuestions((current) =>
      current.map((item) =>
        item.id === questionId
          ? {
              ...item,
              attempt_count: result.attempt_count,
              correct_count: result.correct_count,
              error_count: result.error_count,
              last_selected_option: result.last_selected_option,
              last_answered_at: result.last_answered_at,
              next_review: result.next_review,
            }
          : item,
      ),
    );
    return result;
  }

  async function handleCopyTopic() {
    if (!topic.ai_content) return;
    try {
      await navigator.clipboard.writeText(buildCopyableTopic(topic.title, topic.ai_content, subjectName));
      setTopicCopy('copied');
    } catch {
      setTopicCopy('failed');
    }
  }

  async function handleCopyFlashcards() {
    setCopyMessage('');
    setImportFcError('');
    const payload = flashcards.map((fc) => ({
      front: fc.front,
      back: fc.back,
      ...(fc.code_example ? { code_example: fc.code_example } : {}),
    }));
    const text = JSON.stringify(payload, null, 2);
    try {
      await navigator.clipboard.writeText(text);
      setCopyMessage(t("JSON copiado."));
    } catch {
      setImportFcText(text);
      setShowImportFc(true);
      setCopyMessage(t("Não consegui copiar automaticamente; deixei o JSON no campo de importacao."));
    }
  }

  async function handleImportFlashcards(e: React.FormEvent) {
    e.preventDefault();
    if (generating || generatingAdditionalFlashcards) return;
    if (loadingFc || loadedFlashcardTopicId !== topic.id) return;
    setImportFcError('');
    setCopyMessage('');

    let drafts: FlashcardDraft[];
    try {
      drafts = parseFlashcardImport(importFcText);
    } catch (err) {
      setImportFcError(err instanceof Error ? err.message : t("Não foi possível ler os flashcards."));
      return;
    }
    if (drafts.length === 0) {
      setImportFcError(t("Cole pelo menos um flashcard."));
      return;
    }

    setImportingFc(true);
    try {
      const created: ProgrammingFlashcard[] = [];
      for (const draft of drafts) {
        created.push(await curriculum.createTopicFlashcard(topic.id, draft));
      }
      setFlashcards((prev) => [...prev, ...created]);
      setImportFcText('');
      setShowImportFc(false);
      setCopyMessage(`${created.length} flashcard${created.length === 1 ? '' : 's'} importado${created.length === 1 ? '' : 's'}.`);
    } catch (err) {
      setImportFcError(err instanceof Error ? err.message : t("Não foi possível importar os flashcards."));
    } finally {
      setImportingFc(false);
    }
  }

  async function handleDeleteFlashcard(id: number) {
    if (generating || generatingAdditionalFlashcards || generatingQuestions) return;
    if (loadingFc || loadedFlashcardTopicId !== topic.id) return;
    await curriculum.deleteCodingFlashcard(id);
    setFlashcards((prev) => prev.filter((fc) => fc.id !== id));
  }

  function handleQuizAnswer(qIdx: number, option: string, question: AIQuizQuestion) {
    setQuizState((prev) =>
      prev.map((s, i) =>
        i === qIdx ? { answered: true, selected: option, correct: option === question.correct_option } : s,
      ),
    );
  }

  /** Lets a wrong answer be tried again, with the options open as before. */
  function handleQuizRetry(qIdx: number) {
    setQuizState((prev) => prev.map((s, i) => (i === qIdx ? { answered: false, selected: '', correct: false } : s)));
  }

  function handleStartReadingStudy(index = savedReadingStepIndex) {
    setReadingCompletionError('');
    if (!topic.ai_content || readingStudySteps.length === 0) return;
    handleReadingStepChange(Math.min(Math.max(index, 0), readingStudySteps.length - 1));
    setShowReadingStudy(true);
  }

  function handleCloseReadingStudy() {
    if (completingReading) return;
    setShowReadingStudy(false);
    flushReadingProgress();
  }

  async function handleFinishReadingStudy() {
    if (completingReading) return;
    setCompletingReading(true);
    setReadingCompletionError('');
    if (readingProgressTimer.current !== null) window.clearTimeout(readingProgressTimer.current);
    pendingReadingProgress.current = null;
    try {
      // One save records the final pages and completion, including re-reading.
      // The server restarts the bookmark while retaining the furthest part.
      const updated = await curriculum.updateCodingTopic(topic.id, {
        reading_progress: readingProgress,
        reading_completed: true,
        status: topic.status === 'not_started' ? 'studied' : topic.status,
      });
      const progress = updated.reading_progress ?? { ...readingProgress, step_index: 0 };
      setReadingProgress(progress);
      onReadingProgressChange?.(topic.id, progress);
      setTopic(updated);
      onTopicUpdated(updated);
      setShowReadingStudy(false);
    } catch {
      setReadingCompletionError(t('Não consegui registrar a conclusão. Tente novamente.'));
    } finally {
      setCompletingReading(false);
    }
  }

  function handleStartQuestionPractice() {
    if (loadingQuestions || loadedQuestionTopicId !== topic.id) return;
    if (questions.length === 0) {
      setShowQuestionGenerationForm(true);
      setQuestionGenerationError('');
      return;
    }
    setQuestionPracticeOpen(true);
  }

  const savedReadingStepIndex = readingProgress.step_index < readingStudySteps.length ? readingProgress.step_index : 0;
  const favoriteReadingSteps = readingProgress.favorites
    .filter((index) => index < readingStudySteps.length)
    .map((index) => ({ index, step: readingStudySteps[index] }));
  // Lessons are titled "02. ...", so the number says where the button goes.
  const nextTopicNumber = nextTopicTitle?.match(/^\s*(\d+)[.)]/)?.[1] ?? '';

  const statusLabel =
    topic.status === 'mastered' ? t("⭐ Dominado") : topic.status === 'studied' ? t("✅ Estudado") : t("🔘 Não iniciado");
  const flashcardCountLabel = loadedFlashcardTopicId === topic.id && !loadingFc ? flashcards.length : '—';
  // PracticeQuestionsModal snapshots the list. Keep an explicit replay of the
  // completed attempt available while nothing is due.
  const pending = buildPracticeQueue(questions);
  const resumePractice = !pending.length || !questions.some((q) => q.next_review);
  const practiceQuestions = resumePractice ? questions : pending;
  const questionCountLabel = loadedQuestionTopicId === topic.id && !loadingQuestions ? questions.length : '—';
  const questionActionsDisabled = generating || generatingAdditionalFlashcards || generatingQuestions || loadingQuestions || loadedQuestionTopicId !== topic.id;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div ref={headerRef} className="app-surface scroll-mt-24 border-primary/30 p-6">
        <button
          type="button"
          onClick={() => {
            if (generating || generatingAdditionalFlashcards || generatingQuestions) return;
            onBack();
          }}
          disabled={generating || generatingAdditionalFlashcards || generatingQuestions}
          aria-disabled={generating || generatingAdditionalFlashcards || generatingQuestions}
          className="-ml-2 mb-3 flex min-h-11 items-center gap-2 px-2 text-sm font-bold text-slate-500 hover:text-primary disabled:cursor-not-allowed disabled:opacity-50"
        >
          <ArrowLeft size={16} /> {subjectName}
        </button>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-500">{statusLabel}</span>
            <h1 className="mt-2 text-2xl font-black text-slate-800">{topic.title}</h1>
          </div>
          <div className="flex w-full flex-col gap-2 sm:w-auto sm:min-w-44">
            {topic.ai_content && readingStudySteps.length > 0 && (
              <button
                type="button"
                onClick={() => handleStartReadingStudy()}
                className="study-primary-action study-primary-action-prominent flex w-full items-center justify-center gap-3 rounded-2xl bg-primary-dark text-white hover:bg-sky-800 sm:w-auto"
              >
                <BookOpen size={16} />
                {savedReadingStepIndex > 0
                  ? `${t("Continuar estudo")} · ${savedReadingStepIndex + 1} de ${readingStudySteps.length}`
                  : t("Iniciar estudo")}
              </button>
            )}
            {topic.ai_content && savedReadingStepIndex > 0 && (
              <button
                type="button"
                onClick={() => handleStartReadingStudy(0)}
                className="flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl px-4 py-2 text-sm font-bold text-slate-500 hover:bg-slate-100 hover:text-primary"
              >
                <RotateCcw size={14} />
                {t("Recomeçar do início")}
              </button>
            )}
            <button
              type="button"
              onClick={handleStartQuestionPractice}
              disabled={questionActionsDisabled}
              className="study-primary-action flex w-full items-center justify-center gap-2 rounded-2xl bg-amber-700 text-white hover:bg-amber-800 disabled:opacity-50 sm:w-auto"
            >
              <ClipboardList size={16} />
              {t("Fazer simulado")}
            </button>
            {topic.ai_content && (
              <button
                type="button"
                onClick={() => void openTopicSummary()}
                disabled={loadingSummary}
                className="flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl border-2 border-violet-200 bg-violet-50 px-4 py-2 text-sm font-black text-violet-700 hover:bg-violet-100 disabled:opacity-50"
              >
                {loadingSummary ? <Loader2 size={16} className="animate-spin" /> : <FileText size={16} />}
                {!loadingSummary
                  ? t("Resumo do tópico")
                  : regeneratingSummary
                    ? t('Resumindo')
                    : t('Abrindo')}
              </button>
            )}
            {topic.ai_content && readingStudySteps.length > 0 && (
              <>
                <button
                  type="button"
                  onClick={() => void handleCopyTopic()}
                  className="flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl border-2 border-slate-200 px-4 py-2 text-sm font-black text-slate-600 hover:border-primary hover:bg-sky-50 hover:text-primary"
                >
                  {topicCopy === 'copied' ? <Check size={16} /> : <Copy size={16} />}
                  <span aria-live="polite">{topicCopy === 'copied' ? t("Tópico copiado") : t("Copiar tópico inteiro")}</span>
                </button>
                {topicCopy === 'failed' && (
                  <p role="alert" className="text-xs font-bold text-rose-600 sm:max-w-52">
                    {t("Não consegui copiar automaticamente; selecione o texto e copie.")}
                  </p>
                )}
              </>
            )}
            {topic.ai_content && (
              <button
                type="button"
                onClick={() => {
                  setGenError('');
                  setShowRegenerateContext((value) => !value);
                }}
                disabled={loadingFc || generating || generatingAdditionalFlashcards || generatingQuestions}
                title={loadingFc || generating || generatingAdditionalFlashcards || generatingQuestions ? t('Espere terminar o que está carregando ou sendo criado.') : undefined}
                className="flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl border-2 border-violet-200 bg-violet-50 px-4 py-2 text-sm font-black text-violet-700 hover:bg-violet-100 disabled:opacity-50"
              >
                {generating ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
                {t("Recriar aula com IA")}
              </button>
            )}
            {topic.status !== 'mastered' && (
              <button
                type="button"
                onClick={() => handleSetStatus(topic.status === 'studied' ? 'mastered' : 'studied')}
                className="flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl bg-emerald-700 px-4 py-2 text-sm font-black text-white hover:bg-emerald-800 sm:w-auto"
              >
                {topic.status === 'studied' ? <><Star size={14} /> {t("Dominar")}</> : <><CheckCircle2 size={14} /> {t("Estudado")}</>}
              </button>
            )}
            {nextTopicTitle && onOpenNextTopic && (
              <button
                type="button"
                onClick={onOpenNextTopic}
                disabled={generating || generatingAdditionalFlashcards || generatingQuestions}
                title={nextTopicTitle}
                className="flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl border-2 border-slate-200 px-4 py-2 text-sm font-black text-slate-600 hover:border-primary hover:bg-sky-50 hover:text-primary disabled:opacity-50 sm:w-auto"
              >
                {t("Próximo tópico")}
                {nextTopicNumber && ` · ${nextTopicNumber}`}
                <ChevronRight size={16} />
              </button>
            )}
          </div>
        </div>

        {favoriteReadingSteps.length > 0 && (
          <div className="mt-5 border-t border-slate-200 pt-4">
            <p className="flex items-center gap-1.5 text-xs font-black uppercase tracking-widest text-amber-600">
              <Star size={13} fill="currentColor" />
              {t("Etapas favoritas")}
            </p>
            <ul className="mt-2 flex flex-col gap-1.5">
              {favoriteReadingSteps.map(({ index, step }) => (
                <li key={index}>
                  <button
                    type="button"
                    onClick={() => handleStartReadingStudy(index)}
                    className="flex min-h-11 w-full items-center gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-2 text-left text-sm font-bold text-slate-700 hover:border-amber-300 hover:bg-amber-100"
                  >
                    <span className="shrink-0 text-xs font-black text-amber-600">{index + 1}/{readingStudySteps.length}</span>
                    <span className="min-w-0 flex-1 truncate">{readingStepLabel(step)}</span>
                    <ChevronRight size={16} className="shrink-0 text-amber-500" />
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {topic.ai_content && showRegenerateContext && (
        <div className="rounded-3xl border-2 border-violet-200 bg-violet-50 p-4">
          <label className="block text-left">
            <span className="text-sm font-black text-violet-800">{t("Como quer recriar esta aula?")}</span>
            <textarea
              value={regenerateContext}
              onChange={(event) => setRegenerateContext(event.target.value)}
              placeholder={general
                ? t("Ex.: explique mais devagar, traga mais exemplos, foque no que cai na prova...")
                : t("Ex.: foque em exemplos de entrevista, explique mais devagar, use TypeScript, traga armadilhas comuns...")}
              maxLength={1000}
              rows={3}
              className="mt-2 w-full resize-none rounded-2xl border-2 border-violet-200 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-violet-500"
            />
          </label>
          <CreditCostNote className="mt-2 text-violet-800" />
          {genError && <p className="mt-2 text-sm font-bold text-rose-600">{genError}</p>}
          <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:justify-end">
            <button
              type="button"
              onClick={() => {
                setShowRegenerateContext(false);
                setRegenerateContext('');
                setGenError('');
              }}
              disabled={loadingFc || generating || generatingAdditionalFlashcards || generatingQuestions}
              className="rounded-2xl border-2 border-violet-200 bg-white px-4 py-2 text-sm font-black text-violet-700 hover:bg-violet-100 disabled:opacity-50"
            >
              {t("Cancelar")}
            </button>
            <button
              type="button"
              onClick={() => void handleGenerate(regenerateContext)}
              disabled={loadingFc || generating || generatingAdditionalFlashcards || generatingQuestions}
              className="min-h-11 flex items-center justify-center gap-2 rounded-2xl bg-violet-600 px-4 py-2 text-sm font-black text-white hover:bg-violet-700 disabled:opacity-50"
            >
              {generating ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />}
              {t("Recriar agora")}
            </button>
          </div>
        </div>
      )}

      <div className="rounded-3xl border-2 border-amber-100 bg-amber-50 p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="flex items-center gap-2 font-black text-amber-900">
              <ClipboardList size={18} />
              {tf('Questões do tópico ({count})', { count: questionCountLabel })}
            </h2>
            <p className="mt-1 text-xs font-bold text-amber-700">{t("Questões criadas não se repetem neste tópico.")}</p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <button
              type="button"
              onClick={handleStartQuestionPractice}
              disabled={questionActionsDisabled || questions.length === 0}
              title={questions.length === 0 ? t('Crie questões para fazer o simulado.') : undefined}
              className="study-primary-action flex items-center justify-center gap-2 rounded-2xl bg-amber-700 text-white hover:bg-amber-800 disabled:opacity-50"
            >
              <ClipboardList size={15} />
              {t("Fazer simulado")}
            </button>
            <button
              type="button"
              onClick={() => {
                setShowQuestionGenerationForm((value) => !value);
                setQuestionGenerationError('');
                setQuestionGenerationSuccess('');
              }}
              disabled={questionActionsDisabled}
              className="flex min-h-11 items-center justify-center gap-2 rounded-2xl border-2 border-amber-200 bg-white px-4 py-2 text-sm font-black text-amber-800 hover:bg-amber-100 disabled:opacity-50"
            >
              {generatingQuestions ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
              {t("Gerar mais questões")}
            </button>
          </div>
        </div>
        {loadedQuestionTopicId === topic.id && (
          <MistakeReview
            key={topic.id}
            subjectName={subjectName}
            topicTitle={topic.title}
            source={questions}
            onAnswer={handleQuestionAttempt}
            disabled={questionActionsDisabled}
          />
        )}
        {questionLoadError && (
          <div role="alert" className="mt-3 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">
            <p>{questionLoadError}</p>
            <button
              type="button"
              onClick={() => void loadTopicQuestions(topic.id)}
              disabled={loadingQuestions || generatingQuestions}
              className="mt-2 rounded-xl bg-rose-600 px-3 py-1.5 text-xs font-black text-white hover:bg-rose-700 disabled:opacity-50"
            >
              {t("Recarregar questões")}
            </button>
          </div>
        )}
        {showQuestionGenerationForm && (
          <form onSubmit={handleGenerateMoreQuestions} className="mt-4 space-y-3 rounded-2xl border-2 border-amber-100 bg-white p-4">
            <label className="block">
              <span className="text-sm font-black text-amber-900">{t("Foco das novas questões")}</span>
              <textarea
                value={questionGenerationContext}
                onChange={(event) => setQuestionGenerationContext(event.target.value)}
                placeholder={t("Ex.: questões estilo prova, cenários práticos, pegadinhas comuns, dificuldade maior...")}
                maxLength={1000}
                rows={3}
                className="mt-2 w-full resize-none rounded-2xl border-2 border-amber-100 bg-amber-50/40 px-3 py-2 text-sm text-slate-700 outline-none focus:border-amber-400"
              />
            </label>
            <CreditCostNote className="text-amber-900" />
            <div className="flex flex-col gap-3 sm:flex-row sm:justify-end">
              <button
                type="button"
                onClick={() => {
                  setShowQuestionGenerationForm(false);
                  setQuestionGenerationContext('');
                  setQuestionGenerationError('');
                }}
                disabled={generatingQuestions}
                className="rounded-2xl border-2 border-amber-200 bg-white px-4 py-2 text-sm font-black text-amber-800 hover:bg-amber-100 disabled:opacity-50"
              >
                {t("Cancelar")}
              </button>
              <button
                type="submit"
                disabled={questionActionsDisabled}
                className="flex min-h-11 items-center justify-center gap-2 rounded-2xl bg-amber-700 px-4 py-2 text-sm font-black text-white hover:bg-amber-800 disabled:opacity-50"
              >
                {generatingQuestions ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
                {generatingQuestions ? t("Gerando questões") : t("Criar 5 questões")}
              </button>
            </div>
          </form>
        )}
        {questionGenerationError && <p role="alert" className="mt-3 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">{questionGenerationError}</p>}
        {questionGenerationSuccess && <p role="status" className="mt-3 rounded-2xl bg-emerald-50 px-4 py-3 text-sm font-bold text-emerald-700">{questionGenerationSuccess}</p>}
      </div>

      {/* Generate button or AI content */}
      {!topic.ai_content ? (
        <div className="rounded-3xl border-2 border-violet-100 bg-violet-50 p-8 text-center">
          <Sparkles size={32} className="mx-auto mb-3 text-violet-400" />
          <p className="font-bold text-violet-700">{t("Nenhum conteúdo ainda.")}</p>
          <p className="mt-1 text-sm text-violet-500">{t("Gere a aula com IA para criar seções, quiz e flashcards automaticamente.")}</p>
          {genError && <p className="mt-3 text-sm font-bold text-rose-600">{genError}</p>}
          <CreditCostNote className="mt-3 text-violet-800" />
          <button
            type="button"
            onClick={() => void handleGenerate()}
            disabled={loadingFc || generating || generatingAdditionalFlashcards}
            className="mx-auto mt-4 flex items-center gap-2 rounded-2xl bg-violet-600 px-6 py-3 font-black text-white hover:bg-violet-700 disabled:opacity-50"
          >
            {generating ? <Loader2 size={18} className="animate-spin" /> : <Sparkles size={18} />}
            {t("Gerar com IA")}
          </button>
        </div>
      ) : (
        <>
          {/* Sections */}
          <div className="space-y-4">
            {topic.ai_content.sections.map((section, i) => (
              <div key={i} className="rounded-3xl border-2 border-slate-100 bg-white p-5">
                <h3 className="mb-2 text-base font-black text-slate-800">{section.title}</h3>
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-600">{section.body}</p>
                {section.code_example && (
                  <SyntaxCodeBlock code={section.code_example} language={subjectName} className="mt-3" />
                )}
              </div>
            ))}
          </div>

          {/* Quiz */}
          {topic.ai_content.quiz.length > 0 && (
            <div className="rounded-3xl border-2 border-amber-100 bg-amber-50 p-5">
              <h2 className="mb-4 flex items-center gap-2 font-black text-amber-800">
                <BookOpen size={18} /> {topic.ai_content.quiz.length === 1 ? t('Quiz (1 pergunta)') : tf('Quiz ({count} perguntas)', { count: topic.ai_content.quiz.length })}
              </h2>
              <div className="space-y-5">
                {topic.ai_content.quiz.map((q, qIdx) => {
                  const state = quizState[qIdx];
                  // Shuffle options consistently per question to avoid correct answer always being first
                  const seed = (q.id || qIdx) + (q.question.charCodeAt(0) || 0) * 73;
                  const shuffledOptions = [...q.options].sort((a, b) => {
                    const hash_a = (seed * 73856093 ^ a.charCodeAt(0) * 19349663) % 1000;
                    const hash_b = (seed * 73856093 ^ b.charCodeAt(0) * 19349663) % 1000;
                    return hash_a - hash_b;
                  });
                  
                  return (
                    <div key={q.id} className="rounded-2xl bg-white p-4">
                      <p className="mb-3 whitespace-pre-line font-semibold text-slate-800">{qIdx + 1}. {q.question}</p>
                      <div className="space-y-2">
                        {shuffledOptions.map((opt) => {
                          const isSelected = state?.selected === opt;
                          const isCorrect = opt === q.correct_option;
                          const answered = state?.answered;
                          let cls = 'min-h-11 rounded-xl border-2 px-4 py-2.5 text-sm font-semibold text-left w-full transition ';
                          if (!answered) cls += 'border-slate-200 hover:border-primary cursor-pointer';
                          else if (isCorrect) cls += 'border-emerald-400 bg-emerald-50 text-emerald-700';
                          else if (isSelected) cls += 'border-rose-300 bg-rose-50 text-rose-700';
                          else cls += 'border-slate-100 text-slate-400';
                          return (
                            <button key={opt} type="button" className={cls} disabled={answered} onClick={() => handleQuizAnswer(qIdx, opt, q)}>
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                      {state?.answered && (
                        <div className={`mt-3 whitespace-pre-line rounded-xl px-3 py-2 text-xs font-semibold ${state.correct ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>
                          {state.correct ? t("✅ Correto!") : t("❌ Incorreto.")}{' '}{q.explanation}
                        </div>
                      )}
                      {state?.answered && !state.correct && <QuizRetryButton onClick={() => handleQuizRetry(qIdx)} />}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </>
      )}

      {/* Notes */}
      <div className="rounded-3xl border-2 border-slate-100 bg-white p-5">
        <h2 className="mb-3 font-black text-slate-800">{t("Minhas Notas")}</h2>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder={t("Anote o que aprendeu, dúvidas, links...")}
          maxLength={5000}
          rows={4}
          className="w-full resize-none rounded-2xl border-2 border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none focus:border-primary"
        />
        <button
          type="button"
          onClick={handleSaveNotes}
          disabled={savingNotes || notes === (topic.notes ?? '')}
          title={notes === (topic.notes ?? '') ? t('Nada novo para salvar.') : undefined}
          className="mt-2 min-h-11 rounded-2xl bg-primary-dark px-5 py-2 text-sm font-black text-white hover:bg-primary-dark disabled:opacity-40"
        >
          {savingNotes ? t('Salvando') : t("Salvar Notas")}
        </button>
      </div>

      {/* Flashcards */}
      <div className="rounded-3xl border-2 border-slate-100 bg-white p-5">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <h2 className="font-black text-slate-800">{tf('Flashcards ({count})', { count: flashcardCountLabel })}</h2>
          <div className="flex flex-wrap gap-2">
            {!showAdditionalFlashcardForm && (
              <button
                type="button"
                onClick={() => {
                  setShowAdditionalFlashcardForm(true);
                  setShowAddFc(false);
                  setShowImportFc(false);
                  setAdditionalFlashcardError('');
                  setAdditionalFlashcardSuccess('');
                }}
                disabled={loadedFlashcardTopicId !== topic.id || generating || generatingAdditionalFlashcards || addingFc || importingFc || loadingFc}
                className="min-h-11 flex items-center gap-1.5 rounded-2xl border-2 border-violet-200 bg-violet-50 px-3 py-1.5 text-sm font-bold text-violet-700 hover:bg-violet-100"
              >
                <Sparkles size={14} />
                {t("Criar mais questões com IA")}
              </button>
            )}
            <button
              type="button"
              onClick={handleCopyFlashcards}
              disabled={loadingFc || loadedFlashcardTopicId !== topic.id || flashcards.length === 0}
              className="min-h-11 flex items-center gap-1.5 rounded-2xl border-2 border-slate-200 px-3 py-1.5 text-sm font-bold text-slate-600 hover:border-primary disabled:opacity-40"
            >
              <Copy size={14} />
              {t("Copiar JSON")}
            </button>
            <button
              type="button"
              onClick={() => {
                setShowImportFc((value) => !value);
                setShowAddFc(false);
                setShowAdditionalFlashcardForm(false);
                setAdditionalFlashcardError('');
                setImportFcError('');
              }}
              disabled={loadingFc || loadedFlashcardTopicId !== topic.id || generating || generatingAdditionalFlashcards}
              className="min-h-11 flex items-center gap-1.5 rounded-2xl border-2 border-slate-200 px-3 py-1.5 text-sm font-bold text-slate-600 hover:border-primary"
            >
              {showImportFc ? <X size={14} /> : <Upload size={14} />}
              {showImportFc ? t("Cancelar") : 'Importar'}
            </button>
            <button
              type="button"
              onClick={() => {
                setShowAddFc((v) => !v);
                setShowImportFc(false);
                setShowAdditionalFlashcardForm(false);
                setAdditionalFlashcardError('');
              }}
              disabled={loadingFc || loadedFlashcardTopicId !== topic.id || generating || generatingAdditionalFlashcards}
              className="min-h-11 flex items-center gap-1.5 rounded-2xl border-2 border-slate-200 px-3 py-1.5 text-sm font-bold text-slate-600 hover:border-primary"
            >
              {showAddFc ? <X size={14} /> : <Plus size={14} />}
              {showAddFc ? t("Cancelar") : t("Adicionar")}
            </button>
          </div>
        </div>
        {additionalFlashcardSuccess && (
          <p role="status" aria-live="polite" className="mb-3 rounded-2xl bg-emerald-50 px-4 py-2 text-sm font-bold text-emerald-700">{additionalFlashcardSuccess}</p>
        )}
        {showAdditionalFlashcardForm && (
          <form aria-busy={generatingAdditionalFlashcards} onSubmit={handleGenerateAdditionalFlashcards} className="mb-4 space-y-3 rounded-2xl border-2 border-violet-100 bg-violet-50 p-4">
            <label className="block">
              <span className="text-sm font-black text-violet-800">{t("Contexto para as novas questões (opcional)")}</span>
              <textarea
                value={additionalFlashcardContext}
                onChange={(event) => setAdditionalFlashcardContext(event.target.value)}
                placeholder={general
                  ? t("Ex.: foque em aplicação prática, pegadinhas de prova ou comparações...")
                  : t("Ex.: foque em debugging, entrevistas técnicas ou armadilhas comuns...")}
                maxLength={1000}
                rows={3}
                disabled={loadingFc || loadedFlashcardTopicId !== topic.id || generating || generatingAdditionalFlashcards}
                className="mt-2 w-full resize-none rounded-2xl border-2 border-violet-200 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-violet-500 disabled:opacity-60"
              />
            </label>
            <p className="text-sm font-bold text-violet-700">{t("Serão criadas 5 questões")}</p>
            {additionalFlashcardError && (
              <p role="alert" className="rounded-xl bg-rose-50 px-3 py-2 text-sm font-bold text-rose-700">{additionalFlashcardError}</p>
            )}
            <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                onClick={() => {
                  setShowAdditionalFlashcardForm(false);
                  setAdditionalFlashcardContext('');
                  setAdditionalFlashcardError('');
                }}
                disabled={generating || generatingAdditionalFlashcards}
                className="rounded-2xl border-2 border-violet-200 bg-white px-4 py-2 text-sm font-black text-violet-700 hover:bg-violet-100 disabled:opacity-50"
              >
                {t("Cancelar")}
              </button>
              <button
                type="submit"
                disabled={loadingFc || loadedFlashcardTopicId !== topic.id || generating || generatingAdditionalFlashcards}
                className="min-h-11 flex items-center justify-center gap-2 rounded-2xl bg-violet-600 px-4 py-2 text-sm font-black text-white hover:bg-violet-700 disabled:opacity-50"
              >
                {generatingAdditionalFlashcards ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />}
                {generatingAdditionalFlashcards ? t("Criando questões") : t("Criar 5 questões")}
              </button>
            </div>
          </form>
        )}
        {copyMessage && (
          <p className="mb-3 rounded-2xl bg-emerald-50 px-4 py-2 text-sm font-bold text-emerald-700">{copyMessage}</p>
        )}
        {showImportFc && (
          <form onSubmit={handleImportFlashcards} className="mb-4 space-y-3 rounded-2xl bg-slate-50 p-4">
            <textarea
              value={importFcText}
              onChange={(e) => setImportFcText(e.target.value)}
              placeholder={'[\n  {"front":"O que é closure?","back":"Função que lembra o escopo onde foi criada.","code_example":"function outer() { return function inner() {} }"}\n]\n\nou:\nPergunta | Resposta\nOutra pergunta => Outra resposta'}
              rows={8}
              className="w-full resize-y rounded-xl border-2 border-slate-200 bg-white px-3 py-2 font-mono text-xs text-slate-700 outline-none focus:border-primary"
            />
            {importFcError && <p className="rounded-xl bg-rose-50 px-3 py-2 text-sm font-bold text-rose-700">{importFcError}</p>}
            <button
              type="submit"
              disabled={loadingFc || loadedFlashcardTopicId !== topic.id || importingFc || generating || generatingAdditionalFlashcards || !importFcText.trim()}
              className="min-h-11 flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 py-2 font-black text-white hover:bg-violet-700 disabled:opacity-50"
            >
              {importingFc ? <Loader2 size={16} className="animate-spin" /> : <Upload size={16} />}
              {t("Importar flashcards")}
            </button>
          </form>
        )}
        {showAddFc && (
          <form onSubmit={handleAddFlashcard} className="mb-4 space-y-3 rounded-2xl bg-slate-50 p-4">
            <input
              aria-label={t("Frente (conceito / pergunta)")} value={addFcFront} onChange={(e) => setAddFcFront(e.target.value)} placeholder={t("Frente (conceito / pergunta)")} maxLength={500} required className="w-full rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-semibold text-slate-700 outline-none focus:border-primary" />
            <textarea value={addFcBack} onChange={(e) => setAddFcBack(e.target.value)} placeholder={t("Verso (resposta / explicação)")} maxLength={2000} required rows={3} className="w-full resize-none rounded-xl border-2 border-slate-200 px-3 py-2 text-sm text-slate-700 outline-none focus:border-primary" />
            <textarea value={addFcCode} onChange={(e) => setAddFcCode(e.target.value)} placeholder={general ? t("Exemplo (opcional)") : t("Exemplo de código (opcional)")} maxLength={3000} rows={2} className="w-full resize-none rounded-xl border-2 border-slate-900 bg-slate-900 px-3 py-2 font-mono text-xs text-slate-100 outline-none focus:border-violet-400" />
            <button type="submit" disabled={loadingFc || loadedFlashcardTopicId !== topic.id || addingFc || generating || generatingAdditionalFlashcards || !addFcFront.trim() || !addFcBack.trim()} className="min-h-11 flex w-full items-center justify-center gap-2 rounded-xl bg-primary-dark py-2 font-black text-white hover:bg-primary-dark disabled:opacity-50">
              {addingFc ? <Loader2 size={16} className="animate-spin" /> : <Plus size={16} />} {t("Adicionar Flashcard")}
            </button>
          </form>
        )}
        {loadingFc ? (
          <div className="flex justify-center py-4"><Loader2 className="animate-spin text-primary" size={24} /></div>
        ) : flashcardsLoadError || loadedFlashcardTopicId !== topic.id ? (
          <div role="alert" className="rounded-2xl border-2 border-rose-100 bg-rose-50 p-4 text-center">
            <p>{flashcardsLoadError || t("Não foi possível confirmar os flashcards deste tópico.")}</p>
            <button
              type="button"
              onClick={() => void loadTopicFlashcards(topic.id)}
              disabled={loadingFc || generating || generatingAdditionalFlashcards}
              className="mt-3 rounded-xl bg-rose-600 px-4 py-2 text-sm font-black text-white hover:bg-rose-700 disabled:opacity-50"
            >
              {t("Tentar recarregar")}
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {flashcards.map((fc) => (
              <TopicFlashcard
                key={fc.id}
                card={fc}
                language={subjectName}
                onDelete={() => void handleDeleteFlashcard(fc.id)}
                disabled={generating || generatingAdditionalFlashcards}
              />
            ))}
            {loadedFlashcardTopicId === topic.id && !flashcardsLoadError && flashcards.length === 0 && (
              <p className="py-4 text-center text-sm text-slate-400">{t("Nenhum flashcard. Gere com IA ou adicione manualmente.")}</p>
            )}
          </div>
        )}
      </div>

      {showReadingStudy && topic.ai_content && (
        <ReadingStudyModal
          topicId={topic.id}
          subjectName={subjectName}
          topicTitle={topic.title}
          steps={readingStudySteps}
          currentIndex={readingStepIndex}
          quizState={quizState}
          favorites={readingProgress.favorites}
          maxStep={readingProgress.max_step ?? 0}
          onStepChange={handleReadingStepChange}
          onToggleFavorite={toggleReadingFavorite}
          onQuizAnswer={handleQuizAnswer}
          onQuizRetry={handleQuizRetry}
          onClose={handleCloseReadingStudy}
          onFinish={() => void handleFinishReadingStudy()}
          completing={completingReading}
          completionError={readingCompletionError}
        />
      )}
      {questionPracticeOpen && loadedQuestionTopicId === topic.id && questions.length > 0 && (
        <PracticeQuestionsModal
          subjectName={subjectName}
          topicTitle={topic.title}
          questions={practiceQuestions}
          resumeFromHistory={resumePractice}
          onAnswer={handleQuestionAttempt}
          onClose={() => setQuestionPracticeOpen(false)}
        />
      )}
      {summaryOpen && summary && (
        <SummarySheetModal
          subjectName={subjectName}
          heading={t("Resumo do tópico")}
          scopeLabel={topic.title}
          content={summary.content}
          updatedAt={summary.updated_at}
          regenerating={loadingSummary}
          error={summaryError}
          enableReadingMode
          onSave={handleSaveTopicSummary}
          onRegenerate={() => void openTopicSummary(true)}
          // Keep the sheet in memory so reopening is instant and free.
          onClose={() => setSummaryOpen(false)}
        />
      )}
    </div>
  );
}


function ReadingStudyModal({
  topicId,
  subjectName,
  topicTitle,
  steps,
  currentIndex,
  quizState,
  favorites,
  maxStep,
  onStepChange,
  onToggleFavorite,
  onQuizAnswer,
  onQuizRetry,
  onClose,
  onFinish,
  completing = false,
  completionError = '',
}: {
  topicId: number;
  subjectName: string;
  topicTitle: string;
  steps: ReadingStudyStep[];
  currentIndex: number;
  quizState: QuizState;
  favorites: number[];
  maxStep: number;
  onStepChange: (index: number) => void;
  onToggleFavorite: (index: number) => void;
  onQuizAnswer: (qIdx: number, option: string, question: AIQuizQuestion) => void;
  onQuizRetry: (qIdx: number) => void;
  onClose: () => void;
  onFinish: () => void;
  completing?: boolean;
  completionError?: string;
}) {
  const curriculum = useCurriculumApi();
  const [speaking, setSpeaking] = useState(false);
  const [speechError, setSpeechError] = useState('');
  const [showDeepening, setShowDeepening] = useState(false);
  const [deepeningQuestion, setDeepeningQuestion] = useState('');
  const [deepeningAnswer, setDeepeningAnswer] = useState('');
  const [deepeningError, setDeepeningError] = useState('');
  const [deepeningLoading, setDeepeningLoading] = useState(false);
  const [deepeningCopied, setDeepeningCopied] = useState(false);
  const [stepCopy, setStepCopy] = useState<'idle' | 'copied' | 'failed'>('idle');
  const readingFont = useReadingFontSize();
  const readingGoal = useReadingGoal();
  const total = steps.length;
  const sectionCount = steps.filter((item) => item.type === 'section').length;
  const safeIndex = Math.min(Math.max(currentIndex, 0), Math.max(total - 1, 0));
  const step = steps[safeIndex];
  const progress = total > 0 ? ((safeIndex + 1) / total) * 100 : 0;
  const isFirst = safeIndex === 0;
  const isLast = safeIndex + 1 >= total;
  // The reading guide: ↓ underlines the next sentence, ↑ the previous one, so
  // the reader keeps their place and their eyes on one line at a time.
  const [guideSentence, setGuideSentence] = useState(-1);
  const guideRef = useRef<HTMLSpanElement | null>(null);
  const sectionBody = step?.type === 'section' ? step.section.body : '';
  const bodySegments = useMemo(() => splitReadingSentences(sectionBody), [sectionBody]);
  const sentenceCount = bodySegments.reduce((count, segment) => (segment.sentence === null ? count : count + 1), 0);
  const guideActive = step?.type === 'section' && !showDeepening && sentenceCount > 0;
  // Guided reading moves the same marked sentence by itself, at reading speed.
  const guided = useGuidedReading(bodySegments, setGuideSentence);
  const { active: guidedActive, seek: seekGuided, stop: stopGuided } = guided;

  useEffect(() => {
    if (!guideActive) return;
    function handleKey(event: KeyboardEvent) {
      if (!isReadingGuideKey(event)) return;
      // Past either end the arrows go back to scrolling the page, so the code
      // example below the text can still be reached.
      const moveTo = guidedActive ? seekGuided : setGuideSentence;
      if (event.key === 'ArrowDown' && guideSentence < sentenceCount - 1) {
        event.preventDefault();
        moveTo(guideSentence + 1);
      } else if (event.key === 'ArrowUp' && guideSentence > 0) {
        event.preventDefault();
        moveTo(guideSentence - 1);
      }
    }
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [guideActive, guideSentence, guidedActive, seekGuided, sentenceCount]);

  useEffect(() => {
    // The guided arrow scrolls the page itself, one text line at a time.
    if (guidedActive || guideSentence < 0 || !guideRef.current) return;
    const reduceMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    guideRef.current.scrollIntoView({ block: 'center', behavior: reduceMotion ? 'auto' : 'smooth' });
  }, [guideSentence, guidedActive, showDeepening]);

  useEffect(() => {
    setGuideSentence(-1);
    stopGuided();
    stopBrowserSpeech();
    setSpeaking(false);
    setSpeechError('');
    setShowDeepening(false);
    setDeepeningQuestion('');
    setDeepeningAnswer('');
    setDeepeningError('');
    setDeepeningCopied(false);
    setStepCopy('idle');
  }, [safeIndex, stopGuided]);

  useEffect(() => {
    if (stepCopy === 'idle') return;
    const timer = window.setTimeout(() => setStepCopy('idle'), 2500);
    return () => window.clearTimeout(timer);
  }, [stepCopy]);

  useEffect(() => {
    if (!deepeningCopied) return;
    const timer = window.setTimeout(() => setDeepeningCopied(false), 2500);
    return () => window.clearTimeout(timer);
  }, [deepeningCopied]);

  useEffect(() => {
    return () => {
      stopBrowserSpeech();
    };
  }, []);

  // → next part, ← previous part. The last part is only finished with the
  // "Concluir" button, so a stray key press never closes the lesson.
  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      const direction = readingStepKey(event);
      if (!direction) return;
      if (direction === 'next' && !isLast) {
        event.preventDefault();
        onStepChange(safeIndex + 1);
      } else if (direction === 'previous' && !isFirst) {
        event.preventDefault();
        onStepChange(safeIndex - 1);
      }
    }
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [isFirst, isLast, onStepChange, safeIndex]);

  if (!step) return null;

  async function handleSpeakCurrentStep() {
    if (!step) return;
    if (speaking) {
      stopBrowserSpeech();
      setSpeaking(false);
      return;
    }
    setSpeechError('');
    setSpeaking(true);
    const spoken = await speakWithBrowserVoice(buildSpeakableReadingText(step), 0.95, 'pt-BR');
    setSpeaking(false);
    if (!spoken) setSpeechError(t("Não consegui tocar o áudio neste navegador."));
  }

  async function handleDeepenCurrentStep(e: React.FormEvent) {
    e.preventDefault();
    if (!step || deepeningLoading) return;
    setDeepeningLoading(true);
    setDeepeningError('');
    setDeepeningAnswer('');
    setDeepeningCopied(false);
    try {
      const response = await curriculum.deepenCodingReadingStep(topicId, buildDeepeningPayload(step, deepeningQuestion));
      setDeepeningAnswer(response.content);
    } catch (err) {
      setDeepeningError(err instanceof Error ? err.message : t("Não foi possível aprofundar este assunto."));
    } finally {
      setDeepeningLoading(false);
    }
  }

  async function handleCopyDeepening() {
    if (!deepeningAnswer.trim()) return;
    await navigator.clipboard.writeText(deepeningAnswer);
    setDeepeningCopied(true);
  }

  async function handleCopyCurrentStep() {
    if (!step) return;
    try {
      await navigator.clipboard.writeText(buildCopyableReadingText(step, subjectName));
      setStepCopy('copied');
    } catch {
      setStepCopy('failed');
    }
  }

  const isFavorite = favorites.includes(safeIndex);

  function goPrevious() {
    if (!isFirst) onStepChange(safeIndex - 1);
  }

  function goNext() {
    if (isLast) onFinish();
    else onStepChange(safeIndex + 1);
  }

  // Portalled to <body>: inside the page a transformed or scrolled
  // ancestor shifted the "fixed" sheet and let the header peek through.
  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="reading-study-title"
      className="fixed inset-0 z-[60] flex min-h-[100dvh] items-stretch justify-center bg-slate-950/80"
    >
      {/* Reading takes the whole screen: no margin, no rounded card. */}
      <div className="relative flex h-[100dvh] min-h-0 w-full flex-col dialog-sheet text-slate-900">
        {/* Phones stack title, controls and progress; on a computer the title,
            the step count and the controls share one row so the lesson keeps
            the height. */}
        <header className="shrink-0 border-b border-slate-200 px-3 pb-2 pt-[calc(0.5rem_+_env(safe-area-inset-top))] sm:px-7 sm:pb-4 sm:pt-4 lg:pb-3 lg:pt-3">
          <div className="flex flex-wrap items-start justify-between gap-x-3 lg:flex-nowrap lg:items-center lg:gap-x-4">
            <div className="min-w-0 flex-1">
              <p className="text-[0.65rem] font-black uppercase tracking-widest text-primary sm:text-xs">
                {subjectName}
                <span className="hidden font-bold normal-case tracking-normal text-slate-500 lg:inline">
                  {' · '}<ReadingStepCount position={safeIndex + 1} sections={sectionCount} questions={total - sectionCount} />
                </span>
                <ReadingGoalBadge goal={readingGoal} className="ml-2 hidden lg:inline-flex" />
              </p>
              <h2
                id="reading-study-title"
                title={topicTitle}
                className="mt-0.5 text-base font-black leading-tight text-slate-900 sm:mt-1 sm:text-2xl lg:mt-0.5 lg:truncate lg:text-xl"
              >
                {topicTitle}
              </h2>
            </div>

            {/* On its own row, so both counts and the goal fit beside each other. */}
            <p className="order-last mt-0.5 flex basis-full flex-wrap items-center gap-x-2 gap-y-1 text-xs font-bold text-slate-500 sm:mt-1 sm:text-sm lg:hidden">
              <ReadingStepCount position={safeIndex + 1} sections={sectionCount} questions={total - sectionCount} />
              <ReadingGoalBadge goal={readingGoal} />
            </p>

            {/* Below lg the controls wrap to their own row under the title, so a
                long title is not squeezed; close stays anchored top-right. */}
            <div className="mt-2 flex flex-nowrap items-center gap-1 order-last basis-full sm:mt-3 sm:flex-wrap sm:gap-2 lg:order-none lg:mt-0 lg:basis-auto lg:shrink-0 lg:flex-nowrap">
              <ReadingFontControls {...readingFont} />
              <button
                type="button"
                onClick={() => void handleSpeakCurrentStep()}
                title={t("Ouvir o texto desta etapa")}
                className="inline-flex min-h-11 shrink-0 items-center gap-1 rounded-xl border border-slate-200 px-2 py-1 text-[0.68rem] font-black text-slate-600 transition hover:border-primary hover:bg-sky-50 hover:text-primary sm:min-h-11 sm:gap-2 sm:rounded-2xl sm:px-3 sm:py-2 sm:text-xs lg:min-h-10"
              >
                <Volume2 size={15} />
                <span className="whitespace-nowrap">{speaking ? t("Parar áudio") : t("Ouvir texto")}</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  stopGuided();
                  setShowDeepening(true);
                  setDeepeningError('');
                }}
                title={t("Aprofundar este assunto com IA")}
                className="inline-flex min-h-11 min-w-0 items-center gap-1 rounded-xl border border-violet-200 px-2 py-1 text-[0.68rem] font-black text-violet-700 transition hover:border-violet-400 hover:bg-violet-50 sm:min-h-11 sm:gap-2 sm:rounded-2xl sm:px-3 sm:py-2 sm:text-xs lg:min-h-10"
              >
                <Sparkles size={15} />
                <span className="whitespace-nowrap">{t("Aprofundar com IA")}</span>
              </button>
            </div>

            <PomodoroCorner embedded />

            {/* Star and copy sit beside close so the mobile controls row keeps
                its labelled buttons on one line. */}
            <div className="flex shrink-0 items-center gap-1 sm:gap-2">
              <button
                type="button"
                onClick={() => onToggleFavorite(safeIndex)}
                aria-pressed={isFavorite}
                aria-label={isFavorite ? t("Remover dos favoritos") : t("Favoritar esta etapa")}
                title={isFavorite ? t("Remover dos favoritos") : t("Favoritar esta etapa")}
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition sm:h-11 sm:w-11 sm:rounded-2xl lg:h-10 lg:w-10 ${
                  isFavorite
                    ? 'border-amber-300 bg-amber-50 text-amber-500 hover:bg-amber-100'
                    : 'border-slate-200 text-slate-500 hover:bg-slate-100 hover:text-amber-500'
                }`}
              >
                <Star size={17} fill={isFavorite ? 'currentColor' : 'none'} />
              </button>
              <button
                type="button"
                onClick={() => void handleCopyCurrentStep()}
                aria-label={stepCopy === 'copied' ? t("Texto copiado") : t("Copiar texto desta etapa")}
                title={stepCopy === 'copied' ? t("Texto copiado") : t("Copiar texto desta etapa")}
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition sm:h-11 sm:w-11 sm:rounded-2xl lg:h-10 lg:w-10 ${
                  stepCopy === 'copied'
                    ? 'border-emerald-300 bg-emerald-50 text-emerald-600'
                    : 'border-slate-200 text-slate-500 hover:bg-slate-100 hover:text-primary'
                }`}
              >
                {stepCopy === 'copied' ? <Check size={17} /> : <Copy size={17} />}
              </button>
              <button
                type="button"
                onClick={onClose}
                aria-label={t("Fechar estudo")}
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-slate-200 text-slate-500 hover:bg-slate-100 sm:h-11 sm:w-11 sm:rounded-2xl lg:h-10 lg:w-10"
              >
                <X size={18} />
              </button>
            </div>
          </div>
          {stepCopy === 'failed' && (
            <p role="alert" className="mt-3 rounded-2xl bg-rose-50 px-4 py-2 text-xs font-bold text-rose-700 lg:mt-2">
              {t("Não consegui copiar automaticamente; selecione o texto e copie.")}
            </p>
          )}
          {speechError && (
            <p className="mt-3 rounded-2xl bg-rose-50 px-4 py-2 text-xs font-bold text-rose-700 lg:mt-2">{speechError}</p>
          )}
          <div className="mt-2 h-1 w-full rounded-full bg-slate-100 sm:mt-4 sm:h-2 lg:mt-3 lg:h-1.5">
            <div className="h-1 rounded-full bg-primary-dark transition-all sm:h-2 lg:h-1.5" style={{ width: `${progress}%` }} />
          </div>
        </header>

        {/* Every size below is in `em`, so the reader's choice scales the whole
            pane proportionally instead of only the body copy. A new scroll
            container starts each step at the top while the modal stays mounted. */}
        {completionError ? <p role="alert" className="shrink-0 px-5 py-2 text-sm font-bold text-rose-600">{completionError}</p> : null}
        <main className="min-h-0 flex-1 overflow-y-auto px-5 py-6 sm:px-8 lg:px-12 lg:py-10" key={`${topicId}:${safeIndex}`} style={{ fontSize: readingFont.fontSize }}>
          {showDeepening ? (
            <section className="mx-auto w-full max-w-[76ch]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
                <div>
                  <p className="text-[0.72em] font-black uppercase tracking-widest text-violet-600">{t("Aprofundamento com IA")}</p>
                  <h3 className="mt-1 text-[1.45em] font-black leading-tight text-slate-950">{t("Explore esta parte da aula")}</h3>
                </div>
                <button
                  type="button"
                  onClick={() => setShowDeepening(false)}
                  className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-slate-200 px-4 py-2 text-[0.8em] font-black text-slate-700 hover:bg-slate-100"
                >
                  <ChevronLeft size={16} />
                  {t("Voltar à aula")}
                </button>
              </div>

              <form onSubmit={handleDeepenCurrentStep} className="mt-5 rounded-2xl border border-violet-200 bg-violet-50 p-4">
                <label className="block">
                  <span className="text-[0.82em] font-black text-violet-900">{t("Qual dúvida você tem sobre este assunto?")}</span>
                  <textarea
                    value={deepeningQuestion}
                    onChange={(event) => setDeepeningQuestion(event.target.value)}
                    placeholder={t("Padrão: ensinar os conceitos importantes de forma resumida e objetiva, com exemplos de cada conceito, pronto para copiar no Notion.")}
                    maxLength={1000}
                    rows={3}
                    className="mt-2 w-full resize-y rounded-2xl border-2 border-violet-100 bg-white px-4 py-3 text-[0.9em] leading-relaxed text-slate-800 outline-none focus:border-violet-400"
                  />
                </label>
                {deepeningError && (
                  <p role="alert" className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-[0.8em] font-bold text-rose-700">
                    {deepeningError}
                  </p>
                )}
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="submit"
                    disabled={deepeningLoading}
                    className="inline-flex min-h-11 items-center justify-center gap-2 rounded-2xl bg-violet-600 px-4 py-2 text-[0.8em] font-black text-white hover:bg-violet-700 disabled:opacity-50"
                  >
                    {deepeningLoading ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
                    {deepeningLoading ? t('Aprofundando') : deepeningAnswer ? t("Gerar novamente") : t("Gerar aprofundamento")}
                  </button>
                  {deepeningAnswer && (
                    <button
                      type="button"
                      onClick={() => void handleCopyDeepening()}
                      className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-violet-200 bg-white px-4 py-2 text-[0.8em] font-black text-violet-700 hover:bg-violet-100"
                    >
                      <Copy size={16} />
                      {deepeningCopied ? 'Copiado!' : t("Copiar para Notion")}
                    </button>
                  )}
                </div>
              </form>

              {deepeningLoading && !deepeningAnswer ? (
                <div role="status" className="mt-8 flex items-center justify-center gap-3 rounded-3xl border border-slate-200 bg-slate-50 px-5 py-12 text-[0.95em] font-bold text-slate-600">
                  <Loader2 size={22} className="animate-spin text-violet-600" />
                  {t("Preparando um aprofundamento claro e objetivo...")}
                </div>
              ) : deepeningAnswer ? (
                <div className="mt-8 pb-4">
                  <DeepeningMarkdown content={deepeningAnswer} fallbackLanguage={subjectName} />
                </div>
              ) : (
                <p className="mt-6 rounded-2xl bg-slate-50 px-5 py-4 text-[0.9em] font-medium leading-relaxed text-slate-600">
                  {t("Você pode escrever uma dúvida específica ou deixar o campo vazio para receber os conceitos mais importantes desta etapa, com exemplos.")}
                </p>
              )}
            </section>
          ) : step.type === 'section' ? (
            <article className="mx-auto w-full max-w-[72ch]">
              <div className="flex min-h-11 items-center justify-between gap-3">
                <p className="text-[0.72em] font-black uppercase tracking-widest text-slate-400">
                  {t("Parte")} {step.sectionIndex + 1}
                </p>
                <GuidedReadingStart guided={guided} sentence={guideSentence} />
              </div>
              <h3 className="mt-2 text-[1.55em] font-black leading-tight text-slate-900">
                {step.section.title}
              </h3>
              <div ref={guided.wrapperRef} className="relative mt-5">
                <p
                  ref={guided.textRef}
                  data-testid="reading-body"
                  className={`whitespace-pre-wrap text-[1em] font-medium text-slate-700 ${guidedActive ? 'leading-[2.3]' : 'leading-[1.8]'}`}
                >
                  {bodySegments.map((segment, index) => {
                    if (segment.sentence === null || segment.sentence !== guideSentence) {
                      return <span key={index} className={guidedActive ? 'opacity-40' : undefined}>{segment.text}</span>;
                    }
                    return (
                      <span
                        key={index}
                        ref={guideRef}
                        aria-current="true"
                        className={guidedActive
                          ? 'text-slate-900'
                          : 'text-slate-900 underline decoration-primary decoration-[0.14em] underline-offset-[0.35em] [box-decoration-break:clone]'}
                      >
                        {segment.text}
                      </span>
                    );
                  })}
                </p>
                <GuidedReadingArrow guided={guided} />
              </div>
              <p className="mt-4 hidden text-[0.72em] font-bold text-slate-400 lg:block">
                {t("Dica: use as setas ↓ e ↑ do teclado para sublinhar a frase que você está lendo, e → e ← para mudar de parte.")}
              </p>
              {step.section.code_example && (
                <div className="mt-6 overflow-hidden rounded-2xl">
                  <SyntaxCodeBlock code={step.section.code_example} language={subjectName} textSize="text-[0.72em]" />
                </div>
              )}
            </article>
          ) : (
            <ReadingQuizStep
              question={step.question}
              quizIndex={step.quizIndex}
              state={quizState[step.quizIndex]}
              onQuizAnswer={onQuizAnswer}
              onQuizRetry={onQuizRetry}
            />
          )}
        </main>

        <GuidedReadingBar guided={guided} />

        <footer className="shrink-0 border-t border-slate-200 dialog-sheet px-3 pt-2 pb-[calc(0.5rem_+_env(safe-area-inset-bottom))] sm:px-7 sm:pt-4 sm:pb-4">
          <div className="flex items-center gap-2 sm:justify-between sm:gap-3">
            <button
              type="button"
              onClick={goPrevious}
              disabled={isFirst}
              aria-label={t("Etapa anterior do estudo")}
              className="flex flex-1 items-center justify-center gap-1 rounded-xl border-2 border-slate-200 px-3 py-2 text-xs font-black text-slate-600 sm:flex-none hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40 sm:gap-2 sm:rounded-2xl sm:px-4 sm:py-3 sm:text-sm"
            >
              <ChevronLeft className="h-4 w-4 sm:h-[17px] sm:w-[17px]" />
              {t("Anterior")}
            </button>
            {/* The focus light bulb (FocusTracker) docks here during a pomodoro,
                between the buttons, so it never covers the text. */}
            <div id="focus-bulb-slot" className="relative shrink-0 empty:hidden" />
            <button
              type="button"
              onClick={goNext}
              aria-label={t("Próxima etapa do estudo")}
              disabled={completing}
              className="flex flex-1 items-center justify-center gap-1 rounded-xl bg-primary-dark sm:flex-none px-3 py-2 text-xs font-black text-white hover:bg-primary-dark sm:gap-2 sm:rounded-2xl sm:px-4 sm:py-3 sm:text-sm"
            >
              {completing ? t('Salvando') : isLast ? 'Concluir' : 'Próximo'}
              {!isLast && <ChevronRight className="h-4 w-4 sm:h-[17px] sm:w-[17px]" />}
            </button>
          </div>
        </footer>
      </div>
    </div>,
    document.body,
  );
}

function QuizRetryButton({ onClick }: { onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className="mt-3 inline-flex min-h-11 items-center gap-2 rounded-2xl border-2 border-slate-300 bg-white px-4 text-sm font-black text-slate-700 hover:bg-slate-50 active:scale-[0.98]">
      <RotateCcw size={16} aria-hidden /> {t('Tentar de novo')}
    </button>
  );
}

/** Closed until asked: the answer below the quiz would give the quiz away. */
function TopicFlashcard({ card, language, onDelete, disabled }: { card: ProgrammingFlashcard; language: string; onDelete: () => void; disabled: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-2xl border-2 border-slate-100 p-4">
      <div className="flex items-start justify-between gap-3">
        <p className="min-w-0 flex-1 break-words text-sm font-black text-slate-800">{card.front}</p>
        <button type="button" onClick={onDelete} disabled={disabled} aria-label={t('Excluir flashcard')} className="-mr-2 -mt-2 flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-slate-600 hover:bg-rose-50 hover:text-rose-700 disabled:opacity-50">
          <Trash2 size={16} aria-hidden />
        </button>
      </div>
      {open && (
        <div className="mt-1">
          <p className="whitespace-pre-line break-words text-sm leading-relaxed text-slate-600">{card.back}</p>
          {card.code_example && <SyntaxCodeBlock code={card.code_example} language={language} className="mt-2" rounded="rounded-xl" padding="p-3" />}
        </div>
      )}
      <button type="button" aria-expanded={open} onClick={() => setOpen((value) => !value)} className="mt-1 min-h-11 text-sm font-bold text-primary-dark underline">
        {open ? t('Esconder resposta') : t('Ver resposta')}
      </button>
    </div>
  );
}

function ReadingQuizStep({
  question,
  quizIndex,
  state,
  onQuizAnswer,
  onQuizRetry,
}: {
  question: AIQuizQuestion;
  quizIndex: number;
  state?: { answered: boolean; selected: string; correct: boolean };
  onQuizAnswer: (qIdx: number, option: string, question: AIQuizQuestion) => void;
  onQuizRetry: (qIdx: number) => void;
}) {
  return (
    <section className="mx-auto w-full max-w-[72ch]">
      <p className="text-[0.72em] font-black uppercase tracking-widest text-amber-500">{t("Questão")} {quizIndex + 1}</p>
      <h3 className={`mt-3 whitespace-pre-line text-slate-900 ${question.question.length > LONG_QUESTION_CHARS ? 'text-[1.1em] font-semibold leading-relaxed' : 'text-[1.55em] font-black leading-tight'}`}>{question.question}</h3>
      <div className="mt-6 space-y-3">
        {(() => {
          // Shuffle options consistently per question to avoid correct answer always being first
          const seed = (question.id || quizIndex) + (question.question.charCodeAt(0) || 0) * 73;
          const shuffledOptions = [...question.options].sort((a, b) => {
            const hash_a = (seed * 73856093 ^ a.charCodeAt(0) * 19349663) % 1000;
            const hash_b = (seed * 73856093 ^ b.charCodeAt(0) * 19349663) % 1000;
            return hash_a - hash_b;
          });
          return shuffledOptions.map((option) => {
            const answered = Boolean(state?.answered);
            const selected = state?.selected === option;
            const correct = question.correct_option === option;
            let className = 'w-full min-h-11 rounded-2xl border-2 px-4 py-3 text-left text-[0.95em] font-black transition ';
            if (!answered) className += 'border-slate-200 bg-white text-slate-700 hover:border-primary hover:bg-sky-50';
            else if (correct) className += 'border-emerald-400 bg-emerald-50 text-emerald-800';
            else if (selected) className += 'border-rose-300 bg-rose-50 text-rose-700';
            else className += 'border-slate-100 bg-slate-50 text-slate-400';

            return (
              <button
                key={option}
                type="button"
                disabled={answered}
                onClick={() => onQuizAnswer(quizIndex, option, question)}
                className={className}
              >
                {option}
              </button>
            );
          });
        })()}
      </div>
      {state?.answered && (
        <div className={`mt-6 whitespace-pre-line rounded-2xl px-4 py-3 text-[0.9em] font-bold leading-relaxed ${state.correct ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>
          {state.correct ? 'Correto.' : t("Ainda não.")}{' '}
          {question.explanation}
        </div>
      )}
      {state?.answered && !state.correct && <QuizRetryButton onClick={() => onQuizRetry(quizIndex)} />}
    </section>
  );
}
