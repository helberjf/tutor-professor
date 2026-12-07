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
