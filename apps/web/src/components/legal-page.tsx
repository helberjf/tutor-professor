import type { ReactNode } from 'react';

import { SiteFooter } from '@/components/site-footer';
import { LEGAL_ADDRESS, LEGAL_DETAILS_READY, LEGAL_DOCUMENT, LEGAL_NAME, SUPPORT_EMAIL } from '@/lib/site';

/** The frame both legal texts share. They are in Portuguese only: that is the version that applies. */
export function LegalPage({ title, updated, children }: { title: string; updated: string; children: ReactNode }) {
  return (
    <main className="min-h-screen px-3 py-6 sm:px-5 md:py-10">
      <article className="app-surface mx-auto max-w-3xl p-5 text-base font-medium leading-7 text-slate-700 sm:p-8 [&_h2]:mt-8 [&_h2]:text-xl [&_h2]:font-black [&_h2]:text-[color:var(--text-strong)] [&_h3]:mt-6 [&_h3]:font-black [&_h3]:text-[color:var(--text-strong)] [&_li]:mt-1 [&_p]:mt-3 [&_ul]:mt-3 [&_ul]:list-disc [&_ul]:pl-5">
        <h1 className="text-3xl font-black text-slate-800">{title}</h1>
        <p className="text-sm font-bold text-slate-500">Atualizado em {updated}</p>
        {LEGAL_DETAILS_READY ? (
          <p>
            <strong>Prestador:</strong> {LEGAL_NAME}, {LEGAL_DOCUMENT}
            {LEGAL_ADDRESS ? `, ${LEGAL_ADDRESS}` : ''}. <strong>Contato:</strong>{' '}
            <a className="font-bold text-primary-dark underline" href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a>.
            {LEGAL_DOCUMENT.includes('*') ? ' O número completo do documento é informado a quem pedir por esse e-mail.' : ''}
          </p>
        ) : (
          <p role="note" className="rounded-2xl border-2 border-amber-200 bg-amber-50 p-4 text-sm font-bold text-amber-800">
            Versão preliminar. Os dados completos do prestador e do canal de atendimento serão publicados aqui antes do início da cobrança.
          </p>
        )}
        {children}
      </article>
      <SiteFooter />
    </main>
  );
}
