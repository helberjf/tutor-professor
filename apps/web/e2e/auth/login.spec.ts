import { test, expect, signIn, API_URL } from '../fixtures/test';

// Source: LoginForm, UserRegisterSchema and the real authentication routes.
test('login pela tela respeita o destino solicitado e mantém a sessão ao recarregar', async ({ page, account }) => {
  await page.goto('/login?next=%2Fobjectives');
  await page.getByLabel('E-mail', { exact: true }).fill(account.email);
  await page.getByLabel('Senha', { exact: true }).fill(account.password);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(page).toHaveURL(/\/objectives$/);
  await expect(page.getByRole('heading', { name: 'Objetivos', exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Objetivos', exact: true })).toBeVisible();
});

test('senha incorreta mostra erro sem abrir uma área privada', async ({ page, account }) => {
  await page.goto('/login');
  await page.getByLabel('E-mail', { exact: true }).fill(account.email);
  await page.getByLabel('Senha', { exact: true }).fill('E2e!Incorrect123');
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(page.getByText('E-mail ou senha incorretos.', { exact: true })).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
});

test('sessão revogada impede acesso após recarregar', async ({ page, account, api }) => {
  await signIn(page, account);
  await page.goto('/objectives');
  await expect(page.getByRole('heading', { name: 'Objetivos', exact: true })).toBeVisible();
  expect((await api.post('/api/account/sessions/revoke')).ok()).toBeTruthy();
  await page.reload();
  await expect(page).toHaveURL(/\/login\?next=/);
});

test('API rejeita senha fraca, CPF inválido e cadastro duplicado', async ({ request, account }) => {
  const payload = { first_name: 'Pessoa', last_name: 'E2E', email: account.email, is_foreign: true, password: account.password };
  expect((await request.post(`${API_URL}/api/auth/register`, { data: { ...payload, password: 'abcdefgh' } })).status()).toBe(422);
  expect((await request.post(`${API_URL}/api/auth/register`, { data: { ...payload, is_foreign: false, cpf: '11111111111' } })).status()).toBe(422);
  expect((await request.post(`${API_URL}/api/auth/register`, { data: payload })).status()).toBe(409);
});

test('cadastro pela tela pede só o essencial e leva ao primeiro acesso', async ({ page }) => {
  await page.goto('/register');
  await page.getByRole('button', { name: 'Criar conta grátis' }).click();
  await expect(page.getByText('Informe o nome.', { exact: true })).toBeVisible();
  await expect(page.getByText('Aceite os termos para criar a conta.', { exact: true })).toBeVisible();
  await page.getByRole('textbox', { name: 'Nome', exact: true }).fill('Pessoa');
  await page.getByRole('textbox', { name: 'Sobrenome', exact: true }).fill('Nova');
  await page.getByRole('textbox', { name: 'E-mail', exact: true }).fill(`nova-${Date.now()}@example.test`);
  await page.getByLabel(/^Senha/).fill('E2e!Synthetic123');
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Criar conta grátis' }).click();
  await expect(page).toHaveURL(/\/onboarding$/);
});

test('o botão do Google só aparece quando a API o oferece', async ({ page }) => {
  await page.goto('/login');
  await expect(page.getByRole('heading', { name: 'Entrar na sua conta' })).toBeVisible();
  await expect(page.getByRole('button', { name: /Google/ })).toHaveCount(0);
  await page.goto('/login?google=expirou');
  await expect(page.getByText('O login com Google expirou. Tente de novo.')).toBeVisible();
});

test('token de recuperação inválido é recusado pela API real', async ({ request }) => {
  const response = await request.post(`${API_URL}/api/auth/password/reset`, {
    data: { token: 'synthetic-invalid-token', password: 'E2e!Synthetic123' },
  });
  expect(response.status()).toBe(400);
});

test('e-mail incompleto é apontado ao lado do campo, sem chamar o servidor', async ({ page }) => {
  let calls = 0;
  page.on('request', request => { if (request.url().endsWith('/api/auth/login')) calls++; });
  await page.goto('/login');
  const email = page.getByLabel('E-mail', { exact: true });
  await email.fill('pessoa@');
  await page.getByLabel('Senha', { exact: true }).fill('E2e!Synthetic123');
  await expect(email).toHaveAttribute('aria-invalid', 'true');
  await expect(page.locator('#email-problem')).toBeVisible();
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(email).toBeFocused();
  expect(calls).toBe(0);
});
