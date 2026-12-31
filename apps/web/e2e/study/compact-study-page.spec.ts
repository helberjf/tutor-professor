import type { Locator } from '@playwright/test';
import { test, expect, signIn } from '../fixtures/test';
import { findBrokenWords, findOverlaps } from '../support/overlap';

const box = async (locator: Locator) => (await locator.boundingBox())!;
const middle = (area: { y: number; height: number }) => area.y + area.height / 2;

for (const width of [320, 360, 390, 430, 768, 1440]) {
  test(`Matérias fica compacta em ${width}px`, async ({ page, createAccount }, testInfo) => {
    test.setTimeout(120_000);
    await page.setViewportSize({ width, height: 932 });
    await signIn(page, await createAccount({ seed_discipline: true }));
    await page.goto('/study?tab=diverse');
    const main = page.getByRole('main');
    const picker = page.locator('.discipline-picker');
    const modes = page.getByTestId('study-modes');
    await expect(modes).toBeVisible();
    // Public or private waits behind the arrow, on the same line as the other two buttons.
    const visibility = picker.getByRole('button', { name: /Deixar (pública|privada)/ });
    const arrow = picker.getByRole('button', { name: 'Mais opções' });
    await expect(visibility).toHaveCount(0);

    // Back, Controle and the date share one line, in this order.
    const back = await box(main.getByRole('link', { name: 'Voltar', exact: true }));
    const log = await box(main.getByRole('link', { name: 'Controle de estudos', exact: true }));
    const dateInput = main.getByLabel('Data', { exact: true });
    const date = await box(dateInput);
    expect(Math.abs(middle(log) - middle(date))).toBeLessThan(2);
    expect(Math.abs(middle(back) - middle(log))).toBeLessThan(2);
    expect(back.x + back.width).toBeLessThanOrEqual(log.x);
    expect(log.x + log.width).toBeLessThan(date.x);
    // iPhones write the date in full, which is longer than what Chromium shows.
    const written = await dateInput.evaluate((input) => {
      const text = document.createElement('span');
      text.textContent = '30 de dez. de 2026';
      text.style.cssText = `position:absolute;white-space:nowrap;font:${getComputedStyle(input).font}`;
      document.body.append(text);
      const size = text.getBoundingClientRect().width;
      text.remove();
      return size;
    });
    expect(date.width).toBeGreaterThanOrEqual(written);

    // The repository sits beside the "Disciplina" title, smaller than the other button of the card.
    const title = await box(picker.getByText('Disciplina', { exact: true }));
    const repository = await box(picker.getByRole('button', { name: 'Repositório', exact: true }));
    const create = await box(picker.getByRole('button', { name: 'Criar nova disciplina' }));
    expect(Math.abs(middle(title) - middle(repository))).toBeLessThan(2);
    expect(repository.x).toBeGreaterThan(title.x + title.width);
    expect(repository.height).toBeLessThan(create.height);
    expect(repository.width).toBeLessThan(create.width);
    const [bin, more] = [await box(picker.getByRole('button', { name: 'Excluir disciplina' })), await box(arrow)];
    expect(Math.abs(middle(create) - middle(more))).toBeLessThan(2);
    expect(Math.abs(middle(bin) - middle(more))).toBeLessThan(2);
    expect(Math.min(more.width, more.height)).toBeGreaterThanOrEqual(44);

    // Four modes: a 2x2 square up to tablets, one row on a computer.
    const tiles = await Promise.all((await modes.getByRole('button').all()).map(box));
    expect(tiles).toHaveLength(4);
    expect(new Set(tiles.map((tile) => Math.round(tile.y))).size).toBe(width < 1024 ? 2 : 1);
    expect(new Set(tiles.map((tile) => Math.round(tile.x))).size).toBe(width < 1024 ? 2 : 4);
    expect(new Set(tiles.map((tile) => Math.round(tile.height))).size).toBe(1);

    expect(await findOverlaps(page)).toEqual([]);
    expect(await findBrokenWords(page)).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
    await page.evaluate(() => window.scrollTo(0, 0));
    for (const theme of ['light', 'dark']) {
      await page.evaluate((name) => { document.documentElement.dataset.theme = name; }, theme);
      await page.screenshot({ path: testInfo.outputPath(`materias-${width}-${theme}.png`), animations: 'disabled', style: 'nextjs-portal { display: none !important }' });
    }

    for (const [name, opened] of [['Modo flashcards', /Modo flashcards: escolha/], ['Modo questões', /questões/i], ['Modo leitura', /Modo leitura: escolha/]] as const) {
      await modes.getByRole('button', { name: new RegExp(`^${name}`) }).click();
      await expect(main.getByText(opened).first()).toBeVisible();
    }
    await arrow.click();
    await expect(visibility).toBeVisible();
    expect(await findOverlaps(page)).toEqual([]);
    expect(await findBrokenWords(page)).toEqual([]);
    await arrow.click();
    await expect(visibility).toHaveCount(0);
    await picker.getByRole('button', { name: 'Repositório', exact: true }).click();
    await expect(page.getByRole('dialog', { name: 'Repositório de disciplinas' })).toBeVisible();
  });
}
