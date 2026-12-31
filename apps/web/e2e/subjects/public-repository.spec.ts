import { test, expect, signIn } from '../fixtures/test';

const shot = (name: string) => (process.env.E2E_SHOTS ? { path: `${process.env.E2E_SHOTS}/${name}.png` } : {});

test('criar pergunta se é pública e exige uma resposta', async ({ page, api, account }) => {
  await signIn(page, account);
  await page.goto('/study?tab=diverse');
  await page.getByRole('button', { name: 'Criar nova disciplina' }).first().click();
  await page.getByRole('textbox', { name: 'Nome da disciplina' }).fill('Geografia E2E');
  await expect(page.getByText('Quer deixar esta disciplina pública?')).toBeVisible();
  const create = page.getByRole('button', { name: 'Criar disciplina' });
  await expect(create).toBeDisabled();
  await page.getByText('Não, só minha').click();
  await expect(create).toBeEnabled();
  await page.getByText('Sim, pública').click();
  await page.screenshot(shot('1-criar'));
  await create.click();
  await expect(page.getByRole('combobox', { name: 'Abrir lista de disciplinas' })).toContainText('Geografia E2E');
  const [created] = await (await api.get('/api/general/disciplines')).json();
  expect(created).toMatchObject({ name: 'Geografia E2E', is_public: true });
  // Nothing about it on the card until the arrow is clicked; then it goes back to private.
  const visibility = page.getByRole('button', { name: /Deixar (pública|privada)/ });
  await expect(visibility).toHaveCount(0);
  await page.getByRole('button', { name: 'Mais opções' }).click();
  await page.getByRole('button', { name: 'Pública. Deixar privada' }).click();
  await expect(page.getByText('Agora só você vê esta disciplina.')).toBeVisible();
  expect((await (await api.get('/api/general/disciplines')).json())[0].is_public).toBe(false);
  await page.getByRole('button', { name: 'Mais opções' }).click();
  await expect(visibility).toHaveCount(0);
});

test('publicar, copiar com outra conta, denunciar e moderar', async ({ page, browser, createAccount, adminAccount }) => {
  const author = await createAccount({ seed_discipline: true });
  await signIn(page, author);
  await page.goto('/study?tab=diverse');
  await expect(page.getByText('Folhas').first()).toBeVisible();
  await page.getByRole('button', { name: 'Mais opções' }).click();
  const before = await page.evaluate(() => window.scrollY);
  await page.getByRole('button', { name: 'Privada. Deixar pública' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Deixar pública', exact: true }).click();
  await expect(page.getByText('Publicada no repositório.')).toBeVisible();
  expect(await page.evaluate(() => window.scrollY), 'publicar não move a tela').toBeLessThanOrEqual(before);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot(shot('2-publicada'));
  const name = `Botânica ${author.email.split('@')[0]}`;

  const readerContext = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const readerPage = await readerContext.newPage();
  await signIn(readerPage, await createAccount());
  await readerPage.goto('/study?tab=diverse');
  await readerPage.getByRole('button', { name: 'Repositório' }).click();
  await readerPage.getByRole('searchbox', { name: 'Buscar no repositório' }).fill(name.toLowerCase().replace('â', 'a'));
  const card = readerPage.getByRole('article').filter({ hasText: name });
  await card.getByRole('button', { name: 'Ver aulas' }).click();
  await expect(card.getByText('Partes da folha')).toBeVisible();
  await card.getByRole('button', { name: `Denunciar ${name}` }).click();
  await card.getByRole('textbox', { name: 'Detalhes da denúncia' }).fill('A parte 2 está errada.');
  await readerPage.screenshot(shot('3-repositorio-celular'));
  await card.getByRole('button', { name: 'Enviar', exact: true }).click();
  await expect(card.getByText('Denúncia enviada. Obrigado por avisar.')).toBeVisible();
  await card.getByRole('button', { name: `Adicionar ${name}` }).click();
  await expect(readerPage.getByRole('dialog')).toHaveCount(0);
  await expect(readerPage.getByText('Folhas').first()).toBeVisible();
  await readerContext.close();

  const adminContext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const adminPage = await adminContext.newPage();
  await signIn(adminPage, adminAccount);
  await adminPage.goto('/admin/reports');
  const report = adminPage.getByRole('article').filter({ hasText: name });
  await expect(report.getByText('A parte 2 está errada.')).toBeVisible();
  await report.getByRole('button', { name: 'Ler conteúdo' }).click();
  await report.getByText('Partes da folha').click();
  await expect(report.getByText('Limbo e pecíolo.').first()).toBeVisible();
  await adminPage.screenshot(shot('4-moderacao'));
  await report.getByRole('button', { name: 'Retirar' }).click();
  await expect(report).toHaveCount(0);
  await adminContext.close();

  await page.reload();
  await expect(page.getByText('Retirada do repositório pela moderação. Continua disponível para você.')).toBeVisible();
});

test('perfil de menor não recebe a pergunta nem abre o repositório', async ({ page, api, account }) => {
  expect((await api.post('/api/parent/settings', { data: { birth_date: '2017-01-01' } })).ok()).toBeTruthy();
  await signIn(page, account);
  await page.goto('/study?tab=diverse');
  await page.getByRole('button', { name: 'Repositório' }).click();
  await expect(page.getByText('O repositório é aberto só para perfis de adultos.', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Fechar' }).click();
  await page.getByRole('button', { name: 'Criar nova disciplina' }).first().click();
  await page.getByRole('textbox', { name: 'Nome da disciplina' }).fill('Ciências E2E');
  await expect(page.getByRole('button', { name: 'Criar disciplina' })).toBeEnabled();
  await expect(page.getByText('Quer deixar esta disciplina pública?')).toHaveCount(0);
});

test('termos novos aparecem uma vez e somem depois do aceite', async ({ page, createAccount }) => {
  await signIn(page, await createAccount({ old_terms: true }));
  await page.goto('/study');
  await expect(page.getByRole('region', { name: 'Mudança nos termos' })).toBeVisible();
  await page.screenshot(shot('5-termos'));
  await page.getByRole('button', { name: 'Li e aceito' }).click();
  await expect(page.getByRole('region', { name: 'Mudança nos termos' })).toHaveCount(0);
  await page.reload();
  await expect(page.getByRole('heading').first()).toBeVisible();
  await expect(page.getByRole('region', { name: 'Mudança nos termos' })).toHaveCount(0);
});
