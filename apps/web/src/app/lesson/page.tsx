'use client';

import Link from 'next/link';
import { Suspense, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { ArrowLeft, BookA, Brain, CheckCircle2, ChevronRight, History, Loader2, Minus, PartyPopper, Plus, Sparkles, Volume2 } from 'lucide-react';

import { StatusCard } from '@/components/status-card';
import { CelebrationOverlay } from '@/components/celebration';
import { ApiError, api, type LevelAnalysis, type Lesson, type LessonItem, type PhraseBreakdown } from '@/lib/api';
import { playAudioWithFallback } from '@/lib/browser-speech';
import { isUncertainLessonQuestionGenerationError, mergeLessonQuestionsById, validateConfirmedLessonQuestionBatch } from '@/lib/lesson-question-state';
import { useRequireAuth } from '@/hooks/use-require-auth';
import { rememberStudyLocation } from '@/lib/study-resume';
import { lessonTitle } from '@/lib/study-language';
import { t } from '@/lib/i18n';

export default function LessonPage() {
  return (
    <Suspense
      fallback={
        <StatusCard
          tone="loading"
          title={t("Abrindo a lição de hoje")}
          message={t("Estamos preparando as frases, os sons e a miniatividade para você.")}
          secondaryHref="/"
          secondaryLabel={t("Voltar ao início")}
        />
      }
    >
      <LessonPageContent />
    </Suspense>
  );
}

const LEVEL_CACHE_KEY = 'child_level_cache';

/**
 * A value cached before the level controls shipped is missing the newer fields,
 * which would render "undefined questões" and mis-disable the +/- buttons.
 * Fill the gaps so an old cache degrades gracefully until the API responds.
 */
function withLevelDefaults(level: LevelAnalysis): LevelAnalysis {
  return {
    ...level,
    questions_answered: level.questions_answered ?? 0,
    is_manual_level: level.is_manual_level ?? false,
    min_level: level.min_level ?? 1,
    max_level: level.max_level ?? 10,
    level_labels: level.level_labels ?? [],
    next_level_at: level.next_level_at ?? 0,
  };
}

function LessonPageContent() {
  const authState = useRequireAuth();
  const searchParams = useSearchParams();
  const lessonIdParam = searchParams.get('lessonId');

  const [lesson, setLesson] = useState<Lesson | null>(null);

  // Initialise from localStorage so level is visible instantly on every visit
  const [levelInfo, setLevelInfo] = useState<LevelAnalysis | null>(() => {
    try {
      const cached = localStorage.getItem(LEVEL_CACHE_KEY);
      return cached ? withLevelDefaults(JSON.parse(cached) as LevelAnalysis) : null;
    } catch {
      return null;
    }
  });
  const [levelSaving, setLevelSaving] = useState(false);
  const [levelMessage, setLevelMessage] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [audioLoading, setAudioLoading] = useState(false);
  const [options, setOptions] = useState<string[]>([]);
  const [selectedAnswer, setSelectedAnswer] = useState<string | null>(null);
  const [answerCorrect, setAnswerCorrect] = useState(false);
  const [submittingAnswer, setSubmittingAnswer] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);
  const [savingLesson, setSavingLesson] = useState(false);
  const [audioSpeed, setAudioSpeed] = useState<0.5 | 0.75 | 1.0>(1.0);
  const [showCelebration, setShowCelebration] = useState(false);
  const [allDone, setAllDone] = useState(false);
  const [generatingNew, setGeneratingNew] = useState(false);
  const [lessonQuestionFormOpen, setLessonQuestionFormOpen] = useState(false);
  const [lessonQuestionContext, setLessonQuestionContext] = useState('');
  const [lessonQuestionGenerating, setLessonQuestionGenerating] = useState(false);
  const [lessonQuestionMessage, setLessonQuestionMessage] = useState<{
    tone: 'success' | 'error';
    text: string;
  } | null>(null);
  const mountedRef = useRef(false);
  const activeLessonIdRef = useRef<number | null>(null);
  const generationRequestRef = useRef<symbol | null>(null);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      activeLessonIdRef.current = null;
      generationRequestRef.current = null;
    };
  }, []);

  useEffect(() => {
    activeLessonIdRef.current = lesson?.id ?? null;
  }, [lesson?.id]);

  useEffect(() => {
    if (completed) setShowCelebration(true);
  }, [completed]);

  async function loadLesson() {
    activeLessonIdRef.current = null;
    generationRequestRef.current = null;
    setLoading(true);
    setGenerating(false);
    setLessonQuestionGenerating(false);
    setLessonQuestionFormOpen(false);
    setLessonQuestionContext('');
    setLessonQuestionMessage(null);
    setAllDone(false);
    try {
      const id = lessonIdParam ? parseInt(lessonIdParam, 10) : null;

      let lessonPromise: Promise<Lesson>;
      if (id && !isNaN(id)) {
        lessonPromise = api.getLessonById(id);
      } else {
        // Try to resume from where the user left off — no AI generation
        lessonPromise = api.getNextLesson().catch((err) => {
          if (err instanceof ApiError && err.status === 404) {
            setAllDone(true);
            return Promise.reject(err);
          }
          return Promise.reject(err);
        });
      }

      const [data, level] = await Promise.all([
        lessonPromise,
        api.getChildLevel().catch(() => null),
      ]);

      setLesson(data);
      rememberStudyLocation({ kind: 'language_lesson', lesson_id: data.id });
      setCurrentIndex(0);
      setCompleted(false);
      setSelectedAnswer(null);
      setSaveError(null);
      setError(null);

      if (level) {
        setLevelInfo(level);
        try { localStorage.setItem(LEVEL_CACHE_KEY, JSON.stringify(level)); } catch { /* ignore */ }
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        // allDone already set — not a real error
      } else {
        setError(err instanceof ApiError ? err : new ApiError(t("Não foi possível carregar a lição.")));
      }
    } finally {
      setLoading(false);
      setGenerating(false);
    }
  }

  async function generateNewLesson() {
    activeLessonIdRef.current = null;
    generationRequestRef.current = null;
    setGeneratingNew(true);
    setLessonQuestionGenerating(false);
    setLessonQuestionFormOpen(false);
    setLessonQuestionContext('');
    setLessonQuestionMessage(null);
    setAllDone(false);
    setError(null);
    try {
      setGenerating(true);
      const [data, level] = await Promise.all([
        api.getTodayLesson(),
        api.getChildLevel().catch(() => null),
      ]);
      setLesson(data);
      rememberStudyLocation({ kind: 'language_lesson', lesson_id: data.id });
      setCurrentIndex(0);
      setCompleted(false);
      setSelectedAnswer(null);
      setSaveError(null);
      if (level) {
        setLevelInfo(level);
        try { localStorage.setItem(LEVEL_CACHE_KEY, JSON.stringify(level)); } catch { /* ignore */ }
      }
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(t("Não foi possível gerar a lição.")));
    } finally {
      setGeneratingNew(false);
      setGenerating(false);
    }
  }

  useEffect(() => {
    void loadLesson();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lessonIdParam]);

  useEffect(() => {
    if (!lesson?.items.length) {
      return;
    }

    const currentItem = lesson.items[currentIndex];
    setOptions(buildActivityOptions(lesson.items, currentItem));
    setSelectedAnswer(null);
    setAnswerCorrect(false);
    setSaveError(null);
  }, [lesson, currentIndex]);

  async function playAudio(text: string, speed = audioSpeed) {
    setAudioLoading(true);
    try {
      const data = await api.speak(text, undefined, lesson?.items[currentIndex + 1]?.word_en);
      await playAudioWithFallback(
        data.audio_url ? api.getAudioUrl(data.audio_url) : null,
        data.fallback_text || text,
        speed,
        data.lang,
      );
    } catch (err) {
      console.error('Áudio error:', err);
    } finally {
      setAudioLoading(false);
    }
  }

  /** Pin the level by hand, or pass null to go back to the automatic ladder. */
  async function changeLevel(nextLevel: number | null) {
    if (levelSaving) {
      return;
    }

    setLevelSaving(true);
    setLevelMessage(null);
    try {
      const updated = await api.setChildLevel(nextLevel);
      setLevelInfo(updated);
      try { localStorage.setItem(LEVEL_CACHE_KEY, JSON.stringify(updated)); } catch { /* ignore */ }
      setLevelMessage(
        nextLevel === null
          ? 'Voltando a ajustar o nível sozinho conforme você responde.'
          : `Nível ${updated.level} — ${updated.label}. As próximas lições usam esse nível.`,
      );
    } catch (err) {
      setLevelMessage(err instanceof ApiError ? err.message : t("Não foi possível mudar o nível."));
    } finally {
      setLevelSaving(false);
    }
  }

  async function handleAnswer(option: string) {
    if (!lesson || selectedAnswer || submittingAnswer) {
      return;
    }

    const currentItem = lesson.items[currentIndex];
    const isCorrect = option === currentItem.word_pt;
    setSelectedAnswer(option);
    setAnswerCorrect(isCorrect);
    setSubmittingAnswer(true);

    try {
      await api.submitReviewAttempt({
        card_type: 'vocabulary',
        word_en: currentItem.word_en,
        word_pt: currentItem.word_pt,
        correct: isCorrect,
      });
    } catch (err) {
      const nextError = err instanceof ApiError ? err : new ApiError(t("Não foi possível salvar a sua prática."));
      setSaveError(nextError.message);
    } finally {
      setSubmittingAnswer(false);
    }
  }

  async function handleNext() {
    if (!lesson) {
      return;
    }

    if (currentIndex < lesson.items.length - 1) {
      setCurrentIndex((value) => value + 1);
      return;
    }

    setSavingLesson(true);
    try {
      await api.completeLesson(lesson.id);
      setCompleted(true);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(t("Não foi possível salvar a lição.")));
    } finally {
      setSavingLesson(false);
    }
  }

  async function handleGenerateLessonQuestions() {
    if (!lesson || generationRequestRef.current) {
      return;
    }

    const requestLessonId = lesson.id;
    const requestToken = Symbol(`lesson-questions-${requestLessonId}`);
    generationRequestRef.current = requestToken;
    setLessonQuestionGenerating(true);
    setLessonQuestionMessage(null);

    try {
      const response = await api.generateLessonQuestions(requestLessonId, lessonQuestionContext);
      const confirmedQuestions = validateConfirmedLessonQuestionBatch(response, requestLessonId);
      if (
        !mountedRef.current
        || activeLessonIdRef.current !== requestLessonId
        || generationRequestRef.current !== requestToken
      ) {
        return;
      }

      setLesson((currentLesson) => {
        if (!currentLesson || currentLesson.id !== requestLessonId) {
          return currentLesson;
        }
        return {
          ...currentLesson,
          questions: mergeLessonQuestionsById(currentLesson.questions, confirmedQuestions),
        };
      });
      setLessonQuestionContext('');
      setLessonQuestionFormOpen(false);
      setLessonQuestionMessage({
        tone: 'success',
        text: t("5 novas questões foram adicionadas a esta lição."),
      });
    } catch (err) {
      if (
        !mountedRef.current
        || activeLessonIdRef.current !== requestLessonId
        || generationRequestRef.current !== requestToken
      ) {
        return;
      }

      if (isUncertainLessonQuestionGenerationError(err)) {
        setLessonQuestionMessage({
          tone: 'error',
          text: t("Não foi possível confirmar o resultado. Recarregue a lição antes de tentar novamente para evitar questões duplicadas."),
        });
      } else {
        setLessonQuestionMessage({
          tone: 'error',
          text: err instanceof ApiError ? err.message : t("Não foi possível criar novas questões."),
        });
      }
    } finally {
      if (generationRequestRef.current === requestToken) {
        generationRequestRef.current = null;
        if (mountedRef.current && activeLessonIdRef.current === requestLessonId) {
          setLessonQuestionGenerating(false);
        }
      }
    }
  }

  if (authState.status === 'loading' || authState.status === 'unauthenticated') {
    return (
      <StatusCard
        tone="loading"
        title={t("Verificando acesso")}
        message={t("Confirmando seu cadastro...")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }
  if (authState.status === 'server_missing') {
    return (
      <StatusCard
        tone="offline"
        title={t("Servidor não disponível")}
        message={t("O sistema está temporariamente indisponível. Tente novamente em instantes.")}
        primaryAction={
          <Link href="/offline" className="app-button bg-primary-dark hover:bg-primary-dark">
            {t("Conectar")}
          </Link>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (loading || generating) {
    return (
      <StatusCard
        tone="loading"
        title={generating ? t("Gerando nova lição com IA...") : t("Abrindo onde você parou")}
        message={
          generating
            ? t("O Gemini está criando frases no nível certo para você. Pode demorar alguns segundos.")
            : t("Buscando sua próxima lição...")
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (allDone) {
    return (
      <main className="min-h-screen px-3 py-5 sm:px-4 sm:py-6 md:px-10 md:py-12">
        <div className="mx-auto max-w-2xl">
          <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-primary-dark hover:text-primary mb-6">
            <ArrowLeft size={18} /> {t("Voltar")}
          </Link>
          <div className="app-surface border-emerald-200 p-8 text-center md:p-12">
            <div className="mx-auto mb-5 flex h-20 w-20 items-center justify-center rounded-full bg-emerald-100">
              <CheckCircle2 className="text-emerald-600" size={44} />
            </div>
            <h1 className="text-3xl font-black text-slate-800 md:text-4xl">{t("Tudo em dia!")}</h1>
            <p className="mt-3 text-base leading-7 text-slate-500 md:text-lg">
              {t("Você completou todas as lições disponíveis no seu nível. Quer continuar com uma nova lição gerada por IA?")}
            </p>

            <div className="mt-8 flex flex-col items-center gap-4">
              <div className="rounded-[1.25rem] border-2 border-amber-200 bg-amber-50 px-5 py-3 text-sm font-semibold text-amber-700">
                {t("⚠️ Gerar uma nova lição consome tokens da API Gemini.")}
              </div>
              <button
                type="button"
                onClick={() => void generateNewLesson()}
                disabled={generatingNew}
                className="inline-flex w-full items-center justify-center gap-3 rounded-full bg-primary-dark px-6 py-4 text-lg font-black text-white shadow-[0_12px_30px_rgba(14,165,233,0.35)] transition hover:scale-105 hover:bg-primary-dark disabled:opacity-70 sm:w-auto sm:px-10 sm:py-5 sm:text-xl"
              >
                {generatingNew ? <Loader2 className="animate-spin" size={24} /> : <Sparkles size={24} />}
                {generatingNew ? t('Gerando') : t("Gerar nova lição com IA")}
              </button>
              <Link href="/review" className="rounded-full border-2 border-slate-200 px-8 py-4 text-base font-bold text-slate-600 transition hover:border-primary hover:text-primary">
                {t("Praticar revisão das frases")}
              </Link>
              <Link href="/" className="text-sm font-semibold text-slate-400 hover:text-slate-600 transition">
                {t("Voltar ao início")}
              </Link>
            </div>
          </div>
        </div>
      </main>
    );
  }

  if (error?.isUnconfigured) {
    return (
      <StatusCard
        tone="offline"
        title={t("Tutor temporariamente indisponível")}
        message={t("Não foi possível carregar esta lição agora. Tente novamente em instantes.")}
        primaryAction={
          <Link href="/offline" className="app-button bg-primary-dark hover:bg-primary-dark">
            {t("Abrir configuração de conexão")}
          </Link>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (error?.isOffline) {
    return (
      <StatusCard
        tone="offline"
        title={t("A lição não conseguiu se conectar")}
        message={t("Não foi possível carregar esta lição agora. Tente novamente em instantes.")}
        primaryAction={
          <button onClick={() => void loadLesson()} className="app-button bg-brand-orange hover:bg-secondary-dark">
            {t("Tentar de novo")}
          </button>
        }
        secondaryHref="/offline"
        secondaryLabel={t("Trocar conexão")}
      />
    );
  }

  if (error?.status === 503 || error?.status === 502) {
    return (
      <StatusCard
        tone="error"
        title={t("Chave Gemini não configurada")}
        message={t("Não foi possível gerar uma lição agora. Tente novamente mais tarde.")}
        primaryAction={
          <button onClick={() => void loadLesson()} className="app-button bg-brand-pink hover:bg-pink-500">
            {t("Tentar de novo")}
          </button>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (error) {
    return (
      <StatusCard
        tone="error"
        title={t("A lição encontrou um problema")}
        message={error.message}
        primaryAction={
          <button onClick={() => void loadLesson()} className="app-button bg-brand-pink hover:bg-pink-500">
                  {t("Recarregar lição")}
          </button>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (!lesson || lesson.items.length === 0) {
    return (
      <StatusCard
        tone="empty"
        title={t("Ainda não há lição")}
        message={t("Não encontramos a lição de hoje. Adicione o conteúdo da lição ou popule o banco e volte depois.")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (completed) {
    return (
      <>
        <CelebrationOverlay show={showCelebration} />
        <main className="min-h-screen px-3 py-5 sm:px-4 sm:py-6 md:px-10 md:py-12">
          <div className="mx-auto flex max-w-2xl flex-col items-center gap-5">

            {/* Celebration card */}
            <div className="app-surface w-full border-accent/60 p-7 text-center md:p-12 celebrate-pop">
              <div className="mx-auto mb-4 flex h-24 w-24 items-center justify-center rounded-full bg-accent-light md:h-28 md:w-28">
                <PartyPopper className="text-accent-dark" size={52} />
              </div>
              <p className="app-tag mb-3">{t("Lição concluída!")}</p>
              <h1 className="text-2xl font-black text-slate-800 sm:text-3xl md:text-4xl">{t("Você terminou")}</h1>
              <p className="mt-1 text-2xl font-black text-primary md:text-3xl">{lesson.theme}!</p>
              <p className="mx-auto mt-4 max-w-sm text-base leading-7 text-slate-500">
                {lesson.items.length} frase{lesson.items.length !== 1 ? 's' : ''} aprendida{lesson.items.length !== 1 ? 's' : ''}{t(". Agora pratique para fixar!")}
              </p>

              {/* Primary CTA — Revisao */}
              <div className="relative mt-8 flex w-full sm:inline-flex sm:w-auto">
                <span className="absolute inset-0 animate-ping rounded-full bg-emerald-700 opacity-20" />
                <Link
                  href="/review"
                  className="relative inline-flex w-full items-center justify-center gap-3 rounded-full bg-emerald-700 px-6 py-4 text-lg font-black text-white shadow-[0_12px_30px_rgba(34,197,94,0.40)] transition hover:scale-105 hover:bg-emerald-800 sm:w-auto sm:px-10 sm:py-5 sm:text-xl md:text-2xl"
                >
                  <Brain size={24} />
                  {t("Praticar revisão")}
                </Link>
              </div>

              {/* Secondary CTA — Next lesson */}
              <div className="mt-4 flex w-full sm:inline-flex sm:w-auto">
                <button
                  onClick={() => void loadLesson()}
                  className="inline-flex w-full items-center justify-center gap-3 rounded-full bg-primary-dark px-6 py-4 text-lg font-black text-white shadow-[0_12px_30px_rgba(14,165,233,0.35)] transition hover:scale-105 hover:bg-primary-dark sm:w-auto sm:px-10 sm:py-5 sm:text-xl md:text-2xl"
                >
                  <Sparkles size={24} />
                {t("Próxima lição")}
                </button>
              </div>
            </div>

            {/* Secondary actions */}
            <div className="grid w-full grid-cols-1 gap-3 sm:grid-cols-2">
              <Link
                href="/quick-review"
                className="app-surface flex flex-col items-center gap-2 border-amber-200 p-5 text-center transition hover:-translate-y-0.5 hover:shadow-md"
              >
                <ChevronRight size={28} className="text-amber-500" />
                <p className="text-sm font-black text-slate-800">{t("Revisão Rápida")}</p>
                <p className="text-xs text-slate-500">{t("3 opções, bem rápido")}</p>
              </Link>
              <Link
                href="/"
                className="app-surface flex flex-col items-center gap-2 border-slate-200 p-5 text-center transition hover:-translate-y-0.5 hover:shadow-md"
              >
                <CheckCircle2 size={28} className="text-slate-400" />
                <p className="text-sm font-black text-slate-800">{t("Voltar ao início")}</p>
                <p className="text-xs text-slate-500">{t("Ver todas as atividades")}</p>
              </Link>
            </div>

          </div>
        </main>
      </>
    );
  }

  const currentItem = lesson.items[currentIndex];
  const progressWidth = ((currentIndex + 1) / lesson.items.length) * 100;
  const isLastPhrase = currentIndex >= lesson.items.length - 1;

  return (
    <>
      <main className="min-h-screen pb-32 px-3 py-5 sm:px-4 sm:py-6 md:px-8 md:py-10">
        <div className="mx-auto max-w-2xl">

          {/* Level banner — shown as soon as level is known (from cache or API) */}
          {levelInfo && (
            <div className="lesson-level-banner mb-4 px-4 py-3">
              <div className="flex items-center gap-3">
                <div className="lesson-level-icon flex h-10 w-10 shrink-0 items-center justify-center rounded-full">
                  <Sparkles size={20} className="lesson-level-icon-symbol" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="lesson-level-label text-xs font-bold uppercase tracking-widest">{t("Seu nível")}</p>
                  <p className="lesson-level-title text-base font-black">{t("Nivel")} {levelInfo.level} — {levelInfo.label}</p>
                </div>

                {/* Level controls — the child can make it easier or harder */}
                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => void changeLevel(levelInfo.level - 1)}
                    disabled={levelSaving || levelInfo.level <= levelInfo.min_level}
                    aria-label={t("Deixar mais fácil (baixar um nível)")}
                    title={t("Deixar mais fácil")}
                    className="inline-flex h-9 w-9 items-center justify-center rounded-full border-2 border-slate-200 bg-white text-slate-600 transition hover:border-primary hover:text-primary disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <Minus size={16} />
                  </button>
                  <button
                    type="button"
                    onClick={() => void changeLevel(levelInfo.level + 1)}
                    disabled={levelSaving || levelInfo.level >= levelInfo.max_level}
                    aria-label={t("Deixar mais difícil (subir um nível)")}
                    title={t("Deixar mais difícil")}
                    className="inline-flex h-9 w-9 items-center justify-center rounded-full border-2 border-slate-200 bg-white text-slate-600 transition hover:border-primary hover:text-primary disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <Plus size={16} />
                  </button>
                </div>
              </div>

              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1">
                <p className="lesson-level-stat text-xs">
                  {levelInfo.questions_answered} quest{levelInfo.questions_answered === 1 ? 'ão' : 'ões'} respondida
                  {levelInfo.questions_answered === 1 ? '' : 's'}
                </p>
                {!levelInfo.is_manual_level && levelInfo.next_level_at > 0 && (
                  <p className="lesson-level-stat text-xs">
                    faltam {Math.max(0, levelInfo.next_level_at - levelInfo.questions_answered)} {t("para o nível")} {levelInfo.level + 1}
                  </p>
                )}
                {levelInfo.is_manual_level && (
                  <button
                    type="button"
                    onClick={() => void changeLevel(null)}
                    disabled={levelSaving}
                    className="text-xs font-bold text-primary-dark underline underline-offset-2 transition hover:text-primary disabled:opacity-50"
                  >
                    {t("Nível escolhido por você — voltar ao automático")}
                  </button>
                )}
              </div>

              {levelMessage && (
                <p role="status" className="lesson-level-stat mt-2 text-xs font-bold">{levelMessage}</p>
              )}
            </div>
          )}

          {/* Nav row */}
          <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-primary-dark hover:text-primary md:text-base">
              <ArrowLeft size={20} /> {t("Sair")}
            </Link>
            <div className="flex flex-wrap items-center gap-2">
              <Link href="/words" className="inline-flex items-center gap-1.5 rounded-full border-2 border-slate-200 px-3 py-1.5 text-xs font-bold text-slate-600 transition hover:border-primary hover:text-primary">
                <BookA size={14} /> {t("Minhas palavras")}
              </Link>
              <Link href="/lesson/history" className="inline-flex items-center gap-1.5 rounded-full border-2 border-slate-200 px-3 py-1.5 text-xs font-bold text-slate-600 transition hover:border-primary hover:text-primary">
                <History size={14} /> Anteriores
              </Link>
              <p className="app-tag text-xs md:text-sm">
                {currentIndex + 1} / {lesson.items.length}
              </p>
            </div>
          </div>

          {/* Card */}
          <div className="app-surface overflow-hidden border-primary/40">

            {/* Progress bar */}
            <div className="h-3 w-full bg-slate-100">
              <div className="h-full rounded-r-full bg-primary-dark transition-all duration-500" style={{ width: `${progressWidth}%` }} />
            </div>

            <div className="p-5 md:p-8">

              {/* Phrase */}
              <div className="flex flex-wrap items-center gap-2">
                <p className="app-tag text-xs">{lessonTitle(lesson.title)}</p>
              </div>
              <h1 className="mt-3 break-words text-2xl font-black leading-tight text-slate-800 sm:text-3xl md:text-4xl">{currentItem.word_en}</h1>
              <p className="mt-2 text-base leading-7 text-slate-500 md:text-lg md:leading-8">
                {lesson.content.daily_goal || lesson.objective}
              </p>

              {/* Play + Speed */}
              <div className="mt-5 flex items-center gap-4">
                <button
                  onClick={() => void playAudio(currentItem.word_en)}
                  disabled={audioLoading}
                  className="inline-flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-primary-dark text-white shadow-[0_12px_28px_rgba(14,165,233,0.30)] transition active:scale-95 hover:bg-primary-dark disabled:cursor-not-allowed disabled:opacity-70 md:h-16 md:w-16"
                  aria-label={`Ouvir: ${currentItem.word_en}`}
                >
                  {audioLoading ? <Loader2 size={24} className="animate-spin" /> : <Volume2 size={24} />}
                </button>
                <div className="flex flex-col gap-1.5">
                  <span className="text-xs font-bold uppercase tracking-widest text-slate-400">{t("Velocidade")}</span>
                  <div className="flex gap-2">
                    {([0.5, 0.75, 1.0] as const).map((speed) => (
                      <button
                        key={speed}
                        type="button"
                        onClick={() => setAudioSpeed(speed)}
                        className={`rounded-full px-3 py-1.5 text-sm font-bold transition ${
                          audioSpeed === speed
                            ? 'bg-primary-dark text-white'
                            : 'border border-slate-200 text-slate-500 hover:border-primary hover:text-primary'
                        }`}
                      >
                        {speed}x
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Divider */}
              <div className="my-5 h-px bg-slate-100" />

              {/* Answer options */}
              <div className="grid gap-3">
                {options.map((option) => {
                  const isSelected = selectedAnswer === option;
                  const isCorrectOption = option === currentItem.word_pt;
                  const stateClass = !selectedAnswer
                    ? 'border-slate-200 hover:border-primary hover:bg-primary-light active:scale-[.98]'
                    : isCorrectOption
                      ? 'border-accent bg-accent-light text-accent-dark'
                      : isSelected
                        ? 'border-brand-pink bg-rose-50 text-rose-700'
                        : 'border-slate-200 opacity-60';

                  return (
                    <button
                      key={option}
                      onClick={() => void handleAnswer(option)}
                      disabled={Boolean(selectedAnswer)}
                      className={`rounded-2xl border-2 px-5 py-4 text-left text-lg font-bold transition md:text-xl ${stateClass}`}
                    >
                      {option}
                    </button>
                  );
                })}
              </div>

              {/* After-answer feedback */}
              {selectedAnswer ? (
                <div className="mt-5 rounded-2xl bg-slate-50 p-4 md:p-5">
                  <p className={`text-xl font-black md:text-2xl ${answerCorrect ? 'text-accent-dark' : 'text-rose-600'}`}>
                    {answerCorrect ? t("Sim! Muito bem! 🎉") : t("Quase! Vamos lembrar. 💪")}
                  </p>
                  <p className="mt-2 text-base text-slate-700 md:text-lg">
                    <span className="font-black">{currentItem.word_en}</span> significa{' '}
                    <span className="font-black">{currentItem.word_pt}</span>.
                  </p>
                  <p className="mt-3 text-sm leading-6 text-slate-600 md:text-base md:leading-7">{currentItem.example_sentence_en}</p>
                  <p className="text-xs leading-5 text-slate-500 md:text-sm md:leading-6">{currentItem.example_sentence_pt}</p>
                  {renderPhraseBreakdown(lesson, currentItem, currentIndex)}
                  {saveError ? <p className="mt-3 text-sm font-bold text-brand-pink">{saveError}</p> : null}
                </div>
              ) : (
                /* Miniatividade hint — fica no final do card antes de responder */
                <div className="mt-5 rounded-2xl bg-sky-50 p-4 md:p-5">
                  <p className="text-xs font-bold uppercase tracking-[0.18em] text-sky-600">{t("Miniatividade")}</p>
                  <p className="mt-2 text-base font-black text-slate-800 md:text-lg">{t("Toque no significado em português.")}</p>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{t("Ouça a frase primeiro e depois escolha a tradução certa.")}</p>
                </div>
              )}

            </div>
          </div>

          <section className="app-surface mt-6 border-violet-200 p-5 md:p-7" aria-labelledby="lesson-questions-title">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-violet-600">{t("Perguntas da lição")}</p>
                <h2 id="lesson-questions-title" className="mt-1 text-2xl font-black text-slate-800">
                  {t("Pratique o conteúdo")}
                </h2>
                <p className="mt-1 text-sm leading-6 text-slate-500">
                  {lesson.questions.length > 0
                    ? `${lesson.questions.length} questão${lesson.questions.length === 1 ? '' : 'ões'} salva${lesson.questions.length === 1 ? '' : 's'} nesta lição.`
                    : t("Ainda não há questões extras nesta lição.")}
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setLessonQuestionFormOpen((open) => !open);
                  setLessonQuestionMessage(null);
                }}
                disabled={lessonQuestionGenerating}
                aria-expanded={lessonQuestionFormOpen}
                aria-controls="lesson-question-generator"
                className="inline-flex shrink-0 items-center justify-center gap-2 rounded-full bg-violet-600 px-5 py-3 text-sm font-black text-white transition hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                <Sparkles size={17} />
                {lessonQuestionFormOpen ? t("Fechar") : t("Criar mais questões")}
              </button>
            </div>

            {lessonQuestionFormOpen ? (
              <form
                id="lesson-question-generator"
                className="mt-5 rounded-2xl border border-violet-200 bg-violet-50 p-4 md:p-5"
                onSubmit={(event) => {
                  event.preventDefault();
                  void handleGenerateLessonQuestions();
                }}
              >
                <label htmlFor="lesson-question-context" className="text-sm font-black text-slate-800">
                  {t("Contexto opcional")}
                </label>
                <p className="mt-1 text-xs leading-5 text-slate-500">
                  {t("Informe um foco, como gramática, vocabulário ou uma situação de uso. A IA criará exatamente 5 novas questões ligadas a esta lição.")}
                </p>
                <textarea
                  id="lesson-question-context"
                  value={lessonQuestionContext}
                  onChange={(event) => setLessonQuestionContext(event.target.value)}
                  maxLength={1000}
                  disabled={lessonQuestionGenerating}
                  rows={3}
                  placeholder={t("Ex.: priorize pronomes e conversacao em viagens")}
                  className="mt-3 w-full resize-y rounded-2xl border-2 border-violet-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none transition focus:border-violet-500 disabled:opacity-60"
                />
                <div className="mt-2 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <span className="text-xs font-bold text-slate-400">
                    {lessonQuestionContext.length} / 1000
                  </span>
                  <button
                    type="submit"
                    disabled={lessonQuestionGenerating}
                    className="inline-flex items-center justify-center gap-2 rounded-full bg-violet-600 px-6 py-3 text-sm font-black text-white transition hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {lessonQuestionGenerating ? <Loader2 size={17} className="animate-spin" /> : <Sparkles size={17} />}
                    {lessonQuestionGenerating ? t("Criando 5 questões") : t("Criar 5 novas questões")}
                  </button>
                </div>
              </form>
            ) : null}

            {lessonQuestionMessage ? (
              <p
                role={lessonQuestionMessage.tone === 'error' ? 'alert' : 'status'}
                className={`mt-4 rounded-2xl px-4 py-3 text-sm font-bold ${
                  lessonQuestionMessage.tone === 'error'
                    ? 'bg-rose-50 text-rose-700'
                    : 'bg-emerald-50 text-emerald-700'
                }`}
              >
                {lessonQuestionMessage.text}
              </p>
            ) : null}

            {lesson.questions.length > 0 ? (
              <div className="mt-5 space-y-3">
                {lesson.questions.map((question, index) => (
                  <article key={question.id} className="rounded-2xl border border-slate-200 bg-white p-4 md:p-5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-violet-100 px-3 py-1 text-xs font-black text-violet-700">
                        {formatQuestionType(question.question_type)}
                      </span>
                      <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-500">
                        {question.target_language}
                      </span>
                      <span className="ml-auto text-xs font-bold text-slate-400">#{index + 1}</span>
                    </div>
                    <p className="mt-3 text-base font-black leading-7 text-slate-800 md:text-lg">
                      {question.native_front || question.front}
                    </p>
                    {question.native_front ? (
                      <p className="mt-1 text-sm font-semibold leading-6 text-slate-500">
                        {question.front}
                      </p>
                    ) : null}
                    <details className="group mt-3 rounded-xl bg-slate-50 px-4 py-3">
                      <summary className="cursor-pointer text-sm font-black text-violet-700 marker:text-violet-400">
                        {t("Ver resposta")}
                      </summary>
                      <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-700 md:text-base">
                        {question.back}
                      </p>
                      {question.supporting_example ? (
                        <div className="mt-3 rounded-xl bg-white px-3 py-2 text-sm leading-6 text-slate-600">
                          <span className="font-black text-slate-700">{t("Exemplo:")} </span>
                          {question.supporting_example}
                        </div>
                      ) : null}
                    </details>
                  </article>
                ))}
              </div>
            ) : null}
          </section>

        </div>
      </main>

      {/* Sticky bottom bar — aparece depois de responder */}
      {selectedAnswer && (
        <div className="fixed inset-x-0 bottom-0 z-50 border-t border-slate-100 bg-white/95 px-4 py-3 backdrop-blur-sm md:px-8 md:py-4">
          <div className="mx-auto max-w-2xl">
            <button
              onClick={() => void handleNext()}
              disabled={savingLesson || submittingAnswer}
              className="flex w-full items-center justify-center gap-2 rounded-2xl bg-primary-dark py-4 text-lg font-black text-white shadow-[0_8px_24px_rgba(14,165,233,0.35)] transition active:scale-[.98] hover:bg-primary-dark disabled:cursor-not-allowed disabled:opacity-70 md:py-5 md:text-xl"
            >
              {isLastPhrase
                ? savingLesson
                  ? t('Salvando')
                  : t("Finalizar lição")
                : t("Próxima frase")}
              <ChevronRight size={22} />
            </button>
          </div>
        </div>
      )}
    </>
  );
}

function formatQuestionType(questionType: string) {
  const labels: Record<string, string> = {
    vocabulary: t("Vocabulário"),
    translation: t("Tradução"),
    grammar: t("Gramática"),
    sentence_completion: t("Completar frase"),
    comprehension: 'Compreensao',
    contextual_usage: t("Uso em contexto"),
  };
  return labels[questionType] || questionType.replaceAll('_', ' ');
}

function buildActivityOptions(items: LessonItem[], currentItem: LessonItem) {
  const distractors = items
    .filter((item) => item.word_pt !== currentItem.word_pt)
    .map((item) => item.word_pt)
    .slice(0, 3);

  const pool = [currentItem.word_pt, ...distractors];

  // Fisher-Yates shuffle para posição aleatória real
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }

  return pool;
}

function getPhraseBreakdown(lesson: Lesson, currentItem: LessonItem, currentIndex: number): PhraseBreakdown | null {
  const phraseBreakdowns = Array.isArray(lesson.content.phrase_breakdowns) ? lesson.content.phrase_breakdowns : [];
  const matchedBreakdown = phraseBreakdowns.find((breakdown) => breakdown.phrase_en === currentItem.word_en);
  if (matchedBreakdown) {
    return matchedBreakdown;
  }

  return phraseBreakdowns[currentIndex] || null;
}

function renderPhraseBreakdown(lesson: Lesson, currentItem: LessonItem, currentIndex: number) {
  const phraseBreakdown = getPhraseBreakdown(lesson, currentItem, currentIndex);
  if (!phraseBreakdown || !Array.isArray(phraseBreakdown.word_by_word) || phraseBreakdown.word_by_word.length === 0) {
    return null;
  }

  return (
    <div className="mt-6 rounded-[1.25rem] bg-amber-50 p-4 md:rounded-[1.5rem] md:p-5">
      <p className="text-sm font-bold uppercase tracking-[0.18em] text-amber-700">{t("Palavra por palavra")}</p>
      <p className="mt-3 text-xl font-black text-slate-800 md:text-2xl">
        {t("Frase")} {currentIndex + 1} - {phraseBreakdown.phrase_en}
      </p>
      <div className="mt-4 space-y-3">
        {phraseBreakdown.word_by_word.map((pair) => (
          <div key={`${pair.en}-${pair.pt}`} className="flex flex-col gap-2 rounded-[1rem] bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
            <span className="text-base font-black text-slate-800 md:text-lg">{pair.en}</span>
            <span className="text-base font-bold text-slate-500">=</span>
            <span className="text-base font-bold text-slate-700 md:text-lg">{pair.pt}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
