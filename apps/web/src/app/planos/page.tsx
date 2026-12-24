import type { Metadata } from 'next';

import { PlansPageContent } from '@/components/plans-page-content';

export const metadata: Metadata = {
  title: 'Planos | Tutor and Professor',
  description: 'Comece grátis ou teste um plano pago por 14 dias, sem cartão.',
  alternates: { canonical: '/planos' },
};

export default function PlansPage() {
  return <PlansPageContent />;
}
