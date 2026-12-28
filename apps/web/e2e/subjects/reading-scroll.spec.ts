import { test, expect, signIn } from '../fixtures/test';

for (const viewport of [{ width: 1440, height: 1000 }, { width: 390, height: 844 }]) {
  test(`cada parte da leitura começa no topo em ${viewport.width}px`, async ({ page, account, api }) => {
    await page.setViewportSize(viewport);
    expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
    const subjectResponse = await api.post('/api/coding/subjects', { data: { name: 'Leitura longa E2E' } });
    expect(subjectResponse.ok()).toBeTruthy();
    const subject = await subjectResponse.json();
    const topicResponse = await api.post(`/api/coding/subjects/${subject.id}/topics`, {
      data: { title: 'Duas partes de leitura', generate_ai: false },
    });
    expect(topicResponse.ok()).toBeTruthy();
    const topic = await topicResponse.json();
    const saved = await api.put(`/api/coding/topics/${topic.id}`, { data: { ai_content: {
      sections: ['Primeira parte', 'Segunda parte'].map(title => ({
        title, body: Array(70).fill(`${title}: texto longo para percorrer até o final.`).join('\n\n'),
      })), quiz: [], flashcards: [],
    } } });
    expect(saved.ok()).toBeTruthy();
    await signIn(page, account);
    await page.goto(`/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`);
    await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
    const dialog = page.getByRole('dialog');
    const body = dialog.locator('main');
    const fontSize = await body.evaluate(element => getComputedStyle(element).fontSize);

    await body.evaluate(element => { element.scrollTop = element.scrollHeight; });
    await expect.poll(() => body.evaluate(element => element.scrollTop)).toBeGreaterThan(0);
    await dialog.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
    await expect(dialog.getByRole('heading', { name: 'Segunda parte', exact: true })).toBeAttached();
    await expect.poll(() => body.evaluate(element => element.scrollTop)).toBe(0);
    await expect(dialog.getByRole('heading', { name: 'Segunda parte', exact: true })).toBeVisible();
    expect(await body.evaluate(element => getComputedStyle(element).fontSize)).toBe(fontSize);

    await body.evaluate(element => { element.scrollTop = element.scrollHeight; });
    await expect.poll(() => body.evaluate(element => element.scrollTop)).toBeGreaterThan(0);
    await dialog.getByRole('button', { name: 'Etapa anterior do estudo', exact: true }).click();
    await expect(dialog.getByRole('heading', { name: 'Primeira parte', exact: true })).toBeAttached();
    await expect.poll(() => body.evaluate(element => element.scrollTop)).toBe(0);
  });

  test(`resumo do tópico tem modo leitura em ${viewport.width}px`, async ({ page, account, api }) => {
    await page.setViewportSize(viewport);
    expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
    const subjectResponse = await api.post('/api/coding/subjects', { data: { name: 'Revisão E2E' } });
    expect(subjectResponse.ok()).toBeTruthy();
    const subject = await subjectResponse.json();
    const topicResponse = await api.post(`/api/coding/subjects/${subject.id}/topics`, {
      data: { title: 'Revisão de tipos', generate_ai: false },
    });
    expect(topicResponse.ok()).toBeTruthy();
    const topic = await topicResponse.json();
    expect((await api.put(`/api/coding/topics/${topic.id}`, { data: { ai_content: {
      sections: [{ title: 'Aula de tipos', body: 'Tipos descrevem valores.' }], quiz: [], flashcards: [],
    } } })).ok()).toBeTruthy();
    const content = [
      '## Conceitos para revisar',
      '- **Tipos** descrevem os valores aceitos.',
      ...Array(54).fill('- Tipos descrevem os valores aceitos.'),
      '## Último conceito',
    ].join('\n');
    expect((await api.put(`/api/coding/topics/${topic.id}/summary`, { data: { content } })).ok()).toBeTruthy();

    await signIn(page, account);
    // Headless Chromium may have no installed voices. Observe what the app
    // passes to the browser and hold playback until the reader stops it.
    await page.addInitScript(() => {
      let current: SpeechSynthesisUtterance | undefined;
      Object.defineProperty(window, 'speechSynthesis', { value: {
        paused: false,
        getVoices: () => [],
        speak: (utterance: SpeechSynthesisUtterance) => {
          current = utterance;
          document.documentElement.dataset.spoken = utterance.text;
        },
        cancel: () => {
          current?.onerror?.(new SpeechSynthesisErrorEvent('error', { error: 'canceled', utterance: current }));
          current = undefined;
          delete document.documentElement.dataset.spoken;
        },
      } });
    });
    await page.goto(`/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`);
    await page.getByRole('button', { name: 'Resumo do tópico', exact: true }).click();
    const summary = page.getByRole('dialog', { name: 'Resumo do tópico' });
    await summary.getByRole('button', { name: 'Modo leitura', exact: true }).click();
    await expect(summary.getByRole('button', { name: 'Editar', exact: true })).toBeHidden();
    await summary.getByRole('button', { name: 'Ouvir texto', exact: true }).click();
    await expect(page.locator('html')).toHaveAttribute('data-spoken', /^Conceitos para revisar\. Tipos descrevem/);
    await expect(summary.getByRole('button', { name: 'Parar áudio', exact: true })).toBeVisible();
    const body = summary.locator('main');
    await expect(body).toHaveCSS('font-size', '16px');
    await summary.getByRole('button', { name: 'Aumentar tamanho da letra', exact: true }).click();
    await expect(body).toHaveCSS('font-size', '18px');
    await summary.getByRole('heading', { name: 'Último conceito', exact: true }).scrollIntoViewIfNeeded();
    await expect.poll(() => body.evaluate(element => element.scrollTop)).toBeGreaterThan(0);

    await summary.getByRole('button', { name: 'Sair do modo leitura', exact: true }).click();
    await expect(page.locator('html')).not.toHaveAttribute('data-spoken');
    await expect(summary.getByRole('button', { name: 'Editar', exact: true })).toBeVisible();
    await summary.getByRole('button', { name: 'Fechar resumo', exact: true }).click();
    await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
    await expect(page.getByRole('dialog').locator('main')).toHaveCSS('font-size', '18px');
  });
}

