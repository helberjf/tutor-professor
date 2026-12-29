import { test, expect, signIn } from '../fixtures/test';

// Recorded with codegen (pnpm test:e2e:codegen), then given names and checks:
// every button of the home, pressed for real, opens the place it announces.
for (const size of [{ width: 390, height: 844 }, { width: 1440, height: 900 }]) {
  test(`cada botão da home abre o lugar certo em ${size.width}px`, async ({ page, createAccount }) => {
    await page.setViewportSize(size);
    await signIn(page, await createAccount({ seed_discipline: true, seed_exam: true }));
    const errors: string[] = [];
    page.on('pageerror', error => errors.push(error.message));
    const hello = page.getByRole('heading', { level: 1, name: /^Olá/ });
    await page.goto('/');
    const today = page.getByRole('region', { name: 'Seu dia de estudo' });
    const access = page.getByRole('region', { name: 'Acesso rápido' });
    const shortcuts = page.getByRole('navigation', { name: size.width < 1024 ? 'Navegação rápida' : 'Atalhos de estudo' });
    const visits = [
      [today.getByRole('link', { name: 'Estudar outras matérias' }), /\/study\?tab=diverse/],
      [today.getByRole('link', { name: 'Idiomas' }), /\/lesson$/],
      [today.getByRole('link', { name: 'Continuar de onde parou' }), /\/lesson/],
      [access.getByRole('link', { name: /^Revisão de inglês/ }), /\/review$/],
      [access.getByRole('link', { name: /^Simulados/ }), /\/exams$/],
      [access.getByRole('link', { name: /^Questões de inglês/ }), /\/quiz$/],
      [access.getByRole('link', { name: /^English/ }), /\/lesson$/],
      [access.getByRole('link', { name: /^Revisão rápida de inglês/ }), /\/quick-review$/],
      [access.getByRole('link', { name: /^Controle de estudos/ }), /\/study-log$/],
      [shortcuts.getByRole('link', { name: 'Matérias' }), /\/study\?tab=diverse/],
      [shortcuts.getByRole('link', { name: /^Revis(ão de|ar) inglês$/ }), /\/review$/],
    ] as const;
    for (const [link, url] of visits) {
      await expect(hello).toBeVisible();
      // The lesson saves where the student is; that is what "Continuar" opens next.
      const saved = url.test('/lesson') ? page.waitForResponse(response => response.url().endsWith('/api/study/resume') && response.request().method() !== 'GET') : null;
      await link.click();
      await expect(page).toHaveURL(url);
      await saved;
      await page.getByRole('link', { name: 'Tutor Professor', exact: true }).click();
    }
    await expect(hello).toBeVisible();
    expect(errors).toEqual([]);
  });
}
