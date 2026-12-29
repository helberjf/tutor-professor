'use client';

import { useEffect, useState } from 'react';

import { api, type AICredits } from '@/lib/api';
import { t, tf } from '@/lib/i18n';

const RULES = [
  'O limite do plano é por dia. Ele volta ao total todos os dias e o que sobra não acumula.',
  'Cada criação concluída usa 1 crédito: uma aula, um conjunto de questões, um resumo ou uma página de livro.',
  'Questões no padrão de prova passam por uma segunda IA que confere a resposta e podem usar mais de 1.',
  'Se a IA falhar, o crédito volta.',
  'Estudar, revisar, refazer erros e fazer simulados com questões já salvas não gasta nada.',
];

/** The balance and what it is spent on, told in one place. */
export function AICreditsExplainer({ credits }: { credits?: AICredits | null }) {
  return (
    <div>
      {credits ? (
        <div className={`rounded-[1.25rem] border-2 p-4 ${!credits.metered || credits.credits > 0 ? 'border-slate-200 bg-slate-50' : 'border-amber-200 bg-amber-50'}`}>
          <p className="text-lg font-black text-slate-800">
            {!credits.metered || credits.unlimited
              ? t('Sem limite diário de créditos nesta conta')
              : credits.credits === 0
                ? t('Seus créditos de IA de hoje acabaram')
                : credits.credits === 1
                  ? tf('1 de {limit} créditos disponível hoje', { limit: credits.daily_limit })
                  : tf('{count} de {limit} créditos disponíveis hoje', { count: credits.credits, limit: credits.daily_limit })}
          </p>
          <p className="mt-1 text-sm font-semibold text-slate-600">
            {credits.used === 1 ? t('Você já usou 1 hoje.') : tf('Você já usou {count} hoje.', { count: credits.used })}
          </p>
        </div>
      ) : null}
      <ul className="mt-4 list-disc space-y-2 pl-5 text-sm font-semibold leading-6 text-slate-600">
        {RULES.map((rule) => <li key={rule}>{t(rule)}</li>)}
      </ul>
    </div>
  );
}

/** "Esta ação usa até 1 crédito de IA. Você tem 3 hoje." */
export function creditCostText(credits: AICredits | null, cost = 1): string {
  const price = cost === 1
    ? t('Esta ação usa até 1 crédito de IA.')
    : tf('Esta ação usa até {count} créditos de IA.', { count: cost });
  if (!credits || credits.unlimited || !credits.metered) return price;
  return `${price} ${tf('Você tem {count} hoje.', { count: credits.credits })}`;
}

/** The cost of the button next to it, for forms that already ask before creating. */
export function CreditCostNote({ className = '' }: { className?: string }) {
  const [credits, setCredits] = useState<AICredits | null>(null);
  useEffect(() => {
    let cancelled = false;
    api.getMyAICredits().then((data) => { if (!cancelled) setCredits(data); }).catch(() => undefined);
    return () => { cancelled = true; };
  }, []);
  return <p className={`text-sm font-semibold ${className}`}>{creditCostText(credits)}</p>;
}
