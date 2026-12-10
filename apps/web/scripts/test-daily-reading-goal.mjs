import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const ts = require('typescript');
let source;
try { source = readFileSync(new URL('../src/lib/daily-reading-goal.ts', import.meta.url), 'utf8'); }
catch { assert.fail('Daily reading goal must distinguish topics from parts'); }
const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } }).outputText;
const mod = { exports: {} };
new Function('exports', 'module', compiled)(mod.exports, mod);
const { readingGoalProgress } = mod.exports;
const state = { daily_reading_goal: 2, daily_reading_goal_unit: 'topics', reading_parts_today: 18, topics_completed_today: 1 };
assert.equal(readingGoalProgress(state, 10), 1, 'ten page turns cannot complete a topic');
assert.equal(readingGoalProgress({ ...state, topics_completed_today: 2 }, 10), 2);
assert.equal(readingGoalProgress({ ...state, daily_reading_goal_unit: 'parts' }, 3), 21);
assert.equal(readingGoalProgress({ ...state, daily_reading_goal_unit: undefined }, 3), 21, 'legacy states use parts');
assert.equal(readingGoalProgress({ ...state, daily_reading_goal_unit: 'parts' }, -2), 18, 'going backwards never removes progress');
console.log('Daily reading goal progress checks passed.');

const { requireDailyReadingGoalSupport } = mod.exports;
assert.equal(typeof requireDailyReadingGoalSupport, 'function', 'old servers must not silently treat topic goals as parts');
assert.throws(() => requireDailyReadingGoalSupport({ daily_reading_goal: 2, reading_parts_today: 12 }), /atualizado/);
assert.throws(() => requireDailyReadingGoalSupport({ ...state, topics_completed_today: undefined }), /atualizado/);
assert.throws(() => requireDailyReadingGoalSupport({ ...state, daily_reading_goal_unit: 'unknown' }), /atualizado/);
assert.equal(requireDailyReadingGoalSupport(state), state);
assert.equal(requireDailyReadingGoalSupport({ ...state, daily_reading_goal_unit: 'parts' }).daily_reading_goal_unit, 'parts');
console.log('Outdated reading goal server checks passed.');

assert.equal(new mod.exports.DailyReadingGoalUnavailableError('A confirmação falhou. Confira a meta salva.').message, 'A confirmação falhou. Confira a meta salva.', 'post-write failures cannot claim that the goal was unchanged');
