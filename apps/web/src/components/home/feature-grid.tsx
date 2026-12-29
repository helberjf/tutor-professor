'use client';

import Link from 'next/link';
import { useState, type ReactNode } from 'react';
import { ChevronDown, ChevronRight, type LucideIcon } from 'lucide-react';

import { t } from '@/lib/i18n';

export type HomeTone = 'sky' | 'emerald' | 'violet' | 'rose' | 'indigo' | 'teal' | 'amber' | 'orange' | 'cyan' | 'slate';

export interface HomeFeature {
  href: string;
  title: string;
  detail: string;
  icon: LucideIcon;
  tone: HomeTone;
  badge?: string | null;
}

/** A coloured square with a line icon, in front of a name. */
export function HomeTile({ icon: Icon, tone }: { icon: LucideIcon; tone: HomeTone }) {
  return <span className="home-tile" data-tone={tone}><Icon size={20} strokeWidth={1.75} aria-hidden /></span>;
}

function FeatureCard({ feature, disabled }: { feature: HomeFeature; disabled: boolean }) {
  const inner = (
    <>
      <HomeTile icon={feature.icon} tone={feature.tone} />
      <ChevronRight size={16} aria-hidden className="home-card-arrow" />
      <strong>{feature.title}</strong>
      <span className="home-small home-soft">{feature.detail}</span>
      {feature.badge ? <span className="home-badge">{feature.badge}</span> : null}
    </>
  );
  return (
    <li>
      {disabled
        ? <div aria-disabled="true" className="home-card cursor-not-allowed">{inner}</div>
        : <Link href={feature.href} className="home-card">{inner}</Link>}
    </li>
  );
}

/** Four cards in view and every other place of the app one tap away. */
export function FeatureGrid({ title, intro, first, rest, disabled = false, children }: {
  title: string;
  intro?: string;
  first: HomeFeature[];
  rest: HomeFeature[];
  disabled?: boolean;
  /** Shown after the cards when all of them are open. */
  children?: ReactNode;
}) {
  const [all, setAll] = useState(false);
  return (
    <section aria-labelledby="home-features">
      <div className="home-panel-head">
        <h2 id="home-features" className="home-title">{title}</h2>
        <button type="button" onClick={() => setAll((value) => !value)} aria-expanded={all} className="home-link">
          {all ? t('Mostrar menos') : t('Ver tudo')}
          <ChevronDown size={16} aria-hidden className={all ? 'rotate-180' : ''} />
        </button>
      </div>
      {intro ? <p className="home-soft">{intro}</p> : null}
      <ul className="home-cards">
        {(all ? [...first, ...rest] : first).map((feature) => <FeatureCard key={feature.title} feature={feature} disabled={disabled} />)}
      </ul>
      {all ? children : null}
    </section>
  );
}
