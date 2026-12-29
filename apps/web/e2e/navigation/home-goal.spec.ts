import { test, expect, signIn } from '../fixtures/test';

test('a home mostra a meta em tópicos e leva até onde ela é alterada', async ({ page, account, api }) => {
  await page.setViewportSize({ width: 393, height: 852 });
  // Saved by an older version of the app, in parts: 10 parts are 2 topics.
  expect((await api.put('/api/study/motivation/goal', {
    data: { daily_reading_goal: 10, daily_reading_goal_unit: 'parts' },
  })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.goto('/');
  const progress = page.getByRole('progressbar', { name: 'Meta do dia' });
  await expect(progress).toBeVisible();
  await expect(page.getByText('0 de 2 tópicos', { exact: true })).toBeVisible();
  await expect(page.locator('main').getByText(/\bpartes\b/)).toHaveCount(0);

  await page.getByRole('main').getByRole('link', { name: 'Editar meta', exact: true }).click();
  await expect(page).toHaveURL(/\/dashboard#daily-reading-goal$/);
  const goal = page.getByRole('region', { name: 'Meta diária', exact: true });
  await goal.getByRole('button', { name: 'Alterar meta', exact: true }).click();
  await goal.getByRole('button', { name: '3', exact: true }).click();
  await expect(goal.getByText('Faltam 3 tópicos para a meta de hoje.')).toBeVisible();
  await page.goto('/');
  await expect(page.getByText('0 de 3 tópicos', { exact: true })).toBeVisible();
});

test('sem meta, a home oferece definir uma', async ({ page, account }) => {
  await signIn(page, account);
  await page.route('**/api/study/motivation', async route => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), daily_reading_goal: null } });
  });
  await page.goto('/');
  await expect(page.getByRole('link', { name: 'Definir a meta do dia' })).toHaveAttribute('href', '/dashboard#daily-reading-goal');
  await expect(page.getByRole('progressbar', { name: 'Meta do dia' })).toHaveCount(0);
});

test('os cartões do acesso rápido têm a mesma altura em qualquer largura', async ({ page, account }) => {
  await signIn(page, account);
  await page.goto('/');
  const cards = page.locator('.home-card');
  await expect(cards).toHaveCount(6);
  for (const width of [320, 393, 768, 1280]) {
    await page.setViewportSize({ width, height: 852 });
    const boxes = await cards.evaluateAll(elements => elements.map(element => {
      const box = element.getBoundingClientRect();
      return { top: Math.round(box.top), height: Math.round(box.height) };
    }));
    for (const top of new Set(boxes.map(box => box.top))) {
      expect(new Set(boxes.filter(box => box.top === top).map(box => box.height)).size, `${width}px`).toBe(1);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBeTruthy();
  }
});
