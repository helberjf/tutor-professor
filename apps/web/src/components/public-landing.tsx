'use client';

import { PlanCards } from '@/components/plan-cards';
import { SiteFooter } from '@/components/site-footer';
import { t } from '@/lib/i18n';

const STEPS = [
  { title: 'Diga o que quer estudar', text: 'Um idioma, uma matéria da escola, um concurso ou uma certificação.' },
  { title: 'Estude em blocos curtos', text: 'Leitura, questões e cartões montados para o seu nível, no celular ou no computador.' },
  { title: 'Revise na hora certa', text: 'O app traz de volta o que você está perto de esquecer e mostra a sua evolução.' },
];

export const FAQ = [
  { question: 'Preciso de cartão para testar?', answer: 'Não. O teste dos planos pagos dura 14 dias, não pede cartão e termina sozinho. Depois dele, a conta volta ao plano gratuito e o que você estudou continua lá.' },
  { question: 'Para quem é?', answer: 'Para qualquer pessoa que estuda. A idade informada ajusta o vocabulário e o tom do conteúdo. Menores de 18 anos usam a conta de um adulto responsável.' },
  { question: 'O conteúdo feito por IA pode ter erros?', answer: 'Pode. Use como material de estudo e confira o que for importante. Você pode editar ou apagar o que for criado.' },
  { question: 'Consigo levar ou apagar meus dados?', answer: 'Sim. Na área da conta você baixa uma cópia de tudo ou apaga a conta, sem precisar pedir a ninguém.' },
];

/** What a visitor reads below the hero: how it works, the price, the doubts. */
export function PublicLanding() {
  return (
    <>
      <section aria-labelledby="como-funciona" className="mt-10">
        <h2 id="como-funciona" className="text-2xl font-black text-slate-800 sm:text-3xl">{t('Como funciona')}</h2>
        <ol className="mt-4 grid gap-3 md:grid-cols-3">
          {STEPS.map((step, index) => (
            <li key={step.title} className="app-surface p-5">
              <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-sky-100 text-base font-black text-sky-700">{index + 1}</span>
              <h3 className="mt-3 text-lg font-black text-slate-800">{t(step.title)}</h3>
              <p className="mt-1 text-sm font-semibold leading-6 text-slate-600">{t(step.text)}</p>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="planos" className="mt-10">
        <h2 id="planos" className="text-2xl font-black text-slate-800 sm:text-3xl">{t('Planos')}</h2>
        <p className="mb-4 mt-1 text-base font-semibold text-slate-600">{t('Comece grátis e mude só se precisar de mais.')}</p>
        <PlanCards />
      </section>

      <Faq />
      <SiteFooter />
    </>
  );
}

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
