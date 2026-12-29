import Link from 'next/link';
import type { CSSProperties } from 'react';
import { ArrowRight, Languages, Library } from 'lucide-react';

import type { StudyMotivation } from '@/lib/api';
import { dailyGoalProgress } from '@/lib/daily-reading-goal';
import type { HomeDestination, HomeHeadline } from '@/lib/home-today';
import { t, tf } from '@/lib/i18n';

/** The first block: how far the student is, and the three ways to keep going. */
export function ContinueCard({ headline, resumeDestination, action, motivation }: {
  headline: HomeHeadline;
  motivation: StudyMotivation | null | undefined;
  resumeDestination: HomeDestination | null;
  /** What to open when there is nothing to continue. */
  action: (HomeDestination & { title: string }) | null;
}) {
  const primary = resumeDestination ? { ...resumeDestination, title: t('Continuar de onde parou') } : action;
  // The API answers "Matéria — tópico". The headline already says the subject.
  const label = primary?.label ?? '';
  const [subject, ...topic] = label.split(' — ');
  const place = headline.rest?.includes(subject) ? topic.join(' — ') : label;
  const goal = motivation?.daily_reading_goal;
  const goalDone = motivation ? dailyGoalProgress(motivation) : 0;

  return (
    <section aria-label={t('Seu dia de estudo')} className="home-hero home-enter" data-home-today>
      <div>
        {headline.percent ? (
          <h2 className="home-hero-title">
            <span>{headline.lead}</span> <strong>{headline.percent}</strong> <span title={headline.rest}>{headline.rest}</span>
          </h2>
        ) : (
          <h2 className="home-hero-title"><span>{headline.lead}</span></h2>
        )}
        <p>{headline.note}</p>
        {headline.bar && (
          <div className="home-hero-progress">
            <div>
              <div className="home-hero-track" aria-hidden="true"><span style={{ width: `${headline.bar.percent}%` }} /></div>
              <p className="home-small home-soft">{headline.bar.done}</p>
            </div>
            {goal ? (
              <p
                className="home-mini-goal"
                style={{ '--value': `${Math.min(100, Math.round((goalDone / goal) * 100))}%` } as CSSProperties}
              >
                <i aria-hidden="true" />
                <span>
                  <span className="max-[359px]:sr-only">{t('Meta')} </span>
                  <strong>{tf('{done}/{goal}', { done: goalDone, goal })}</strong> {goal === 1 ? t('tópico') : t('tópicos')}
                </span>
              </p>
            ) : null}
          </div>
        )}
      </div>
      <div className="home-hero-actions">
        {primary && (
          <Link href={primary.href} className="home-hero-button home-hero-button-main">
            <span className="min-w-0">
              {primary.title}
              {place && <small title={place}>{place}</small>}
            </span>
            <ArrowRight size={16} aria-hidden />
          </Link>
        )}
        <Link href="/study?tab=diverse" className={`home-hero-button${primary ? '' : ' home-hero-button-main'}`}>
          <Library size={16} aria-hidden /> {t('Estudar outras matérias')}
        </Link>
        <Link href="/lesson" className="home-hero-button">
          <Languages size={16} aria-hidden /> {t('Idiomas')}
        </Link>
      </div>
    </section>
  );
}
