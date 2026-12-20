import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const ts = createRequire(import.meta.url)('typescript');
const source = readFileSync(new URL('../src/components/coding/topic-copy.ts', import.meta.url), 'utf8');
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText;
const module = { exports: {} };
new Function('require', 'exports', 'module', compiled)((path) => {
  assert.equal(path, '@/lib/i18n');
  return { t: (text) => text };
}, module.exports, module);

const question = (id) => ({
  id, question: `Pergunta ${id}?`, options: ['Sim', 'Não'], correct_option: 'Sim', explanation: `Motivo ${id}.`,
});
const content = {
  sections: [
    { title: 'Primeira', body: 'Linha 1\nLinha 2', code_example: 'const x = 1;' },
    { title: 'Segunda', body: 'Sem código' },
  ],
  quiz: [question(1), question(2)],
  flashcards: [],
};

assert.equal(
  module.exports.buildCopyableTopic('01. Tipos', content, 'TypeScript'),
  [
    '01. Tipos',
    'Primeira', 'Linha 1\nLinha 2', '```typescript\nconst x = 1;\n```',
    'Segunda', 'Sem código',
    'Questão 1: Pergunta 1?', '- Sim\n- Não', 'Resposta correta: Sim', 'Motivo 1.',
    'Questão 2: Pergunta 2?', '- Sim\n- Não', 'Resposta correta: Sim', 'Motivo 2.',
  ].join('\n\n'),
);
assert.equal(
  module.exports.buildCopyableTopic('Só texto', { ...content, sections: [content.sections[1]], quiz: [] }, 'Direito'),
  'Só texto\n\nSegunda\n\nSem código',
);

console.log('Topic copy checks passed.');
