import { test, expect, signIn } from '../fixtures/test';

for (const width of [1440, 390]) {
test(`meta por tópicos persiste entre dashboard e Objetivos em ${width}px`, async ({ page, createAccount }) => {
  test.setTimeout(120_000);
  await page.setViewportSize({ width, height: 900 });
  const account = await createAccount({ onboarding_completed: true });
  await signIn(page, account);
  await page.goto('/dashboard');
  const goal = page.getByRole('region', { name: 'Meta diária', exact: true });
  await goal.getByLabel('Medir a meta por').selectOption('topics');
  await goal.getByRole('button', { name: '2', exact: true }).click();
  await expect(goal.getByText('Faltam 2 tópicos completos para a meta de hoje.')).toBeVisible();
  await page.reload();
  await expect(goal.getByText('Faltam 2 tópicos completos para a meta de hoje.')).toBeVisible();
  await page.goto('/objectives');
  const size = await page.evaluate(() => ({ client: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth }));
  expect(size.scroll).toBeLessThanOrEqual(size.client + 1);
  await expect(goal.getByText('Faltam 2 tópicos completos para a meta de hoje.')).toBeVisible();
  await goal.getByRole('button', { name: 'Alterar meta', exact: true }).click();
  await goal.getByRole('button', { name: '1', exact: true }).click();
  await expect(goal.getByText('Falta 1 tópico completo para a meta de hoje.')).toBeVisible();
  await page.goto('/dashboard');
  await expect(goal.getByText('Falta 1 tópico completo para a meta de hoje.')).toBeVisible();
  await goal.getByRole('button', { name: 'Alterar meta', exact: true }).click();
  await goal.getByLabel('Medir a meta por').selectOption('parts');
  await goal.getByLabel('Quantidade por dia').fill('7');
  await goal.getByRole('button', { name: 'Salvar meta', exact: true }).click();
  await expect(goal.getByText('Faltam 7 partes. Cada “Próximo” na leitura conta.')).toBeVisible();
  await goal.getByRole('button', { name: 'Alterar meta', exact: true }).click();
  await goal.getByLabel('Medir a meta por').selectOption('topics');
  await goal.getByRole('button', { name: 'Cancelar', exact: true }).click();
  await expect(goal.getByText('Faltam 7 partes. Cada “Próximo” na leitura conta.')).toBeVisible();
  await goal.getByRole('button', { name: 'Alterar meta', exact: true }).click();
  await goal.getByRole('button', { name: 'Sem meta', exact: true }).click();
  await expect(goal.getByLabel('Medir a meta por')).toBeVisible();
});

}

test('a leitura só fecha a meta por tópicos ao concluir os dois tópicos', async ({ page, account, api }) => {
  test.setTimeout(120_000);
  expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
  const subject = await (await api.post('/api/coding/subjects', { data: { name: 'Meta por tópicos E2E' } })).json();
  const topics = [];
  for (const title of ['Primeiro tópico', 'Segundo tópico']) {
    const created = await api.post(`/api/coding/subjects/${subject.id}/topics`, { data: { title, generate_ai: false } });
    expect(created.status()).toBe(201);
    const topic = await created.json();
    topics.push(topic);
    expect((await api.put(`/api/coding/topics/${topic.id}`, {
      data: { ai_content: { sections: ['Parte A', 'Parte B', 'Parte C'].map(title => ({ title, body: 'Texto de estudo.' })), quiz: [], flashcards: [] } },
    })).ok()).toBeTruthy();
  }
  expect((await api.put('/api/study/motivation/goal', { data: { daily_reading_goal: 2, daily_reading_goal_unit: 'topics' } })).ok()).toBeTruthy();
  await signIn(page, account);
  for (const [index, topic] of topics.entries()) {
    await page.goto(`/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`);
    await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
    const reader = page.getByRole('dialog', { name: topic.title });
    const badge = reader.getByRole('status').filter({ visible: true });
    await expect(badge).toHaveText(`Meta do dia: ${index}/2 tópicos`);
    for (let step = 0; step < 2; step++) {
      await reader.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
      await expect(badge).toHaveText(`Meta do dia: ${index}/2 tópicos`);
    }
    const completed = page.waitForResponse(response => response.request().method() === 'PUT' && response.url().endsWith(`/api/coding/topics/${topic.id}`) && response.request().postDataJSON()?.status === 'studied');
    await reader.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
    expect((await completed).ok()).toBeTruthy();
    await expect(reader).toHaveCount(0);
  }
  // Finishing the same studied topic again must remain at two, and sends an
  // explicit completion rather than relying on a status transition.
  const topic = topics[0];
  await page.goto(`/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`);
  await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
  const reader = page.getByRole('dialog', { name: topic.title });
  for (let step = 0; step < 2; step++) {
    await reader.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
  }
  const saved = page.waitForResponse(response => response.request().method() === 'PUT' && response.url().endsWith(`/api/coding/topics/${topic.id}`) && response.request().postDataJSON()?.reading_completed === true);
  await reader.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
  expect((await saved).ok()).toBeTruthy();
  await expect(reader).toHaveCount(0);
  const state = await (await api.get('/api/study/motivation')).json();
  expect(state.topics_completed_today).toBe(2);
  await page.goto('/dashboard');
  await expect(page.getByRole('region', { name: 'Meta diária', exact: true }).getByText('Meta batida! O dia já conta para a sequência.')).toBeVisible();
});


test('uma API antiga não pode salvar uma meta por tópicos como partes', async ({ page, createAccount }) => {
  const account = await createAccount({ onboarding_completed: true });
  await signIn(page, account);
  await page.goto('/dashboard');
  const goal = page.getByRole('region', { name: 'Meta diária', exact: true });
  await goal.getByLabel('Medir a meta por').selectOption('topics');
  let writes = 0;
  await page.route('**/api/study/motivation', async route => {
    const response = await route.fetch();
    const old = await response.json();
    delete old.daily_reading_goal_unit;
    delete old.topics_completed_today;
    await route.fulfill({ response, json: old });
  });
  await page.route('**/api/study/motivation/goal', async route => {
    writes++;
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ daily_reading_goal: 2, reading_parts_today: 10 }) });
  });
  await goal.getByRole('button', { name: '2', exact: true }).click();
  await expect(goal.getByRole('alert')).toHaveText('O servidor precisa ser atualizado para usar metas por tópicos. A meta não foi alterada.');
  expect(writes).toBe(0);
  await expect(goal.getByLabel('Medir a meta por')).toHaveValue('topics');
});
