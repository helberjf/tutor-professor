import { test, expect, signIn, API_URL } from '../fixtures/test';
import { findOverlaps } from '../support/overlap';

const shot = (name: string) => (process.env.E2E_SHOTS ? { path: `${process.env.E2E_SHOTS}/${name}.png` } : {});
const sizes = [{ width: 390, height: 844 }, { width: 1440, height: 900 }];

test('buscar matéria acha as de outras páginas, sem acento, e volta à lista', async ({ page, api, account }) => {
  const names = ['Programação Avançada', 'Redes', 'Git', 'Docker', 'Cloud', 'Python', 'Java', 'Kotlin', 'React', 'Node', 'Banco de Dados', 'Zig'];
  expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
  for (const name of names) expect((await api.post('/api/coding/subjects', { data: { name } })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.goto('/study?tab=coding');
  const search = page.getByRole('searchbox', { name: 'Buscar matéria' });
  const target = page.getByRole('heading', { name: 'Programação Avançada' });
  await expect(page.getByText('Página 1 de 2')).toBeVisible();
  await expect(target).toHaveCount(0);

  await search.fill('programacao');
  await expect(target).toBeVisible();
  await expect(page.getByText('1 matéria encontrada')).toBeVisible();
  for (const size of sizes) {
    await page.setViewportSize(size);
    expect(await findOverlaps(page), `${size.width}px`).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    await search.evaluate((box) => box.scrollIntoView({ block: 'center' }));
    await page.screenshot(shot(`busca-${size.width}`));
  }
  // Another order keeps the search.
  await page.getByLabel('Ordenar por').selectOption('alphabetical');
  await expect(target).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Redes' })).toHaveCount(0);

  await search.fill('matéria que não existe');
  await expect(page.getByText('Nenhuma matéria com “matéria que não existe”.')).toBeVisible();
  await page.getByRole('button', { name: 'Limpar busca' }).click();
  await expect(search).toHaveValue('');
  await expect(page.getByText('Página 1 de 2')).toBeVisible();
});

test('o repositório vem em páginas de dez, em ordem alfabética', async ({ page, createAccount, playwright }) => {
  test.slow();
  const client = await playwright.request.newContext({ baseURL: API_URL });
  for (let index = 0; index < 11; index += 1) {
    const author = await createAccount({ seed_discipline: true });
    const headers = { Authorization: `Bearer ${author.token}`, 'X-Child-ID': String(author.child_id) };
    const [discipline] = await (await client.get('/api/general/disciplines', { headers })).json();
    expect((await client.put(`/api/general/disciplines/${discipline.id}/visibility`, { headers, data: { is_public: true } })).ok()).toBeTruthy();
  }
  await client.dispose();

  await signIn(page, await createAccount());
  await page.goto('/study?tab=diverse');
  await page.getByRole('button', { name: 'Repositório' }).click();
  const dialog = page.getByRole('dialog', { name: 'Repositório de disciplinas' });
  const cards = dialog.getByRole('article');
  await expect(cards).toHaveCount(10);
  const first = await dialog.getByRole('heading', { level: 3 }).allTextContents();
  expect(first).toEqual([...first].sort((a, b) => a.localeCompare(b, 'pt-BR')));
  await expect(dialog.getByRole('button', { name: 'Anterior' })).toBeDisabled();
  for (const size of sizes) {
    await page.setViewportSize(size);
    await expect(dialog.getByRole('button', { name: 'Próxima' })).toBeInViewport();
    await page.screenshot(shot(`repositorio-${size.width}`));
  }
  await dialog.getByRole('button', { name: 'Próxima' }).click();
  await expect(dialog.getByText(/^Página 2 de/)).toBeVisible();
  const second = await dialog.getByRole('heading', { level: 3 }).allTextContents();
  expect(second.filter((name) => first.includes(name))).toEqual([]);
  // A new search starts on its first page.
  await dialog.getByRole('searchbox').fill(first[0].replace(/^[^\p{L}]+/u, ''));
  await expect(cards).toHaveCount(1);
  await expect(dialog.getByRole('navigation')).toHaveCount(0);
});
