'use client';

import type { ReactNode } from 'react';
import { Check, Minus, Trophy, X } from 'lucide-react';

import { t, tf } from '@/lib/i18n';
import type { PracticeQuestion } from './PracticeQuestionsModal';

/**
 * The end of a simulado: how it went, what to review, and every question one tap
 * away. The percentage counts only what was answered, because the student may
 * open the result halfway through; blanks are shown on their own.
 */
export function PracticeResult({
  title, topicTitle, questions, answers, reviewing, unsaved, timing, onOpenQuestion, children,
}: {
  title: string;
  topicTitle: string;
  questions: PracticeQuestion[];
  answers: Record<number, string>;
  reviewing: boolean;
  /** Question ids whose answer never reached the server. */
  unsaved: Record<number, string>;
  timing: string;
  onOpenQuestion: (position: number) => void;
  /** The actions, right under the numbers. */
  children: ReactNode;
}) {
  const unsavedCount = Object.keys(unsaved).length;
  const total = questions.length;
  const answered = questions.filter((item) => answers[item.id]).length;
  const right = questions.filter((item) => answers[item.id] === item.correct_option).length;
  const wrong = answered - right;
  const percent = answered > 0 ? Math.round((right / answered) * 100) : 0;

  const missesByTopic = new Map<string, number>();
  for (const item of questions) {
    if (!item.topicTitle || !answers[item.id] || answers[item.id] === item.correct_option) continue;
    missesByTopic.set(item.topicTitle, (missesByTopic.get(item.topicTitle) ?? 0) + 1);
  }
  const topicsToReview = [...missesByTopic].sort((left, second) => second[1] - left[1]);

  const verdict = answered < total
    ? tf('Resultado parcial: faltam {count} de {total} questões.', { count: total - answered, total })
    : reviewing && wrong === 0
      ? t('Você corrigiu todos os erros desta rodada!')
      : percent >= 90
        ? tf('Excelente desempenho! Você está com uma base muito sólida em {topic}.', { topic: topicTitle })
        : percent >= 70
          ? tf('Bom desempenho em {topic}! Revise os erros para fechar o que falta.', { topic: topicTitle })
          : tf('Vale reler {topic} e depois refazer as questões que você errou.', { topic: topicTitle });

  const cards = [
    { label: t('Respondidas'), value: `${answered}/${total}`, tone: 'border-slate-200 bg-slate-50 text-slate-800' },
    { label: t('Acertos'), value: right, tone: 'border-emerald-200 bg-emerald-50 text-emerald-800' },
    { label: t('Erros'), value: wrong, tone: 'border-rose-200 bg-rose-50 text-rose-800' },
    { label: t('Aproveitamento'), value: `${percent}%`, tone: 'border-amber-200 bg-amber-50 text-amber-800' },
  ];

  return (
    <section className="mx-auto max-w-2xl text-center">
      <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-amber-50 text-amber-700">
        <Trophy size={34} aria-hidden />
      </div>
      <h3 className="mt-4 text-2xl font-black text-slate-900">{title}</h3>
      <p className="mt-2 text-sm font-bold text-slate-600">{verdict}</p>
      {timing && <p role="status" className="mt-2 text-sm font-bold text-slate-500">{timing}</p>}
      {unsavedCount > 0 && (
        <p role="alert" className="mt-3 rounded-2xl bg-amber-50 px-4 py-3 text-sm font-bold text-amber-800">
          {tf('Respostas que não foram salvas: {count}. Abra a questão marcada para tentar de novo.', { count: unsavedCount })}
        </p>
      )}

      <dl className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {cards.map(({ label, value, tone }) => (
          <div key={label} className={`flex flex-col rounded-2xl border-2 px-2 py-3 ${tone}`}>
            <dt className="text-xs font-black">{label}</dt>
            <dd className="mt-1 text-2xl font-black tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>

      <div className="mt-6 flex flex-col flex-wrap justify-center gap-2 sm:flex-row">{children}</div>

      {topicsToReview.length > 0 && (
        <div className="mt-8 text-left">
          <h4 className="text-sm font-black text-slate-700">{t('O que revisar')}</h4>
          <ul className="mt-2 space-y-2">
            {topicsToReview.map(([topic, count]) => (
              <li key={topic} className="flex items-center justify-between gap-3 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-800">
                <span className="min-w-0 break-words">{topic}</span>
                <span className="shrink-0">{tf('Erros: {count}', { count })}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-8 text-left">
        <h4 className="text-sm font-black text-slate-700">{t('Visão geral por questão (toque para abrir)')}</h4>
        <div className="mt-3 grid grid-cols-5 gap-2 sm:grid-cols-8">
          {questions.map((item, position) => {
            const answer = answers[item.id];
            const correct = answer === item.correct_option;
            const Icon = !answer ? Minus : correct ? Check : X;
            const state = !answer ? t('em branco') : unsaved[item.id] ? t('não salva') : correct ? t('certa') : t('errada');
            const tone = !answer
              ? 'border-slate-200 bg-white text-slate-600'
              : correct
                ? 'border-emerald-700 bg-emerald-700 text-white hover:bg-emerald-800'
                : 'border-rose-700 bg-rose-700 text-white hover:bg-rose-800';
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onOpenQuestion(position)}
                aria-label={tf('Questão {number}: {state}', { number: position + 1, state })}
                className={`flex min-h-11 items-center justify-center gap-1 rounded-xl border-2 text-sm font-black tabular-nums ${tone} ${unsaved[item.id] ? 'ring-4 ring-amber-400' : ''}`}
              >
                {position + 1}
                <Icon size={13} aria-hidden />
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
}
