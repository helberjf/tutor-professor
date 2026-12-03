'use client';

import { useEffect, useState } from 'react';
import { Target } from 'lucide-react';

import { api } from '@/lib/api';
import { t, tf } from '@/lib/i18n';

export interface ReadingGoalState {
  goal: number;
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
  const [base, setBase] = useState<{ goal: number; read: number } | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .getStudyMotivation()
      .then((state) => {
        if (!cancelled && state.daily_reading_goal) {
          setBase({ goal: state.daily_reading_goal, read: state.reading_parts_today });
        }
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  if (!base) return null;
  const read = base.read + Math.max(0, maxStep - initialMax);
  const reached = read >= base.goal;
  return { goal: base.goal, read, reached, justReached: reached && base.read < base.goal };
}

export function ReadingGoalBadge({ goal, className = '' }: { goal: ReadingGoalState | null; className?: string }) {
  if (!goal) return null;
  const label = goal.reached
    ? goal.justReached
      ? t('Meta do dia batida! 🎉')
      : t('Meta do dia batida')
    : tf('Meta do dia: {read}/{goal}', { read: goal.read, goal: goal.goal });
  return (
    <span
      role="status"
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[0.7rem] font-black normal-case tracking-normal ${
        goal.reached ? 'bg-emerald-100 text-emerald-700' : 'bg-sky-50 text-sky-700'
      } ${className}`}
    >
      <Target size={12} aria-hidden />
      {label}
    </span>
  );
}
