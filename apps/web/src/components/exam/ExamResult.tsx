'use client';

import { useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';

import { formatClock } from '@/components/questions/use-countdown';
import type { ExamAttemptResult } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { ExamGenerationForm } from './ExamGenerationForm';

/**
 * The result screen. The percentage is the headline: it is the number that tells
 * you whether you are ready, which is the whole reason to sit a simulado.
 */
export function ExamResult({ result, onClose }: { result: ExamAttemptResult; onClose: () => void }) {
  const { attempt, exam, review } = result;
  const [showReview, setShowReview] = useState(false);
  const percent = attempt.score_percent ?? 0;
  const passed = attempt.passed ?? false;
  const missed = review.filter((item) => !item.correct);
  const blank = missed.filter((item) => item.selected_options.length === 0).length;
  const domains = Object.entries(attempt.domain_breakdown ?? {});
  // A single "Geral" bucket says nothing the headline has not already said.
  const showDomains = domains.length > 1;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="exam-result-title"
      className="fixed inset-0 z-50 flex min-h-[100dvh] items-stretch justify-center bg-slate-950/85 sm:items-center sm:p-6"
    >
      <div className="flex min-h-[100dvh] w-full max-w-3xl flex-col dialog-sheet text-slate-900 shadow-2xl sm:min-h-0 sm:max-h-[92dvh] sm:rounded-3xl">
        <main className="flex-1 overflow-y-auto px-5 pb-8 pt-[calc(2rem_+_env(safe-area-inset-top))] sm:px-8 sm:pt-8">
          <section className="text-center">
            <p className="text-sm font-bold text-slate-600">{exam.name}</p>
            <p className="mt-2 text-sm font-bold text-indigo-700">{t(attempt.mode === 'competition' ? 'Prova estilo concurso' : 'Prova normal')}</p>
            <p
              id="exam-result-title"
              className={`mt-3 text-6xl font-black tabular-nums ${passed ? 'text-emerald-700' : 'text-amber-700'}`}
            >
              {percent}%
            </p>
            <p className="mt-2 text-lg font-black text-slate-700">
              {tf('{correct} de {total} corretas', { correct: attempt.correct_count, total: attempt.question_count })}
            </p>
            {blank > 0 && (
              <p className="mt-1 text-sm font-semibold text-slate-600">
                {blank === 1 ? t('1 em branco, contada como erro') : tf('{count} em branco, contadas como erro', { count: blank })}
              </p>
            )}
            <p className={`mt-3 inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-black ${
              passed ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
            }`}
            >
              {passed ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
              {passed
                ? tf('Atingiu a meta de {percent}%', { percent: exam.passing_percent })
                : tf('Abaixo da meta de {percent}%', { percent: exam.passing_percent })}
            </p>
            {attempt.duration_seconds !== null && (
              <p className="mt-3 text-sm font-bold text-slate-500">
                {t("Tempo usado:")} {formatClock(attempt.duration_seconds)}{attempt.duration_minutes != null && <> {t('de')} {formatClock(attempt.duration_minutes * 60)}</>}
              </p>
            )}
          </section>

          <ExamGenerationForm examId={exam.id} mistakesCount={missed.length} attemptId={attempt.id} />

          {showDomains && (
            <section className="mt-8">
              <h3 className="text-base font-black text-slate-800">{t("Por assunto")}</h3>
              <div className="mt-3 space-y-3">
                {domains.map(([name, counts]) => {
                  const domainPercent = counts.total > 0 ? Math.round((counts.correct / counts.total) * 100) : 0;
                  return (
                    <div key={name}>
                      <div className="flex items-baseline justify-between gap-3 text-sm font-bold">
                        <span className="text-slate-700">{name}</span>
                        <span className="tabular-nums text-slate-500">
                          {counts.correct}/{counts.total} · {domainPercent}%
                        </span>
                      </div>
                      <div className="mt-1 h-2 w-full rounded-full bg-slate-100">
                        <div
                          className={`h-2 rounded-full ${domainPercent >= exam.passing_percent ? 'bg-emerald-700' : 'bg-amber-700'}`}
                          style={{ width: `${domainPercent}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>
          )}

          {missed.length > 0 && (
            <section className="mt-8">
              <button
                type="button"
                onClick={() => setShowReview((value) => !value)}
                className="w-full rounded-2xl border-2 border-slate-200 px-4 py-3 text-sm font-black text-slate-700 hover:bg-slate-50"
              >
                {showReview ? t('Ocultar') : missed.length === 1 ? t('Revisar a que errei') : tf('Revisar as {count} que errei', { count: missed.length })}
              </button>

              {showReview && (
                <div className="mt-4 space-y-4">
                  {missed.map((item) => (
                    <article key={item.question.id} className="rounded-2xl border-2 border-slate-100 p-4">
                      <p className="text-sm font-bold text-slate-600">
                        {item.question.domain}
                      </p>
                      <p className="mt-2 whitespace-pre-line break-words font-bold text-slate-800">{item.question.question}</p>
                      {item.selected_options.length > 0 ? (
                        <p className="mt-3 text-sm font-bold text-rose-600">
                          {t("Você marcou:")} {item.selected_options.join(' · ')}
                        </p>
                      ) : (
                        <p className="mt-3 text-sm font-bold text-rose-700">{t("Você deixou em branco.")}</p>
                      )}
                      <p className="mt-1 text-sm font-bold text-emerald-700">
                        {t("Correta:")} {item.question.correct_options.join(' · ')}
                      </p>
                      <p className="mt-3 leading-relaxed text-slate-600">{item.question.explanation}</p>
                      {Object.entries(item.question.option_explanations ?? {}).length > 0 && <dl className="mt-3 space-y-2 text-sm">{Object.entries(item.question.option_explanations).map(([option, reason]) => <div key={option}><dt className="font-bold text-slate-800">{option}</dt><dd className="text-slate-600">{reason}</dd></div>)}</dl>}
                      {item.question.source_excerpt && <blockquote className="mt-3 border-l-4 border-indigo-200 pl-3 text-sm text-slate-600"><p className="font-bold">{t('Trecho do material de apoio')}</p>{item.question.source_excerpt}</blockquote>}
                      {item.question.reference_url && (
                        <a
                          href={item.question.reference_url}
                          target="_blank"
                          rel="noreferrer"
                          className="mt-2 inline-flex min-h-11 items-center text-sm font-black text-indigo-700 underline"
                        >
                          {t("Ver documentação")}
                        </a>
                      )}
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}
        </main>

        <footer className="border-t border-slate-200 px-5 pt-4 pb-[calc(1rem_+_env(safe-area-inset-bottom))] sm:rounded-b-3xl sm:px-7 sm:pb-4">
          <button
            type="button"
            onClick={onClose}
            className="min-h-12 w-full rounded-2xl bg-indigo-600 px-4 font-black text-white hover:bg-indigo-700"
          >
            {t("Voltar aos simulados")}
          </button>
        </footer>
      </div>
    </div>
  );
}
