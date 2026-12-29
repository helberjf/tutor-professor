import { test, expect, signIn } from '../fixtures/test';

/**
 * The whole motivation loop as a learner walks it, in the order a recording
 * would capture: pick a daily goal and an exam date in Meu progresso, finish
 * a lesson and meet the goal, run a focus pomodoro with a goal and a parked
 * thought, and see all of it come back in Meu progresso and on the home.
 */
for (const viewport of [{ width: 1440, height: 1000 }, { width: 390, height: 844 }]) {
  test(`jornada de estudo: meta, prova, leitura e foco em ${viewport.width}px`, async ({ page, account, api }) => {
    test.setTimeout(120_000);
    await page.setViewportSize(viewport);

    // A subject with three lessons; the first has four parts to read.
    expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
    const subject = await (await api.post('/api/coding/subjects', { data: { name: 'DVA-C02 E2E' } })).json();
    const topics = [];
    for (const title of ['IAM para desenvolvedores', 'Lambda', 'DynamoDB']) {
      const created = await api.post(`/api/coding/subjects/${subject.id}/topics`, { data: { title, generate_ai: false } });
      expect(created.status()).toBe(201);
      topics.push(await created.json());
    }
    const sections = ['Policies', 'Avaliação', 'Condições', 'Menor privilégio'].map(title => ({
      title, body: `${title}: texto curto da parte.`,
    }));
    expect((await api.put(`/api/coding/topics/${topics[0].id}`, {
      data: { ai_content: { sections, quiz: [], flashcards: [] } },
    })).ok()).toBeTruthy();

    await signIn(page, account);
    await page.goto('/dashboard');
    await expect(page.getByText('Seu ritmo de estudo', { exact: true })).toBeVisible();

    // 1. Daily goal: 1 topic.
    await page.getByRole('button', { name: '1', exact: true }).click();
    await expect(page.getByText('Falta 1 tópico para a meta de hoje.')).toBeVisible();

    // 2. Exam date three weeks ahead: the countdown and the readiness card appear.
    await page.getByRole('button', { name: 'Definir data da prova' }).click();
    await page.getByLabel('Matéria').selectOption({ label: 'DVA-C02 E2E' });
    const examDay = new Date(Date.now() + 21 * 24 * 3600 * 1000).toISOString().slice(0, 10);
    await page.getByLabel('Data da prova').fill(examDay);
    await page.getByRole('button', { name: 'Salvar' }).click();
    await expect(page.getByText(/^(20|21|22) dias$/)).toBeVisible();
    await expect(page.getByText('0 de 3 tópicos estudados', { exact: false })).toBeVisible();
    await expect(page.getByText('Prontidão: DVA-C02 E2E', { exact: true })).toBeVisible();
    await expect(page.getByRole('link', { name: /IAM para desenvolvedores/ })).toBeVisible();

    // 3. Reading: turning pages does not count, finishing the lesson does.
    await page.getByRole('link', { name: /IAM para desenvolvedores/ }).click();
    await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
    const reader = page.getByRole('dialog', { name: 'IAM para desenvolvedores' });
    const badge = reader.getByRole('status').filter({ visible: true });
    await expect(badge).toHaveText('Meta do dia: 0/1 tópico');
    for (const next of ['Avaliação', 'Condições', 'Menor privilégio']) {
      await reader.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
      await expect(reader.getByRole('heading', { name: next, exact: true })).toBeVisible();
    }
    await expect(badge).toHaveText('Meta do dia: 0/1 tópico');
    await reader.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
    await expect(reader).toHaveCount(0);

    // 4. A focus pomodoro with a goal and one parked thought.
    await page.goto('/study');
    await page.getByRole('button', { name: 'Iniciar', exact: true }).first().click();
    const goalDialog = page.getByRole('dialog', { name: 'O que você vai fazer nestes 25 minutos?' });
    await goalDialog.getByLabel('Objetivo do pomodoro').fill('Revisar condições de IAM');
    await goalDialog.getByRole('button', { name: 'Começar foco' }).click();
    await page.getByRole('button', { name: 'Anotar um pensamento para depois' }).click();
    await page.getByLabel('Pensamento para depois', { exact: true }).fill('pagar o boleto');
    await page.getByRole('button', { name: 'Guardar pensamento' }).click();
    await expect(page.getByText('pagar o boleto')).toBeVisible();

    // Off the study page (which keeps its own copy of the timer), jump to the end.
    await page.goto('/');
    await page.evaluate(() => {
      const key = 'english-kids-tutor:pomodoro:v1';
      const state = JSON.parse(window.localStorage.getItem(key) ?? '{}');
      state.endsAt = Date.now() - 1000;
      window.localStorage.setItem(key, JSON.stringify(state));
    });
    const review = page.getByRole('dialog', { name: 'Pomodoro concluído' });
    await expect(review.getByText('Revisar condições de IAM')).toBeVisible();
    await expect(review.getByText('pagar o boleto')).toBeVisible();
    await review.getByRole('button', { name: 'Sim', exact: true }).click();
    await expect(review).toHaveCount(0);

    // 5. The home celebrates it: how much of the subject, the streak and the goal.
    await page.reload();
    await expect(page.getByRole('heading', { level: 2, name: 'Você já estudou 33% de DVA-C02 E2E.' })).toBeVisible();
    await expect(page.getByText('Meta de hoje batida. Sua evolução continua!')).toBeVisible();
    await expect(page.getByText('1 dia seguido', { exact: true })).toBeVisible();

    // 6. And Meu progresso keeps the details.
    await page.goto('/dashboard');
    await expect(page.getByText('Meta batida! O dia já conta para a sequência.')).toBeVisible();
    await expect(page.getByText(/Foco: 1 de 1 objetivos cumpridos/)).toBeVisible();
    await expect(page.getByText('1 dia estudado', { exact: true })).toBeVisible();
    await expect(page.getByText('Folga da semana disponível: faltar um dia não quebra a sequência.')).toBeVisible();
    // Names what is too wide instead of only saying that something is.
    const wide = await page.evaluate(() => {
      const limit = document.documentElement.clientWidth + 1;
      if (document.documentElement.scrollWidth <= limit) return [];
      return [...document.querySelectorAll<HTMLElement>('main *')].filter(element => element.getBoundingClientRect().right > limit)
        .map(element => `${element.tagName} .${element.className} "${element.innerText?.slice(0, 40)}"`);
    });
    expect(wide).toEqual([]);
  });
}
