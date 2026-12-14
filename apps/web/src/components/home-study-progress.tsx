'use client';

import Link from 'next/link';
import { useState } from 'react';
import { Flame, Pause, Play, Target } from 'lucide-react';
import { useFocusTimer } from '@/hooks/use-focus-timer';
import { t, tf } from '@/lib/i18n';
import type { StudyMotivation } from '@/lib/api';
import { readingGoalProgress } from '@/lib/daily-reading-goal';
import { formatTimer, getSessionFocusSeconds, getTodaysPomodoroCount } from '@/lib/pomodoro';

const tile = 'app-surface flex min-h-[4.5rem] min-w-0 items-center justify-center gap-1 rounded-xl px-1 py-2 text-center sm:gap-2 sm:px-2';

export function HomeStudyProgress({ streak, motivation }: { streak?: number; motivation: StudyMotivation | null }) {
  const { state, change, storageError } = useFocusTimer();
  const [saved, setSaved] = useState(false);
  const goalLabel = !motivation ? '—' : motivation.daily_reading_goal == null
    ? t('Definir meta')
    : tf(motivation.daily_reading_goal_unit === 'topics' ? '{read}/{goal} tópicos' : '{read}/{goal} partes', {
      read: readingGoalProgress(motivation), goal: motivation.daily_reading_goal,
    });
  const paused = !!state?.sessionId && !state.running;
  const timerLabel = state?.mode === 'break' ? t('Intervalo') : 'Pomodoro';
  const count = state ? getTodaysPomodoroCount(state) : null;
  const timerAction = state?.running ? t('Pausar') : paused ? t('Retomar') : t('Iniciar');
  const TimerIcon = state?.running ? Pause : Play;

  return (
    <section data-home-focus-timer aria-label={t('Seu progresso')} className="mb-4">
      <div className="grid grid-cols-3 gap-1.5 sm:gap-3">
        <Link href="/dashboard" className={tile}>
          <Flame size={15} aria-hidden className="shrink-0 text-orange-600" />
          <span>
            <strong className="block text-sm text-slate-800">{streak ?? '—'}</strong>
            <span className="block text-[11px] font-semibold leading-tight text-slate-600">{t('Dias seguidos')}</span>
          </span>
        </Link>
        <Link href="/dashboard#daily-reading-goal" className={tile}>
          <Target size={15} aria-hidden className="shrink-0 text-emerald-600" />
          <span>
            <strong className="block break-words text-sm text-slate-800">
              {goalLabel}
            </strong>
            <span className="block text-[11px] font-semibold leading-tight text-slate-600">{t('Meta do dia')}</span>
          </span>
        </Link>
        <button
          type="button"
          disabled={!state}
          aria-label={`${timerAction} ${timerLabel}`}
          onClick={() => { if (change('toggle')) setSaved(false); }}
          className={`${tile} disabled:opacity-60 ${state?.running ? 'bg-[var(--surface-tint)] ring-2 ring-inset ring-primary/60' : 'hover:ring-1 hover:ring-inset hover:ring-primary/50'}`}
        >
          <TimerIcon size={15} aria-hidden className="shrink-0 text-primary-dark" />
          <span>
            <strong className="block text-sm tabular-nums text-slate-800">{state ? formatTimer(state.seconds) : '—'}</strong>
            <span className="block text-[11px] font-semibold leading-tight text-slate-600">
              {count ?? '—'} {count === 1 ? 'Pomodoro' : 'Pomodoros'}
            </span>
          </span>
        </button>
      </div>
      {paused && state && (
        <div className="app-surface mt-2 flex flex-wrap items-center justify-between gap-2 rounded-xl px-3 py-2 text-sm">
          <span>{state.mode === 'focus' ? `${formatTimer(getSessionFocusSeconds(state))} ${t('de foco')}` : t('Intervalo pausado')}</span>
          <button
            type="button"
            onClick={() => { if (change('finish')) setSaved(state.mode === 'focus'); }}
            className="min-h-11 rounded-lg bg-primary-light px-3 font-bold text-primary-dark"
          >
            {state.mode === 'focus' ? t('Encerrar e salvar') : t('Encerrar intervalo')}
          </button>
        </div>
      )}
      {saved && <p role="status" className="mt-2 text-xs font-semibold text-slate-600">{t('Tempo de foco registrado.')}</p>}
      {storageError && <p role="alert" className="mt-2 text-xs text-rose-700">{t('Não foi possível salvar o Pomodoro neste navegador.')}</p>}
    </section>
  );
}
