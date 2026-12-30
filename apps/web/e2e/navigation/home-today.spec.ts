import { test, expect, signIn } from '../fixtures/test';
import { findBrokenWords, findOverlaps, printWholePage } from '../support/overlap';

const sizes = [
  { name: 'celular', width: 390, height: 844 },
  { name: 'computador', width: 1440, height: 900 },
] as const;

/** Real answers of a new account, widened with what a long-time student has. */
async function withHistory(page: import('@playwright/test').Page) {
  await page.route('**/api/study/session', async route => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), due_review: 72, pending_questions: 4 } });
  });
  await page.route('**/api/study/resume', route => route.fulfill({ json: {
    has_resume: true, href: '/study?tab=diverse&subject_id=3', kind: 'coding_topic', label: 'Direito Administrativo — Atos administrativos', updated_at: null,
    last_subject: { id: 3, name: 'Direito Administrativo', href: '/study?tab=diverse&subject_id=3', topics_total: 20, topics_done: 4 },
  } }));
  await page.route('**/api/progress', async route => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), study_streak_count: 5 } });
  });
  await page.route('**/api/study/motivation', async route => {
    const response = await route.fetch();
    const body = await response.json();
    const names = ['Português', 'Direito Constitucional', 'Direito Administrativo', 'Economia', 'Estatística', 'Contabilidade', 'Redes', 'Auditoria', 'Raciocínio Lógico', 'português '];
    // Studied last to first; the others were never opened.
    const studied = ['Redes', 'Economia', 'Estatística'];
    body.daily_reading_goal = 3;
    body.topics_completed_today = 1;
    const today = new Date(`${body.today}T12:00:00Z`).getTime();
    body.heatmap = [0, 1, 2, 3, 4].map(back => ({ date: new Date(today - back * 86_400_000).toISOString().slice(0, 10), activities: 2, reading_parts: 0 }));
    body.subjects = names.map((name, index) => ({
      id: index + 1, name, exam_date: null, study_tab: 'diverse', discipline_id: 9, topics_total: 20, topics_done: index * 2,
      last_used_at: studied.includes(name) ? `2026-12-${20 - studied.indexOf(name)}T10:00:00` : null,
    }));
    body.exams = [{ subject_id: 2, subject_name: 'Direito Constitucional', days_left: 30, exam_date: '2027-04-11', topics_done: 2, topics_total: 20 }];
    body.readiness = [{
      subject_id: 2, subject_name: 'Direito Constitucional', study_tab: 'diverse', score: 77, coverage_percent: 53, practice_accuracy_percent: 67,
      practice_answers: 3, last_exam_score: null, passing_percent: 72, domains: [], next_topics: [],
    }];
    await route.fulfill({ response, json: body });
  });
}

