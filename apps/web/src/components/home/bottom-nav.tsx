'use client';

import Link from 'next/link';
import { BarChart3, Brain, Home, LayoutGrid, Library } from 'lucide-react';

import { t, tf } from '@/lib/i18n';
import { languageOnButton } from '@/lib/study-language';

/** Under the thumb on a phone; a wide screen has the same places in the header. */
export function HomeBottomNav({ language }: { language: string | null | undefined }) {
  const links = [
    { href: '/', label: t('Início'), icon: Home },
    { href: '/study?tab=diverse', label: t('Matérias'), icon: Library },
    // Shorter than in the other places: "Revisão de espanhol" takes three lines on a small phone.
    { href: '/review', label: tf('Revisar {language}', { language: languageOnButton(language) }), icon: Brain },
    { href: '/dashboard', label: t('Progresso'), icon: BarChart3 },
  ];
  return (
    <nav aria-label={t('Navegação rápida')} className="app-bottom-nav home-bottom-nav">
      {links.map(({ href, label, icon: Icon }) => (
        <Link key={href} href={href} aria-current={href === '/' ? 'page' : undefined}>
          <Icon size={20} strokeWidth={1.75} aria-hidden />
          {label}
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
