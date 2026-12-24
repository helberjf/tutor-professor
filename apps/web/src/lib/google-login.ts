import { api } from '@/lib/api';

/**
 * The website's half of the Google sign-in.
 *
 * The API answers from another domain, so it cannot leave a cookie here. It
 * sends the browser back with a one-time code instead, and that code only works
 * together with the secret below, which never leaves this tab until it is spent.
 */
const VERIFIER_KEY = 'tutor-professor.google-login';

function randomVerifier(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
}

async function sha256Hex(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

/** Only a path of this site: anything else would send the person elsewhere. */
export function safeInternalPath(raw: string | null | undefined, fallback: string): string {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//') || raw.includes('\\')) return fallback;
  return raw;
}

export async function openGoogleLogin(next: string): Promise<void> {
  const verifier = randomVerifier();
  const url = await api.getGoogleLoginUrl(next, await sha256Hex(verifier));
  window.sessionStorage.setItem(VERIFIER_KEY, verifier);
  window.location.href = url;
}

/** Spends the code in the address bar. Resolves to where the person should land. */
export async function finishGoogleLogin(fragment: string): Promise<string> {
  const params = new URLSearchParams(fragment.replace(/^#/, ''));
  const code = params.get('code') ?? '';
  const verifier = window.sessionStorage.getItem(VERIFIER_KEY) ?? '';
  window.sessionStorage.removeItem(VERIFIER_KEY);
  if (!code || !verifier) throw new Error('missing code');
  await api.exchangeGoogleLogin(code, verifier);
  return safeInternalPath(params.get('next'), '/');
}
