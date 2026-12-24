import { expect, test } from '../fixtures/test';

// React's router broke once under the fuzzer, above every page, where no error
// screen of ours can reach. The app has to come back by itself.
test.describe('erro fora das páginas', () => {
  test.use({ allowedPageErrors: [/falha simulada/] });
  test('o app se recarrega sozinho e avisa a API', async ({ page }) => {
    test.skip(process.env.E2E_COMPILED !== '1', 'o servidor de desenvolvimento cobre a tela com o próprio aviso');
    await page.goto('/planos');
    const report = page.waitForRequest(/\/api\/client-errors$/);
    await page.evaluate(() => {
      // The router reads the address twice: to accept the change, then while it
      // renders. Only the second one is a crash.
      const Original = window.URL;
      let seen = 0;
      window.URL = new Proxy(Original, {
        construct(target, args) {
          if (String(args[0]).includes('quebra=1') && ++seen > 1) throw new Error('falha simulada');
          return Reflect.construct(target, args);
        },
      });
      window.history.pushState(null, '', '/planos?quebra=1');
    });
    await report;
    await expect(page.getByRole('heading', { name: 'Planos', level: 1 })).toBeVisible();
    await expect(page.getByText('Application error')).toHaveCount(0);
  });
});