test('setas do teclado sublinham a frase que está sendo lida', async ({ page, account, api }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
  const subject = await (await api.post('/api/coding/subjects', { data: { name: 'Guia de leitura E2E' } })).json();
  const topic = await (await api.post(`/api/coding/subjects/${subject.id}/topics`, {
    data: { title: 'Frases marcadas', generate_ai: false },
  })).json();
  const sentences = Array.from({ length: 400 }, (_, index) => `Frase número ${index + 1} da aula.`);
  expect((await api.put(`/api/coding/topics/${topic.id}`, { data: { ai_content: {
    sections: [{ title: 'Parte guiada', body: `${sentences.slice(0, 30).join(' ')}\n\n${sentences.slice(30).join(' ')}` }],
    quiz: [], flashcards: [],
  } } })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.goto(`/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`);
  await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
  const dialog = page.getByRole('dialog');
  const current = dialog.locator('[data-testid="reading-body"] [aria-current="true"]');
  const body = dialog.locator('main');

  await expect(current).toHaveCount(0);
  await page.keyboard.press('ArrowDown');
  await expect(current).toHaveText('Frase número 1 da aula.');
  await page.keyboard.press('ArrowDown');
  await expect(current).toHaveText('Frase número 2 da aula.');
  await page.keyboard.press('ArrowUp');
  await expect(current).toHaveText('Frase número 1 da aula.');
  for (let i = 0; i < 199; i += 1) await page.keyboard.press('ArrowDown');
  await expect(current).toHaveText('Frase número 200 da aula.');
  await expect(current).toBeInViewport();
  await expect.poll(() => body.evaluate(element => element.scrollTop)).toBeGreaterThan(0);
  // The paragraph break between sentence 30 and 31 survives the split.
  expect(await dialog.locator('[data-testid="reading-body"]').evaluate(element => element.textContent)).toContain('aula.\n\nFrase número 31');
});

for (const viewport of [{ width: 1440, height: 1000 }, { width: 390, height: 844 }]) {
  test(`leitura guiada leva a linha, a espiral e a seta pelas palavras em ${viewport.width}px`, async ({ page, account, api }, testInfo) => {
    await page.setViewportSize(viewport);
    expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
    const subject = await (await api.post('/api/coding/subjects', { data: { name: 'Leitura guiada E2E' } })).json();
    const topic = await (await api.post(`/api/coding/subjects/${subject.id}/topics`, {
      data: { title: 'Ritmo de leitura', generate_ai: false },
    })).json();
    const long = Array.from({ length: 60 }, (_, index) => `A frase número ${index + 1} explica um conceito importante, com calma e um exemplo prático.`);
    expect((await api.put(`/api/coding/topics/${topic.id}`, { data: { ai_content: {
      sections: [{ title: 'Parte longa', body: long.join(' ') }, { title: 'Parte curta', body: 'Fim da aula.' }], quiz: [], flashcards: [],
    } } })).ok()).toBeTruthy();
    await signIn(page, account);
    await page.goto(`/study?tab=coding&subject_id=${subject.id}&topic_id=${topic.id}`);
    await page.getByRole('button', { name: 'Iniciar estudo', exact: true }).click();
    const dialog = page.getByRole('dialog');
    const main = dialog.locator('main');
    const arrow = dialog.getByTestId('guided-reading-arrow');
    const tip = arrow.locator('> path');
    const trail = arrow.locator('svg');
    const current = dialog.locator('[data-testid="reading-body"] [aria-current="true"]');
    const place = () => tip.evaluate(element => element.getAttribute('transform'));

    await expect(arrow).toHaveCount(0);
    await dialog.getByRole('button', { name: 'Iniciar leitura guiada', exact: true }).click();
    await expect(current).toContainText('A frase número 1 explica');
    await expect(current).toContainText('A frase número 2 explica');
    await page.screenshot({ path: testInfo.outputPath('guiada.png') });
    // The arrow sits right under the sentence being read.
    const [tipBox, textBox] = [await tip.boundingBox(), await current.boundingBox()];
    expect(tipBox!.y).toBeGreaterThan(textBox!.y);
    expect(tipBox!.y).toBeLessThan(textBox!.y + textBox!.height + 30);

    // The line behind it reaches the arrow, and the spiral travels along.
    const joined = await trail.evaluate(element => {
      const end = Number(element.getAttribute('x')) + Number(element.getAttribute('width'));
      const tipX = Number(/translate\((\S+)/.exec(element.nextElementSibling!.getAttribute('transform')!)![1]);
      return Math.abs(end - tipX);
    });
    expect(joined).toBeLessThan(0.01);
    const spiralPlace = () => trail.locator('path').getAttribute('transform');
    const spiralBefore = await spiralPlace();
    await expect.poll(spiralPlace).not.toBe(spiralBefore);

    await page.keyboard.press('Space');
    await expect(dialog.getByRole('button', { name: 'Continuar', exact: true })).toBeVisible();
    const paused = await place();
    await page.waitForTimeout(400);
    expect(await place()).toBe(paused);

    // The arrow keys jump sentences, and the page follows the arrow.
    for (let i = 0; i < 40; i += 1) await page.keyboard.press('ArrowDown');
    await expect(current).toContainText('A frase número 42 explica');
    await expect.poll(() => main.evaluate(element => element.scrollTop)).toBeGreaterThan(0);
    await expect(tip).toBeInViewport();
    const width = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(width).toBeLessThanOrEqual(viewport.width);

    await dialog.getByRole('button', { name: 'Ler mais rápido', exact: true }).click();
    await expect(dialog.getByText('200 palavras/min')).toBeVisible();
    await dialog.getByRole('button', { name: 'Continuar', exact: true }).click();
    await expect.poll(place).not.toBe(paused);
    await page.waitForTimeout(1500);
    await page.screenshot({ path: testInfo.outputPath('guiada-meio.png') });

    await dialog.getByRole('button', { name: 'Próxima etapa do estudo', exact: true }).click();
    await expect(arrow).toHaveCount(0);
    await dialog.getByRole('button', { name: 'Iniciar leitura guiada', exact: true }).click();
    await expect(dialog.getByText('Você leu esta parte até o fim!')).toBeVisible();
    await dialog.getByRole('button', { name: 'Sair da leitura guiada', exact: true }).click();
    await expect(arrow).toHaveCount(0);
    await expect(dialog.getByRole('button', { name: 'Iniciar leitura guiada', exact: true })).toBeVisible();
  });
}
