import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const ts = require('typescript');
function compile(name, imports = {}) {
  const source = readFileSync(new URL(`../src/components/coding/${name}.ts`, import.meta.url), 'utf8');
  const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } }).outputText;
  const module = { exports: {} };
  new Function('require', 'exports', 'module', compiled)((path) => {
    assert.ok(path in imports, `Unexpected import: ${path}`);
    return imports[path];
  }, module.exports, module);
  return module.exports;
}
const parser = compile('deepening-markdown');
const { buildSubjectPrintHtml, printSubject } = compile('subject-print', { './deepening-markdown': parser });
const unsafe = '<script>window.pwned = true</script><img src=x onerror=alert(1)>';
const topic = {
  id: 2, order_index: 2, title: 'Segunda aula', notes: 'Anotação pessoal',
  ai_content: {
    sections: [{ title: 'Explicação', body: `**Importante**\n\n- Primeiro item\n- Segundo item\n\n${unsafe}`, code_example: 'if (a < b) {\n  return "<tag>";\n}' }],
    quiz: [{ question: 'Qual alternativa?', options: ['Opção A', 'Opção B'], correct_option: 'Opção B', explanation: 'Porque funciona.' }],
    flashcards: [{ front: 'Pergunta do cartão', back: 'Resposta do cartão', code_example: 'const n = 1;' }],
  },
};
const topics = [topic, { id: 1, order_index: 1, title: 'Primeira aula', ai_content: null }];
const html = buildSubjectPrintHtml(`Matéria ${unsafe}`, topics);
assert.ok(html.indexOf('id="topic-1"') < html.indexOf('id="topic-2"'));
assert.equal(topics[0], topic, 'Printing must not reorder study state');
assert.ok(html.includes('Conteúdo ainda não gerado'));
assert.ok(html.includes('1 tópico(s) ainda sem conteúdo'));
for (const text of ['Anotação pessoal', 'Opção A', 'Opção B', 'Porque funciona.', 'Pergunta do cartão', 'Resposta do cartão', 'const n = 1;']) assert.ok(html.includes(text), text);
assert.ok(html.includes('<strong>Importante</strong>'));
assert.ok(html.includes('a &lt; b'));
assert.ok(!html.includes('<script>'));
assert.ok(!html.includes('<img'));
assert.ok(buildSubjectPrintHtml('Vazia', []).includes('0 tópicos'));
assert.ok(buildSubjectPrintHtml('Aula importada', [{ ...topic, ai_content: { sections: [{ title: 'Sem exercícios', body: 'Texto da aula importada.' }] } }]).includes('Texto da aula importada.'));

if (process.argv.includes('--browser')) {
  const { chromium } = require('@playwright/test');
  const browser = await chromium.launch({ headless: true });
  try {
    const context = await browser.newContext();
    await context.addInitScript(() => { window.print = () => { window.printRequested = true; }; });
    const page = await context.newPage();
    await page.setContent('<button id="open-print">Imprimir</button>');
    await page.evaluate(({ printFunction, documentHtml }) => {
      window.buildSubjectPrintHtml = () => documentHtml;
      const run = new Function(`return (${printFunction})`)();
      document.getElementById('open-print').onclick = () => run('Matéria', []);
    }, { printFunction: printSubject.toString(), documentHtml: html });
    await page.evaluate(() => { window.open = () => { throw new Error('Popups disabled'); }; });
    await page.locator('#open-print').click();
    const preview = page.frameLocator('iframe[title="Matéria completa para impressão"]');
    await preview.locator('html').waitFor();
    await page.waitForFunction(() => document.querySelector('iframe')?.contentWindow?.printRequested === true);
    assert.equal(await preview.locator('article').count(), 2);
    assert.equal(context.pages().length, 1, 'Printing must not open a tab');
    await preview.locator('html').evaluate(() => { window.printRequested = false; });
    await preview.locator('#print-button').click();
    assert.equal(await preview.locator('html').evaluate(() => window.printRequested), true);
    await page.getByRole('button', { name: 'Voltar à matéria' }).click();
    await page.locator('[data-subject-print]').waitFor({ state: 'detached' });
    await page.locator('#open-print').click();
    await page.getByRole('dialog').waitFor();
    await page.keyboard.press('Escape');
    await page.locator('[data-subject-print]').waitFor({ state: 'detached' });
    // Exercise Chromium's actual frame print lifecycle as well as the UI spy.
    const nativeContext = await browser.newContext();
    const nativePage = await nativeContext.newPage();
    await nativePage.setContent('<button id="print-native">Imprimir</button>');
    await nativePage.evaluate(({ printFunction, documentHtml }) => {
      window.buildSubjectPrintHtml = () => documentHtml;
      const run = new Function(`return (${printFunction})`)();
      document.getElementById('print-native').onclick = () => {
        run('Matéria', []);
        const frame = document.querySelector('iframe');
        frame.addEventListener('load', () => {
          frame.contentWindow.addEventListener('beforeprint', () => {
            document.documentElement.dataset.nativePrint = String(frame.contentDocument.querySelectorAll('article').length);
          });
        }, { once: true });
      };
    }, { printFunction: printSubject.toString(), documentHtml: html });
    await nativePage.locator('#print-native').click();
    await nativePage.waitForFunction(() => document.documentElement.dataset.nativePrint === '2');
    await nativeContext.close();
    await page.setContent(html);
    assert.equal(await page.locator('article').count(), 2);
    assert.equal(await page.locator('script, img').count(), 0);
    assert.ok((await page.locator('pre').first().textContent()).includes('a < b'));
    await page.emulateMedia({ media: 'print' });
    assert.equal(await page.locator('.toolbar').isVisible(), false);
    // A large course must paginate without truncating its final lesson.
    const longTopics = Array.from({ length: 15 }, (_, index) => ({ ...topic, id: index + 1, order_index: index, title: `Aula ${index + 1}`, ai_content: { ...topic.ai_content, sections: [{ title: 'Texto longo', body: 'Conteúdo integral da aula. '.repeat(500) }] } }));
    await page.setContent(buildSubjectPrintHtml('Curso extenso', longTopics));
    assert.equal(await page.locator('article').count(), 15);
    assert.ok(await page.locator('article').last().textContent().then((text) => text.includes('Aula 15')));
    const pdf = await page.pdf({ preferCSSPageSize: true });
    assert.ok(pdf.subarray(0, 5).toString() === '%PDF-');
    const pages = pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)?.length ?? 0;
    assert.ok(pages >= 15, `Expected all lessons to paginate, got ${pages} pages`);
    console.log(`Browser print checks passed (${pages} PDF pages).`);
  } finally { await browser.close(); }
}
console.log('Subject print checks passed.');
