'use client';

import { useEffect, useState } from 'react';
import { Target } from 'lucide-react';
import Link from 'next/link';
import { api, type StudyMotivation } from '@/lib/api';
import { dailyGoalProgress } from '@/lib/daily-reading-goal';
import { t, tf } from '@/lib/i18n';

export interface ReadingGoalState {
  goal: number;
  done: number;
}

/** Today's goal as seen from inside a lesson: finishing the lesson counts one topic. */
export function useReadingGoal(): ReadingGoalState | null {
  const [base, setBase] = useState<StudyMotivation | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .getStudyMotivation()
      .then((state) => {
        if (!cancelled && state.daily_reading_goal) {
          setBase(state);
        }
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  if (!base || !base.daily_reading_goal) return null;
  return { goal: base.daily_reading_goal, done: dailyGoalProgress(base) };
}

export function ReadingGoalBadge({ goal, className = '' }: { goal: ReadingGoalState | null; className?: string }) {
  if (!goal) return null;
  const reached = goal.done >= goal.goal;
  const label = reached
    ? t('Meta do dia batida')
    : goal.goal === 1
      ? tf('Meta do dia: {read}/1 tópico', { read: goal.done })
      : tf('Meta do dia: {read}/{goal} tópicos', { read: goal.done, goal: goal.goal });
  return (
    <Link href="/dashboard#daily-reading-goal" title={t('Alterar meta diária no dashboard')}>
      <span
        role="status"
        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[0.7rem] font-black normal-case tracking-normal ${
          reached ? 'bg-emerald-100 text-emerald-700' : 'bg-sky-50 text-sky-700'
        } ${className}`}
      >
        <Target size={12} aria-hidden />
        {label}
      </span>
    </Link>
  );
}
