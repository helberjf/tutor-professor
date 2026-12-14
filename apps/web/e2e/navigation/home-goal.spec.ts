import { test, expect, signIn } from '../fixtures/test';

test('a home mantém outras matérias e usa a meta diária da conta', async ({ page, account, api }, testInfo) => {
  await page.setViewportSize({ width: 393, height: 852 });
  expect((await api.put('/api/study/motivation/goal', {
    data: { daily_reading_goal: 2, daily_reading_goal_unit: 'parts' },
  })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.route('**/api/study/resume', route => route.fulfill({ json: {
    has_resume: true, href: '/lesson', kind: 'language_lesson', label: 'Francês de hoje', updated_at: null,
  } }));
  await page.goto('/');
  await expect(page.getByRole('link', { name: /Continuar de onde parou/ })).toBeVisible();
  const subjects = page.getByRole('link', { name: /Estudar outras matérias/ });
  await expect(subjects).toBeVisible();
  await expect(subjects).toHaveAttribute('href', '/study?tab=diverse');
  const summary = page.locator('[data-home-focus-timer]');
  await expect(summary.getByText('0/2 partes', { exact: true })).toBeVisible();
  await expect(summary.getByText('Meta do dia', { exact: true })).toBeVisible();
  await expect(summary.getByRole('link', { name: /0\/2 partes/ })).toHaveAttribute('href', '/dashboard#daily-reading-goal');
  await page.screenshot({ path: testInfo.outputPath('home-parts-mobile.png') });
  const goal = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Meta de leitura de hoje', exact: true }) }).last();
  await goal.getByRole('button', { name: 'Alterar meta', exact: true }).click();
  await goal.getByLabel('Medir a meta por').selectOption('topics');
  await goal.getByRole('button', { name: '2', exact: true }).click();
  await expect(summary.getByText('0/2 tópicos', { exact: true })).toBeVisible();
  const progress = page.getByRole('region', { name: 'Progresso do aluno', exact: true });
  await expect(progress).toBeVisible();
  for (const width of [320, 393, 768, 1280]) {
    await page.setViewportSize({ width, height: 852 });
    const boxes = await progress.locator(':scope > span').evaluateAll(elements => elements.map(element => {
      const rect = element.getBoundingClientRect();
      return { center: rect.y + rect.height / 2, height: rect.height };
    }));
    expect(boxes).toHaveLength(3);
    for (const box of boxes) {
      expect(Math.abs(box.center - boxes[0].center)).toBeLessThan(2);
      expect(box.height).toBeLessThan(35);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBeTruthy();
  }
});
