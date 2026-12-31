import type { Page } from '@playwright/test';
import { test, expect, signIn } from '../fixtures/test';
import { findOverlaps } from '../support/overlap';

test('seletor mantém Programação e a disciplina escolhida ao alternar abas', async ({ page, api, account }) => {
  expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
  const response = await api.post('/api/general/disciplines', { data: { name: 'Francês E2E', icon_emoji: '🇫🇷' } });
  expect(response.ok()).toBeTruthy();
  const discipline = await response.json();
  await signIn(page, account);
  await page.goto('/study?tab=coding#english-grammar');
  const picker = page.getByRole('combobox', { name: 'Abrir lista de disciplinas' });
  await expect(picker).toHaveValue('coding');
  await page.getByRole('button', { name: 'English', exact: true }).click();
  await page.getByRole('button', { name: 'Matérias', exact: true }).click();
  await expect(picker).toHaveValue('coding');
  expect(new URL(page.url()).hash).toBe('');
  await picker.selectOption(`discipline:${discipline.id}`);
  await page.getByRole('button', { name: 'Resumo', exact: true }).click();
  await page.getByRole('button', { name: 'Matérias', exact: true }).click();
  await expect(picker).toHaveValue(`discipline:${discipline.id}`);
});

const lastSubject = (page: Page) => page.getByRole('button', { name: /^Última matéria estudada/ });
const scrolled = (page: Page) => page.evaluate(() => Math.round(window.scrollY));

for (const [width, height] of [[390, 844], [1440, 900]]) {
  test(`Matérias abre no topo e oferece a última matéria em ${width}px`, async ({ page, api, account }) => {
    await page.setViewportSize({ width, height });
    const create = async (path: string, name: string) => {
      const response = await api.post(path, { data: { name } });
      expect(response.ok(), await response.text()).toBeTruthy();
      return response.json();
    };
    const first = await create('/api/general/disciplines', 'Administração E2E');
    const other = await create('/api/general/disciplines', 'Direito E2E');
    const opened = await create(`/api/general/subjects?discipline_id=${first.id}`, 'Gestão E2E');
    const last = await create(`/api/general/subjects?discipline_id=${other.id}`, 'Constitucional E2E');
    expect((await api.post(`/api/general/subjects/${last.id}/use`)).ok()).toBeTruthy();
    await signIn(page, account);
    await page.goto('/study?tab=diverse');

    // The first discipline and its list, with the screen still at the top.
    const picker = page.getByRole('combobox', { name: 'Abrir lista de disciplinas' });
    await expect(page.getByRole('heading', { name: opened.name, level: 3 })).toBeVisible();
    await expect(lastSubject(page)).toContainText(last.name);
    await expect(lastSubject(page)).toBeInViewport({ ratio: 1 });
    await expect(picker).toHaveValue(`discipline:${first.id}`);
    expect(await scrolled(page)).toBe(0);
    expect(await findOverlaps(page)).toEqual([]);

    // The button works from the simulado too, which has no subject to open.
    await page.getByRole('button', { name: /^Modo simulado/ }).click();
    await lastSubject(page).click();
    await expect(page.getByRole('heading', { name: last.name, level: 1 })).toBeVisible();
    await expect(picker).toHaveValue(`discipline:${other.id}`);
    await expect(lastSubject(page)).toHaveCount(0);

    // Opening another subject makes it the last one; leaving and coming back keeps the top.
    await picker.selectOption(`discipline:${first.id}`);
    await page.getByRole('heading', { name: opened.name, level: 3 }).click();
    await expect(page.getByRole('heading', { name: opened.name, level: 1 })).toBeVisible();
    await page.getByRole('button', { name: 'Todas as matérias' }).click();
    await expect(lastSubject(page)).toContainText(opened.name);
    await page.getByRole('button', { name: 'Resumo', exact: true }).click();
    await expect(lastSubject(page)).toHaveCount(0);
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
    await page.getByRole('button', { name: 'Matérias', exact: true }).click();
    await expect(page.getByRole('heading', { name: opened.name, level: 3 })).toBeVisible();
    await expect(lastSubject(page)).toContainText(opened.name);
    expect(await scrolled(page)).toBe(0);

    // Deleting it offers the one before.
    await page.getByRole('button', { name: 'Remover matéria' }).click();
    await page.getByRole('button', { name: 'Excluir matéria', exact: true }).click();
    await expect(lastSubject(page)).toContainText(last.name);
  });
}

test('a última matéria de Programação só abre pelo botão', async ({ page, api, account }) => {
  expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
  const response = await api.post('/api/coding/subjects', { data: { name: 'Última matéria E2E' } });
  expect(response.ok()).toBeTruthy();
  const subject = await response.json();
  expect((await api.post(`/api/coding/subjects/${subject.id}/use`)).ok()).toBeTruthy();
  await signIn(page, account);
  await page.goto('/study');
  await page.getByRole('button', { name: 'Matérias', exact: true }).click();
  const picker = page.getByRole('combobox', { name: 'Abrir lista de disciplinas' });
  await expect(page.getByRole('heading', { name: 'Crie sua primeira disciplina' })).toBeVisible();
  await expect(picker).toHaveValue('');
  await lastSubject(page).click();
  await expect(page.getByRole('heading', { name: 'Última matéria E2E', level: 1 })).toBeVisible();
  await expect(picker).toHaveValue('coding');
});

test('quem ainda não estudou nenhuma matéria não vê o botão', async ({ page, createAccount }) => {
  await signIn(page, await createAccount({ seed_discipline: true }));
  const resume = page.waitForResponse((response) => response.url().includes('/api/study/resume?scope=curriculum'));
  await page.goto('/study?tab=diverse');
  await resume;
  await expect(page.getByRole('heading', { name: 'Folhas', level: 3 })).toBeVisible();
  await expect(lastSubject(page)).toHaveCount(0);
});
