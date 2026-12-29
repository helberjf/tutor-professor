import { test, expect, signIn } from '../fixtures/test';

test('Meu progresso mostra meta diária, contagem da prova e o ano de estudo', async ({ page, createAccount }) => {
  const account = await createAccount({ onboarding_completed: true });
  await signIn(page, account);
  await page.goto('/dashboard');

  await expect(page.getByText('Seu ritmo de estudo', { exact: true })).toBeVisible();
  await expect(page.getByText('Seu ano de estudo', { exact: true })).toBeVisible();
  await expect(page.getByText('0 dias estudados', { exact: true })).toBeVisible();
  // Sem matéria ainda, a contagem manda criar uma.
  await expect(page.getByText('Crie uma matéria em', { exact: false })).toBeVisible();

  // Escolher a meta grava no servidor e sobrevive a um recarregamento.
  await page.getByRole('button', { name: '2', exact: true }).click();
  await expect(page.getByRole('progressbar', { name: 'Meta de hoje' })).toBeVisible();
  await expect(page.getByText('Faltam 2 tópicos para a meta de hoje.')).toBeVisible();
  await page.reload();
  await expect(page.getByText('Faltam 2 tópicos para a meta de hoje.')).toBeVisible();
});

test('Meu progresso mostra a semana e a folga da sequência', async ({ page, createAccount }) => {
  const account = await createAccount({ onboarding_completed: true });
  await signIn(page, account);
  await page.goto('/dashboard');
  await expect(page.getByText('Esta semana x semana passada', { exact: true })).toBeVisible();
  await expect(page.getByText('Folga da semana disponível: faltar um dia não quebra a sequência.')).toBeVisible();
});

test('modo foco pede objetivo, guarda pensamentos e pergunta o resultado no fim', async ({ page, createAccount }) => {
  const account = await createAccount({ onboarding_completed: true });
  await signIn(page, account);
  await page.goto('/study');

  await page.getByRole('button', { name: 'Iniciar', exact: true }).first().click();
  const goalDialog = page.getByRole('dialog', { name: 'O que você vai fazer nestes 25 minutos?' });
  await expect(goalDialog).toBeVisible();
  await goalDialog.getByLabel('Objetivo do pomodoro').fill('Ler as partes 1 a 5 de IAM');
  await goalDialog.getByRole('button', { name: 'Começar foco' }).click();
  await expect(goalDialog).toHaveCount(0);

  await page.getByRole('button', { name: 'Anotar um pensamento para depois' }).click();
  await page.getByLabel('Pensamento para depois', { exact: true }).fill('responder o e-mail do banco');
  await page.getByRole('button', { name: 'Guardar pensamento' }).click();
  await expect(page.getByText('responder o e-mail do banco')).toBeVisible();

  // Fast-forward the pomodoro to its end instead of waiting 25 minutes. Off the
  // study page, which would write its own copy of the timer back.
  await page.goto('/');
  await page.evaluate(() => {
    const key = 'english-kids-tutor:pomodoro:v1';
    const state = JSON.parse(window.localStorage.getItem(key) ?? '{}');
    state.endsAt = Date.now() - 1000;
    window.localStorage.setItem(key, JSON.stringify(state));
  });
  const review = page.getByRole('dialog', { name: 'Pomodoro concluído' });
  await expect(review).toBeVisible();
  await expect(review.getByText('Ler as partes 1 a 5 de IAM')).toBeVisible();
  await expect(review.getByText('responder o e-mail do banco')).toBeVisible();
  await review.getByRole('button', { name: 'Sim', exact: true }).click();
  await expect(review).toHaveCount(0);

  await page.goto('/dashboard');
  await expect(page.getByText(/Foco: 1 de 1 objetivos cumpridos/)).toBeVisible();
});

for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
  test(`na leitura a lâmpada fica no rodapé e a leitura ocupa a tela toda em ${viewport.width}px`, async ({ page, account, api }) => {
    await page.setViewportSize(viewport);
    expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
    const subject = await (await api.post('/api/coding/subjects', { data: { name: 'Leitura E2E' } })).json();
    const topic = await (await api.post(`/api/coding/subjects/${subject.id}/topics`, { data: { title: 'IAM', generate_ai: false } })).json();
    const body = 'Uma policy é um documento JSON que diz quem pode fazer o quê em qual recurso. '.repeat(40);
    expect((await api.put(`/api/coding/topics/${topic.id}`, {
      data: { ai_content: { sections: [{ title: 'Policies', body }, { title: 'Avaliação', body }], quiz: [], flashcards: [] } },
    })).ok()).toBeTruthy();

    await signIn(page, account);
    await page.goto(`/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`);
    await expect(page.getByRole('button', { name: 'Iniciar estudo', exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Iniciar', exact: true }).first().click();
    await page.getByLabel('Objetivo do pomodoro').fill('Ler IAM');
    await page.getByRole('button', { name: 'Começar foco' }).click();

    await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
    const reader = page.getByRole('dialog', { name: 'IAM' });

    // The panel fills the viewport: no margin and no rounded card around it.
    const panel = await reader.locator('> div').first().boundingBox();
    expect(panel).toMatchObject({ x: 0, y: 0, width: viewport.width, height: viewport.height });

    // The bulb sits in the footer, between the buttons, below the text.
    const bulb = reader.getByRole('button', { name: 'Anotar um pensamento para depois' });
    await expect(bulb).toBeVisible();
    await expect(reader.locator('footer').getByRole('button', { name: 'Anotar um pensamento para depois' })).toHaveCount(1);
    const bulbBox = await bulb.boundingBox();
    const mainBox = await reader.locator('main').boundingBox();
    expect(bulbBox!.y).toBeGreaterThanOrEqual(mainBox!.y + mainBox!.height - 1);
    await page.screenshot({ path: test.info().outputPath(`leitura-${viewport.width}.png`) });

    // → turns to the next part and ← back; the daily count follows the same path as "Próximo".
    await page.keyboard.press('ArrowRight');
    await expect(reader.getByRole('heading', { name: 'Avaliação', exact: true })).toBeVisible();
    await page.keyboard.press('ArrowRight');
    await expect(reader.getByRole('heading', { name: 'Avaliação', exact: true })).toBeVisible();
    await expect(reader).toBeVisible();
    await page.keyboard.press('ArrowLeft');
    await expect(reader.getByRole('heading', { name: 'Policies', exact: true })).toBeVisible();

    // The box opens upwards and still fits on the screen.
    await bulb.click();
    await expect(page.getByLabel('Pensamento para depois', { exact: true })).toBeInViewport();
    await page.screenshot({ path: test.info().outputPath(`leitura-caixa-${viewport.width}.png`) });
  });
}
