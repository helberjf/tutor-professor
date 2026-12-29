// Run against an isolated local `next dev` with NEXT_PUBLIC_API_BASE_URL=https://exam-preview.invalid.
// Every backend response is synthetic. Other external network access is blocked.
import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import { chromium, expect } from '@playwright/test';
const origin = process.env.EXAM_PREVIEW_URL || 'http://127.0.0.1:3198';
const output = process.env.EXAM_PREVIEW_OUTPUT || 'test-results/exam-generation';
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'pt-BR', serviceWorkers: 'block' });
const errors = [];
const page = await context.newPage();
page.on('pageerror', (error) => errors.push(error.message));
const calls = [];
const exam = { id: 1, name: 'Direito Constitucional', code: 'mock', subject_id: 1, question_count: 20, duration_minutes: 60, passing_percent: 70, domains: [], created_at: '2026-12-10T10:00:00Z' };
let paper = { id: 7, exam_id: 1, status: 'planned', question_count: 10, duration_minutes: 30, generated_count: 0, plan: [{ domain: 'Direitos fundamentais', count: 5, source_label: 'Constituição — material salvo' }, { domain: 'Organização do Estado', count: 5, source_label: 'Aula de organização do Estado' }], error: null, created_at: '2026-12-10T10:00:00Z' };
let planned = false;
let advances = 0;
let activeMode = null;
const practicePayloads = [];
await context.addInitScript(() => {
  localStorage.setItem('english-kids-tutor.session-token', 'synthetic-preview');
  localStorage.setItem('english-kids-tutor.active-child-id', '1');
  localStorage.setItem('english-kids-tutor.active-child-id.explicit', 'true');
  localStorage.setItem('english-kids-tutor.locale-preference', 'pt-BR');
});
await page.route('**/*', async (route) => {
  const request = route.request(), url = new URL(request.url());
  if (url.origin === origin) return route.continue();
  if (url.hostname !== 'exam-preview.invalid') return route.abort('blockedbyclient');
  const path = url.pathname;
  calls.push(`${request.method()} ${path}`);
  let body = {};
  if (path === '/api/auth/me') body = { id: 1, first_name: 'Preview', last_name: '', email: 'preview@example.invalid', status: 'approved', is_admin: false, modules: { exams: true } };
  else if (path === '/api/parent/children') body = [{ id: 1, name: 'Preview', age: 20 }];
  else if (path === '/api/parent/progress') body = [];
  else if (path === '/api/child/level') body = { target_language: 'English' };
  else if (path === '/api/exams/sources') body = [];
  else if (path === '/api/exams') body = [{ exam, pool_size: 12, pool_by_domain: [], best_score_percent: 70, attempts_count: 2, active_attempt_id: null, active_seconds_remaining: null, mistakes_count: 3, error_history: [{ attempt_id: 1, mode: 'standard', finished_at: '2026-12-10T10:00:00Z', total: 10, errors: 3, error_percent: 30 }, { attempt_id: 2, mode: 'competition', finished_at: '2026-12-10T11:00:00Z', total: 10, errors: 5, error_percent: 50 }] }];
  else if (path === '/api/exams/1/papers' && request.method() === 'GET') body = planned ? [paper] : [];
  else if (path === '/api/exams/1/papers' && request.method() === 'POST') { planned = true; body = paper; }
  else if (path.endsWith('/advance')) {
    advances++;
    paper = advances === 1 ? { ...paper, status: 'incomplete', generated_count: 5, error: 'Revisão rejeitou o lote. Retome para tentar novamente.' } : { ...paper, status: 'ready', generated_count: 10, error: null };
    body = paper;
  } else if (path === '/api/exams/1/papers/7/attempts') { activeMode = 'competition'; body = {
    exam, attempt: { id: 4, exam_id: 1, mode: 'competition', paper_id: 7, duration_minutes: 30, status: 'in_progress', question_count: 10, started_at: new Date().toISOString(), correct_count: 0 },
    questions: [{ id: 1, order_index: 0, domain: 'Direitos fundamentais', question: 'Qual garantia está prevista no material?', options: ['Alternativa A', 'Alternativa B', 'Alternativa C', 'Alternativa D', 'Alternativa E'], response_type: 'single' }], answers: [], seconds_remaining: 1800, resumed: false,
  }; }
  else if (path === '/api/exams/attempts/4/finish') {
    activeMode = null;
    body = { exam, attempt: { id: 4, exam_id: 1, mode: 'competition', paper_id: 7, duration_minutes: 30, duration_seconds: 30, status: 'finished', correct_count: 0, question_count: 1, score_percent: 0, passed: false, domain_breakdown: {} }, review: [{ question: { id: 1, exam_id: 1, domain: 'Direitos fundamentais', question: 'Qual garantia está prevista no material?', options: ['Alternativa A', 'Alternativa B'], correct_options: ['Alternativa B'], explanation: 'A garantia está descrita no material.', option_explanations: { 'Alternativa A': 'Não corresponde ao material.', 'Alternativa B': 'Corresponde ao trecho citado.' }, source_excerpt: 'Trecho literal sintético para revisão.', reference_url: null }, selected_options: [], correct: false }] };
  }
  else if (path.endsWith('/questions/generate')) { practicePayloads.push(request.postDataJSON()); body = { created: 5, pool_size: 17 }; }
  if (path === '/api/exams') {
    body[0].active_mode = activeMode;
    body[0].active_paper_id = activeMode ? 7 : null;
    body[0].active_attempt_id = activeMode ? 4 : null;
    body[0].active_seconds_remaining = activeMode ? 1800 : null;
    body[0].error_history.push({ attempt_id: 3, mode: 'standard', finished_at: '2026-12-09T10:00:00Z', total: 10, errors: 5, error_percent: 50 });
  }
  return route.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': origin, 'access-control-allow-credentials': 'true' }, body: JSON.stringify(body) });
});
try {
  await page.goto(`${origin}/exams`);
  await expect(page.getByRole('heading', { name: 'Prova normal', exact: true, level: 4 })).toBeVisible({ timeout: 90000 });
  await expect(page.getByRole('heading', { name: 'Prova estilo concurso', exact: true, level: 4 })).toBeVisible();
  await expect(page.getByText('Variação dos erros: -20 p.p. em relação à prova anterior.', { exact: true })).toBeVisible();
  await expect(page.getByText(/Ao usar os créditos do app/)).toBeVisible();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true, 'mode cards fit a 390px viewport');
  await page.screenshot({ path: `${output}/mobile-modes.png`, fullPage: true });
  await page.getByRole('button', { name: 'Ver provas e planejar' }).click();
  await expect(page.getByRole('heading', { name: 'Planejar nova prova' })).toBeVisible();
  assert.equal(calls.filter((call) => call.startsWith('POST')).length, 0, 'opening choices must not trigger generation');
  await page.getByRole('button', { name: 'Criar plano de cobertura' }).click();
  await expect(page.getByRole('heading', { name: 'Cobertura e fontes' })).toBeVisible();
  assert.equal(advances, 0, 'coverage is shown before paid generation');
  await page.getByRole('heading', { name: 'Cobertura e fontes' }).scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${output}/mobile-coverage.png` });
  await page.getByRole('button', { name: 'Gerar prova com IA', exact: true }).click();
  await expect(page.getByText(/Prova incompleta/)).toBeVisible();
  assert.equal(advances, 1, 'incomplete stops automatic requests');
  await page.getByRole('button', { name: 'Fechar', exact: true }).click();
  await page.getByRole('button', { name: 'Ver provas e planejar' }).click();
  await expect(page.getByText('5 de 10 questões salvas', { exact: true })).toBeVisible();
  assert.equal(advances, 1, 'reopening resumes saved selection without auto-generation');
  await page.getByRole('button', { name: 'Retomar geração com IA' }).click();
  await expect(page.getByRole('button', { name: 'Iniciar ou retomar prova pronta' })).toBeVisible();
  await page.getByRole('button', { name: 'Iniciar ou retomar prova pronta' }).click();
  await expect(page.getByRole('heading', { name: 'Qual garantia está prevista no material?' })).toBeVisible();
  await expect(page.getByText('30 min', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Sair do simulado sem perder o progresso' }).click();
  await expect(page.getByRole('button', { name: 'Fazer simulado', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Continuar prova estilo concurso' }).click();
  await expect(page.getByRole('heading', { name: 'Qual garantia está prevista no material?' })).toBeVisible();
  assert.equal(calls.filter((call) => call === 'POST /api/exams/1/attempts').length, 0, 'competition resume must never call normal start');
  assert.equal(calls.filter((call) => call === 'POST /api/exams/1/papers/7/attempts').length, 2);
  await page.getByRole('button', { name: 'Sair do simulado sem perder o progresso' }).click();
  await page.locator('summary').filter({ hasText: 'Gerar questões com IA' }).click();
  const practice = page.locator('form').filter({ has: page.getByLabel('Tipo de prática') });
  await practice.getByLabel('Tipo de prática').selectOption('mistakes');
  await practice.getByLabel('Quantidade de questões (1 a 20)').fill('3');
  await practice.getByLabel('Contexto adicional (opcional)').fill('Priorizar garantias constitucionais');
  await practice.getByRole('button', { name: 'Gerar questões com IA', exact: true }).click();
  await expect(page.getByText('5 questões criadas. Acervo normal: 17.', { exact: true })).toBeVisible();
  assert.deepEqual(practicePayloads, [{ mode: 'mistakes', count: 3, context: 'Priorizar garantias constitucionais' }]);
  await page.getByRole('button', { name: 'Continuar prova estilo concurso' }).click();
  await page.getByRole('button', { name: 'Finalizar e ver resultado' }).click();
  await page.getByRole('button', { name: 'Entregar assim mesmo' }).click();
  await page.locator('summary').filter({ hasText: 'Gerar questões com base nestes erros' }).click();
  await expect(page.getByLabel('Tipo de prática')).toHaveValue('mistakes');
  await page.getByRole('button', { name: 'Gerar questões com IA', exact: true }).click();
  await expect(page.getByText('5 questões criadas. Acervo normal: 17.', { exact: true })).toBeVisible();
  assert.deepEqual(practicePayloads[1], { mode: 'mistakes', count: 5, context: '', attempt_id: 4 });
  await page.getByRole('button', { name: 'Revisar a que errei' }).click();
  await expect(page.locator('blockquote')).toContainText('Trecho literal sintético para revisão.');
  await expect(page.getByText('Corresponde ao trecho citado.', { exact: true })).toBeVisible();
  assert.deepEqual(errors, []);
  console.log(`Exam browser interactions passed. Mobile screenshots: ${output}`);
} finally { await browser.close(); }
