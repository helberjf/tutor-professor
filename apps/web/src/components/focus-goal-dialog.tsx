'use client';

import { useState } from 'react';
import { createPortal } from 'react-dom';
import { Target } from 'lucide-react';

import { t } from '@/lib/i18n';

/**
 * Asked before a focus pomodoro starts: one concrete line about what these
 * minutes are for. A goal you can check at the end is much harder to drift
 * away from than "study a bit".
 */
export function FocusGoalDialog({ onStart, onCancel }: { onStart: (goal: string) => void; onCancel: () => void }) {
  const [goal, setGoal] = useState('');

  return createPortal(
    <div
      className="fixed inset-0 z-[80] flex items-end justify-center bg-slate-950/60 p-3 sm:items-center"
      role="dialog"
      aria-modal="true"
      aria-labelledby="focus-goal-title"
      onKeyDown={(event) => {
        if (event.key === 'Escape') onCancel();
      }}
    >
      <form
        className="dialog-sheet w-full max-w-md rounded-3xl p-5 shadow-2xl"
        onSubmit={(event) => {
          event.preventDefault();
          onStart(goal);
        }}
      >
        <h2 id="focus-goal-title" className="flex items-center gap-2 text-lg font-black text-slate-900">
          <Target size={18} className="text-sky-600" aria-hidden />
          {t('O que você vai fazer nestes 25 minutos?')}
        </h2>
        <p className="mt-1 text-sm font-semibold text-slate-500">
          {t('Algo que dê para conferir no fim. Ex.: ler as partes 6 a 10 de IAM.')}
        </p>
        <input
          autoFocus
          value={goal}
          maxLength={200}
          onChange={(event) => setGoal(event.target.value)}
          aria-label={t('Objetivo do pomodoro')}
          className="mt-3 min-h-11 w-full rounded-xl border-2 border-slate-200 bg-white px-3 text-sm font-semibold text-slate-700"
        />
        <p className="mt-2 text-xs font-semibold text-slate-400">
          {t('Durante o foco, o app conta quantas vezes você sai da tela. A lâmpada guarda pensamentos para depois.')}
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="submit"
            disabled={!goal.trim()}
              title={goal.trim() ? undefined : t('Escreva o que você vai estudar.')}
            className="min-h-11 flex-1 rounded-xl bg-sky-600 px-4 text-sm font-black text-white hover:bg-sky-700 disabled:opacity-50"
          >
            {t('Começar foco')}
          </button>
          <button
            type="button"
            onClick={() => onStart('')}
            className="min-h-11 rounded-xl border-2 border-slate-200 px-3 text-sm font-bold text-slate-600 hover:border-primary hover:text-primary"
          >
            {t('Sem objetivo')}
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="min-h-11 rounded-xl px-3 text-sm font-bold text-slate-500 hover:bg-slate-100"
          >
            {t('Cancelar')}
          </button>
        </div>
      </form>
    </div>,
    document.body,
  );
}
