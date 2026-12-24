import type { Page } from '@playwright/test';
import { expect, signIn, test } from '../fixtures/test';
import { routes } from '../support/routes';

/*
  Uses every screen badly on purpose: random clicks, strange text, going back in
  the middle, and an API that fails. Nothing here knows what a screen should do,
  only that it must not break: the shared diagnostics fail the test on any
  JavaScript exception or HTTP 5xx.

  Not part of the normal run. See docs/testing.md:
    pnpm test:e2e:fuzz            FUZZ_SEED repeats a run, FUZZ_STEPS makes it longer
*/
const SEED = Number(process.env.FUZZ_SEED || 20261223);
const STEPS = Number(process.env.FUZZ_STEPS || 25);
const TEXTS = ['', ' ', '0', '-1', '99999999999', 'á'.repeat(300), '👩‍🎓🇧🇷', '<b>x</b>', '2026-12-23', '10:30', 'a@b.co', "' OR 1=1"];
const WIDGETS = 'button:visible, a[href]:visible, summary:visible, input:visible, textarea:visible, select:visible, [role="tab"]:visible';

// Each test has its own account, so they can share the machine.
test.describe.configure({ mode: 'parallel' });

/** mulberry32: small, and the same seed always gives the same run. */
function random(seed: number) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Opens a page, asking once more when the browser never got an answer. Chromium
 * on a machine short of memory stalls for 10 to 20 seconds even against an empty
 * server, and that says nothing about the app. Anything else still fails.
 */
async function open(page: Page, path: string) {
  await page.goto(path, { timeout: 45_000 }).catch(async (error: Error) => {
    if (error.name !== 'TimeoutError') throw error;
    await page.goto(path, { timeout: 45_000 });
  });
}

async function expectAlive(page: Page, history: string[]) {
  const context = `seed ${SEED}\n${history.join('\n')}`;
  await expect(page.getByRole('heading', { name: /^(Algo saiu do lugar|Something)/ }), context).toHaveCount(0);
  await expect.poll(async () => ((await page.locator('body').innerText()).trim().length), { message: `tela em branco\n${context}`, timeout: 30_000 })
    .toBeGreaterThan(20);
}

async function step(page: Page, next: () => number, history: string[], home: string) {
  const pick = <T,>(items: T[]) => items[Math.floor(next() * items.length)];
  const action = next();
  if (action < 0.04) {
    history.push('back');
    await page.goBack({ waitUntil: 'commit' }).catch(() => undefined);
    // Before the first screen there is only the browser's empty page.
    if (page.url() === 'about:blank') await open(page, home);
    return;
  }
  if (action < 0.08) {
    history.push('Escape');
    await page.keyboard.press('Escape');
    return;
  }
  const widgets = page.locator(WIDGETS);
  const count = await widgets.count();
  if (!count) return;
  const widget = widgets.nth(Math.floor(next() * count));
  const kind = await widget.evaluate((element: HTMLElement) => ({
    tag: element.tagName,
    type: (element as HTMLInputElement).type || '',
    href: element.getAttribute('href') || '',
    download: element.hasAttribute('download'),
    label: (element.getAttribute('aria-label') || element.innerText || element.getAttribute('placeholder') || '').trim().slice(0, 50),
  }), undefined, { timeout: 1000 }).catch(() => null);
  // The app's own pages only: an address outside is blocked, and a file or print
  // dialog belongs to the browser.
  if (!kind || kind.type === 'file' || kind.download || /^(https?:|mailto:|tel:)/.test(kind.href)) return;
  if (/imprimir|print|pdf/i.test(kind.label)) return;
  const quick = { timeout: 1500 };
  if (kind.tag === 'SELECT') {
    const options = await widget.locator('option').count().catch(() => 0);
    history.push(`select ${kind.label}`);
    if (options) await widget.selectOption({ index: Math.floor(next() * options) }, quick).catch(() => undefined);
  } else if (kind.tag === 'TEXTAREA' || (kind.tag === 'INPUT' && !/checkbox|radio|submit|button|range/.test(kind.type))) {
    const text = pick(TEXTS);
    history.push(`fill "${kind.label}" ${JSON.stringify(text.slice(0, 20))}`);
    await widget.fill(text, quick).catch(() => undefined);
    if (next() < 0.4) await widget.press('Enter', quick).catch(() => undefined);
  } else {
    history.push(`click ${kind.tag} "${kind.label}" ${kind.href}`);
    await widget.click({ ...quick, clickCount: next() < 0.15 ? 2 : 1 }).catch(() => undefined);
  }
}

const screens = routes.filter(route => !route.destination && route.path !== '/connect');

for (const [index, route] of screens.entries()) {
  test(`fuzz ${route.path}: cliques e textos ao acaso`, async ({ page, account, adminAccount }, testInfo) => {
    test.setTimeout(240_000);
    const next = random(SEED + index);
    const history: string[] = [];
    page.on('dialog', dialog => void (next() < 0.5 ? dialog.accept() : dialog.dismiss()).catch(() => undefined));
    if (route.access !== 'public') await signIn(page, route.access === 'admin' ? adminAccount : account);
    await open(page, route.path);
    await expectAlive(page, history);
    for (let count = 0; count < STEPS; count += 1) {
      await step(page, next, history, route.path);
      // Wandering off is part of it, but most of the steps belong to this screen.
      if (count % 8 === 7) {
        await expectAlive(page, history);
        if (new URL(page.url()).pathname !== route.path) await open(page, route.path);
      }
    }
    await expectAlive(page, history);
    await testInfo.attach('steps', { body: history.join('\n') });
  });
}

for (const failure of ['500', 'offline'] as const) {
  test.describe(`API falhando (${failure})`, () => {
    test.use({ allowedServerErrors: [500] });
    for (const route of screens) {
      test(`fuzz ${route.path}: a tela continua de pé`, async ({ page, account, adminAccount, allowedRequestFailures }) => {
        if (route.access !== 'public') await signIn(page, route.access === 'admin' ? adminAccount : account);
        await page.route('**/api/**', async intercepted => {
          const path = new URL(intercepted.request().url()).pathname;
          // Without the account every screen is just the login page.
          if (/\/api\/(auth|user)\/(me|config)$|runtime-backend|client-errors/.test(path)) return intercepted.fallback();
          if (failure === '500') return intercepted.fulfill({ status: 500, contentType: 'application/json', body: '{"detail":"falha simulada"}' });
          allowedRequestFailures.push(path);
          return intercepted.abort('connectionrefused');
        });
        await open(page, route.path);
        await page.waitForLoadState('networkidle').catch(() => undefined);
        await expectAlive(page, [`${route.path} ${failure}`]);
      });
    }
  });
}
