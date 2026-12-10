'use client';

import { useEffect, useState } from 'react';
import { Target } from 'lucide-react';
import Link from 'next/link';
import { api, type StudyMotivation } from '@/lib/api';
import { readingGoalProgress } from '@/lib/daily-reading-goal';
import { t, tf } from '@/lib/i18n';

export interface ReadingGoalState {
  goal: number;
  unit: 'parts' | 'topics';
  read: number;
  reached: boolean;
  /** True only when the goal was crossed in this reading session. */
  justReached: boolean;
}

/**
 * Today's reading goal as seen from inside a lesson.
 *
 * The server counts a part the first time the reader moves past it, measured
 * from the furthest part ever reached in this topic. The badge mirrors that
 * from the same `maxStep`, so it moves on every "Próximo" without a request.
 */
export function useReadingGoal(maxStep: number): ReadingGoalState | null {
  const [initialMax] = useState(maxStep);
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
  const read = readingGoalProgress(base, maxStep - initialMax);
  const goal = base.daily_reading_goal;
  const reached = read >= goal;
  return { goal, unit: base.daily_reading_goal_unit ?? 'parts', read, reached,
    justReached: reached && readingGoalProgress(base) < goal };
}

export function ReadingGoalBadge({ goal, className = '' }: { goal: ReadingGoalState | null; className?: string }) {
  if (!goal) return null;
  const label = goal.reached
    ? goal.justReached
      ? t('Meta do dia batida! 🎉')
      : t('Meta do dia batida')
    : goal.unit === 'topics'
      ? tf('Meta do dia: {read}/{goal} tópicos', { read: goal.read, goal: goal.goal })
      : tf('Meta do dia: {read}/{goal}', { read: goal.read, goal: goal.goal });
  return (
    <Link href="/dashboard#daily-reading-goal" title={t('Alterar meta diária no dashboard')}>
      <span
        role="status"
        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[0.7rem] font-black normal-case tracking-normal ${
          goal.reached ? 'bg-emerald-100 text-emerald-700' : 'bg-sky-50 text-sky-700'
        } ${className}`}
      >
        <Target size={12} aria-hidden />
        {label}
      </span>
    </Link>
  );
}
