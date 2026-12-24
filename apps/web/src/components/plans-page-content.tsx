'use client';

import { PlanCards } from '@/components/plan-cards';
import { Faq } from '@/components/public-landing';
import { SiteFooter } from '@/components/site-footer';
import { t } from '@/lib/i18n';

export function PlansPageContent() {
  return (
    <main className="min-h-screen px-3 py-6 sm:px-5 md:px-8 md:py-10">
      <div className="mx-auto max-w-6xl">
        <h1 className="text-3xl font-black text-slate-800 sm:text-4xl">{t('Planos')}</h1>
        <p className="mb-6 mt-2 text-base font-semibold text-slate-600">
          {t('Comece grátis e mude só se precisar de mais.')}
        </p>
        <PlanCards />
        <Faq />
        <SiteFooter />
      </div>
    </main>
  );
}
