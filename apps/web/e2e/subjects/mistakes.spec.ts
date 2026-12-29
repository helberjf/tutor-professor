import { test, expect, signIn } from '../fixtures/test';
import { API_URL } from '../../scripts/e2e/safety.mjs';

test('revisão da matéria separa perfis, prioriza erros e repete só os que restam', async ({ page, createAccount, request, api }) => {
  const account = await createAccount({ seed_mistakes: true });
  const headers = { Authorization: `Bearer ${account.token}`, 'X-Child-ID': String(account.child_id) };
  const data = { modules: { coding: true, diverse: true } };
  expect((await request.put(`${API_URL}/api/account/modules`, { headers, data })).ok()).toBeTruthy();
  expect((await api.put('/api/account/modules', { data })).ok()).toBeTruthy();
  const subjects = await (await request.get(`${API_URL}/api/coding/subjects`, { headers })).json();
  const { id } = subjects.find((item: { name: string }) => item.name === 'AWS E2E');
  const path = `/api/coding/subjects/${id}/questions/mistakes`;
  const [firstMistake] = await (await request.get(API_URL + path, { headers })).json();
  expect((await api.get(path)).status()).toBe(404);
  expect((await request.get(API_URL + path.replace('/coding/', '/general/'), { headers })).status()).toBe(404);
  await signIn(page, account);
  await page.goto(`/study?tab=coding&subject_id=${id}`);
  const start = page.getByRole('button', { name: 'Revisar erros da matéria' });
  await start.click();
  const dialog = page.getByRole('dialog');
  const click = (name: string) => dialog.getByRole('button', { name, exact: true }).click();
  await expect(dialog.getByText('Questão 1 de 2')).toBeVisible();
  await expect(dialog.getByText('Serviço para Funções?')).toBeVisible();
  await expect(dialog.getByText('Resposta anterior')).toHaveCount(0);
  await click('Lambda');
  await expect(dialog.getByRole('definition').first()).toHaveText('S3');
  await click('Próxima questão');
  await click('S3');
  await click('Ver resultado');
  await click('Revisar erros (1)');
  await expect(dialog.getByText('Serviço para Filas?')).toBeVisible();
  await click('SQS');
  await expect(dialog.getByRole('definition').first()).toHaveText('S3');
  await click('Ver resultado');
  await expect(dialog.getByText('Você corrigiu todos os erros desta rodada!')).toBeVisible();
  await click('Fechar');
  await start.click();
  await expect(page.getByText('Nenhum erro pendente nesta matéria.')).toBeVisible();
  expect(await (await request.get(API_URL + path, { headers })).json()).toEqual([]);

  // A new miss after clearing the subject reopens just that topic's review.
  const wrong = firstMistake.options.find((option: string) => option !== firstMistake.correct_option);
  const attempt = await request.post(`${API_URL}/api/coding/questions/${firstMistake.id}/attempt`, {
    headers, data: { selected_option: wrong },
  });
  expect(attempt.ok()).toBeTruthy();
  await page.goto(`/study?tab=coding&subject_id=${id}&topic_id=${firstMistake.topic_id}`);
  await page.getByRole('button', { name: 'Revisar erros (1)' }).click();
  await expect(dialog.getByText(firstMistake.question, { exact: true })).toBeVisible();
  await click(firstMistake.correct_option);
  await click('Ver resultado');
  await click('Fechar');
  await expect(page.getByRole('button', { name: 'Revisar erros (1)' })).toHaveCount(0);
});

