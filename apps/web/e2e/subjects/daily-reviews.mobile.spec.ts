import { expect, signIn, test } from '../fixtures/test';
import { API_URL } from '../../scripts/e2e/safety.mjs';

test('revisão diária agenda novamente e mantém a alteração depois de recarregar', async ({ page, createAccount, request }) => {
  const account = await createAccount({ seed_mistakes: true });
  const headers = { Authorization: `Bearer ${account.token}`, 'X-Child-ID': String(account.child_id) };
  expect((await request.put(`${API_URL}/api/account/modules`, { headers, data: { modules: { coding: true } } })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.goto('/dashboard');
  const panel = page.locator('#daily-reviews');
  await expect(panel.locator('time')).toHaveCount(7);
  await panel.getByRole('button', { name: 'Revisar agora (1)' }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog.getByText('Serviço para Filas?')).toBeVisible();
  await dialog.getByRole('button', { name: 'SQS' }).click();
  await dialog.getByRole('button', { name: 'Confirmar resposta' }).click();
  await expect(dialog.getByText(/Próxima revisão em/)).toBeVisible();
  await dialog.getByRole('button', { name: 'Concluir revisão' }).click();
  await expect(panel.getByText(/AWS E2E \(1\)/)).toBeVisible();
  await page.reload();
  await expect(panel.getByText(/AWS E2E \(1\)/)).toBeVisible();
  await expect(panel.getByRole('button', { name: /Revisar agora/ })).toHaveCount(0);
  expect(await panel.evaluate((node) => node.scrollWidth <= node.clientWidth)).toBeTruthy();
});
