import type { Metadata } from 'next';

import { HelpPageContent } from '@/components/help-page-content';

export const metadata: Metadata = {
  title: 'Ajuda | Tutor Professor',
  description: 'Como estudar, testar e revisar no Tutor Professor, e como funcionam os créditos de IA.',
  alternates: { canonical: '/ajuda' },
};

export default function HelpPage() {
  return <HelpPageContent />;
}
