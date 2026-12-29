import { test, expect, signIn } from '../fixtures/test';
import { findBrokenWords, findOverlaps, printWholePage } from '../support/overlap';

const languagePlaces = ['/quiz', '/review', '/quick-review', '/chat', '/grammar', '/books', '/lesson/history'];

/** The same student, now studying another language. */
async function studying(page: import('@playwright/test').Page, language: string) {
  await page.route('**/api/child/level', async route => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), target_language: language } });
  });
  await page.route('**/api/parent/children', async route => {
    const response = await route.fetch();
    const children = await response.json();
    await route.fulfill({ response, json: children.map((child: object) => ({ ...child, target_language: language })) });
  });
  // Questions of every subject: none of them is in the language quiz.
  await page.route('**/api/study/session', async route => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), due_review: 12, pending_questions: 4 } });
  });
}

// Spanish has the longest name in Portuguese, so it is the one that could not fit.
test('todo botão que abre uma tela de idioma diz qual é o idioma', async ({ page, account }, testInfo) => {
  await signIn(page, account);
  await studying(page, 'Spanish');
  await page.goto('/');
  const access = page.getByRole('region', { name: 'Acesso rápido' });
  await access.getByRole('button', { name: 'Ver tudo' }).click();
  await expect(access.getByRole('link', { name: /^Revisão rápida de espanhol/ })).toHaveAttribute('href', '/quick-review');
  await expect(access.getByRole('link', { name: /^Questões de espanhol/ })).toHaveAttribute('href', '/quiz');
  await expect(access.getByRole('link', { name: /^Questões de espanhol/ })).not.toContainText('4 questões');
  await expect(access.getByRole('link', { name: /^Treino do dia/ })).toContainText('4 questões');
  await expect(page.getByRole('navigation', { name: 'Atalhos de estudo' }).getByRole('link', { name: 'Questões de espanhol' })).toBeVisible();

  const unnamed = await page.evaluate(places => [...document.querySelectorAll<HTMLAnchorElement>('a[href]')]
    .filter(link => places.includes(link.pathname) && !/espanhol/i.test(link.textContent ?? ''))
    .map(link => `${link.pathname}: ${link.textContent}`), languagePlaces);
  expect(unnamed).toEqual([]);

  await page.addStyleTag({ content: 'nextjs-portal, .skip-link { display: none }' });
  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 844 });
    expect(await findOverlaps(page), `${width}px`).toEqual([]);
    expect(await findBrokenWords(page), `palavras quebradas em ${width}px`).toEqual([]);
    const cramped = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('.home-bottom-nav > *, .app-navbar-link')]
      .filter(link => link.getClientRects().length && /espanhol/.test(link.innerText))
      .filter(link => link.scrollWidth > link.clientWidth + 1 || (link.matches('.app-navbar-link') && link.offsetHeight > 48))
      .map(link => `${link.innerText}: ${link.scrollWidth} em ${link.clientWidth}`));
    expect(cramped, `atalhos apertados em ${width}px`).toEqual([]);
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
    if ([320, 390, 1440].includes(width)) await printWholePage(page, testInfo.outputPath(`home-${width}.png`));
    await page.screenshot({ path: testInfo.outputPath(`tela-${width}.png`) });
  }

  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole('button', { name: 'Abrir menu' }).click();
  await page.screenshot({ path: testInfo.outputPath('menu-390.png') });

  await page.goto('/dashboard');
  await expect(page.getByRole('link', { name: 'Revisão de espanhol' }).first()).toBeVisible();
  await page.getByText('Iniciar estudo').scrollIntoViewIfNeeded();
  await page.screenshot({ path: testInfo.outputPath('dashboard-390.png') });
  // An answer still on its way when the test ends would count as an error.
  await page.unrouteAll({ behavior: 'ignoreErrors' });
});

/** WCAG contrast of the letters against what is really painted behind them. */
async function contrast(button: import('@playwright/test').Locator) {
  return button.evaluate(element => {
    const pen = document.createElement('canvas').getContext('2d', { willReadFrequently: true })!;
    const layers: string[] = [];
    for (let node: Element | null = element; node; node = node.parentElement) layers.unshift(getComputedStyle(node).backgroundColor);
    const read = () => [...pen.getImageData(0, 0, 1, 1).data].slice(0, 3);
    for (const layer of layers) { pen.fillStyle = layer; pen.fillRect(0, 0, 1, 1); }
    const behind = read();
    pen.fillStyle = getComputedStyle(element).color;
    pen.fillRect(0, 0, 1, 1);
    const light = (color: number[]) => color.map(part => part / 255)
      .map(part => (part <= 0.03928 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4))
      .reduce((sum, part, index) => sum + part * [0.2126, 0.7152, 0.0722][index], 0);
    const [low, high] = [light(behind), light(read())].sort((first, second) => first - second);
    return (high + 0.05) / (low + 0.05);
  });
}

for (const theme of ['light', 'dark']) {
  test(`"Virar carta" continua legível com o mouse em cima (${theme})`, async ({ page, account }, testInfo) => {
    await page.addInitScript(theme => localStorage.setItem('english-kids-tutor.theme-preference', theme), theme);
    await signIn(page, account);
    await page.route('**/api/review?**', route => route.fulfill({ json: { total_due: 1, items: [{
      card_type: 'vocabulary', review_item_id: 1, word_en: 'Good morning', word_pt: 'Bom dia', prompt: 'Good morning', answer: 'Bom dia',
      options: ['Bom dia', 'Boa noite', 'Obrigado'], difficulty_score: 0.7, error_count: 1, correct_count: 0,
    }] } }));
    await page.goto('/review');
    const flip = page.getByRole('button', { name: /^Virar carta/ });
    await expect(flip).toBeVisible();
    await flip.hover();
    await page.waitForTimeout(400);
    await page.screenshot({ path: testInfo.outputPath(`virar-carta-${theme}.png`) });
    expect(await contrast(flip)).toBeGreaterThan(4.5);
  });
}

test('visitante: sem idioma escolhido, o botão diz que é de idiomas', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('link', { name: /^Revisão de idiomas/ })).toBeVisible();
  await expect(page.getByRole('link', { name: /^Tutor IA de idiomas/ })).toBeVisible();
});
