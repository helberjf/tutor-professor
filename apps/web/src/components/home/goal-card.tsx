import type { CSSProperties } from 'react';
import Link from 'next/link';
import { Check } from 'lucide-react';

import type { StudyMotivation } from '@/lib/api';
import { dailyGoalProgress } from '@/lib/daily-reading-goal';
import { homeWeek, weekdayInitial } from '@/lib/home-today';
import { t, tf } from '@/lib/i18n';

const GOAL_HREF = '/dashboard#daily-reading-goal';

/** Today's goal in a ring, and the days of this week that had study. */
export function GoalCard({ motivation }: {
  /** undefined while it loads, null when the server did not answer. */
  motivation: StudyMotivation | null | undefined;
}) {
  if (motivation === null) return null;
  if (motivation === undefined) {
    return (
      <div className="home-panel grid content-between gap-4" aria-hidden="true">
        <span className="home-skeleton h-6 w-32" />
        <span className="home-skeleton h-24 w-full" />
        <span className="home-skeleton h-14 w-full" />
      </div>
    );
  }

  const goal = motivation.daily_reading_goal;
  const done = dailyGoalProgress(motivation);
  const percent = goal ? Math.min(100, Math.round((done / goal) * 100)) : 0;
  const left = goal ? Math.max(0, goal - done) : 0;
  const amount = tf('{done} de {goal} {unit}', { done, goal: goal ?? 0, unit: goal === 1 ? t('tópico') : t('tópicos') });
  const week = homeWeek(motivation);

  return (
    <section aria-labelledby="home-goal" className="home-panel home-goal">
      <div className="home-panel-head">
        <h2 id="home-goal" className="home-heading">{t('Meta diária')}</h2>
        {goal ? <Link href={GOAL_HREF} className="home-link">{t('Editar meta')}</Link> : null}
      </div>
      {goal ? (
        <div className="home-goal-body">
          <div
            className="home-ring"
            role="progressbar"
            aria-label={t('Meta do dia')}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={percent}
            aria-valuetext={amount}
            style={{ '--value': `${percent}%` } as CSSProperties}
          >
            <strong>{`${percent}%`}</strong>
          </div>
          <div className="min-w-0">
            <p className="font-bold">{amount}</p>
            <p className="home-small home-soft">
              {left === 0
                ? t('Meta de hoje batida!')
                : left === 1 ? t('Falta 1 tópico para bater a meta de hoje.') : tf('Faltam {count} tópicos para bater a meta de hoje.', { count: left })}
            </p>
          </div>
        </div>
      ) : (
        <div className="home-goal-body home-goal-empty">
          <p className="home-soft">{t('Escolha quantos tópicos quer estudar por dia.')}</p>
          <Link href={GOAL_HREF} className="home-button-quiet">{t('Definir a meta do dia')}</Link>
        </div>
      )}
      <div
        className="home-week"
        role="img"
        aria-label={tf('Estudou {count} de 7 dias nesta semana', { count: week.filter((day) => day.studied).length })}
      >
        {week.map((day) => (
          <span key={day.date} data-studied={day.studied || undefined} data-today={day.today || undefined}>
            {weekdayInitial(day.date)}
            <i>{day.studied ? <Check size={16} strokeWidth={2.5} /> : null}</i>
          </span>
        ))}
      </div>
    </section>
  );
}
