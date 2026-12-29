'use client';

import Link from 'next/link';
import { BarChart3, Brain, Home, LayoutGrid, Library } from 'lucide-react';

import { t } from '@/lib/i18n';

const LINKS = [
  { href: '/', label: 'Início', icon: Home },
  { href: '/study?tab=diverse', label: 'Matérias', icon: Library },
  { href: '/review', label: 'Revisão', icon: Brain },
  { href: '/dashboard', label: 'Progresso', icon: BarChart3 },
];

/** Under the thumb on a phone; a wide screen has the same places in the header. */
export function HomeBottomNav() {
  return (
    <nav aria-label={t('Navegação rápida')} className="app-bottom-nav home-bottom-nav">
      {LINKS.map(({ href, label, icon: Icon }) => (
        <Link key={href} href={href} aria-current={href === '/' ? 'page' : undefined}>
          <Icon size={20} strokeWidth={1.75} aria-hidden />
          {t(label)}
        </Link>
      ))}
      <button
        type="button"
        aria-haspopup="dialog"
        aria-controls="app-menu-panel"
        onClick={() => (document.getElementById('app-menu-panel') as HTMLDialogElement | null)?.showModal()}
      >
        <LayoutGrid size={20} strokeWidth={1.75} aria-hidden />
        {t('Mais')}
      </button>
    </nav>
  );
}
