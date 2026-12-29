'use client';

import { useEffect, useState } from 'react';
import { usePathname } from 'next/navigation';
import { readFocusTimer } from '@/hooks/use-focus-timer';
import {
  formatTimer,
  parseStoredPomodoroState,
  POMODORO_STORAGE_KEY,
  resolvePomodoroState,
} from '@/lib/pomodoro';
import { t } from '@/lib/i18n';

interface CornerState {
  seconds: number;
  mode: 'focus' | 'break';
}

function readCorner(persist: boolean): CornerState | null {
  try {
    const stored = parseStoredPomodoroState(window.localStorage.getItem(POMODORO_STORAGE_KEY));
    const resolved = persist ? readFocusTimer() : resolvePomodoroState(stored, Date.now());
    if (!stored.running || !resolved.running) return null;
    return { seconds: resolved.seconds, mode: resolved.mode };
  } catch {
    return null;
  }
}

/** Contagem translúcida no canto superior direito enquanto o pomodoro roda. */
export function PomodoroCorner({ embedded = false }: { embedded?: boolean }) {
  const [corner, setCorner] = useState<CornerState | null>(null);
  const pathname = usePathname();

  useEffect(() => {
    const tick = () => {
      // A leitura mostra o seu próprio contador dentro do cartão; o global some.
      const current = readCorner(!embedded && pathname !== '/study');
      const next = !embedded && (
        document.querySelector('[aria-labelledby="reading-study-title"]')
        || document.querySelector('[data-home-focus-timer]')
      ) ? null : current;
      setCorner((prev) =>
        prev?.seconds === next?.seconds && prev?.mode === next?.mode ? prev : next,
      );
    };
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [embedded, pathname]);

  if (!corner) return null;

  return (
    <div
      aria-hidden="true"
      className={`pointer-events-none z-[9999] select-none font-mono leading-none ${embedded ? 'shrink-0 self-center text-[24px] sm:text-[36px]' : 'fixed right-2 top-[4.25rem] text-[36px]'} tabular-nums text-slate-500/60 [text-shadow:0_0_2px_rgba(15,23,42,0.35)] dark:text-slate-300/50`}
    >
      {corner.mode === 'break' ? `${t('Pausa')} ` : ''}
      {formatTimer(corner.seconds)}
    </div>
  );
}
