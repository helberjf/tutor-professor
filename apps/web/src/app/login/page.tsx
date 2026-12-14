'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useState, Suspense } from 'react';
import { ArrowLeft, Chrome, Eye, EyeOff, Lock, Mail, ShieldCheck } from 'lucide-react';

import { DemoButton } from '@/components/demo-access';
import { ApiError, api } from '@/lib/api';
import { t } from '@/lib/i18n';

/** Where to land after signing in.
 *
 *  useRequireAuth sends people here as /login?next=<the page they wanted>, so
 *  honour it instead of always dropping everyone on /study. Only same-site
 *  paths are accepted: anything else (an absolute URL, or a protocol-relative
 *  "//host" that the browser would treat as another site) is an open redirect
 *  and falls back to the default.
 */
function resolveNext(raw: string | null): string {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//')) {
    return '/study';
  }
  return raw;
}

/**
 * Where to land after a successful login.
 *
 * An account that has not been through the guided first run goes there once: it
 * is what creates the child profile and places the level, and skipping it is how
 * a new account ends up staring at an empty dashboard. A link the person asked
 * for (`?next=`) always wins — being sent somewhere else after clicking a real
 * link is worse than a missed introduction.
 */
async function destinationAfterLogin(next: string): Promise<string> {
  if (next !== '/') return next;
  try {
    const state = await api.getOnboardingState();
    return state.completed ? next : '/onboarding';
  } catch {
    return next;
  }
}

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = resolveNext(searchParams.get('next'));

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const [error, setError] = useState('');
  const [lockedOut, setLockedOut] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!email.trim() || !password) return;

    setLoading(true);
    setError('');
    setLockedOut(false);

    try {
      await api.userLogin(email.trim(), password);
      router.push(await destinationAfterLogin(next));
      router.refresh();
    } catch (err) {
      // 429 traz o tempo restante do bloqueio por tentativas; mostrar a mensagem
      // do servidor em vez de "senha incorreta" evita a pessoa insistir à toa.
      const message =
        err instanceof ApiError && err.status === 401
          ? t("E-mail ou senha incorretos.")
          : err instanceof ApiError
            ? (err.detail ?? t("Não foi possível entrar."))
            : t("Não foi possível entrar.");
      setError(message);
      setLockedOut(err instanceof ApiError && err.status === 429);
    } finally {
      setLoading(false);
    }
  }

  async function handleGoogleLogin() {
    setGoogleLoading(true);
    setError('');
    try {
      window.location.href = await api.getGoogleLoginUrl(next);
    } catch (err) {
      const message =
        err instanceof ApiError
          ? (err.detail ?? err.message)
          : t("Não foi possível iniciar o login com Google.");
      setError(message);
      setGoogleLoading(false);
    }
  }

  const inputCls =
    'w-full rounded-2xl border-2 border-slate-200 bg-white py-3 pl-10 pr-4 text-base text-slate-800 outline-none transition placeholder:text-slate-300 focus:border-primary disabled:opacity-60';

  return (
    <div className="flex min-h-screen flex-col px-3 py-5 sm:px-4 sm:py-6">
      {/* Header */}
      <div className="mx-auto w-full max-w-md">
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-sm font-bold text-slate-500 transition hover:text-primary-dark"
        >
          <ArrowLeft size={16} />
          {t("Voltar ao início")}
        </Link>
      </div>

      {/* Card */}
      <div className="mx-auto mt-6 w-full max-w-md sm:mt-10">
        {/* Icon + title */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-[1.5rem] bg-gradient-to-br from-sky-100 via-amber-50 to-emerald-100 shadow-[0_16px_40px_rgba(14,165,233,0.15)]">
            <ShieldCheck className="text-primary-dark" size={32} />
          </div>
          <p className="text-xs font-bold uppercase tracking-[0.28em] text-slate-400">{t("Área restrita")}</p>
          <h1 className="mt-2 text-3xl font-black text-slate-800 md:text-4xl">{t("Entrar na sua conta")}</h1>
          <p className="mt-2 text-sm text-slate-500">
            {t("Não tem conta?")}{' '}
            <Link href="/register" className="font-bold text-primary hover:underline">
              {t("Cadastrar")}
            </Link>
          </p>
        </div>

        <div className="app-surface border-slate-200/60 p-5 sm:p-7 md:p-9">
          <DemoButton className="mb-3" />
          <button
            type="button"
            onClick={() => void handleGoogleLogin()}
            disabled={loading || googleLoading}
            className="mb-5 flex w-full items-center justify-center gap-3 rounded-2xl border-2 border-slate-200 bg-white px-4 py-3 text-sm font-black text-slate-700 transition hover:border-primary hover:text-primary disabled:opacity-60"
          >
            <Chrome size={18} />
            {googleLoading ? t("Abrindo Google…") : t("Entrar com Google")}
          </button>

          <div className="mb-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-slate-200" />
            <span className="text-xs font-black uppercase tracking-[0.18em] text-slate-300">{t("ou")}</span>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <form onSubmit={handleSubmit} noValidate className="space-y-5">
            {/* Email */}
            <div className="space-y-1.5">
              <label htmlFor="email" className="block text-sm font-bold uppercase tracking-[0.16em] text-slate-400">
                {t("E-mail")}
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-4">
                  <Mail size={16} className="text-slate-400" />
                </div>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder={t("seu@email.com")}
                  autoComplete="email"
                  disabled={loading}
                  className={inputCls}
                />
              </div>
            </div>

            {/* Password */}
            <div className="space-y-1.5">
              <label htmlFor="password" className="block text-sm font-bold uppercase tracking-[0.16em] text-slate-400">
                {t("Senha")}
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-4">
                  <Lock size={16} className="text-slate-400" />
                </div>
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t("Sua senha")}
                  autoComplete="current-password"
                  disabled={loading}
                  className={`${inputCls} pr-11`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute inset-y-0 right-0 flex items-center pr-4 text-slate-400 transition hover:text-slate-600"
                  tabIndex={-1}
                  aria-label={showPassword ? t("Ocultar senha") : t("Mostrar senha")}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                className={`rounded-2xl border px-4 py-3 text-sm font-semibold ${
                  lockedOut
                    ? 'border-amber-100 bg-amber-50 text-amber-700'
                    : 'border-red-100 bg-red-50 text-red-600'
                }`}
              >
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading || lockedOut || !email.trim() || !password}
              className="app-button w-full bg-primary-dark hover:bg-primary-dark"
            >
              {loading ? 'Entrando…' : t("Entrar")}
            </button>

            <p className="text-center text-sm font-semibold text-slate-500">
              <Link href="/forgot-password" className="font-bold text-primary hover:underline">
                {t("Esqueci minha senha")}
              </Link>
            </p>
          </form>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
