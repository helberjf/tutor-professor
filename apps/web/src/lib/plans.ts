/**
 * The plans as the public pages show them, without waiting for the API.
 *
 * The API (services/billing_service.py) is what actually applies prices and
 * limits; scripts/test_public_pages.py fails when the two disagree.
 */
export interface PublicPlan {
  code: string;
  name: string;
  summary: string;
  priceCents: number;
  /** null means no limit. */
  students: number | null;
  aiPerDay: number;
  trialDays: number;
  highlight?: boolean;
}

export const PUBLIC_PLANS: PublicPlan[] = [
  { code: 'free', name: 'Gratuito', summary: 'Para conhecer e manter o hábito.', priceCents: 0, students: 1, aiPerDay: 3, trialDays: 0 },
  { code: 'family', name: 'Família', summary: 'Para estudar junto, cada um no seu ritmo.', priceCents: 3490, students: 3, aiPerDay: 10, trialDays: 14, highlight: true },
  { code: 'study', name: 'Estudo', summary: 'Para quem estuda todo dia e usa muita IA.', priceCents: 6900, students: null, aiPerDay: 50, trialDays: 14 },
];

export function formatPlanPrice(cents: number): string {
  return (cents / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
}
