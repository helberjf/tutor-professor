'use client';

import Link from 'next/link';
import { Suspense, useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { ArrowLeft, CheckCircle2, ChevronRight, Star, Trophy, XCircle } from 'lucide-react';

import { StatusCard } from '@/components/status-card';
import { ApiError, api, type Quiz, type QuizSubmitResponse } from '@/lib/api';
import { formatQuestionPrompt } from '@/lib/question-format';
import { useRequireAuth } from '@/hooks/use-require-auth';
import { t, tf } from '@/lib/i18n';

export default function QuizPage() {
  return (
    <Suspense
      fallback={
        <StatusCard
          tone="loading"
          title={t("Preparando o quiz")}
          message={t("O tutor está separando as perguntas de hoje e as estrelas da pontuação.")}
          secondaryHref="/"
          secondaryLabel={t("Voltar ao início")}
        />
      }
    >
      <QuizPageContent />
    </Suspense>
  );
}

function QuizPageContent() {
  const authState = useRequireAuth();
  const searchParams = useSearchParams();
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  // What was answered first on this question: it is what counts, however many
  // times the student tries again to get it right.
  const [firstOption, setFirstOption] = useState<string | null>(null);
  const [score, setScore] = useState(0);
  const [answeredQuestions, setAnsweredQuestions] = useState<Record<number, {
    question_number: number;
    question: string;
    selected_option: string;
    correct: boolean;
  }>>({});
  const [finished, setFinished] = useState(false);
  const [savingResult, setSavingResult] = useState(false);
  const [submitMessage, setSubmitMessage] = useState<QuizSubmitResponse | null>(null);

  const shuffledOptionsMap = useMemo<Record<number, string[]>>(() => {
    if (!quiz) return {};
    return Object.fromEntries(
      quiz.questions.map((q, i) => [i, [...q.options].sort(() => Math.random() - 0.5)])
    );
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [quiz?.id]);

  const loadQuiz = useCallback(async () => {
    setLoading(true);
    try {
      const lessonIdParam = searchParams.get('lessonId');
      const lessonId = lessonIdParam ? Number(lessonIdParam) : undefined;
      const data = await api.getTodayQuiz(Number.isFinite(lessonId) ? lessonId : undefined);
      setQuiz(data);
      setCurrentIndex(0);
      setSelectedOption(null);
      setFirstOption(null);
      setScore(0);
      setAnsweredQuestions({});
      setFinished(false);
      setSubmitMessage(null);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(t("Não foi possível carregar o quiz.")));
    } finally {
      setLoading(false);
    }
  }, [searchParams]);

  useEffect(() => {
    void loadQuiz();
  }, [loadQuiz]);

  async function handleNext() {
    if (!quiz || !selectedOption) {
      return;
    }

    const question = quiz.questions[currentIndex];
    const counted = firstOption ?? selectedOption;
    const correct = counted === question.correct_option;
    const nextScore = correct ? score + 1 : score;
    const answer = {
      question_number: currentIndex + 1,
      question: question.question,
      selected_option: counted,
      correct,
    };
    const allAnswers = [...Object.values(answeredQuestions), answer].sort(
      (left, right) => left.question_number - right.question_number,
    );
    setAnsweredQuestions((current) => ({ ...current, [question.id]: answer }));
    setScore(nextScore);

    if (currentIndex < quiz.questions.length - 1) {
      setCurrentIndex((value) => value + 1);
      setSelectedOption(null);
      setFirstOption(null);
      return;
    }

    setSavingResult(true);
    try {
      const response = await api.submitQuiz({
        lesson_id: quiz.lesson_id,
        score: nextScore,
        total_questions: quiz.questions.length,
        answers: allAnswers,
      });
      setSubmitMessage(response);
      setFinished(true);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(t("Não foi possível salvar o resultado do quiz.")));
    } finally {
      setSavingResult(false);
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

  if (loading) {
    return (
      <StatusCard
        tone="loading"
        title={t("Preparando o quiz")}
        message={t("O tutor está separando as perguntas de hoje e as estrelas da pontuação.")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (error?.isUnconfigured) {
    return (
      <StatusCard
        tone="offline"
        title={t("Tutor temporariamente indisponível")}
        message={t("Não foi possível carregar os quizzes agora. Tente novamente em instantes.")}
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
        title={t("O quiz não conseguiu se conectar")}
        message={t("Não foi possível carregar o quiz agora. Tente novamente em instantes.")}
        primaryAction={
          <button onClick={() => void loadQuiz()} className="app-button bg-brand-orange hover:bg-secondary-dark">
            {t("Tentar de novo")}
          </button>
        }
        secondaryHref="/offline"
        secondaryLabel={t("Trocar conexão")}
      />
    );
  }

  if (error) {
    return (
      <StatusCard
        tone="error"
        title={t("O quiz se enrolou")}
        message={error.message}
        primaryAction={
          <button onClick={() => void loadQuiz()} className="app-button bg-brand-pink hover:bg-pink-500">
            {t("Recarregar quiz")}
          </button>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (!quiz || quiz.questions.length === 0) {
    return (
      <StatusCard
        tone="empty"
        title={t("Ainda não há quiz")}
        message={t("Não encontramos perguntas de quiz. Adicione o conteúdo do quiz e volte depois.")}
        secondaryHref="/lesson"
        secondaryLabel={t("Ir para a lição")}
      />
    );
  }

  if (finished) {
    const total = quiz.questions.length;
    const percentage = Math.round((score / total) * 100);
    const stars = percentage === 100 ? 3 : percentage >= 60 ? 2 : 1;

    return (
      <main className="min-h-screen px-4 py-6 md:px-10 md:py-12">
        <div className="mx-auto max-w-3xl">
          <div className="app-surface border-secondary/60 p-6 text-center md:p-10">
            <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-secondary-light md:h-28 md:w-28">
              <Trophy className="text-secondary-dark" size={54} />
            </div>
            <h1 className="mt-5 text-3xl font-black text-slate-800 md:mt-6 md:text-5xl">{t("Quiz completo!")}</h1>
            <p className="mt-4 text-lg text-slate-600 md:text-2xl">
              {score === 1 ? tf('Você acertou 1 de {total}.', { total }) : tf('Você acertou {score} de {total}.', { score, total })}
            </p>
            <div className="mt-6 flex justify-center gap-2">
              {Array.from({ length: 3 }, (_, index) => (
                <Star
                  key={index}
                  className={index < stars ? 'fill-secondary text-secondary-dark' : 'text-slate-300'}
                  size={34}
                />
              ))}
            </div>
            <p className="mx-auto mt-6 max-w-xl text-lg leading-8 text-slate-600 md:text-xl md:leading-9">
              {submitMessage?.encouragement || buildFallbackMessage(percentage)}
            </p>
            <div className="mt-8 flex flex-col items-center justify-center gap-4 sm:flex-row">
              <Link href="/review" className="app-button bg-primary-dark hover:bg-primary-dark">
                {t("Praticar revisão de frases")}
              </Link>
              <Link
                href="/"
                className="rounded-full border-2 border-slate-200 px-5 py-3.5 text-base font-bold text-slate-600 transition hover:border-primary hover:text-primary md:px-6 md:py-4 md:text-lg"
              >
                {t("Voltar ao início")}
              </Link>
            </div>
          </div>
        </div>
      </main>
    );
  }

  const question = quiz.questions[currentIndex];
  const isCorrect = selectedOption === question.correct_option;
  const formattedQuestion = formatQuestionPrompt(question.question);

  return (
    <main className="min-h-screen px-4 py-6 md:px-10 md:py-12">
      <div className="mx-auto max-w-4xl">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <Link href="/" className="inline-flex min-h-11 items-center gap-2 text-base font-bold text-primary-dark hover:text-primary md:text-lg">
            <ArrowLeft size={22} /> {t("Voltar")}
          </Link>
          <p className="app-tag">
            {tf('Pergunta {number} de {total}', { number: currentIndex + 1, total: quiz.questions.length })}
          </p>
        </div>

        <div className="app-surface border-secondary/50 p-5 md:p-10">
          <p className="app-tag">{t("Hora do quiz")}</p>
          {formattedQuestion.focusText ? (
            <div className="mt-4 space-y-3 md:mt-5 md:space-y-4">
              <p className="text-lg font-black leading-8 text-slate-600 md:text-2xl md:leading-10">
                {formattedQuestion.prompt}
              </p>
              <h1 className="text-3xl font-black leading-tight text-slate-800 md:text-5xl">
                {formattedQuestion.focusText}
              </h1>
            </div>
          ) : (
            <h1 className="mt-4 text-3xl font-black leading-tight text-slate-800 md:mt-5 md:text-5xl">
              {question.question}
            </h1>
          )}
          <div className="mt-6 grid gap-4 md:mt-8">
            {(shuffledOptionsMap[currentIndex] ?? question.options).map((option) => {
              const isChosen = selectedOption === option;
              const optionClass = !selectedOption
                ? 'border-slate-200 hover:border-secondary hover:bg-secondary-light'
                : option === question.correct_option
                  ? 'border-accent bg-accent-light text-accent-dark'
                  : isChosen
                    ? 'border-brand-pink bg-rose-50 text-rose-700'
                    : 'border-slate-200 opacity-70';

              return (
                <button
                  key={option}
                  onClick={() => { setSelectedOption(option); setFirstOption((current) => current ?? option); }}
                  disabled={Boolean(selectedOption)}
                  className={`rounded-[1.25rem] border-2 px-4 py-3.5 text-left text-lg font-bold transition md:rounded-[1.5rem] md:px-5 md:py-4 md:text-2xl ${optionClass}`}
                >
                  {option}
                </button>
              );
            })}
          </div>

          {selectedOption ? (
            <div className="mt-6 rounded-[1.25rem] bg-slate-50 p-4 md:rounded-[1.5rem] md:p-6">
              <div className="flex items-center gap-3">
                {isCorrect ? (
                  <CheckCircle2 className="text-accent-dark" size={32} />
                ) : (
                  <XCircle className="text-rose-600" size={32} />
                )}
                <p className={`text-xl font-black md:text-2xl ${isCorrect ? 'text-accent-dark' : 'text-rose-600'}`}>
                  {isCorrect ? 'Acertou!' : t("Boa tentativa!")}
                </p>
              </div>
              <p className="mt-4 text-base leading-7 text-slate-700 md:text-xl md:leading-9">{question.explanation}</p>
              {!isCorrect && (
                <p className="mt-3 text-sm font-semibold text-slate-600">{t('Você pode tentar de novo. A pontuação conta a primeira resposta.')}</p>
              )}
              <div className="mt-6 flex flex-wrap gap-3">
              {!isCorrect && (
                <button
                  type="button"
                  onClick={() => setSelectedOption(null)}
                  disabled={savingResult}
                  className="min-h-12 rounded-full border-2 border-slate-300 bg-white px-5 font-black text-slate-700 active:scale-[0.98]"
                >
                  {t('Tentar de novo')}
                </button>
              )}
              <button
                onClick={() => void handleNext()}
                disabled={savingResult}
                className="app-button bg-secondary-dark hover:bg-secondary"
              >
                {currentIndex < quiz.questions.length - 1 ? t("Próxima pergunta") : savingResult ? t('Salvando') : t("Ver minha pontuação")}
                <ChevronRight className="ml-2" size={20} />
              </button>
              </div>
            </div>
          ) : (
            <p className="mt-6 text-base font-semibold text-slate-600">
              {t("Escolha uma resposta para liberar a explicação.")}
            </p>
          )}
        </div>
      </div>
    </main>
  );
}

function buildFallbackMessage(percentage: number) {
  if (percentage === 100) {
    return t("Trabalho incrível! Todas as respostas foram certeiras.");
  }
  if (percentage >= 60) {
    return t("Muito bem! Você lembrou bastante coisa. Um pouco de revisão vai te deixar ainda melhor.");
  }
  return t("Bom esforço! Revise as frases mais uma vez e volte para tentar de novo.");
}
