import { test, expect, signIn } from '../fixtures/test';

test('a home mostra meta diária, contagem da prova e o ano de estudo', async ({ page, createAccount }) => {
  const account = await createAccount({ onboarding_completed: true });
  await signIn(page, account);
  await page.goto('/');

  await expect(page.getByText('Seu ritmo de estudo', { exact: true })).toBeVisible();
  await expect(page.getByText('Seu ano de estudo', { exact: true })).toBeVisible();
  await expect(page.getByText('0 dias estudados', { exact: true })).toBeVisible();
  // Sem matéria ainda, a contagem manda criar uma.
  await expect(page.getByText('Crie uma matéria em', { exact: false })).toBeVisible();

  // Escolher a meta grava no servidor e sobrevive a um recarregamento.
  await page.getByRole('button', { name: '10', exact: true }).click();
  await expect(page.getByRole('progressbar', { name: 'Meta de leitura de hoje' })).toBeVisible();
  await expect(page.getByText('Faltam 10 partes. Cada “Próximo” na leitura conta.')).toBeVisible();
  await page.reload();
  await expect(page.getByText('Faltam 10 partes. Cada “Próximo” na leitura conta.')).toBeVisible();
});
