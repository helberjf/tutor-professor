'use client';

import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronRight, RotateCcw, Timer, X } from 'lucide-react';

import { formatClock, useCountdown } from './use-countdown';
import { PracticeResult } from './PracticeResult';
import { getActiveLocale, t, tf } from '@/lib/i18n';
import { LONG_QUESTION_CHARS } from '@/lib/question-format';

/** Minimal shape a question needs to be practised; ProgrammingQuestion and StudyQuestion both satisfy it. */
export interface PracticeQuestion {
  id: number;
  question: string;
  options: string[];
  correct_option: string;
  explanation: string;
  last_selected_option?: string | null;
  error_count?: number;
  topicTitle?: string;
}

export function PracticeQuestionsModal({
  subjectName,
  topicTitle,
  questions: initialQuestions,
  onAnswer,
  onReviewAnswer = onAnswer,
  reviewMistakes = false,
  onClose,
  durationSeconds,
  resumeFromHistory = false,
}: {
  subjectName: string;
  topicTitle: string;
  questions: PracticeQuestion[];
  onAnswer: (questionId: number, selectedOption: string) => Promise<unknown>;
  onReviewAnswer?: (questionId: number, selectedOption: string) => Promise<unknown>;
  reviewMistakes?: boolean;
  onClose: () => void;
  /** Timed exam when set; omit for an untimed practice session. */
  durationSeconds?: number;
  /** Continue a topic's saved questions; explicit practice/replay sessions start fresh. */
  resumeFromHistory?: boolean;
}) {
  const [mounted, setMounted] = useState(false);
  const [index, setIndex] = useState(() => {
    if (!resumeFromHistory) return 0;
    const firstOpen = initialQuestions.findIndex((question) => !question.last_selected_option);
    return firstOpen === -1 ? Math.max(0, initialQuestions.length - 1) : firstOpen;
  });
  const [answers, setAnswers] = useState<Record<number, string>>(() =>
    resumeFromHistory
      ? Object.fromEntries(
          initialQuestions.flatMap((question) =>
            question.last_selected_option ? [[question.id, question.last_selected_option]] : [],
          ),
        )
      : {},
  );
  const [questions, setQuestions] = useState(initialQuestions);
  const [reviewing, setReviewing] = useState(reviewMistakes);
  const [saving, setSaving] = useState(false);
  const [finished, setFinished] = useState(false);
  // A question opened from the result grid: the session stays finished behind it.
  const [inspecting, setInspecting] = useState(false);
  // Kept per question, so an answer that did not reach the server can be retried
  // later instead of holding the student on the question.
  const [reviews, setReviews] = useState<Record<number, string>>({});
  const [unsaved, setUnsaved] = useState<Record<number, string>>({});
  const [ranOutOfTime, setRanOutOfTime] = useState(false);
  const clock = useCountdown(reviewing ? undefined : durationSeconds, !finished);
  const { timed, remaining } = clock;
  const elapsedRef = useRef(0);
  const total = questions.length;
  const safeIndex = Math.min(Math.max(index, 0), Math.max(total - 1, 0));
  const question = questions[safeIndex];
  const selectedOption = question ? answers[question.id] ?? '' : '';
  const isCorrect = question ? selectedOption === question.correct_option : false;
  const answered = Boolean(selectedOption);
  const progress = total > 0 ? ((safeIndex + 1) / total) * 100 : 0;
  const score = questions.filter((item) => answers[item.id] === item.correct_option).length;
  const answeredCount = questions.filter((item) => answers[item.id]).length;
  const missed = questions.filter((item) => answers[item.id] && answers[item.id] !== item.correct_option);
  const showingResult = finished && !inspecting;
  // Once the clock runs out a blank question can be read, no longer answered.
  const revealed = answered || (finished && timed);
  const attemptError = question ? unsaved[question.id] ?? '' : '';

  useEffect(() => {
    setMounted(true);
    return () => setMounted(false);
  }, []);

  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, []);

  useEffect(() => {
    if (!clock.expired || finished) return;
    elapsedRef.current = durationSeconds ?? 0;
    setRanOutOfTime(true);
    setFinished(true);
  }, [clock.expired, finished, durationSeconds]);

  if (!question || !mounted) return null;

  const shuffledOptions = [...question.options].sort((a, b) => {
    const seed = question.id + question.question.length * 31;
    const hashA = (seed * 73856093 ^ a.charCodeAt(0) * 19349663) % 1000;
    const hashB = (seed * 73856093 ^ b.charCodeAt(0) * 19349663) % 1000;
    return hashA - hashB;
  });

  async function saveAnswer(option: string) {
    if (saving) return;
    const { id } = question;
    setSaving(true);
    setAnswers((current) => ({ ...current, [id]: option }));
    try {
      const result = reviewing
        ? await onReviewAnswer(question.id, option)
        : await onAnswer(question.id, option);
      if (result && typeof result === 'object' && 'next_review' in result && typeof result.next_review === 'string') {
        const date = new Date(result.next_review).toLocaleString(getActiveLocale(), { dateStyle: 'short', timeStyle: 'short' });
        setReviews((current) => ({ ...current, [id]: date }));
      }
      setUnsaved(({ [id]: _saved, ...rest }) => rest);
    } catch (err) {
      const message = err instanceof Error ? err.message : t("Não foi possível salvar esta tentativa nas métricas.");
      setUnsaved((current) => ({ ...current, [id]: message }));
    } finally {
      setSaving(false);
    }
  }

  function finish() {
    if (timed && !finished) elapsedRef.current = (durationSeconds ?? 0) - remaining;
    setInspecting(false);
    setFinished(true);
  }

  function goNext() {
    if (inspecting || safeIndex + 1 >= total) finish();
    else setIndex((current) => current + 1);
  }

  /** From the result: an answered question opens for reading, a blank one resumes the session. */
  function openQuestion(position: number) {
    setIndex(position);
    if (answers[questions[position].id] || timed) setInspecting(true);
    else setFinished(false);
  }

  function restart() {
    setIndex(0);
    setAnswers({});
    setFinished(false);
    setInspecting(false);
    setUnsaved({});
    setReviews({});
    setRanOutOfTime(false);
    elapsedRef.current = 0;
    clock.restart();
  }

  function reviewMissed() {
    setQuestions(
      missed
        .map((item) => ({ ...item, last_selected_option: answers[item.id] }))
        .sort((left, right) => (right.error_count ?? 0) - (left.error_count ?? 0)),
    );
    setReviewing(true);
    restart();
  }

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="practice-questions-title"
      className="fixed inset-0 z-50 flex min-h-[100dvh] items-stretch justify-center bg-slate-950/80 sm:items-center sm:p-6"
    >
      <div className="flex min-h-[100dvh] w-full max-w-5xl flex-col dialog-sheet text-slate-900 shadow-2xl sm:min-h-0 sm:max-h-[92dvh] sm:rounded-3xl">
        <header className="border-b border-slate-200 px-5 pb-4 pt-[calc(1rem_+_env(safe-area-inset-top))] sm:px-7 sm:pt-4">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-xs font-black uppercase tracking-widest text-amber-600">
                {subjectName}{reviewing && !showingResult && <> · {t('Revisão de erros')}</>}
              </p>
              <h2 id="practice-questions-title" className="mt-1 text-xl font-black leading-tight text-slate-900 sm:text-2xl">
                {showingResult ? (reviewing ? t('Revisão de erros') : topicTitle) : question.topicTitle ?? topicTitle}
              </h2>
              <p className="mt-1 text-sm font-bold text-slate-500">
                {showingResult ? t('Resultado') : tf('Questão {current} de {total}', { current: safeIndex + 1, total })}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-3">
              {timed && !finished && (
                <div
                  role="timer"
                  aria-live="off"
                  aria-label={`Tempo restante: ${formatClock(remaining)}`}
                  className={`flex items-center gap-2 rounded-2xl border-2 px-3 py-2 font-black tabular-nums ${
                    remaining <= 60
                      ? 'border-rose-300 bg-rose-50 text-rose-700'
                      : remaining <= 300
                        ? 'border-amber-300 bg-amber-50 text-amber-800'
                        : 'border-slate-200 bg-white text-slate-700'
                  }`}
                >
                  <Timer size={16} />
                  {formatClock(remaining)}
                </div>
              )}
              <button
                type="button"
                onClick={onClose}
                aria-label={t("Fechar questões")}
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-slate-200 text-slate-500 hover:bg-slate-100"
              >
                <X size={18} />
              </button>
            </div>
          </div>
          {!showingResult && (
            <>
              <div className="mt-4 h-2 w-full rounded-full bg-slate-100">
                <div className="h-2 rounded-full bg-amber-700 transition-all" style={{ width: `${progress}%` }} />
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2 text-xs font-black">
                <span className="mr-auto text-slate-500">
                  {tf('Respondidas: {answered} de {total}', { answered: answeredCount, total })}
                </span>
                <span className="flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-emerald-800">
                  <Check size={13} aria-hidden /> {tf('Acertos: {count}', { count: score })}
                </span>
                <span className="flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-1 text-rose-800">
                  <X size={13} aria-hidden /> {tf('Erros: {count}', { count: missed.length })}
                </span>
                {answeredCount > 0 && (
                  <span className="rounded-full bg-amber-50 px-2.5 py-1 text-amber-800">
                    {tf('Aproveitamento: {percent}%', { percent: Math.round((score / answeredCount) * 100) })}
                  </span>
                )}
                {/* The footer already leads to the result on the last question. */}
                {!inspecting && answeredCount > 0 && safeIndex + 1 < total && (
                  <button
                    type="button"
                    onClick={finish}
                    disabled={saving}
                    className="min-h-11 rounded-2xl border-2 border-amber-200 bg-white px-3 text-amber-800 hover:bg-amber-50 disabled:opacity-50"
                  >
                    {t('Ver resultado')}
                  </button>
                )}
              </div>
            </>
          )}
        </header>

        <main key={showingResult ? 'result' : question.id} className="flex-1 overflow-y-auto px-5 py-6 sm:px-8">
          {showingResult ? (
            <PracticeResult
              title={ranOutOfTime ? t('Tempo esgotado') : reviewing ? t('Resultado da revisão') : t('Resultado final do simulado')}
              topicTitle={topicTitle}
              questions={questions}
              answers={answers}
              reviewing={reviewing}
              unsaved={unsaved}
              timing={!timed ? '' : ranOutOfTime
                ? tf('O tempo de {limit} acabou com {count} questões sem responder.', { limit: formatClock(durationSeconds ?? 0), count: total - answeredCount })
                : tf('Tempo usado: {used} de {limit}.', { used: formatClock(elapsedRef.current), limit: formatClock(durationSeconds ?? 0) })}
              onOpenQuestion={openQuestion}
            >
              {missed.length > 0 && (
                <button
                  type="button"
                  disabled={saving}
                  onClick={reviewMissed}
                  className="flex items-center justify-center gap-2 rounded-2xl bg-rose-700 px-5 py-3 text-sm font-black text-white hover:bg-rose-800 disabled:opacity-50"
                >
                  <RotateCcw size={16} /> {t('Revisar erros')} ({missed.length})
                </button>
              )}
              {!timed && answeredCount < total && (
                <button
                  type="button"
                  onClick={() => openQuestion(questions.findIndex((item) => !answers[item.id]))}
                  className="rounded-2xl border-2 border-amber-200 bg-white px-5 py-3 text-sm font-black text-amber-800 hover:bg-amber-50"
                >
                  {t('Continuar respondendo')}
                </button>
              )}
              {!reviewing && (
                <button
                  type="button"
                  disabled={saving}
                  onClick={restart}
                  className="rounded-2xl border-2 border-amber-200 bg-white px-5 py-3 text-sm font-black text-amber-800 hover:bg-amber-50"
                >
                  {t("Fazer novamente")}
                </button>
              )}
              <button
                type="button"
                onClick={onClose}
                className="rounded-2xl bg-amber-700 px-5 py-3 text-sm font-black text-white hover:bg-amber-800"
              >
                {t("Fechar")}
              </button>
            </PracticeResult>
          ) : (
            <section className="mx-auto max-w-2xl">
              <p className="text-xs font-black uppercase tracking-widest text-amber-600">{t("Questão")} {safeIndex + 1}</p>
              <h3 className={`mt-3 whitespace-pre-line text-slate-900 ${question.question.length > LONG_QUESTION_CHARS ? 'text-lg font-semibold leading-relaxed' : 'text-2xl font-black leading-tight'}`}>{question.question}</h3>
              <div className="mt-6 space-y-3">
                {shuffledOptions.map((option) => {
                  const selected = selectedOption === option;
                  const correct = question.correct_option === option;
                  let className = 'w-full min-h-12 rounded-2xl border-2 px-4 py-3 text-left text-base font-black leading-relaxed transition ';
                  if (!revealed) className += 'border-slate-200 bg-white text-slate-700 hover:border-amber-400 hover:bg-amber-50';
                  else if (correct) className += 'border-emerald-400 bg-emerald-50 text-emerald-800';
                  else if (selected) className += 'border-rose-300 bg-rose-50 text-rose-700';
                  else className += 'border-slate-100 bg-slate-50 text-slate-400';

                  return (
                    <button
                      key={option}
                      type="button"
                      disabled={revealed || saving}
                      onClick={() => void saveAnswer(option)}
                      className={className}
                    >
                      {option}
                    </button>
                  );
                })}
              </div>
              {revealed && (
                <div className={`mt-6 whitespace-pre-line rounded-2xl px-4 py-3 text-sm font-bold leading-relaxed ${isCorrect ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>
                  {reviewing && (
                    <dl className="mb-3 space-y-2 border-b border-current/20 pb-3">
                      <div>
                        <dt className="text-xs uppercase tracking-wide">{t('Resposta anterior')}</dt>
                        <dd>{question.last_selected_option}</dd>
                      </div>
                      <div>
                        <dt className="text-xs uppercase tracking-wide">{t('Resposta correta')}</dt>
                        <dd>{question.correct_option}</dd>
                      </div>
                    </dl>
                  )}
                  {!answered ? t('Você deixou em branco.') : isCorrect ? t('Correto.') : t("Ainda não.")}{' '}
                  {question.explanation}
                  {reviews[question.id] && <p className="mt-2 text-xs">{tf('Próxima revisão em {date}', { date: reviews[question.id] })}</p>}
                </div>
              )}
              {attemptError && (
                <div role="alert" className="mt-3 rounded-2xl bg-amber-50 px-4 py-3 text-xs font-bold text-amber-800">
                  <p>{t("Resposta exibida, mas não entrou nas métricas:")} {attemptError}</p>
                  <button
                    type="button"
                    onClick={() => void saveAnswer(selectedOption)}
                    disabled={saving}
                    className="mt-2 min-h-11 rounded-2xl border-2 border-amber-200 bg-white px-4 text-sm font-black text-amber-800 hover:bg-amber-50 disabled:opacity-50"
                  >
                    {t('Tentar salvar novamente')}
                  </button>
                </div>
              )}
            </section>
          )}
        </main>

        {!showingResult && (
          <footer className="border-t border-slate-200 dialog-sheet px-5 pt-4 pb-[calc(1rem_+_env(safe-area-inset-bottom))] sm:rounded-b-3xl sm:px-7 sm:pb-4">
            <button
              type="button"
              onClick={goNext}
              disabled={!revealed || saving}
              className="flex w-full items-center justify-center gap-2 rounded-2xl bg-amber-700 px-4 py-3 text-sm font-black text-white hover:bg-amber-800 disabled:opacity-40"
            >
              {saving ? t('Salvando resposta')
                : inspecting ? t('Voltar ao resultado')
                : safeIndex + 1 >= total ? t("Ver resultado") : t("Próxima questão")}
              {!saving && !inspecting && safeIndex + 1 < total && <ChevronRight size={17} />}
            </button>
          </footer>
        )}
      </div>
    </div>,
    document.body,
  );
}