for (const size of sizes) for (const theme of ['light', 'dark'] as const) {
  test(`home: a primeira tela diz o que fazer agora (${size.name}, ${theme})`, async ({ page, account }, testInfo) => {
    await page.setViewportSize(size);
    await page.addInitScript(theme => localStorage.setItem('english-kids-tutor.theme-preference', theme), theme);
    await signIn(page, account);
    await withHistory(page);
    await page.goto('/');

    await expect(page.getByRole('heading', { level: 1, name: /^Olá/ })).toBeVisible();
    await expect(page.getByRole('heading', { level: 2, name: 'Você já estudou 20% de Direito Administrativo.' })).toBeVisible();
    await expect(page.getByText('4 de 20 tópicos', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('Finalize mais um tópico hoje, mantenha sua evolução!')).toBeVisible();
    await expect(page.getByText('5 dias seguidos', { exact: true })).toBeVisible();
    await expect(page.getByRole('img', { name: /Estudou [1-5] de 7 dias nesta semana/ })).toBeVisible();
    const today = page.getByRole('region', { name: 'Seu dia de estudo' });
    // The headline says the subject, so the button says only the topic.
    await expect(today.getByRole('link', { name: 'Continuar de onde parou Atos administrativos' })).toBeVisible();
    const next = today.getByRole('link', { name: /^Continuar de onde parou/ });
    await expect(next).toHaveAttribute('href', '/study?tab=diverse&subject_id=3');
    await expect(next).toBeInViewport({ ratio: 1 });
    // The first screen already shows where the quick access begins.
    const [title, bar] = await Promise.all([page.getByRole('heading', { name: 'Acesso rápido' }).boundingBox(), page.locator('.home-bottom-nav').boundingBox()]);
    expect(title!.y + title!.height + 40).toBeLessThan(bar?.y ?? size.height);
    // The three ways in that the home always had.
    await expect(today.getByRole('link', { name: /^Estudar outras matérias/ })).toHaveAttribute('href', '/study?tab=diverse');
    await expect(today.getByRole('link', { name: /^Idiomas/ })).toHaveAttribute('href', '/lesson');
    await expect(today.getByText('Meta 1/3 tópicos')).toBeVisible();
    await expect(today.getByText(/faltam/)).toHaveCount(0);
    // The streak sits beside the name.
    const [hello, streak] = await Promise.all([page.getByRole('heading', { level: 1 }).boundingBox(), page.getByText('5 dias seguidos', { exact: true }).boundingBox()]);
    expect(Math.abs(hello!.y + hello!.height / 2 - streak!.y - streak!.height / 2)).toBeLessThan(6);
    // The goal in full comes after the quick access.
    const goal = page.getByRole('region', { name: 'Meta diária' });
    expect((await goal.boundingBox())!.y).toBeGreaterThan((await page.getByRole('region', { name: 'Acesso rápido' }).boundingBox())!.y);
    await expect(goal.getByRole('progressbar', { name: 'Meta do dia' })).toHaveAttribute('aria-valuenow', '33');
    await expect(goal.getByText('1 de 3 tópicos', { exact: true })).toBeVisible();
    await expect(page.getByRole('main').getByRole('link', { name: /72 para revisar/ })).toHaveAttribute('href', '/review');
    const results = page.getByRole('region', { name: 'Seu desempenho' });
    await expect(results.getByRole('img', { name: '10 atividades nos últimos 7 dias' })).toBeVisible();
    await expect(results.getByText('nível de inglês')).toBeVisible();
    // A phone has the shortcuts under the thumb; a wide screen has them in the header.
    await expect(page.getByRole('navigation', { name: 'Navegação rápida' })).toBeVisible({ visible: size.name === 'celular' });
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
    await page.waitForTimeout(700);
    // The development badge of Next is not part of the page.
    await page.addStyleTag({ content: 'nextjs-portal, .skip-link { display: none }' });
    expect(await findBrokenWords(page)).toEqual([]);
    await page.screenshot({ path: testInfo.outputPath(`home-${size.name}-${theme}.png`) });
    await printWholePage(page, testInfo.outputPath(`home-${size.name}-${theme}-inteira.png`));

    const rows = page.getByRole('region', { name: 'Suas matérias' }).getByRole('listitem');
    await expect(rows).toHaveCount(3);
    for (const [index, name] of ['Redes', 'Economia', 'Estatística'].entries()) await expect(rows.nth(index)).toContainText(name);
    await page.getByRole('button', { name: 'Ver todas as 9' }).click();
    await expect(page.getByRole('link', { name: /^Direito Constitucional.*77% pronto/ })).toHaveAttribute('href', '/study?tab=diverse&subject_id=2&discipline_id=9');
    // The same subject twice is one row, with the copy that has more progress.
    await expect(page.getByRole('link', { name: /^português/i })).toHaveCount(1);
    await expect(page.getByRole('link', { name: /^Redes/ })).toBeVisible();
    await page.getByRole('searchbox', { name: 'Buscar matéria' }).fill('estatis');
    await expect(page.getByRole('link', { name: /^Estatística/ })).toBeVisible();
    await expect(page.getByRole('link', { name: /^Economia/ })).toHaveCount(0);
  });
}

/** The account of the test with this many exams marked, the nearest first. */
async function withExams(page: import('@playwright/test').Page, count: number) {
  await page.route('**/api/study/motivation', async route => {
    const response = await route.fetch();
    const exams = Array.from({ length: count }, (_, index) => ({
      subject_id: index + 1, subject_name: `Prova ${index + 1}`, days_left: index, exam_date: '2027-04-11', topics_done: 0, topics_total: 8, topics_per_day: 1,
    }));
    await route.fulfill({ response, json: { ...(await response.json()), exams } });
  });
}

for (const size of [{ name: 'celular-pequeno', width: 320, height: 568 }, ...sizes]) {
  test(`próximas provas: cinco à vista e as outras de cinco em cinco (${size.name})`, async ({ page, account }, testInfo) => {
    await page.setViewportSize(size);
    await signIn(page, account);
    await withExams(page, 14);
    await page.goto('/');
    const panel = page.getByRole('region', { name: 'Próximas provas' });
    const names = panel.locator('.home-row-name');
    const exams = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, index) => `Prova ${from + index}`);
    await expect(names).toHaveText(exams(1, 5));
    // The bars that float over the page are not part of the card.
    const print = async (state: string) => {
      for (const theme of ['light', 'dark']) {
        await page.evaluate(theme => { document.documentElement.dataset.theme = theme; }, theme);
        await panel.screenshot({ path: testInfo.outputPath(`provas-${size.name}-${state}-${theme}.png`), style: 'nextjs-portal, .skip-link, header, .home-bottom-nav { display: none !important }' });
      }
    };
    await print('fechado');

    await panel.getByRole('button', { name: 'Ver mais 9 provas' }).click();
    await expect(panel.getByRole('button', { name: 'Mostrar menos' })).toHaveAttribute('aria-expanded', 'true');
    await expect(names).toHaveText(exams(1, 10));
    await expect(panel.getByText('Página 1 de 2')).toBeVisible();
    await expect(panel.getByRole('button', { name: 'Anterior' })).toBeDisabled();
    await print('aberto');
    expect(await findOverlaps(page)).toEqual([]);
    expect(await findBrokenWords(page)).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
    for (const button of await panel.getByRole('button').all()) expect((await button.boundingBox())!.height).toBeGreaterThanOrEqual(44);

    await panel.getByRole('button', { name: 'Próxima' }).click();
    await expect(names).toHaveText([...exams(1, 5), ...exams(11, 14)]);
    await expect(panel.getByRole('button', { name: 'Próxima' })).toBeDisabled();
    await panel.getByRole('button', { name: 'Anterior' }).click();
    await expect(names).toHaveText(exams(1, 10));

    // Closed on the second page, it opens again from the start.
    await panel.getByRole('button', { name: 'Próxima' }).click();
    await panel.getByRole('button', { name: 'Mostrar menos' }).click();
    await expect(names).toHaveText(exams(1, 5));
    await panel.getByRole('button', { name: 'Ver mais 9 provas' }).click();
    await expect(names).toHaveText(exams(1, 10));
  });
}

