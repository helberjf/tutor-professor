import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const ts = createRequire(import.meta.url)('typescript');
function load(name) {
  const source = readFileSync(new URL(`../src/components/coding/${name}.ts`, import.meta.url), 'utf8');
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
  }).outputText;
  const module = { exports: {} };
  new Function('exports', 'module', 'require', compiled)(module.exports, module, () => ({}));
  return module.exports;
}

const { splitReadingSentences } = load('reading-guide');
const { buildGuidedWords, guidedWordAt, guidedSentenceStart, spiralPath, SPIRAL_LOOPS, GUIDED_READING_SPEEDS, DEFAULT_GUIDED_READING_SPEED } = load('guided-reading');

const segments = splitReadingSentences('A nuvem é elástica. Escala sozinha, sem esforço.\n\nFim');
const words = buildGuidedWords(segments);
assert.deepEqual(words.map((word) => segments[word.segment].text.slice(word.start, word.end)),
  ['A', 'nuvem', 'é', 'elástica.', 'Escala', 'sozinha,', 'sem', 'esforço.', 'Fim']);
assert.deepEqual(words.map((word) => word.sentence), [0, 0, 0, 0, 1, 1, 1, 1, 2]);

// The chosen words per minute must be the real pace of the whole text.
assert.ok(Math.abs(words.at(-1).until - words.length) < 1e-9);
const time = (index) => words[index].until - (index ? words[index - 1].until : 0);
assert.ok(time(3) > time(0), 'a long word that ends a sentence takes longer');

assert.deepEqual(guidedWordAt(words, 0), { index: 0, fraction: 0 });
assert.deepEqual(guidedWordAt(words, words.length + 5), { index: 8, fraction: 1 });
assert.equal(guidedWordAt([], 0).index, -1);
for (const sentence of [0, 1, 2]) {
  assert.equal(words[guidedWordAt(words, guidedSentenceStart(words, sentence)).index].sentence, sentence);
}

// The line ends in a spiral that really loops (it goes back on itself), and
// both ends sit at the height of the line, so line, spiral and tip connect.
const points = [...spiralPath(5, 3, 8).matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)].map((match) => [Number(match[1]), Number(match[2])]);
const loops = points.slice(1);
assert.ok(points[0][0] < -2000);
assert.ok(loops.some(([x], index) => index > 0 && x < loops[index - 1][0]));
assert.deepEqual(loops[0], [0, 5]);
assert.deepEqual(loops.at(-1), [SPIRAL_LOOPS * 8, 5]);
assert.ok(GUIDED_READING_SPEEDS.includes(DEFAULT_GUIDED_READING_SPEED));

console.log('guided reading: ok');
