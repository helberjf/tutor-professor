'use client';

import { useCallback, useEffect, useState } from 'react';
import { CreditCard, Loader2, Sparkles } from 'lucide-react';
import { ApiError, api, type BillingPlan, type BillingSubscription } from '@/lib/api';
import { t, tf } from '@/lib/i18n';

const UNLIMITED = -1;

function formatPrice(plan: BillingPlan): string {
  if (plan.price_cents === 0) return t('Gratuito');
  const value = (plan.price_cents / 100).toLocaleString('pt-BR', {
    style: 'currency',
    currency: plan.currency,
  });
  return `${value}${plan.interval === 'year' ? t('/ano') : t('/mês')}`;
}

function formatStudents(value: number): string {
  if (value === UNLIMITED) return t('Estudantes ilimitados');
  return value === 1 ? t('1 estudante') : tf('Até {count} estudantes', { count: value });
}

function formatDate(value: string): string {
  return new Date(value).toLocaleDateString('pt-BR');
}

function messageOf(cause: unknown, fallback: string): string {
  return cause instanceof ApiError ? (cause.detail ?? cause.message) : fallback;
}

/** The line under the plan's name: what happens next, in words. */
function describeStatus(subscription: BillingSubscription): string {
  if (subscription.status === 'trialing' && subscription.trial_ends_at) {
    return tf('Teste grátis até {date}. Nada será cobrado sozinho.', { date: formatDate(subscription.trial_ends_at) });
  }
  if (subscription.plan.price_cents === 0) return t('Sem cobrança.');
  if (subscription.cancel_at_period_end && subscription.current_period_end) {
    return tf('Cancelada. O plano vale até {date}.', { date: formatDate(subscription.current_period_end) });
  }
  if (subscription.status === 'past_due') {
    return t('O último pagamento não foi aprovado. Confira o cartão no Mercado Pago para não perder o plano.');
  }
  if (subscription.current_period_end) {
    return tf('Próxima cobrança em {date}.', { date: formatDate(subscription.current_period_end) });
  }
  return t('Ativa');
}

