'use client';

import Link from 'next/link';
import { Check } from 'lucide-react';

import { t, tf } from '@/lib/i18n';
import { PUBLIC_PLANS, formatPlanPrice, type PublicPlan } from '@/lib/plans';

export function planBenefits(plan: PublicPlan): string[] {
  return [
    plan.students === null
      ? t('Estudantes ilimitados')
      : plan.students === 1
        ? t('1 estudante')
        : tf('Até {count} estudantes', { count: plan.students }),
    tf('{count} criações com IA por dia', { count: plan.aiPerDay }),
    t('Lições, revisão, questões e simulados'),
  ];
}

export function planAction(plan: PublicPlan): string {
  return plan.trialDays > 0 ? tf('Testar {count} dias grátis', { count: plan.trialDays }) : t('Começar grátis');
}

/** The three plans, for somebody who has no account yet. */
export function PlanCards() {
  return (
    <ul className="grid gap-4 lg:grid-cols-3">
      {PUBLIC_PLANS.map((plan) => (
        <li key={plan.code} className={`app-surface flex flex-col p-5 sm:p-6 ${plan.highlight ? 'ring-2 ring-sky-400' : ''}`}>
          <h3 className="text-xl font-black text-slate-800">{t(plan.name)}</h3>
          <p className="mt-1 text-sm font-semibold text-slate-600">{t(plan.summary)}</p>
          <p className="mt-4 text-3xl font-black text-slate-800">
            {plan.priceCents === 0 ? t('Grátis') : formatPlanPrice(plan.priceCents)}
            {plan.priceCents > 0 ? <span className="text-sm font-bold text-slate-500">{t('/mês')}</span> : null}
          </p>
          <ul className="mt-4 flex-1 space-y-2">
            {planBenefits(plan).map((benefit) => (
              <li key={benefit} className="flex items-start gap-2 text-sm font-semibold text-slate-700">
                <Check aria-hidden size={18} className="mt-0.5 shrink-0 text-emerald-600" />
                {benefit}
              </li>
            ))}
          </ul>
          <Link
            href="/register"
            className={`mt-5 inline-flex min-h-12 items-center justify-center rounded-2xl px-4 text-base font-black transition ${
              plan.highlight
                ? 'bg-primary-dark text-white hover:brightness-110'
                : 'border-2 border-slate-200 text-slate-700 hover:border-sky-300 hover:bg-sky-50'
            }`}
          >
            {planAction(plan)}
          </Link>
        </li>
      ))}
    </ul>
  );
}