test('gramática preserva o erro ao recarregar e só o remove após salvar o acerto', async ({ page, createAccount }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page, await createAccount({ seed_grammar: true }));
  await page.goto('/grammar');
  await page.getByRole('button', { name: 'Praticar o que falta (2)' }).click();
  const dialog = page.getByRole('dialog');
  const click = (name: string) => dialog.getByRole('button', { name, exact: true }).click();
  await click('is');
  await click('Próxima questão');
  await click('likes');
  await click('Ver resultado');
  await click('Revisar erros (1)');
  await expect(dialog.getByText('Complete: I ___ a student.')).toBeVisible();
  await click('Fechar questões');
  await page.reload();
  const review = page.getByRole('button', { name: 'Revisar erros (1)' });
  await review.click();
  await page.route('**/questions/*/attempt', route => route.fulfill({ status: 422, json: { detail: 'Falha de teste' } }), { times: 1 });
  await click('am');
  await expect(dialog.getByRole('alert')).toBeVisible();
  await click('Tentar salvar novamente');
  await click('Ver resultado');
  await click('Fechar');
  await expect(review).toHaveCount(0);
  await page.reload();
  await expect(page.getByRole('button', { name: 'Praticar o que falta (2)' })).toBeEnabled();
  await expect(review).toHaveCount(0);
});

test('resultado do simulado mostra placar, grade por questão e o que falta', async ({ page, createAccount }, testInfo) => {
  await signIn(page, await createAccount({ seed_grammar: true }));
  await page.goto('/grammar');
  await page.getByRole('button', { name: 'Refazer todas' }).click();
  const dialog = page.getByRole('dialog');
  const click = (name: string) => dialog.getByRole('button', { name, exact: true }).click();
  const card = (label: string) => dialog.getByRole('term').filter({ hasText: label }).locator('xpath=following-sibling::dd');

  // The score follows the student, and the result opens before the last question.
  await expect(dialog.getByText('Respondidas: 0 de 2')).toBeVisible();
  await expect(dialog.getByRole('button', { name: 'Ver resultado' })).toHaveCount(0);
  await click('am');
  await expect(dialog.getByText('Acertos: 1')).toBeVisible();
  await expect(dialog.getByText('Aproveitamento: 100%')).toBeVisible();
  await testInfo.attach('questao', { body: await page.screenshot(), contentType: 'image/png' });
  await click('Ver resultado');
  await expect(dialog.getByText('Resultado parcial: faltam 1 de 2 questões.')).toBeVisible();
  await expect(card('Respondidas')).toHaveText('1/2');
  await expect(card('Aproveitamento')).toHaveText('100%');

  // A blank question resumes the session. A failed save does not trap the student.
  await page.route('**/questions/*/attempt', route => route.fulfill({ status: 422, json: { detail: 'Falha de teste' } }), { times: 1 });
  await click('Questão 2: em branco');
  await click('like');
  await expect(dialog.getByRole('alert')).toBeVisible();
  await click('Ver resultado');
  await expect(card('Erros')).toHaveText('1');
  await expect(card('Aproveitamento')).toHaveText('50%');
  await testInfo.attach('resultado', { body: await page.screenshot(), contentType: 'image/png' });
  await click('Questão 2: não salva');
  await click('Tentar salvar novamente');
  await expect(dialog.getByRole('alert')).toHaveCount(0);
  await click('Voltar ao resultado');

  // An answered question opens for reading, with its explanation, and comes back.
  await click('Questão 1: certa');
  await expect(dialog.getByText('O sujeito I usa am no presente do verbo to be.')).toBeVisible();
  await click('Voltar ao resultado');
  await click('Questão 2: errada');
  await expect(dialog.getByText('No presente simples, she pede o verbo com s.')).toBeVisible();
  await click('Voltar ao resultado');

  await click('Fazer novamente');
  await click('am');
  await click('Próxima questão');
  await click('likes');
  await click('Ver resultado');
  await expect(dialog.getByText('Excelente desempenho!')).toBeVisible();
  await expect(card('Aproveitamento')).toHaveText('100%');
  await expect(dialog.getByRole('button', { name: /^Revisar erros/ })).toHaveCount(0);

  await page.setViewportSize({ width: 390, height: 844 });
  await testInfo.attach('resultado-celular', { body: await page.screenshot(), contentType: 'image/png' });
  await page.evaluate(() => { document.documentElement.dataset.theme = 'dark'; });
  await testInfo.attach('resultado-celular-escuro', { body: await page.screenshot(), contentType: 'image/png' });
  expect(await dialog.evaluate(node => node.scrollWidth <= node.clientWidth)).toBeTruthy();
});
