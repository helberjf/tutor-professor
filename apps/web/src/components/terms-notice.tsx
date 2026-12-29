'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { X } from 'lucide-react';

import { api } from '@/lib/api';
import { t } from '@/lib/i18n';

// Closing it is not accepting: it comes back on the next visit.
const CLOSED_KEY = 'tutor-professor:terms-notice-closed';

/** Shown until the account accepts the current terms; studying goes on meanwhile. */
export function TermsNotice() {
  const pathname = usePathname();
  const [outdated, setOutdated] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [closed, setClosed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setClosed(window.sessionStorage.getItem(CLOSED_KEY) === '1');
    api.getUserMe()
      .then((profile) => { if (!cancelled) setOutdated(Boolean(profile.terms_outdated)); })
      .catch(() => { if (!cancelled) setOutdated(false); });
    return () => { cancelled = true; };
  }, [pathname]);

  if (!outdated || closed) return null;

  async function accept() {
    setSaving(true);
    setError('');
    try {
      await api.acceptTerms();
      setOutdated(false);
      void api.refreshUserMe().catch(() => undefined);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("Não foi possível registrar. Tente de novo."));
    } finally {
      setSaving(false);
    }
  }

  function close() {
    window.sessionStorage.setItem(CLOSED_KEY, '1');
    setClosed(true);
  }

  return (
    <section aria-label={t("Mudança nos termos")} className="terms-notice border-b border-sky-200 bg-sky-50 px-4">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-3">
        <p className="min-w-0 flex-1 basis-40 py-1 text-sm font-semibold leading-5 text-sky-900">
          {t("Os termos mudaram.")}{' '}
          <Link href="/termos" className="inline-flex min-h-11 items-center underline">{t("Ver o que mudou")}</Link>
        </p>
        <div className="flex items-center gap-3">
          <button
            type="button"
            disabled={saving}
            onClick={() => void accept()}
            className="terms-accept min-h-11 rounded-xl bg-primary-dark px-4 text-sm font-black text-white active:scale-[0.98] disabled:opacity-50"
          >
            {t("Li e aceito")}
          </button>
          <button type="button" onClick={close} aria-label={t("Fechar aviso")} className="flex h-11 w-11 items-center justify-center rounded-xl text-sky-900 active:scale-[0.98]">
            <X size={18} aria-hidden />
          </button>
        </div>
      </div>
      {error && <p role="alert" className="mx-auto max-w-6xl pb-2 text-sm font-bold text-rose-700">{error}</p>}
    </section>
  );
}
