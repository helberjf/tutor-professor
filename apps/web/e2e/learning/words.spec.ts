import type { APIRequestContext } from '@playwright/test';
import { test, expect, signIn } from '../fixtures/test';

async function addWord(api: APIRequestContext, word_en: string, word_pt: string, extra = {}) {
  const response = await api.post('/api/vocabulary', { data: { word_en, word_pt, ...extra } });
  expect(response.ok(), await response.text()).toBeTruthy();
  return response.json();
}

async function answer(api: APIRequestContext, review_item_id: number, times: number) {
  for (let done = 0; done < times; done += 1) {
    const response = await api.post('/api/review/attempt', { data: { card_type: 'vocabulary', review_item_id, correct: true } });
    expect(response.ok(), await response.text()).toBeTruthy();
  }
}

test('cadastra, marca como difícil, encontra na revisão, edita e exclui uma palavra', async ({ page, account }) => {
  await signIn(page, account);
  await page.goto('/words');
  await expect(page.getByText('Nenhuma palavra ainda.', { exact: false })).toBeVisible();

  const form = page.getByRole('form', { name: 'Cadastrar palavra' });
  await form.getByLabel('Palavra ou expressão').fill('through');
  await form.getByLabel('Tradução').fill('através de');
  await form.getByLabel(/É difícil/).check();
  await form.getByRole('button', { name: 'Cadastrar palavra' }).click();
  await expect(page.getByRole('status')).toContainText('"through" entrou na sua lista.');
  await expect(form.getByLabel('Palavra ou expressão')).toBeFocused();
  const row = page.getByRole('list', { name: 'Palavras', exact: true }).getByRole('listitem');
  await expect(row).toHaveCount(1);
  await expect(row).toContainText('Ainda não revisada');
  const english = page.getByRole('button', { name: /^Inglês/ });
  await expect(english).toContainText('0 de 1 palavras aprendidas');
  await expect(english).toContainText('1 difícil');

  // Adding it again shows the one already there.
  await form.getByLabel('Palavra ou expressão').fill('Through');
  await form.getByLabel('Tradução').fill('por');
  await form.getByRole('button', { name: 'Cadastrar palavra' }).click();
  await expect(form.getByRole('alert')).toHaveText('Essa palavra já está na sua lista.');
  await expect(page.getByLabel('Buscar palavra ou tradução')).toHaveValue('Through');
  await expect(row).toHaveCount(1);

  await page.goto('/review');
  await expect(page.getByText('through').first()).toBeVisible();
  await page.getByRole('button', { name: 'Difícil: through' }).click();
  await expect(page.getByRole('button', { name: 'Marcar como difícil: through' })).toBeVisible();

  await page.goto('/words');
  await expect(english).toContainText('0 difíceis');
  await page.getByRole('button', { name: 'Marcar como difícil: through' }).click();
  await expect(english).toContainText('1 difícil');
  await page.getByRole('button', { name: 'Editar: through' }).click();
  await row.getByLabel('Tradução').fill('por meio de');
  await row.getByRole('button', { name: 'Salvar' }).click();
  await expect(row).toContainText('por meio de');
  await page.getByRole('button', { name: 'Excluir: through' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Excluir' }).click();
  await expect(page.getByText('Nenhuma palavra ainda.', { exact: false })).toBeVisible();
});

test('conta as aprendidas em cada idioma, filtra, busca e mostra mais', async ({ page, account, api }) => {
  const learned = await addWord(api, 'bridge', 'ponte');
  await answer(api, learned.id, 3);
  const learning = await addWord(api, 'journey', 'viagem', { is_hard: true });
  await answer(api, learning.id, 1);
  await addWord(api, 'maison', 'casa', { language: 'French' });
  for (let number = 0; number < 30; number += 1) await addWord(api, `word ${number}`, `palavra ${number}`);

  await signIn(page, account);
  await page.goto('/dashboard');
  const progress = page.getByRole('region', { name: 'Progresso do aluno' });
  await expect(progress).toContainText('Inglês1 de 32 palavras aprendidas');
  await expect(progress).toContainText('Francês0 de 1 palavras aprendidas');
  await progress.getByRole('link', { name: 'Ver minhas palavras' }).click();
  await expect(page).toHaveURL(/\/words$/);

  const rows = page.getByRole('list', { name: 'Palavras', exact: true }).getByRole('listitem');
  await expect(rows).toHaveCount(30);
  await page.getByRole('button', { name: 'Ver mais' }).click();
  await expect(rows).toHaveCount(32);
  await expect(page.getByRole('button', { name: 'Ver mais' })).toHaveCount(0);

  await page.getByRole('button', { name: 'Aprendidas', exact: true }).click();
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText('bridge');
  await page.getByRole('button', { name: 'Difíceis', exact: true }).click();
  await expect(rows).toContainText(['journey']);
  await expect(rows).toContainText('Aprendendo: 1 de 3 acertos seguidos');
  await page.getByRole('button', { name: 'Todas', exact: true }).click();
  await page.getByLabel('Buscar palavra ou tradução').fill('pont');
  await expect(rows).toHaveCount(1);

  await page.getByRole('button', { name: /^Francês/ }).click();
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText('maison');
  await expect(page.getByText(/Agora você estuda inglês/)).toBeVisible();
  await expect(page.getByRole('form', { name: 'Cadastrar palavra' }).getByRole('combobox')).toHaveValue('French');
});

for (const width of [320, 1440]) {
  test(`palavras: textos longos cabem na tela em ${width}px`, async ({ page, account, api }) => {
    await addWord(api, 'Pneumonoultramicroscopicsilicovolcanoconiosis'.repeat(2), 'uma palavra comprida demais para caber em uma linha só do celular');
    await page.setViewportSize({ width, height: 844 });
    await signIn(page, account);
    await page.goto('/words');
    await expect(page.getByText(/^Pneumono/).first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBeTruthy();
  });
}
