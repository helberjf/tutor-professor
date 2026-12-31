import { test, expect, signIn } from '../fixtures/test';
import { findBrokenWords } from '../support/overlap';

const sections = (count: number) => Array.from({ length: count }, (_, index) => ({ title: `Parte ${index + 1}`, body: 'Uma URL pré-assinada dá acesso com prazo a um objeto. Quem tem o link não precisa de credencial.' }));
const quiz = (count: number) => Array.from({ length: count }, (_, index) => ({
  id: index + 1, question: `Pergunta ${index + 1}`, options: ['Certa', 'Errada', 'Talvez', 'Nenhuma'], correct_option: 'Certa', explanation: 'Porque sim.',
}));

type Api = import('@playwright/test').APIRequestContext;

/** A lesson with this many parts and questions, bookmarked at the given step. */
async function createLesson(api: Api, parts: number, questions: number, step: number) {
  expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
  expect((await api.put('/api/study/motivation/goal', { data: { daily_reading_goal: 2, daily_reading_goal_unit: 'topics' } })).ok()).toBeTruthy();
  const subject = await (await api.post('/api/coding/subjects', { data: { name: 'DVA-C03 — só o que mudou da DVA-C02' } })).json();
  const topic = await (await api.post(`/api/coding/subjects/${subject.id}/topics`, { data: { title: '06. URLs pré-assinadas: acesso com prazo no S3 e no CloudFront', generate_ai: false } })).json();
  expect((await api.put(`/api/coding/topics/${topic.id}`, { data: { ai_content: { sections: sections(parts), quiz: quiz(questions), flashcards: [] } } })).ok()).toBeTruthy();
  expect((await api.put(`/api/coding/topics/${topic.id}`, { data: { reading_progress: { step_index: step, favorites: [], max_step: step } } })).ok()).toBeTruthy();
  return { url: `/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`, title: topic.title as string };
}

for (const width of [320, 390, 440, 1440]) {
  test(`o contador da aula separa leitura e questões em ${width}px`, async ({ page, account, api }, testInfo) => {
    test.setTimeout(120_000);
    await page.setViewportSize({ width, height: 844 });
    const lesson = await createLesson(api, 8, 15, 5);
    await signIn(page, account);
    await page.goto(lesson.url);
    await page.getByRole('button', { name: /^(Iniciar|Continuar) estudo/ }).click();
    const reader = page.getByRole('dialog', { name: lesson.title });
    const count = reader.getByTestId('reading-step-count').filter({ visible: true });
    const current = count.locator('[aria-current="step"]');
    const next = reader.getByRole('button', { name: 'Próxima etapa do estudo', exact: true });
    const print = async (state: string) => {
      for (const theme of ['light', 'dark']) {
        await page.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
        await page.screenshot({ path: testInfo.outputPath(`aula-${width}-${state}-${theme}.png`), animations: 'disabled', style: 'nextjs-portal { display: none !important }' });
      }
    };

    await expect(count).toHaveText('Leitura 6/8 · Questões 0/15');
    await expect(current).toHaveText('Leitura 6/8');
    await expect(reader.getByRole('status').filter({ visible: true })).toHaveText('Meta do dia: 0/2 tópicos');
    await print('leitura');
    // Both counts stay on one line, and on phones the goal fits beside them.
    const box = async (locator: import('@playwright/test').Locator) => (await locator.boundingBox())!;
    const countBox = await box(count);
    expect(countBox.height).toBeLessThan(26);
    const goalBox = await box(reader.getByRole('status').filter({ visible: true }));
    if (width >= 390) expect(Math.abs(goalBox.y + goalBox.height / 2 - countBox.y - countBox.height / 2)).toBeLessThan(6);
    expect(await findBrokenWords(page)).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);

    await next.click();
    await next.click();
    await expect(count).toHaveText('Leitura 8/8 · Questões 0/15');
    await next.click();
    await expect(count).toHaveText('Leitura 8/8 · Questões 1/15');
    await expect(current).toHaveText('Questões 1/15');
    await print('questoes');
    await reader.getByRole('button', { name: 'Etapa anterior do estudo', exact: true }).click();
    await expect(count).toHaveText('Leitura 8/8 · Questões 0/15');
    await expect(current).toHaveText('Leitura 8/8');
  });
}

for (const { parts, questions, text } of [{ parts: 3, questions: 0, text: 'Leitura 1/3' }, { parts: 0, questions: 2, text: 'Questões 1/2' }]) {
  test(`o contador mostra só o que a aula tem: ${text}`, async ({ page, account, api }) => {
    test.setTimeout(120_000);
    const lesson = await createLesson(api, parts, questions, 0);
    await signIn(page, account);
    await page.goto(lesson.url);
    await page.getByRole('button', { name: /^(Iniciar|Continuar) estudo/ }).click();
    await expect(page.getByRole('dialog', { name: lesson.title }).getByTestId('reading-step-count').filter({ visible: true })).toHaveText(text);
  });
}
