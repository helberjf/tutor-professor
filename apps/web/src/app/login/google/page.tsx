'use client';

import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { Loader2 } from 'lucide-react';

import { finishGoogleLogin } from '@/lib/google-login';
import { t } from '@/lib/i18n';

// The code works once, and this screen can mount twice: a change of language
// remounts the tree. Both mounts wait for the same answer.
let exchange: Promise<string> | null = null;

/** Where the API sends the browser once Google has said who the person is. */
export default function GoogleLoginPage() {
  const router = useRouter();

  useEffect(() => {
    let cancelled = false;
    if (window.location.hash || !exchange) {
      const fragment = window.location.hash;
      window.history.replaceState(null, '', window.location.pathname);
      exchange = finishGoogleLogin(fragment);
    }
    exchange
      .catch(() => '/login?google=expirou')
      .then((destination) => {
        if (cancelled) return;
        exchange = null;
        router.replace(destination);
      });
    return () => {
      cancelled = true;
    };
  }, [router]);

  return (
    <main className="flex min-h-[60vh] flex-col items-center justify-center gap-3 px-6 text-center">
      <Loader2 aria-hidden className="animate-spin text-primary" size={30} />
      <h1 className="text-lg font-black text-slate-700">{t('Entrando com Google…')}</h1>
    </main>
  );
}
