'use client';

import Link from 'next/link';
import type { ReactNode } from 'react';

import { AICreditsExplainer } from '@/components/ai-credits';
import { SiteFooter } from '@/components/site-footer';
import { t } from '@/lib/i18n';
import { SUPPORT_EMAIL } from '@/lib/site';

const STEPS = [
  { title: 'Estude', text: 'Em Matérias, abra um tópico e leia a aula em partes curtas. Se ele ainda não existe, a IA cria a partir do nome.', href: '/study?tab=diverse', link: 'Abrir Matérias' },
  { title: 'Teste', text: 'No fim da aula, crie questões com IA e faça o simulado do tópico. Para misturar tópicos ou ter tempo marcado, use Simulados.', href: '/exams', link: 'Abrir Simulados' },
  { title: 'Revise', text: 'O resultado mostra o gabarito, a explicação e os tópicos em que você errou. Depois, abra a matéria e toque em "Revisar erros da matéria" para refazer as questões das aulas que você errou, até acertar.', href: '/study?tab=diverse', link: 'Abrir Matérias' },
];

const QUESTIONS = [
  { question: 'O que é o treino do dia?', answer: 'São as revisões e as questões que o app separou para hoje, em uma lista só. Você responde uma por vez e pode parar e voltar.' },
  { question: 'O que são as revisões para fazer?', answer: 'São cartões que você está perto de esquecer. O app marca a data pela sua resposta: quanto mais fácil, mais tarde o cartão volta.' },
  { question: 'Questão em branco conta como erro?', answer: 'Conta. O simulado avisa quantas estão sem resposta antes de você entregar.' },
  { question: 'Como a sequência de dias funciona?', answer: 'Qualquer estudo registrado no dia conta. Há uma folga por semana: faltar um dia não quebra a sequência.' },
  { question: 'Como marco a data da prova?', answer: 'Em Meu progresso, na contagem para a prova. A data some da tela inicial quando passa.' },
  { question: 'Posso estudar no celular e continuar no computador?', answer: 'Pode. O botão Continuar de onde parou abre onde você parou em qualquer aparelho com a sua conta.' },
];

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="app-surface p-5 sm:p-8">
      <h2 className="text-xl font-black text-slate-800">{title}</h2>
      {children}
    </section>
  );
}

/** How to study, test and review here, readable with or without an account. */
export function HelpPageContent() {
  return (
    <main className="min-h-screen px-3 py-6 sm:px-5 md:px-8 md:py-10">
      <div className="mx-auto grid max-w-3xl gap-6">
        <header>
          <h1 className="text-3xl font-black text-slate-800">{t('Ajuda')}</h1>
          <p className="mt-2 text-base font-semibold text-slate-600">{t('Estude, teste, revise: o caminho de uma aula do começo ao fim.')}</p>
        </header>

        <Section title={t('O caminho de uma aula')}>
          <ol className="mt-4 grid gap-6">
            {STEPS.map((step, index) => (
              <li key={step.title}>
                <h3 className="text-base font-black text-slate-800">{`${index + 1}. ${t(step.title)}`}</h3>
                <p className="mt-1 text-base font-medium leading-7 text-slate-600">{t(step.text)}</p>
                <Link href={step.href} className="inline-flex min-h-11 items-center font-bold text-primary-dark underline">{t(step.link)}</Link>
              </li>
            ))}
          </ol>
        </Section>

        <Section title={t('Créditos de IA')}>
          <AICreditsExplainer />
          <Link href="/planos" className="mt-2 inline-flex min-h-11 items-center font-bold text-primary-dark underline">{t('Ver os planos')}</Link>
        </Section>

        <Section title={t('Dúvidas comuns')}>
          <div className="mt-2 divide-y divide-slate-100">
            {QUESTIONS.map((item) => (
              <details key={item.question}>
                <summary className="flex min-h-12 cursor-pointer items-center text-base font-bold text-slate-800">{t(item.question)}</summary>
                <p className="pb-4 text-base font-medium leading-7 text-slate-600">{t(item.answer)}</p>
              </details>
            ))}
          </div>
        </Section>

        {SUPPORT_EMAIL ? (
          <p className="text-base font-semibold text-slate-600">
            {t('Não achou o que precisava?')}{' '}
            <a href={`mailto:${SUPPORT_EMAIL}`} className="inline-flex min-h-11 items-center font-bold text-primary-dark underline">{t('Fale conosco')}</a>
          </p>
        ) : null}
      </div>
      <SiteFooter />
    </main>
  );
}
