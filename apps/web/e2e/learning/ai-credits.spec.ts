import type { Page } from '@playwright/test';
import { test, expect, signIn, API_URL, WEB_URL, type Account } from '../fixtures/test';

/**
 * Recorded with Playwright codegen on /grammar and on the home page, then given
 * outcomes to check. The provider is a local stand-in (scripts/e2e/serve_api.py);
 * the balance, the metering, the validation and the storage are the real ones.
 */
const TOPIC = { area: 'english', subject_name: 'Inglês - Gramática', topic_key: 'grammar:1' };

function read(page: Page, account: Account) {
  const get = async (path: string) => {
    const response = await page.request.get(`${API_URL}${path}`, {
      headers: { Authorization: `Bearer ${account.token}`, 'X-Child-ID': String(account.child_id) },
    });
    expect(response.ok(), await response.text()).toBeTruthy();
    return response.json();
  };
  return {
    credits: async () => { const { credits, used } = await get('/api/ai/credits'); return { credits, used }; },
    providerCalls: async () => (await get(`/__e2e__/ai-calls/${account.id}`)).calls as number,
    questions: async () => (await get(`/api/study/questions?${new URLSearchParams(TOPIC)}`)).length as number,
  };
}

async function openGenerator(page: Page) {
  await page.goto('/grammar');
  await page.getByRole('button', { name: 'Gerar questões' }).click();
  await page.getByRole('textbox', { name: 'Foco das novas questões' }).fill('verbo to be');
}

const generate = (page: Page) => page.getByRole('button', { name: 'Criar 5 questões' }).click();
const panel = (page: Page) => page.locator('#english-grammar');

test('gerar questões gasta um crédito e as questões continuam depois de recarregar', async ({ page, createAccount }) => {
  const account = await createAccount({ ai_credits: 2 });
  await signIn(page, account);
  await openGenerator(page);
  await generate(page);
  await expect(panel(page).getByRole('status')).toHaveText('5 questões criadas.');
  expect(await read(page, account).credits()).toEqual({ credits: 1, used: 1 });
  await page.reload();
  await expect(page.getByRole('button', { name: 'Praticar o que falta (5)' })).toBeEnabled();
});

test('sem crédito a tela explica e a IA não é chamada', async ({ page, createAccount }) => {
  const account = await createAccount({ ai_credits: 0 });
  await signIn(page, account);
  await openGenerator(page);
  await generate(page);
  await expect(panel(page).getByRole('alert')).toContainText(/crédito/i);
  expect(await read(page, account).providerCalls()).toBe(0);
});

test('duas abas com um só crédito não geram duas vezes', async ({ page, context, createAccount }) => {
  const account = await createAccount({ ai_credits: 1 });
  await signIn(page, account);
  const other = await context.newPage();
  await openGenerator(page);
  await openGenerator(other);
  await Promise.all([generate(page), generate(other)]);

  const outcomes = await Promise.all([page, other].map(async tab => {
    const outcome = panel(tab).getByText(/5 questões criadas|crédito/i);
    await expect(outcome).toBeVisible();
    return /criadas/.test(await outcome.innerText()) ? 'criou' : 'sem crédito';
  }));
  expect(outcomes.sort()).toEqual(['criou', 'sem crédito']);
  const saved = read(page, account);
  expect(await saved.providerCalls()).toBe(1);
  expect(await saved.questions()).toBe(5);
  expect(await saved.credits()).toEqual({ credits: 0, used: 1 });
});

test.describe('falha do provedor', () => {
  test.use({ allowedServerErrors: [502] });
  test('a falha não custa crédito', async ({ page, createAccount }) => {
    const account = await createAccount({ ai_credits: 2, ai_fails: true });
    await signIn(page, account);
    await openGenerator(page);
    await generate(page);
    await expect(panel(page).getByRole('alert')).toContainText('Falha sintética do provedor de IA.');
    expect(await read(page, account).credits()).toEqual({ credits: 2, used: 0 });
  });
});

test('responder em duas abas repõe as questões uma única vez', async ({ page, context, createAccount }) => {
  const account = await createAccount({ ai_credits: 3, seed_grammar: true });
  await signIn(page, account);
  const tabs = [page, await context.newPage()];
  for (const tab of tabs) {
    await tab.goto('/grammar');
    await tab.getByRole('button', { name: 'Praticar o que falta (2)' }).click();
  }
  const topUps = tabs.map(tab => tab.waitForResponse(response => response.url().endsWith('/api/study/questions/prefetch')));
  await Promise.all(tabs.map(tab => tab.getByRole('dialog').getByRole('button', { name: 'am', exact: true }).click()));
  for (const topUp of await Promise.all(topUps)) expect(topUp.ok()).toBeTruthy();

  const saved = read(page, account);
  await expect.poll(saved.questions).toBeGreaterThan(2);
  // A second batch would have been paid for by now: both were asked for together.
  expect(await saved.providerCalls()).toBe(1);
  await expect.poll(saved.credits).toEqual({ credits: 2, used: 1 });
  await page.getByRole('button', { name: 'Fechar questões' }).click();
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Modo questões (7)' })).toBeVisible();
  // Both tabs got the same question right, and two hits take it off the pile.
  await expect(page.getByRole('button', { name: 'Praticar o que falta (6)' })).toBeEnabled();
});

test('o progresso soma as palavras e os temas das lições concluídas', async ({ page, createAccount }) => {
  const account = await createAccount({ completed_lessons: 12 });
  await signIn(page, account);
  await page.goto(`${WEB_URL}/dashboard`);
  const progress = page.getByRole('region', { name: 'Progresso do aluno' });
  await expect(progress).toContainText('24 palavras aprendidas');
  await expect(progress).toContainText('12 temas concluídos');
});
