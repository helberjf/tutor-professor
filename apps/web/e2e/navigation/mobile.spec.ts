import { test, expect, signIn } from '../fixtures/test';

for (const path of ['/login', '/study', '/objectives', '/study-log']) {
  test(`mobile: ${path} mantém conteúdo e ações dentro da viewport`, async ({ page, account }) => {
    if (path !== '/login') await signIn(page, account);
    await page.goto(path);
    const expected = path === '/login' ? 'Entrar na sua conta' : path === '/study' ? '3 frases por dia' : path === '/objectives' ? 'Objetivos' : 'Controle de estudos';
    await expect(page.getByRole('heading', { name: expected, exact: true })).toBeVisible();
    const dimensions = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth }));
    expect(dimensions.scroll).toBeLessThanOrEqual(dimensions.width + 1);
  });
}

test('mobile: o painel de ritmo cabe na tela, com o mapa rolando por dentro', async ({ page, account }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page, account);
  await page.goto('/dashboard');
  await expect(page.getByText('Seu ritmo de estudo', { exact: true })).toBeVisible();
  await expect(page.getByText('Esta semana x semana passada', { exact: true })).toBeVisible();
  const dimensions = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth }));
  expect(dimensions.scroll).toBeLessThanOrEqual(dimensions.width + 1);
  // The year grid is wider than a phone: it scrolls inside its box, already at today.
  const grid = page.getByRole('img', { name: /dias estudados/ }).locator('..');
  const scroll = await grid.evaluate((element) => ({ left: element.scrollLeft, max: element.scrollWidth - element.clientWidth }));
  expect(scroll.max).toBeGreaterThan(0);
  expect(scroll.left).toBeGreaterThanOrEqual(scroll.max - 1);
});

test('mobile: títulos longos na prontidão e na contagem quebram linha em vez de alargar a página', async ({ page, account }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await signIn(page, account);
  // A fresh account has no subject, so the real response is widened with the
  // long AWS topic titles that pushed the home sideways on a phone.
  const name = 'DVA-C02 — Revisão Sol 6.1';
  await page.route('**/api/study/motivation', async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.exams = [{ subject_id: 1, subject_name: name, days_left: 30, exam_date: '2027-01-05', topics_done: 18, topics_total: 34 }];
    body.readiness = [{
      subject_id: 1, subject_name: name, score: 77, coverage_percent: 53, practice_accuracy_percent: 67,
      practice_answers: 3, last_exam_score: null, passing_percent: 72, domains: [],
      next_topics: [
        { topic_id: 19, title: '19. STS e roles: credenciais temporárias, trust policy e acesso entre contas', accuracy_percent: null },
        { topic_id: 20, title: '20. Cognito: user pools, identity pools, tokens e autorização de APIs', accuracy_percent: 50 },
      ],
    }];
    await route.fulfill({ response, json: body });
  });
  await page.goto('/dashboard');
  await expect(page.getByText(`Prontidão: ${name}`, { exact: true })).toBeVisible();
  const dimensions = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth }));
  expect(dimensions.scroll).toBeLessThanOrEqual(dimensions.width + 1);
  const longTopic = page.getByRole('link', { name: /20\. Cognito/ });
  await longTopic.scrollIntoViewIfNeeded();
  await expect(longTopic).toBeInViewport({ ratio: 1 });
});

test('mobile: o modo foco abre o objetivo e a lâmpada sem sair da viewport', async ({ page, account }) => {
  await signIn(page, account);
  await page.goto('/study');
  await page.getByRole('button', { name: 'Iniciar', exact: true }).first().click();
  const goalDialog = page.getByRole('dialog', { name: 'O que você vai fazer nestes 25 minutos?' });
  await expect(goalDialog.getByRole('button', { name: 'Começar foco' })).toBeInViewport();
  await goalDialog.getByLabel('Objetivo do pomodoro').fill('Revisar Lambda');
  await goalDialog.getByRole('button', { name: 'Começar foco' }).click();
  const bulb = page.getByRole('button', { name: 'Anotar um pensamento para depois' });
  await expect(bulb).toBeInViewport();
  await bulb.click();
  await expect(page.getByLabel('Pensamento para depois', { exact: true })).toBeInViewport();
  const dimensions = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth }));
  expect(dimensions.scroll).toBeLessThanOrEqual(dimensions.width + 1);
});
