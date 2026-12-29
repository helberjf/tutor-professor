'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';

import { api } from '@/lib/api';
import { t } from '@/lib/i18n';

/** Shown until the account accepts the current terms; studying goes on meanwhile. */
export function TermsNotice() {
  const pathname = usePathname();
  const [outdated, setOutdated] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    api.getUserMe()
      .then((profile) => { if (!cancelled) setOutdated(Boolean(profile.terms_outdated)); })
      .catch(() => { if (!cancelled) setOutdated(false); });
    return () => { cancelled = true; };
  }, [pathname]);

  if (!outdated) return null;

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

  return (
    <section aria-label={t("Mudança nos termos")} className="border-b border-sky-200 bg-sky-50 px-4 py-3">
      <div className="mx-auto flex max-w-5xl flex-col gap-3 sm:flex-row sm:items-center">
        <p className="flex-1 text-sm font-semibold leading-6 text-sky-900">
          {t("Os termos mudaram: agora um adulto pode deixar uma disciplina pública. O que você já criou continua privado.")}{' '}
          <Link href="/termos" className="font-black underline">{t("Termos de uso")}</Link>{' · '}
          <Link href="/privacidade" className="font-black underline">{t("Política de privacidade")}</Link>
        </p>
        <button
          type="button"
          disabled={saving}
          onClick={() => void accept()}
          className="min-h-11 shrink-0 rounded-xl bg-primary-dark px-4 text-sm font-black text-white disabled:opacity-50"
        >
          {t("Li e aceito")}
        </button>
      </div>
      {error && <p role="alert" className="mx-auto mt-2 max-w-5xl text-sm font-bold text-rose-700">{error}</p>}
    </section>
  );
}