for (const { count, more } of [{ count: 5, more: null }, { count: 6, more: 'Ver mais 1 prova' }, { count: 10, more: 'Ver mais 5 provas' }]) {
  test(`próximas provas: com ${count} marcadas não há páginas`, async ({ page, account }) => {
    await signIn(page, account);
    await withExams(page, count);
    await page.goto('/');
    const panel = page.getByRole('region', { name: 'Próximas provas' });
    await expect(panel.getByRole('listitem')).toHaveCount(5);
    await expect(panel.getByRole('button')).toHaveCount(more ? 1 : 0);
    if (!more) return;
    await panel.getByRole('button', { name: more }).click();
    await expect(panel.getByRole('listitem')).toHaveCount(count);
    await expect(panel.getByRole('button')).toHaveCount(1);
  });
}

test('quem já tem sequência não é convidado a começar uma', async ({ page, account }) => {
  await signIn(page, account);
  let days = 5;
  for (const path of ['**/api/progress', '**/api/study/motivation']) await page.route(path, async route => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), study_streak_count: days } });
  });
  await page.goto('/');
  const today = page.getByRole('region', { name: 'Seu dia de estudo' });
  await expect(page.getByText('5 dias seguidos')).toBeVisible();
  await expect(today.getByText('Finalize a lição de hoje, mantenha sua evolução!')).toBeVisible();
  days = 0;
  await page.reload();
  await expect(today.getByText('Finalize hoje e comece sua sequência!')).toBeVisible();
});

