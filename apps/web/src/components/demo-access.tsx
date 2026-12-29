'use client';

import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { PlayCircle } from 'lucide-react';

import { ApiError, api } from '@/lib/api';
import { t } from '@/lib/i18n';

const DEMO_BUTTON = 'inline-flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-amber-300 px-6 text-lg font-black text-[#0f172a] transition hover:bg-amber-200 active:scale-[0.98] disabled:opacity-60';

/** "Try the demo": shown only where the backend has the demo account switched on. */
export function DemoButton({ className = '', buttonClassName = DEMO_BUTTON }: { className?: string; buttonClassName?: string }) {
  const [enabled, setEnabled] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    api.getDemoStatus()
      .then((status) => {
        if (!cancelled) setEnabled(status.enabled);
      })
      // No answer means no button, never a broken one.
      .catch(() => undefined);
    return () => { cancelled = true; };
  }, []);

  if (!enabled) return null;

  async function openDemo() {
    setLoading(true);
    setError('');
    try {
      await api.demoLogin();
      // A full load, so nothing cached from a previous account survives.
      window.location.assign('/');
    } catch (err) {
      setError(err instanceof ApiError && err.detail ? err.detail : t('Não foi possível abrir a demonstração.'));
      setLoading(false);
    }
  }

  return (
    <div className={className}>
      <button
        type="button"
        onClick={() => void openDemo()}
        disabled={loading}
        data-testid="try-demo"
        className={buttonClassName}
      >
        <PlayCircle size={22} />
        {loading ? t('Abrindo a demonstração') : t('Testar a demonstração')}
      </button>
      {error && (
        <p role="alert" className="mt-2 text-sm font-semibold">
          {error}
        </p>
      )}
    </div>
  );
}

/** Tells a demo visitor why saving something is refused. */
export function DemoBanner() {
  const pathname = usePathname();
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api.getUserMe()
      .then((profile) => {
        if (!cancelled) setIsDemo(Boolean(profile.is_demo));
      })
      .catch(() => {
        if (!cancelled) setIsDemo(false);
      });
    return () => { cancelled = true; };
  }, [pathname]);

  if (!isDemo) return null;

  return (
    <p role="status" className="demo-banner border-b border-amber-200 bg-amber-50 px-4 py-2 text-center text-sm font-bold text-amber-800">
      {t('Demonstração com dados de exemplo. Cobrança, administração, IA e edições estão desativadas.')}
    </p>
  );
}
