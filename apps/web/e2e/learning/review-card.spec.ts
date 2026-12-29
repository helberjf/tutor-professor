import { test, expect, signIn } from '../fixtures/test';

for (const width of [320, 390, 1440]) {
  test(`revisão: Ouvir não cobre a dificuldade nem o botão de virar em ${width}px`, async ({ page, account }) => {
    await page.setViewportSize({ width, height: 844 });
    await signIn(page, account);
    await page.route(/\/api\/review\?limit=/, route => route.fulfill({ json: { total_due: 1, items: [{
      card_type: 'vocabulary', review_item_id: 1, word_en: 'Unquestionably straightforward', word_pt: 'Sem dúvida simples',
      prompt: 'Unquestionably straightforward', answer: 'Sem dúvida simples', options: [], difficulty_score: 0.5, error_count: 1,
    }] } }));
    await page.goto('/review');
    const listen = page.getByRole('button', { name: /^Ouvir:/ }).first();
    const flip = page.getByRole('button', { name: /Virar carta/ });
    const difficulty = page.getByText(/Dificuldade:/);
    await expect(difficulty).toContainText('1 erro anterior');
    const [a, b, c] = await Promise.all([listen, flip, difficulty].map(item => item.boundingBox()));
    const overlap = (one: NonNullable<typeof a>, two: NonNullable<typeof a>) =>
      one.x < two.x + two.width && two.x < one.x + one.width && one.y < two.y + two.height && two.y < one.y + one.height;
    expect(overlap(a!, b!)).toBe(false);
    expect(overlap(a!, c!)).toBe(false);
    expect(overlap(b!, c!)).toBe(false);
    for (const box of [a!, b!]) expect(box.height).toBeGreaterThanOrEqual(44);
    await flip.click();
    await expect(page.getByText('Sem dúvida simples').first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBeTruthy();
  });
}
