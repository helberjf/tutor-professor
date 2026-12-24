'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { ArrowLeft, Eye, EyeOff, Lock, Mail, User } from 'lucide-react';

import { ApiError, api } from '@/lib/api';
import { validatePasswordStrength } from '@/lib/password-validation';
import { GoogleLoginButton } from '@/components/google-login-button';
import { PasswordStrengthMeter } from '@/components/password-strength-meter';
import { t } from '@/lib/i18n';

interface FieldProps {
  id: string;
  label: string;
  icon: React.ReactNode;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
}

function Field({ id, label, icon, error, required = false, children }: FieldProps) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-bold text-slate-700">
        {label}
        {required ? <span aria-hidden="true" className="ml-1 text-brand-pink">*</span> : null}
      </label>
      <div className="relative">
        <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-4">
          {icon}
        </div>
        {children}
      </div>
      {error && <p id={`${id}-error`} role="alert" className="text-sm font-semibold text-red-600">{error}</p>}
    </div>
  );
}

/**
 * Only what an account needs. Who studies, their age and the languages are asked
 * by the guided first run (/onboarding), which is where this leads.
 */
export default function RegisterPage() {
  const router = useRouter();

  const [form, setForm] = useState({ first_name: '', last_name: '', email: '', password: '' });
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState<Partial<typeof form & { terms: string; submit: string }>>({});
  const [loading, setLoading] = useState(false);

  const passwordCheck = validatePasswordStrength(form.password);

  function set(field: keyof typeof form, value: string) {
    setForm((prev) => ({ ...prev, [field]: value }));
    setErrors((prev) => ({ ...prev, [field]: '' }));
  }

  function validate(): boolean {
    const next: typeof errors = {};
    if (!form.first_name.trim()) next.first_name = t("Informe o nome.");
    if (!form.last_name.trim()) next.last_name = t("Informe o sobrenome.");

    const email = form.email.trim();
    if (!email) next.email = t("Informe o e-mail.");
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) next.email = t("E-mail inválido.");

    if (!form.password) next.password = t("Informe a senha.");
    else if (!passwordCheck.isValid) next.password = passwordCheck.feedback[0];

    if (!acceptedTerms) next.terms = t("Aceite os termos para criar a conta.");

    setErrors(next);
    const firstInvalid = Object.keys(next)[0];
    if (firstInvalid) document.getElementById(firstInvalid)?.focus();
    return !firstInvalid;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    setErrors({});
    const email = form.email.trim();
    try {
      await api.userRegister({
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        email,
        password: form.password,
        accept_terms: true,
      });
    } catch (err) {
      setErrors({
        submit: err instanceof ApiError
          ? (err.detail ?? t("Não foi possível criar a conta."))
          : t("Não foi possível criar a conta."),
      });
      setLoading(false);
      return;
    }
    // The account exists from here on, so nothing below may read as a failed
    // sign-up. An account still waiting for approval gets that screen instead.
    try {
      await api.userLogin(email, form.password);
      router.push('/onboarding');
    } catch {
      router.push('/login?next=/onboarding');
    }
  }

  const inputCls =
    'min-h-12 w-full rounded-xl border-2 border-slate-200 bg-white py-3 pl-11 pr-4 text-base font-semibold text-slate-800 placeholder:text-slate-400 transition focus:border-primary focus:outline-none';
  const describe = (field: keyof typeof form) => ({
    'aria-invalid': Boolean(errors[field]),
    'aria-describedby': errors[field] ? `${field}-error` : undefined,
  });

  return (
    <div className="flex min-h-screen flex-col px-3 py-5 sm:px-4 sm:py-6">
      <div className="mx-auto w-full max-w-md">
        <Link
          href="/"
          className="inline-flex min-h-11 items-center gap-2 text-sm font-bold text-slate-600 transition hover:text-primary-dark"
        >
          <ArrowLeft aria-hidden size={16} />
          {t("Voltar ao início")}
        </Link>
      </div>

      <div className="mx-auto mt-3 w-full max-w-md sm:mt-6">
        <div className="mb-5 text-center">
          <h1 className="text-3xl font-black text-slate-800 md:text-4xl">{t("Criar conta")}</h1>
          <p className="mt-2 text-sm text-slate-600">
            {t("Já tem conta?")}{' '}
            <Link href="/login" className="inline-flex min-h-11 items-center font-bold text-primary-dark hover:underline">
              {t("Entrar")}
            </Link>
          </p>
        </div>

        <div className="app-surface border-slate-200/60 p-5 sm:p-7">
          <GoogleLoginButton next="/onboarding" disabled={loading} />

          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field id="first_name" label={t("Nome")} icon={<User aria-hidden size={16} className="text-slate-400" />} error={errors.first_name} required>
                <input
                  id="first_name"
                  type="text"
                  autoComplete="given-name"
                  required
                  maxLength={80}
                  value={form.first_name}
                  onChange={(e) => set('first_name', e.target.value)}
                  className={inputCls}
                  {...describe('first_name')}
                />
              </Field>
              <Field id="last_name" label={t("Sobrenome")} icon={<User aria-hidden size={16} className="text-slate-400" />} error={errors.last_name} required>
                <input
                  id="last_name"
                  type="text"
                  autoComplete="family-name"
                  required
                  maxLength={80}
                  value={form.last_name}
                  onChange={(e) => set('last_name', e.target.value)}
                  className={inputCls}
                  {...describe('last_name')}
                />
              </Field>
            </div>

            <Field id="email" label={t("E-mail")} icon={<Mail aria-hidden size={16} className="text-slate-400" />} error={errors.email} required>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                maxLength={254}
                placeholder={t("seu@email.com")}
                value={form.email}
                onChange={(e) => set('email', e.target.value)}
                className={inputCls}
                {...describe('email')}
              />
            </Field>

            <Field id="password" label={t("Senha")} icon={<Lock aria-hidden size={16} className="text-slate-400" />} error={errors.password} required>
              <input
                id="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
                required
                maxLength={128}
                value={form.password}
                onChange={(e) => set('password', e.target.value)}
                className={`${inputCls} pr-12`}
                {...describe('password')}
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-label={showPassword ? t("Ocultar senha") : t("Mostrar senha")}
                className="absolute inset-y-0 right-0 flex w-12 items-center justify-center text-slate-500 hover:text-primary-dark"
              >
                {showPassword ? <EyeOff aria-hidden size={18} /> : <Eye aria-hidden size={18} />}
              </button>
            </Field>

            <PasswordStrengthMeter password={form.password} />

            <div>
              <label className="flex items-start gap-3 text-sm font-semibold leading-6 text-slate-700">
                <input
                  id="terms"
                  type="checkbox"
                  checked={acceptedTerms}
                  aria-invalid={Boolean(errors.terms)}
                  onChange={(e) => {
                    setAcceptedTerms(e.target.checked);
                    setErrors((prev) => ({ ...prev, terms: '' }));
                  }}
                  className="mt-0.5 h-5 w-5 shrink-0 accent-sky-600"
                />
                <span>
                  {t("Tenho 18 anos ou mais e aceito os")}{' '}
                  <Link href="/termos" target="_blank" className="font-bold text-primary-dark underline">{t("termos de uso")}</Link>{' '}
                  {t("e a")}{' '}
                  <Link href="/privacidade" target="_blank" className="font-bold text-primary-dark underline">{t("política de privacidade")}</Link>.
                </span>
              </label>
              {errors.terms ? <p role="alert" className="mt-1 text-sm font-semibold text-red-600">{errors.terms}</p> : null}
            </div>

            {errors.submit && (
              <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-600">
                {errors.submit}
              </p>
            )}

            <button type="submit" disabled={loading} className="app-button w-full bg-primary-dark">
              {loading ? t("Criando conta…") : t("Criar conta grátis")}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