export function BillingSection() {
  const [subscription, setSubscription] = useState<BillingSubscription | null>(null);
  const [plans, setPlans] = useState<BillingPlan[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [confirmingCancel, setConfirmingCancel] = useState(false);
  // The plan being paid for, while the person checks which e-mail they pay with.
  const [paying, setPaying] = useState<BillingPlan | null>(null);
  const [payerEmail, setPayerEmail] = useState('');

  const load = useCallback(async () => {
    try {
      const [current, catalogue] = await Promise.all([api.getMySubscription(), api.listBillingPlans()]);
      setSubscription(current);
      setPlans(catalogue);
      setError('');
    } catch (cause) {
      setError(messageOf(cause, t("Não foi possível carregar o plano.")));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function checkout(plan: BillingPlan, email?: string) {
    setBusy(plan.code);
    setError('');
    setMessage('');
    try {
      const result = await api.startCheckout(plan.code, email);
      if (result.checkout_url) {
        window.location.href = result.checkout_url;
        return;
      }
      setMessage(result.detail);
      await load();
    } catch (cause) {
      setError(messageOf(cause, t("Não foi possível mudar de plano.")));
    } finally {
      setBusy(null);
    }
  }

  async function choose(plan: BillingPlan) {
    if (subscription?.trial_available === false && subscription.payments_enabled) {
      if (!payerEmail) {
        const profile = await api.getUserMe().catch(() => null);
        setPayerEmail(profile?.email ?? '');
      }
      setPaying(plan);
      return;
    }
    await checkout(plan);
  }

  async function cancel() {
    setBusy('cancel');
    setError('');
    setMessage('');
    try {
      setSubscription(await api.cancelSubscription());
      setMessage(t('Assinatura cancelada. Você não será mais cobrado.'));
      setConfirmingCancel(false);
    } catch (cause) {
      setError(messageOf(cause, t('Não foi possível cancelar agora. Tente de novo.')));
    } finally {
      setBusy(null);
    }
  }

  const canTry = subscription?.trial_available !== false;
  const canPay = Boolean(subscription?.payments_enabled);

  return (
    <section id="plano" className="app-surface mb-6 scroll-mt-24 border-amber-200 p-5 md:p-8">
      <div className="flex items-center gap-3">
        <CreditCard aria-hidden className="text-amber-600" size={28} />
        <h2 className="text-2xl font-black text-slate-800 md:text-3xl">{t("Seu plano")}</h2>
      </div>

      {error ? (
        <div role="alert" className="mt-4 rounded-2xl bg-rose-50 p-3 text-sm font-bold text-rose-700">
          <p>{error}</p>
          {subscription === null ? (
            <button type="button" onClick={() => void load()} className="mt-2 min-h-11 underline">{t('Tentar de novo')}</button>
          ) : null}
        </div>
      ) : null}
      {message ? (
        <p role="status" className="mt-4 rounded-2xl bg-emerald-50 p-3 text-sm font-bold text-emerald-700">{message}</p>
      ) : null}

      {subscription === null ? (
        error ? null : (
          <div className="mt-6 flex items-center justify-center p-8">
            <Loader2 className="animate-spin text-primary" size={24} />
          </div>
        )
      ) : (
        <>
          <div className="mt-5 rounded-[1.25rem] border-2 border-slate-100 bg-white p-4">
            <p className="text-xl font-black text-slate-800">{t(subscription.plan.name)}</p>
            <p className="mt-1 text-sm font-semibold text-slate-600">{describeStatus(subscription)}</p>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <Metric label={t("Estudantes")} value={String(subscription.children_used)} />
              <Metric label={t("Criações com IA por dia")} value={String(subscription.daily_ai_limit ?? '—')} />
            </div>

            <a href="#ia-da-conta" className="mt-2 inline-flex min-h-11 items-center text-sm font-bold text-primary-dark underline">
              {t('Saldo de hoje e o que gasta crédito')}
            </a>

            {subscription.checkout_pending ? (
              <div className="mt-4 rounded-2xl bg-sky-50 p-3 text-sm font-bold text-sky-800">
                <p>{t('Há um pagamento em aberto no Mercado Pago. O plano muda assim que ele for confirmado.')}</p>
                <button type="button" onClick={() => void load()} className="mt-1 min-h-11 underline">{t('Já paguei, verificar')}</button>
              </div>
            ) : null}

            {subscription.can_cancel ? (
              confirmingCancel ? (
                <div className="mt-4 rounded-2xl border-2 border-slate-200 p-3">
                  <p className="text-sm font-bold text-slate-700">
                    {t('Cancelar a assinatura? O plano continua até o fim do período já pago.')}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button type="button" disabled={busy !== null} onClick={() => void cancel()} className="min-h-11 rounded-2xl bg-rose-600 px-4 text-sm font-black text-white disabled:opacity-60">
                      {busy === 'cancel' ? t('Cancelando') : t('Sim, cancelar')}
                    </button>
                    <button type="button" onClick={() => setConfirmingCancel(false)} className="min-h-11 rounded-2xl border-2 border-slate-200 px-4 text-sm font-black text-slate-600">
                      {t('Manter o plano')}
                    </button>
                  </div>
                </div>
              ) : (
                <button type="button" onClick={() => setConfirmingCancel(true)} className="mt-3 min-h-11 text-sm font-bold text-slate-600 underline">
                  {t('Cancelar assinatura')}
                </button>
              )
            ) : null}
          </div>

          <ul className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {plans.map((plan) => {
              const isCurrent = plan.code === subscription.plan.code;
              // A trial of this very plan may be turned into a paid one.
              const isPaidCurrent = isCurrent && subscription.status !== 'trialing';
              const offered = plan.price_cents > 0 && !isPaidCurrent && (canPay || (canTry && plan.trial_days > 0));
              return (
                <li
                  key={plan.code}
                  className={`flex flex-col rounded-[1.25rem] border-2 p-4 ${
                    isCurrent ? 'border-primary bg-primary-light/40' : 'border-slate-100 bg-white'
                  }`}
                >
                  <p className="text-lg font-black text-slate-800">{t(plan.name)}</p>
                  <p className="text-sm font-black text-primary-dark">{formatPrice(plan)}</p>
                  <ul className="mt-2 flex-1 list-disc space-y-1 pl-5 text-sm font-semibold text-slate-600">
                    <li>{formatStudents(plan.max_children)}</li>
                    {plan.daily_ai_generations ? (
                      <li>{tf('{count} criações com IA por dia', { count: plan.daily_ai_generations })}</li>
                    ) : null}
                  </ul>
                  {isCurrent ? <p className="mt-4 text-sm font-black text-primary-dark">{t("Plano atual")}</p> : null}
                  {offered ? (
                    <button
                      type="button"
                      onClick={() => void choose(plan)}
                      disabled={busy !== null}
                      className="mt-4 inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-2xl bg-primary-dark px-4 text-sm font-black text-white transition hover:brightness-110 disabled:opacity-60"
                    >
                      {busy === plan.code ? <Loader2 className="animate-spin" size={16} /> : <Sparkles aria-hidden size={16} />}
                      {canTry && plan.trial_days > 0 ? tf('Testar {count} dias grátis', { count: plan.trial_days }) : t('Assinar')}
                    </button>
                  ) : null}
                </li>
              );
            })}
          </ul>

          {paying ? (
            <form
              onSubmit={(event) => {
                event.preventDefault();
                void checkout(paying, payerEmail.trim());
              }}
              className="mt-4 rounded-[1.25rem] border-2 border-sky-200 bg-sky-50 p-4"
            >
              <label htmlFor="payer-email" className="block text-sm font-black text-slate-800">
                {t('E-mail da sua conta no Mercado Pago')}
              </label>
              <p className="mt-1 text-sm font-semibold text-slate-600">
                {t('Precisa ser o mesmo e-mail que você usa lá, ou o pagamento é recusado.')}
              </p>
              <input
                id="payer-email"
                type="email"
                required
                value={payerEmail}
                onChange={(event) => setPayerEmail(event.target.value)}
                className="mt-2 min-h-12 w-full rounded-2xl border-2 border-slate-200 bg-white px-4 text-base font-semibold text-slate-800"
              />
              <div className="mt-3 flex flex-wrap gap-2">
                <button type="submit" disabled={busy !== null} className="min-h-12 rounded-2xl bg-primary-dark px-5 text-sm font-black text-white disabled:opacity-60">
                  {tf('Pagar {plan} no Mercado Pago', { plan: t(paying.name) })}
                </button>
                <button type="button" onClick={() => setPaying(null)} className="min-h-12 rounded-2xl border-2 border-slate-200 bg-white px-5 text-sm font-black text-slate-600">
                  {t('Voltar')}
                </button>
              </div>
            </form>
          ) : null}
        </>
      )}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl bg-slate-50 p-3 text-center">
      <p className="text-xs font-bold text-slate-600">{label}</p>
      <p className="mt-1 text-lg font-black text-slate-800">{value}</p>
    </div>
  );
}
