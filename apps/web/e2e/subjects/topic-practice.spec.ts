import { test as base, expect, signIn } from '../fixtures/test';

// Recorded with codegen on a 390px screen, then reviewed: fixtures instead of the
// typed login, and an assertion for each thing the learner should notice.
const test = base.extend({
  account: async ({ createAccount }, use) => { await use(await createAccount({ seed_discipline: true, ai_credits: 5 })); },
});

test.beforeEach(async ({ page, account }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page, account);
  await page.goto('/');
  await page.getByRole('link', { name: /^Estudar outras matérias/ }).click();
  await page.locator('article, div').filter({ has: page.getByRole('heading', { name: 'Folhas', exact: true }) })
    .getByRole('button', { name: 'Estudar', exact: true }).last().click();
});

test('gerar tópico com IA avisa o custo antes e cancelar não gasta nada', async ({ page, api }) => {
  const before = await (await api.get('/api/ai/credits')).json();
  let generated = 0;
  page.on('request', request => { if (request.method() === 'POST' && /\/generate/.test(request.url())) generated++; });
  await page.getByRole('button', { name: 'Gerar tópico por IA' }).click();
  const dialog = page.getByRole('dialog', { name: 'Gerar um tópico com IA?' });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText(/crédito/)).toBeVisible();
  await dialog.getByRole('button', { name: 'Cancelar' }).click();
  await expect(dialog).toHaveCount(0);
  expect(generated).toBe(0);
  expect(await (await api.get('/api/ai/credits')).json()).toEqual(before);
});

test('quem erra o quiz pode tentar de novo, e o flashcard não entrega a resposta', async ({ page, api }) => {
  // A saved flashcard about the same subject as the quiz, created as the page asks for them.
  await page.route(/\/topics\/\d+\/flashcards$/, async route => {
    if (route.request().method() === 'GET') {
      const saved = await api.post(new URL(route.request().url()).pathname, { data: { front: 'O que a folha faz com a luz?', back: 'Alimento, pela fotossíntese.' } });
      expect(saved.status()).toBe(201);
    }
    await route.continue();
  }, { times: 1 });
  await page.getByRole('button', { name: /Partes da folha/ }).first().click();
  await expect(page.getByText('1. O que a folha faz?')).toBeVisible();
  const answer = page.getByRole('button', { name: 'Ver resposta' }).first();
  await expect(answer).toHaveAttribute('aria-expanded', 'false');
  await expect(page.getByText('Alimento, pela fotossíntese.')).toHaveCount(0);
  await page.getByRole('button', { name: 'Som', exact: true }).first().click();
  await expect(page.getByText('A folha usa a luz.').first()).toBeVisible();
  await page.getByRole('button', { name: 'Tentar de novo' }).click();
  await expect(page.getByRole('button', { name: 'Tentar de novo' })).toHaveCount(0);
  await page.getByRole('button', { name: 'Fotossíntese', exact: true }).first().click();
  await expect(page.getByRole('button', { name: 'Tentar de novo' })).toHaveCount(0);
  await answer.click();
  await expect(page.getByText('Alimento, pela fotossíntese.')).toBeVisible();
});

test('a janela de nova disciplina tem rótulos, sem emoji pronto, e diz o que falta', async ({ page }) => {
  await page.goto('/study?tab=diverse');
  await page.getByRole('button', { name: 'Nova disciplina' }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog.getByLabel('Emoji da disciplina (opcional)')).toHaveValue('');
  const create = dialog.getByRole('button', { name: 'Criar disciplina' });
  await expect(create).toBeDisabled();
  await expect(create).toHaveAttribute('title', /.+/);
  await dialog.getByLabel('Nome da disciplina').fill('História E2E');
  await dialog.getByText('Não, só minha').click();
  await expect(create).toBeEnabled();
});
