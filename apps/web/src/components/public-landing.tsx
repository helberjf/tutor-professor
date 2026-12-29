'use client';

import Link from 'next/link';
import { Check } from 'lucide-react';

import { planAction, planBenefits } from '@/components/plan-cards';
import { t } from '@/lib/i18n';
import { PUBLIC_PLANS, formatPlanPrice } from '@/lib/plans';

const STEPS = [
  { title: 'Estude', text: 'Um idioma, uma matéria da escola, um concurso ou uma certificação, em aulas curtas para o seu nível.' },
  { title: 'Teste', text: 'Terminou a aula, faça um simulado criado com IA sobre ela. O resultado vem com gabarito e explicação.' },
  { title: 'Revise', text: 'O app separa o que você errou e traz de volta na hora certa, até você acertar.' },
];

export const FAQ = [
  { question: 'Preciso de cartão para testar?', answer: 'Não. O teste dos planos pagos dura 14 dias, não pede cartão e termina sozinho. Depois dele, a conta volta ao plano gratuito e o que você estudou continua lá.' },
  { question: 'Para quem é?', answer: 'Para qualquer pessoa que estuda. A idade informada ajusta o vocabulário e o tom do conteúdo. Menores de 18 anos usam a conta de um adulto responsável.' },
  { question: 'O conteúdo feito por IA pode ter erros?', answer: 'Pode. Use como material de estudo e confira o que for importante. Você pode editar ou apagar o que for criado.' },
  { question: 'Consigo levar ou apagar meus dados?', answer: 'Sim. Na área da conta você baixa uma cópia de tudo ou apaga a conta, sem precisar pedir a ninguém.' },
];

/** What a visitor reads below the hero of the home: the loop, the price, the doubts. */
export function PublicLanding() {
  return (
    <>
      <section aria-labelledby="como-funciona">
        <h2 id="como-funciona" className="home-title">{t('Como funciona')}</h2>
        <ol className="home-steps">
          {STEPS.map((step, index) => (
            <li key={step.title} className="home-step">
              <h3 className="home-title">{`${index + 1}. ${t(step.title)}`}</h3>
              <p className="home-soft mt-2">{t(step.text)}</p>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="planos">
        <h2 id="planos" className="home-title">{t('Planos')}</h2>
        <p className="home-soft mt-2">{t('Comece grátis e mude só se precisar de mais.')}</p>
        <ul className="home-plans">
          {PUBLIC_PLANS.map((plan) => (
            <li key={plan.code} className="home-plan" data-highlight={plan.highlight ? 'true' : undefined}>
              <h3 className="font-semibold">{t(plan.name)}</h3>
              <p className="home-small home-soft">{t(plan.summary)}</p>
              <p className="home-title mt-4">
                {plan.priceCents === 0 ? t('Grátis') : formatPlanPrice(plan.priceCents)}
                {plan.priceCents > 0 ? <span className="home-small home-soft font-normal">{t('/mês')}</span> : null}
              </p>
              <ul>
                {planBenefits(plan).map((benefit) => (
                  <li key={benefit}><Check aria-hidden size={16} />{benefit}</li>
                ))}
              </ul>
              <Link href="/register" className={plan.highlight ? 'home-button' : 'home-button-quiet'}>{planAction(plan)}</Link>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="duvidas">
        <h2 id="duvidas" className="home-title">{t('Dúvidas comuns')}</h2>
        <ul className="home-rows">
          {FAQ.map((item) => (
            <li key={item.question}>
              <details className="home-faq">
                <summary>{t(item.question)}</summary>
                <p className="home-soft pb-4">{t(item.answer)}</p>
              </details>
            </li>
          ))}
        </ul>
      </section>

    </>
  );
}

/** The same questions on the plans page, in that page's own look. */
export function Faq() {
  return (
    <section aria-labelledby="duvidas" className="mt-10">
      <h2 id="duvidas" className="text-2xl font-black text-slate-800 sm:text-3xl">{t('Dúvidas comuns')}</h2>
      <div className="mt-4 grid gap-3">
        {FAQ.map((item) => (
          <details key={item.question} className="app-surface px-5 py-1">
            <summary className="flex min-h-12 cursor-pointer items-center text-base font-black text-slate-800">{t(item.question)}</summary>
            <p className="pb-4 text-sm font-semibold leading-6 text-slate-600">{t(item.answer)}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
