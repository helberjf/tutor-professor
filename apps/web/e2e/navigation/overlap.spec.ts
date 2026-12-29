import { test, expect, signIn } from '../fixtures/test';
import { findBrokenWords, findOverlaps } from '../support/overlap';
import { routes } from '../support/routes';

const screens = [
  { width: 320, height: 568 }, { width: 390, height: 844 }, { width: 768, height: 1024 }, { width: 1024, height: 768 }, { width: 1440, height: 900 },
];

test('o teste de sobreposição acusa um botão em cima de outro', async ({ page }) => {
  await page.goto('/ajuda');
  await expect(page.getByRole('heading', { level: 1, name: 'Ajuda' })).toBeVisible();
  expect(await findOverlaps(page)).toEqual([]);
  await page.evaluate(() => {
    document.querySelector('main')!.insertAdjacentHTML('afterbegin', '<div style="position:relative;height:60px"><button style="position:absolute;width:120px;height:44px">Um</button><button style="position:absolute;left:60px;width:120px;height:44px">Dois</button></div>');
  });
  expect((await findOverlaps(page)).join('\n')).toContain('button "Um" e button "Dois" ocupam o mesmo lugar');
});

test('visitante: nenhum botão da home fica em cima de outro', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('link', { name: 'Começar grátis' }).first()).toBeVisible();
  await page.getByRole('button', { name: 'Ver tudo' }).click();
  for (const size of screens) {
    await page.setViewportSize(size);
    expect(await findOverlaps(page), `${size.width}px`).toEqual([]);
    expect(await findBrokenWords(page), `palavras quebradas em ${size.width}px`).toEqual([]);
  }
});

test('aluno: nenhum botão da home fica em cima de outro, com tudo aberto e o foco rodando', async ({ page, createAccount }) => {
  await signIn(page, await createAccount({ seed_discipline: true, seed_exam: true }));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Seu desempenho' })).toBeVisible();
  for (const size of screens) {
    await page.setViewportSize(size);
    expect(await findOverlaps(page), `${size.width}px`).toEqual([]);
    expect(await findBrokenWords(page), `palavras quebradas em ${size.width}px`).toEqual([]);
  }
  // The focus begins on the study page and goes along with the student.
  await page.goto('/study');
  await page.getByRole('button', { name: 'Iniciar', exact: true }).first().click();
  const goal = page.getByRole('dialog', { name: 'O que você vai fazer nestes 25 minutos?' });
  await goal.getByLabel('Objetivo do pomodoro').fill('Ler um tópico');
  await goal.getByRole('button', { name: 'Começar foco' }).click();
  await expect(goal).toHaveCount(0);
  await page.goto('/');
  await page.getByRole('button', { name: 'Ver tudo' }).click();
  await expect(page.getByRole('button', { name: /^Pausar Pomodoro/ })).toBeVisible();
  // Floating in the corner, the bulb of the focus covered the first buttons on a phone.
  const bulb = page.getByRole('region', { name: 'Foco' }).getByRole('button', { name: 'Anotar um pensamento para depois' });
  await bulb.click();
  await expect(page.getByRole('dialog', { name: 'Caixa de pensamentos' })).toBeInViewport({ ratio: 1 });
  await bulb.click();
  for (const size of screens) {
    await page.setViewportSize(size);
    expect(await findOverlaps(page), `${size.width}px com o foco rodando`).toEqual([]);
  }
});

for (const { path, heading } of routes.filter((route) => route.access !== 'admin' && !route.destination && !['/', '/onboarding'].includes(route.path))) {
  test(`${path}: nenhum botão em cima de outro nem palavra quebrada`, async ({ page, createAccount }) => {
    await signIn(page, await createAccount({ seed_discipline: true, seed_exam: true }));
    for (const size of [screens[0], screens[1], screens[4]]) {
      await page.setViewportSize(size);
      await page.goto(path);
      if (heading && path !== '/study') await expect(page.getByRole('heading').first()).toBeVisible();
      await page.waitForLoadState('networkidle');
      expect(await findOverlaps(page), `${size.width}px`).toEqual([]);
    expect(await findBrokenWords(page), `palavras quebradas em ${size.width}px`).toEqual([]);
    }
  });
}
