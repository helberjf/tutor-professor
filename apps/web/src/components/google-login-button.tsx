'use client';

import { useState } from 'react';
import { Chrome } from 'lucide-react';

import { ApiError } from '@/lib/api';
import { openGoogleLogin } from '@/lib/google-login';
import { t } from '@/lib/i18n';
import { usePublicConfig } from '@/lib/public-config';

/** Shown only where the API has Google configured. Carries its own "ou" divider. */
export function GoogleLoginButton({ next, disabled = false }: { next: string; disabled?: boolean }) {
  const config = usePublicConfig();
  const [opening, setOpening] = useState(false);
  const [error, setError] = useState('');

  if (!config?.google_login) return null;

  async function open() {
    setOpening(true);
    setError('');
    try {
      await openGoogleLogin(next);
    } catch (err) {
      setError(err instanceof ApiError ? (err.detail ?? err.message) : t('Não foi possível abrir o Google agora.'));
      setOpening(false);
    }
  }

  return (
    <>
      <button
        type="button"
        onClick={() => void open()}
        disabled={disabled || opening}
        className="flex min-h-12 w-full items-center justify-center gap-3 rounded-2xl border-2 border-slate-200 bg-white px-4 py-3 text-sm font-black text-slate-700 transition hover:border-primary hover:text-primary disabled:opacity-60"
      >
        <Chrome aria-hidden size={18} />
        {opening ? t('Abrindo Google…') : t('Continuar com Google')}
      </button>
      {error ? (
        <p role="alert" className="mt-2 text-sm font-semibold text-red-600">{error}</p>
      ) : null}
      <div className="my-5 flex items-center gap-3">
        <div className="h-px flex-1 bg-slate-200" />
        <span className="text-xs font-black uppercase tracking-[0.18em] text-slate-500">{t('ou')}</span>
        <div className="h-px flex-1 bg-slate-200" />
      </div>
    </>
  );
}
