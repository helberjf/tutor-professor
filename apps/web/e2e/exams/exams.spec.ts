import { test, expect, signIn, API_URL } from '../fixtures/test';

test('responde simulado com acerto e erro e confirma o resultado persistido', async ({ page, createAccount }) => {
  const account = await createAccount({ seed_exam: true });
  await signIn(page, account);
  await page.goto('/exams');
  await page.getByRole('button', { name: 'Fazer simulado', exact: true }).click();
  const first = page.getByRole('heading', { name: /^Traduza:/ });
  await expect(first).toBeVisible();
  const question = await first.textContent();
  const correct = question?.includes('Good morning') ? 'Bom dia' : 'Obrigado';
  await page.getByRole('button', { name: correct, exact: true }).click();
  await page.getByRole('button', { name: 'Próxima', exact: true }).click();
  await page.getByRole('button', { name: 'Por favor', exact: true }).click();
  const finished = page.waitForResponse(response => response.url().includes('/finish') && response.request().method() === 'POST');
  await page.getByRole('button', { name: 'Finalizar e ver resultado' }).click();
  const response = await finished;
  expect(response.ok()).toBeTruthy();
  const result = await response.json();
  expect(result.attempt.correct_count).toBe(1);
  expect(result.attempt.score_percent).toBe(50);
  await expect(page.getByText('50%', { exact: true }).first()).toBeVisible();
  await page.reload();
  await expect(page.getByText(/melhor: 50%/)).toBeVisible();
});

test('simulado sem banco de questões não inicia e campos fora do limite são recusados', async ({ api }) => {
  expect((await api.post('/api/exams', { data: { name: 'Inválido', question_count: 0 } })).status()).toBe(422);
  const exam = await api.post('/api/exams', { data: { name: 'Sem questões E2E', question_count: 2 } });
  expect(exam.status()).toBe(201);
  const { id } = await exam.json();
  expect((await api.post(`/api/exams/${id}/attempts`)).status()).toBe(422);
});

// Recorded with codegen, then reviewed.
test('entregar com questão em branco avisa que ela conta como erro', async ({ page, createAccount }) => {
  await signIn(page, await createAccount({ seed_exam: true }));
  await page.goto('/exams');
  await page.getByRole('button', { name: 'Fazer simulado', exact: true }).click();
  await page.getByRole('button', { name: 'Bom dia', exact: true }).click();
  await page.getByRole('button', { name: 'Próxima', exact: true }).click();
  await page.getByRole('button', { name: 'Finalizar e ver resultado' }).click();
  const warning = page.getByRole('dialog', { name: 'Entregar com 1 questão em branco?' });
  await expect(warning.getByText('Questão em branco conta como erro.')).toBeVisible();
  await warning.getByRole('button', { name: 'Entregar assim mesmo' }).click();
  await expect(page.getByText('1 em branco, contada como erro')).toBeVisible();
});

test('montar simulado começa com um clique e com a quantidade que a matéria tem', async ({ page, createAccount, request }) => {
  const account = await createAccount({ seed_mistakes: true });
  expect((await request.put(`${API_URL}/api/account/modules`, {
    headers: { Authorization: `Bearer ${account.token}`, 'X-Child-ID': String(account.child_id) }, data: { modules: { coding: true } },
  })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.goto('/exams');
  await expect(page.getByLabel('Questões por prova')).toHaveValue('4');
  await expect(page.getByText('Cerca de 8 min, com o tempo na tela. Questão em branco conta como erro.')).toBeVisible();
  await page.getByRole('button', { name: 'Criar simulado e começar' }).click();
  await expect(page.getByRole('heading', { name: /^Serviço para/ })).toBeVisible();
  await expect(page.getByText(/^\d+:\d{2}$/).first()).toBeVisible();
});
