/** "Matérias" offers the subject studied last as a button and never opens it by itself. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const ts = require('typescript');
const helper = new URL('../src/app/study/_lib/last-subject.ts', import.meta.url);
const compiled = ts.transpileModule(readFileSync(helper, 'utf8'), {
  compilerOptions: {module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020},
}).outputText;
const module = {exports: {}};
new Function('exports', 'module', compiled)(module.exports, module);
const {readLastSubject, toLastSubject, canOpenLastSubject} = module.exports;

const resume = (href, label = 'Direito') => ({has_resume: true, href, label});
const law = {tab: 'diverse', disciplineId: 9, subjectId: 8, name: 'Direito'};
const python = {tab: 'coding', disciplineId: null, subjectId: 2, name: 'Python'};
assert.deepEqual(readLastSubject(resume('/study?tab=diverse&mode=reading&subject_id=8&discipline_id=9')), law);
assert.deepEqual(readLastSubject(resume('/study?tab=coding&subject_id=2', 'Python')), python);
for (const href of ['/review', '/study', '/study?tab=diverse&discipline_id=9', '/study?tab=diverse&subject_id=-1', '/study?tab=english&subject_id=8', 'https://external.test/study?tab=diverse&subject_id=8']) {
  assert.equal(readLastSubject(resume(href)), null, href);
}
assert.equal(readLastSubject({has_resume: false, href: '/study?tab=coding&subject_id=2', label: 'Python'}), null);
assert.equal(readLastSubject(resume('/study?tab=coding&subject_id=2', '')), null, 'a button needs a name');

assert.deepEqual(toLastSubject({id: 8, name: 'Direito', track: 'general', discipline_id: 9}), law);
assert.deepEqual(toLastSubject({id: 2, name: 'Python', track: 'programming', discipline_id: null}), python);

const disciplines = [{id: 1}, {id: 9}];
assert.equal(canOpenLastSubject(law, disciplines, false), true);
assert.equal(canOpenLastSubject(law, [{id: 1}], true), false, 'its discipline was deleted');
assert.equal(canOpenLastSubject({...law, disciplineId: null}, disciplines, true), false);
assert.equal(canOpenLastSubject(python, disciplines, true), true);
assert.equal(canOpenLastSubject(python, disciplines, false), false, 'the programming module is off');
console.log('last studied subject checks passed');
