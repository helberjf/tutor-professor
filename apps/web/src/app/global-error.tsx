'use client';

import { useEffect } from 'react';

import './globals.css';
import { reportScreenError } from '@/lib/report-error';
import { t } from '@/lib/i18n';

/**
 * An error in the layout, above every page, which error.tsx cannot catch. A
 * crash of the router itself does not reach here: see CrashRecovery.
 *
 * It replaces the whole document, so it uses nothing that needs the router.
 */
export default function RootError({ error }: { error: Error & { digest?: string } }) {
  useEffect(() => reportScreenError(error), [error]);

  return (
    <html lang="pt-BR">
      <body>
        <main className="mx-auto flex min-h-screen max-w-xl flex-col items-center justify-center gap-5 px-4 text-center">
          <h1 className="text-3xl font-black text-slate-800">{t("Algo saiu do lugar")}</h1>
          <p className="text-base leading-7 text-slate-600">{t("O aplicativo parou de responder. Recarregue a página para continuar.")}</p>
          <button type="button" onClick={() => window.location.reload()} className="app-button bg-primary-dark">
            {t("Recarregar")}
          </button>
        </main>
      </body>
    </html>
  );
}
