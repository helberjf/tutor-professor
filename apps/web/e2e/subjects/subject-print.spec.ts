import { test, expect, signIn } from '../fixtures/test';

for (const track of ['coding', 'general'] as const) {
  for (const width of [1440, 390]) {
    test(`imprime a matéria completa de ${track} em ${width}px`, async ({ page, api, account, context }, testInfo) => {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 1000 });
      expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
      let disciplineId: number | undefined;
      if (track === 'general') {
        const response = await api.post('/api/general/disciplines', { data: { name: 'Ciência da computação', icon_emoji: '📘' } });
        expect(response.ok()).toBeTruthy();
        disciplineId = (await response.json()).id;
      }
      const base = `/api/${track}`;
      const subjectResponse = await api.post(`${base}/subjects`, { data: {
        name: 'TypeScript: fundamentos e boas práticas', description: 'Material de estudo para revisão', discipline_id: disciplineId,
      } });
      expect(subjectResponse.ok()).toBeTruthy();
      const subject = await subjectResponse.json();
      const titles = ['Tipos e variáveis', 'Funções e contratos', 'Próximos passos'];
      for (const [index, title] of titles.entries()) {
        const response = await api.post(`${base}/subjects/${subject.id}/topics`, { data: { title, generate_ai: false, order_index: index } });
        expect(response.ok()).toBeTruthy();
        const topic = await response.json();
        if (index === 2) continue;
        expect((await api.put(`${base}/topics/${topic.id}`, { data: {
          notes: 'Revisar as diferenças entre tipos explícitos e inferência antes da próxima aula.',
          ai_content: {
            sections: [
              { title: 'Entenda o conceito', body: '**Objetivo da aula:** representar dados com clareza e evitar erros.\n\nTypeScript descreve os valores aceitos pelo programa. O compilador verifica esses contratos antes da execução.\n\n- Use nomes que expressem a intenção.\n- Prefira contratos pequenos e explícitos.\n- Valide os dados recebidos de sistemas externos.', code_example: 'type Aluno = {\n  nome: string;\n  pontos: number;\n};\n\nconst aluno: Aluno = { nome: "João", pontos: 10 };\nconsole.log(aluno.pontos < 20);' },
              { title: 'Aplicação prática', body: Array.from({ length: 10 }, (_, part) => `**Exemplo ${part + 1}.** Ao modelar os dados de uma aula, descreva os campos obrigatórios e os valores permitidos. Isso ajuda a encontrar inconsistências antes que cheguem ao estudante. Compare a intenção do código com o resultado observado e registre o que aprendeu.`).join('\n\n') },
            ],
            quiz: [{ id: 1, question: 'Quando o TypeScript verifica os tipos?', options: ['Durante a compilação', 'Somente após um erro'], correct_option: 'Durante a compilação', explanation: 'O compilador verifica os contratos antes da execução do programa.' }],
            flashcards: [{ front: 'O que é inferência de tipos?', back: 'O compilador identifica o tipo a partir do valor atribuído.', code_example: 'const pontos = 10;' }],
          },
        } })).ok()).toBeTruthy();
      }
      await context.addInitScript(() => {
        window.open = () => null;
        window.print = () => { document.documentElement.dataset.printRequested = 'true'; };
      });
      await signIn(page, account);
      const aiRequests: string[] = [];
      page.on('request', request => {
        if (/\/generate|\/summary/.test(request.url())) aiRequests.push(request.url());
      });
      const query = track === 'coding' ? 'tab=coding' : `tab=diverse&discipline_id=${disciplineId}`;
      await page.goto(`/study?${query}&subject_id=${subject.id}`);
      const button = page.getByRole('button', { name: 'Imprimir toda a matéria', exact: true });
      await expect(button).toBeEnabled();
      await button.scrollIntoViewIfNeeded();
      await page.screenshot({ path: testInfo.outputPath('subject-screen.png'), fullPage: true });
      await button.click();
      const preview = page.frameLocator('iframe[title="Matéria completa para impressão"]');
      await expect(preview.locator('html')).toHaveAttribute('data-print-requested', 'true');
      await expect(preview.getByRole('heading', { name: subject.name, exact: true })).toBeVisible();
      await expect(preview.locator('article > h2')).toHaveText(titles.map((title, index) => `${index + 1}. ${title}`));
      await expect(preview.getByText('Conteúdo ainda não gerado para este tópico.', { exact: true })).toBeVisible();
      await expect(preview.locator('pre').first()).toContainText('aluno.pontos < 20');
      expect(await preview.locator('html').evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
      expect(context.pages()).toHaveLength(1);
      await page.screenshot({ path: testInfo.outputPath('print-preview.png'), fullPage: true });
      await preview.locator('html').evaluate(() => { delete document.documentElement.dataset.printRequested; });
      await preview.getByRole('button', { name: 'Imprimir / Salvar em PDF' }).click();
      await expect(preview.locator('html')).toHaveAttribute('data-print-requested', 'true');
      const printHtml = await preview.locator('html').evaluate(element => element.outerHTML);
      const pdfPage = await context.newPage();
      await pdfPage.setContent(printHtml);
      await pdfPage.emulateMedia({ media: 'print' });
      await expect(pdfPage.locator('.toolbar')).toBeHidden();
      await pdfPage.pdf({ path: testInfo.outputPath('subject-print.pdf'), preferCSSPageSize: true, printBackground: true });
      await pdfPage.close();
      await testInfo.attach('subject-print', { path: testInfo.outputPath('subject-print.pdf'), contentType: 'application/pdf' });
      expect(aiRequests).toEqual([]);
      await page.getByRole('button', { name: 'Voltar à matéria' }).click();
      await expect(page.locator('[data-subject-print]')).toHaveCount(0);
      await expect(button).toBeFocused();
    });
  }
}

test('matéria vazia desativa impressão e impressão funciona com popups bloqueados', async ({ page, api, account, context }) => {
  expect((await api.put('/api/account/modules', { data: { modules: { coding: true } } })).ok()).toBeTruthy();
  const response = await api.post('/api/coding/subjects', { data: { name: 'Matéria vazia' } });
  expect(response.ok()).toBeTruthy();
  const subject = await response.json();
  await signIn(page, account);
  await page.goto(`/study?tab=coding&subject_id=${subject.id}`);
  const button = page.getByRole('button', { name: 'Imprimir toda a matéria', exact: true });
  await expect(button).toBeDisabled();
  expect((await api.post(`/api/coding/subjects/${subject.id}/topics`, { data: { title: 'Primeiro tópico', generate_ai: false } })).ok()).toBeTruthy();
  await page.reload();
  await expect(button).toBeEnabled();
  await context.addInitScript(() => { window.print = () => { document.documentElement.dataset.printRequested = 'true'; }; });
  await page.evaluate(() => { window.open = () => { throw new Error('Popups bloqueados'); }; });
  await button.click();
  await expect(page.frameLocator('iframe').locator('html')).toHaveAttribute('data-print-requested', 'true');
  await page.keyboard.press('Escape');
  await expect(page.locator('[data-subject-print]')).toHaveCount(0);
  await expect(button).toBeFocused();
});
