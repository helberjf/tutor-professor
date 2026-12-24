'use client';

import Link from 'next/link';
import { Compass } from 'lucide-react';

import { t } from '@/lib/i18n';

export default function NotFound() {
  return (
    <main className="flex min-h-[70vh] items-center justify-center px-4 py-10">
      <div className="app-surface w-full max-w-lg p-6 text-center sm:p-10">
        <Compass aria-hidden size={44} className="mx-auto text-primary-dark" />
        <h1 className="mt-4 text-2xl font-black text-slate-800 sm:text-3xl">{t('Página não encontrada')}</h1>
        <p className="mt-2 text-base font-semibold leading-7 text-slate-600">
          {t('O endereço pode ter mudado ou estar incompleto.')}
        </p>
        <Link href="/" className="app-button mt-6 bg-primary-dark">{t('Ir para o início')}</Link>
      </div>
    </main>
  );
}