test('foco: uma linha com iniciar, pausar e a seta que muda para pausa', async ({ page, account }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await signIn(page, account);
  await page.goto('/');
  const focus = page.getByRole('region', { name: 'Foco' });
  await expect(focus.getByText('25:00')).toBeVisible();
  expect((await focus.boundingBox())!.height).toBeLessThanOrEqual(48);
  await focus.getByRole('button', { name: 'Iniciar Pomodoro' }).click();
  await expect(focus.getByText('24:58')).toBeVisible();
  await focus.getByRole('button', { name: 'Pausar Pomodoro' }).click();
  await expect(focus.getByRole('button', { name: 'Retomar Pomodoro' })).toBeVisible();
  await focus.getByRole('button', { name: 'Mudar para pausa' }).click();
  await expect(focus.getByText('05:00')).toBeVisible();
  // The minutes already done are kept.
  const kept = await page.evaluate(() => Object.values(JSON.parse(localStorage.getItem('english-kids-tutor:pomodoro:v1')!).focusMillisecondsByDate)[0]);
  expect(kept).toBeGreaterThan(1000);
  await focus.getByRole('button', { name: 'Iniciar Pausa' }).click();
  await focus.getByRole('button', { name: 'Mudar para foco' }).click();
  await expect(focus.getByText('25:00')).toBeVisible();
  await expect(focus.getByRole('button', { name: 'Iniciar Pomodoro' })).toBeVisible();
});

test('a luz passa pela borda da logo na home e respeita menos movimento', async ({ page, account }) => {
  await signIn(page, account);
  await page.goto('/');
  const logo = page.getByRole('banner').locator('.brand-logo');
  const light = () => logo.evaluate(element => {
    const style = getComputedStyle(element, '::after');
    return { content: style.content !== 'none', display: style.display, runs: style.animationIterationCount };
  });
  await expect(logo).toBeVisible();
  // A phone has no pointer to bring the light back, so it returns by itself.
  expect(await light()).toEqual({ content: true, display: 'block', runs: 'infinite' });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  expect((await light()).display).toBe('none');
  await page.goto('/review');
  await expect(logo).toBeVisible();
  expect((await light()).content).toBe(false);
});

test('tudo o que o app tem continua a um toque da home', async ({ page, account }, testInfo) => {
  await page.setViewportSize(sizes[0]);
  await signIn(page, account);
  await page.goto('/');
  const access = page.getByRole('region', { name: 'Acesso rápido' });
  await expect(access.getByRole('listitem')).toHaveCount(6);
  for (const name of [/^English/, /^Revisão rápida de inglês/, /^Controle de estudos/]) await expect(access.getByRole('link', { name })).toBeVisible();
  await access.getByRole('button', { name: 'Ver tudo' }).click();
  for (const href of ['/review', '/exams', '/quiz', '/chat', '/study?tab=diverse', '/lesson', '/words', '/session', '/quick-review', '/books', '/study', '/study-log', '/objectives', '/dashboard', '/ajuda', '/account']) {
    await expect(access.locator(`a[href="${href}"]`), href).toHaveCount(1);
  }
  await page.addStyleTag({ content: 'nextjs-portal, .skip-link { display: none }' });
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  await page.waitForTimeout(700);
  await printWholePage(page, testInfo.outputPath('home-tudo-celular.png'));
  await access.getByRole('button', { name: 'Mostrar menos' }).click();
  await expect(access.getByRole('listitem')).toHaveCount(6);

  await page.getByRole('navigation', { name: 'Navegação rápida' }).getByRole('button', { name: 'Mais' }).click();
  await expect(page.getByRole('dialog', { name: 'Menu' })).toBeVisible();
});

test('home: usa só quatro tamanhos de letra e nenhum emoji', async ({ page, account }) => {
  await signIn(page, account);
  await withHistory(page);
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Suas matérias' })).toBeVisible();
  const found = await page.locator('main').evaluate(main => {
    const sizes = new Set<string>();
    for (const element of main.querySelectorAll<HTMLElement>('*')) {
      const text = [...element.childNodes].some(node => node.nodeType === Node.TEXT_NODE && node.textContent?.trim());
      if (text && element.getClientRects().length) sizes.add(getComputedStyle(element).fontSize);
    }
    return { sizes: [...sizes].sort(), emoji: /\p{Extended_Pictographic}/u.test((main as HTMLElement).innerText) };
  });
  expect(found.sizes).toEqual(['14px', '16px', '24px', '32px']);
  expect(found.emoji).toBe(false);
});

