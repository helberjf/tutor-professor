'use client';

import { useEffect } from 'react';

import { reportScreenError } from '@/lib/report-error';

const RELOADED_AT_KEY = 'english-kids-tutor.crash-reload-at';
const ONE_MINUTE_MS = 60_000;

/** False when it already reloaded a moment ago: a page that always breaks must not loop. */
function mayReload(): boolean {
  try {
    const last = Number(window.sessionStorage.getItem(RELOADED_AT_KEY) || 0);
    if (Date.now() - last < ONE_MINUTE_MS) return false;
    window.sessionStorage.setItem(RELOADED_AT_KEY, String(Date.now()));
    return true;
  } catch {
    return false;
  }
}

/**
 * When Next's own router breaks, Next removes the whole app and shows a bare
 * "Application error" that neither error.tsx nor global-error.tsx can replace.
 * Reloading fixes it, so this does it for the person, once.
 *
 * The listener is never removed: the crash unmounts this component too, and that
 * is exactly when it is needed.
 */
let listening = false;

export function CrashRecovery() {
  useEffect(() => {
    if (listening) return;
    listening = true;
    window.addEventListener('error', (event) => {
      const error = event.error instanceof Error ? event.error : new Error(event.message);
      window.setTimeout(() => {
        if (document.getElementById('main-content') || !mayReload()) return;
        reportScreenError(error);
        // Long enough for the report to leave.
        window.setTimeout(() => window.location.reload(), 300);
      }, 100);
    });
  }, []);

  return null;
}
