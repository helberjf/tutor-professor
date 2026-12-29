'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useState, Suspense } from 'react';
import { ArrowLeft, Eye, EyeOff, Lock, Mail, ShieldCheck } from 'lucide-react';

import { DemoButton } from '@/components/demo-access';
import { GoogleLoginButton } from '@/components/google-login-button';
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
  if (!raw || !raw.startsWith('/') || raw.startsWith('//') || raw.includes('\\')) {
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
async function destinationAfterLogin(next: string, wasAsked: boolean): Promise<string> {
  if (wasAsked && next !== '/') return next;
  try {
    const state = await api.getOnboardingState();
    return state.completed ? next : '/onboarding';
  } catch {
    return next;
  }
}

/** Why the Google sign-in came back without signing anybody in. */
const GOOGLE_PROBLEMS: Record<string, string> = {
  cancelado: 'O login com Google foi cancelado.',
  email: 'O Google não confirmou o e-mail desta conta. Entre com e-mail e senha.',
  expirou: 'O login com Google expirou. Tente de novo.',
  falhou: 'Não foi possível entrar com o Google agora. Tente de novo ou use e-mail e senha.',
  desligado: 'O login com Google não está disponível. Use e-mail e senha.',
};

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = resolveNext(searchParams.get('next'));

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  // Problems with a field are told next to it, when leaving it or on submit.
  const [checked, setChecked] = useState({ email: false, password: false });
  const [loading, setLoading] = useState(false);
  const googleProblem = GOOGLE_PROBLEMS[searchParams.get('google') ?? ''];
  const [error, setError] = useState(googleProblem ? t(googleProblem) : '');
  const [lockedOut, setLockedOut] = useState(false);

  const emailProblem = !email.trim()
    ? t('Digite o seu e-mail.')
    : /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email.trim())
      ? ''
      : t('Confira o e-mail: falta algo como nome@exemplo.com.');
  const passwordProblem = password ? '' : t('Digite a sua senha.');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setChecked({ email: true, password: true });
    if (emailProblem || passwordProblem) {
      document.getElementById(emailProblem ? 'email' : 'password')?.focus();
      return;
    }

    setLoading(true);
    setError('');
    setLockedOut(false);

    try {
      await api.userLogin(email.trim(), password);
      router.push(await destinationAfterLogin(next, searchParams.has('next')));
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

  const inputCls =
    'w-full rounded-2xl border-2 border-slate-200 bg-white py-3 pl-10 pr-4 text-base text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-primary disabled:opacity-60';

  return (
    <div className="flex min-h-screen flex-col px-3 py-5 sm:px-4 sm:py-6">
      {/* Header */}
      <div className="mx-auto w-full max-w-md">
        <Link
          href="/"
          className="inline-flex min-h-11 items-center gap-2 text-sm font-bold text-slate-600 transition hover:text-primary-dark"
        >
          <ArrowLeft size={16} />
          {t("Voltar ao início")}
        </Link>
      </div>

      {/* Card */}
      <div className="mx-auto mt-6 w-full max-w-md sm:mt-10">
        {/* Icon + title */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-[1.5rem] bg-primary-light">
            <ShieldCheck className="text-primary-dark" size={32} />
          </div>
          <h1 className="mt-2 text-3xl font-black text-slate-800 md:text-4xl">{t("Entrar na sua conta")}</h1>
          <p className="mt-2 text-sm text-slate-500">
            {t("Não tem conta?")}{' '}
            <Link href="/register" className="inline-flex min-h-11 items-center px-1 font-bold text-primary-dark underline">
              {t("Cadastrar")}
            </Link>
          </p>
        </div>

        <div className="app-surface border-slate-200/60 p-5 sm:p-7 md:p-9">
          <DemoButton className="mb-3" />
          <GoogleLoginButton next={next} disabled={loading} />

          <form onSubmit={handleSubmit} noValidate className="space-y-5">
            {/* Email */}
            <div className="space-y-1.5">
              <label htmlFor="email" className="block text-sm font-bold text-slate-700">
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
                  onBlur={() => { if (email) setChecked((current) => ({ ...current, email: true })); }}
                  aria-invalid={checked.email && Boolean(emailProblem)}
                  aria-describedby={checked.email && emailProblem ? 'email-problem' : undefined}
                  placeholder={t("seu@email.com")}
                  autoComplete="email"
                  disabled={loading}
                  className={inputCls}
                />
              </div>
              {checked.email && emailProblem && <p id="email-problem" className="text-sm font-semibold text-rose-700">{emailProblem}</p>}
            </div>

            {/* Password */}
            <div className="space-y-1.5">
              <label htmlFor="password" className="block text-sm font-bold text-slate-700">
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
                  aria-invalid={checked.password && Boolean(passwordProblem)}
                  aria-describedby={checked.password && passwordProblem ? 'password-problem' : undefined}
                  placeholder={t("Sua senha")}
                  autoComplete="current-password"
                  disabled={loading}
                  className={`${inputCls} pr-12`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute inset-y-0 right-0 flex w-12 items-center justify-center text-slate-500 transition hover:text-slate-700"
                  aria-label={showPassword ? t("Ocultar senha") : t("Mostrar senha")}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
              {checked.password && passwordProblem && <p id="password-problem" className="text-sm font-semibold text-rose-700">{passwordProblem}</p>}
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
              disabled={loading || lockedOut}
              className="app-button w-full bg-primary-dark hover:bg-primary-dark"
            >
              {loading ? t('Entrando') : t("Entrar")}
            </button>

            <p className="text-center text-sm font-semibold text-slate-500">
              <Link href="/forgot-password" className="inline-flex min-h-11 items-center px-2 font-bold text-primary-dark underline">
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
