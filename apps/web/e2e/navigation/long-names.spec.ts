import { test, expect, signIn } from '../fixtures/test';
import { findBrokenWords, findOverlaps, printWholePage } from '../support/overlap';

// The longest name the server takes: 100 characters.
const SUBJECT = 'Fundamentos do Direito Administrativo Aplicado ao Controle Externo e à Gestão de Contratos Públicos'.padEnd(100, ' I').slice(0, 100);
const DISCIPLINE = 'Conhecimentos Específicos para Auditor Federal de Controle Externo do Tribunal de Contas da União';

test('matéria de nome comprido não vaza nem empurra os botões', async ({ page, createAccount }, testInfo) => {
  test.slow();
  const account = await createAccount({ seed_discipline: true, seed_exam: true });
  const headers = { Authorization: `Bearer ${account.token}`, 'X-Child-ID': String(account.child_id) };
  const api = 'http://127.0.0.1:8100';
  const { subjects } = await (await page.request.get(`${api}/api/study/motivation`, { headers })).json();
  const subject = subjects.find((item: { name: string }) => item.name === 'Folhas');
  const scope = `?discipline_id=${subject.discipline_id}`;
  for (const [path, data] of [
    [`/api/general/subjects/${subject.id}${scope}`, { name: SUBJECT }],
    [`/api/general/disciplines/${subject.discipline_id}`, { name: DISCIPLINE }],
  ] as const) {
    const saved = await page.request.put(api + path, { headers, data });
    expect(saved.ok(), `${path}: ${saved.status()} ${await saved.text()}`).toBeTruthy();
  }
  expect((await page.request.post(`${api}/api/general/subjects/${subject.id}/use${scope}`, { headers })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.route('**/api/study/resume', async route => {
    const response = await route.fetch();
    const body = await response.json();
    await route.fulfill({ response, json: { ...body, last_subject: { ...body.last_subject, topics_total: 20, topics_done: 4 } } });
  });

  for (const path of ['/', '/study?tab=diverse', '/dashboard', '/exams', '/study-log', '/objectives']) {
    for (const size of [{ width: 320, height: 568 }, { width: 390, height: 844 }, { width: 1440, height: 900 }]) {
      await page.setViewportSize(size);
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      const where = `${path} em ${size.width}px`;
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), where).toBeLessThanOrEqual(1);
      expect(await findOverlaps(page), where).toEqual([]);
      expect(await findBrokenWords(page), where).toEqual([]);
      if (path !== '/') continue;
      await expect(page.getByRole('heading', { level: 2, name: /^Você já estudou 20% de Fundamentos/ })).toBeVisible();
      for (const name of [page.locator('.home-hero-title span').last(), page.locator('.home-row-name').first()]) {
        // Two lines at most, whatever the name.
        const lines = await name.evaluate(element => element.getBoundingClientRect().height / parseFloat(getComputedStyle(element).lineHeight));
        expect(lines, where).toBeLessThan(2.1);
      }
      await page.waitForTimeout(600);
      await printWholePage(page, testInfo.outputPath(`nome-comprido-${size.width}.png`));
    }
  }
});
