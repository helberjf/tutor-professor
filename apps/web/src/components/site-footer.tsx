'use client';

import Link from 'next/link';

import { t } from '@/lib/i18n';
import { LEGAL_DOCUMENT, LEGAL_NAME, SUPPORT_EMAIL } from '@/lib/site';

/** The foot of the pages a visitor reads before having an account. */
export function SiteFooter() {
  const linkClass = 'inline-flex min-h-11 items-center px-2 font-bold text-slate-600 hover:text-primary-dark hover:underline';
  return (
    <footer className="mx-auto mt-10 max-w-6xl border-t border-[var(--line-soft)] px-2 py-6 text-center text-sm">
      <nav aria-label={t('Informações do serviço')} className="flex flex-wrap items-center justify-center gap-x-4">
        <Link href="/ajuda" className={linkClass}>{t('Ajuda')}</Link>
        <Link href="/planos" className={linkClass}>{t('Planos')}</Link>
        <Link href="/termos" className={linkClass}>{t('Termos de uso')}</Link>
        <Link href="/privacidade" className={linkClass}>{t('Privacidade')}</Link>
        {SUPPORT_EMAIL ? (
          <a href={`mailto:${SUPPORT_EMAIL}`} className={linkClass}>{t('Fale conosco')}</a>
        ) : null}
      </nav>
      <p className="mt-2 font-semibold text-slate-600">
        {LEGAL_NAME ? `${LEGAL_NAME}${LEGAL_DOCUMENT ? ` · ${LEGAL_DOCUMENT}` : ''}` : 'Tutor Professor'}
      </p>
    </footer>
  );
}