for (const width of [320, 390, 768, 1440]) {
  test(`home: nada vaza e tudo tem tamanho de toque em ${width}px`, async ({ page, account }) => {
    await page.setViewportSize({ width, height: 800 });
    await signIn(page, account);
    await withHistory(page);
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Suas matérias' })).toBeVisible();
    const report = await page.evaluate(() => ({
      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      small: [...document.querySelectorAll<HTMLElement>('main a, main button, main input, header a, header button')]
        .filter(element => element.getClientRects().length)
        .map(element => ({ name: element.innerText || element.ariaLabel, box: element.getBoundingClientRect() }))
        .filter(({ box }) => box.width < 43.5 || box.height < 43.5)
        .map(({ name, box }) => `${name}: ${Math.round(box.width)}x${Math.round(box.height)}`),
    }));
    expect(report.overflow).toBeLessThanOrEqual(1);
    expect(report.small).toEqual([]);
  });
}

test('o tema escuro é o padrão, e quem escolheu o claro continua no claro', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto('/');
  const html = page.locator('html');
  const bar = page.locator('meta[name="theme-color"]');
  await expect(html).toHaveAttribute('data-theme', 'dark');
  await expect(bar).toHaveAttribute('content', '#0F172A');
  await page.getByRole('button', { name: 'Abrir menu' }).click();
  await page.getByRole('radio', { name: 'Tema Claro' }).click();
  await expect(html).toHaveAttribute('data-theme', 'light');
  await page.reload();
  await expect(html).toHaveAttribute('data-theme', 'light');
  await expect(bar).toHaveAttribute('content', '#0EA5E9');
});

test('visitante: a home explica o ciclo e leva ao cadastro', async ({ page }, testInfo) => {
  await page.setViewportSize(sizes[0]);
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1, name: 'Aprenda mais, do seu jeito.' })).toBeVisible();
  await expect(page.getByText(/^Estude, teste, revise: termine uma aula/)).toBeVisible();
  await expect(page.getByRole('link', { name: 'Começar grátis' }).first()).toBeInViewport({ ratio: 1 });
  await expect(page.getByRole('main').getByRole('link', { name: 'Entrar', exact: true })).toHaveCount(1);
  for (const theme of ['dark', 'light']) {
    await page.evaluate(theme => localStorage.setItem('english-kids-tutor.theme-preference', theme), theme);
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
    await page.addStyleTag({ content: 'nextjs-portal, .skip-link { display: none }' });
    for (const size of sizes) {
      await page.setViewportSize(size);
      await page.waitForTimeout(700);
      const mark = await page.locator('main .brand-logo').boundingBox();
      expect(mark!.width).toBe(size.name === 'celular' ? 64 : 128);
      await printWholePage(page, testInfo.outputPath(`visitante-${size.name}-${theme}.png`));
    }
  }
  await page.goto('/cadastro');
  await expect(page).toHaveURL(/\/register$/);
});

test('menu: dois grupos, com Ajuda, Meu progresso e Planos', async ({ page, account }, testInfo) => {
  await page.setViewportSize(sizes[0]);
  await signIn(page, account);
  await page.goto('/');
  await page.getByRole('button', { name: 'Abrir menu' }).click();
  const menu = page.getByRole('dialog', { name: 'Menu' });
  for (const name of ['Estudar', 'Conta']) await expect(menu.getByRole('heading', { name, exact: true })).toBeVisible();
  for (const name of ['Meu progresso', 'Planos', 'Ajuda', 'Planejamento', 'Matérias']) {
    await expect(menu.getByRole('link', { name, exact: true })).toHaveCount(1);
  }
  await page.screenshot({ path: testInfo.outputPath('menu-celular.png') });
  await menu.getByRole('link', { name: 'Ajuda', exact: true }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Ajuda' })).toBeVisible();
});

test('computador: a navegação fica à vista, sem abrir menu', async ({ page, account }) => {
  await page.setViewportSize(sizes[1]);
  await signIn(page, account);
  await page.goto('/');
  const nav = page.getByRole('navigation', { name: 'Atalhos de estudo' });
  await expect(nav.getByRole('link')).toHaveText(['Início', 'Matérias', 'Questões de inglês', 'Revisão de inglês', 'Simulados']);
  await expect(nav.getByRole('link', { name: 'Início' })).toHaveAttribute('aria-current', 'page');
});
