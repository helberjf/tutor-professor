import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const ts = require('typescript');
const source = readFileSync(new URL('../src/components/questions/PracticeQuestionsModal.tsx', import.meta.url), 'utf8');
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020, jsx: ts.JsxEmit.ReactJSX },
}).outputText;

// Exercise the real modal's initial state without mounting a browser or running a timer.
function open(questions, resumeFromHistory = true) {
  const states = [];
  const exports = {};
  const react = {
    useState(initial) {
      const value = typeof initial === 'function' ? initial() : initial;
      states.push(value);
      return [value, () => {}];
    },
    useEffect() {},
    useRef: (current) => ({ current }),
  };
  const deps = {
    react,
    'react-dom': { createPortal() {} },
    'lucide-react': {},
    'react/jsx-runtime': {},
    './PracticeResult': {},
    './use-countdown': { useCountdown: () => ({ timed: false, remaining: 0 }) },
    '@/lib/i18n': { t: (text) => text },
    '@/lib/question-format': { LONG_QUESTION_CHARS: 240 },
  };
  new Function('require', 'exports', compiled)((name) => {
    assert.ok(name in deps, `Unexpected dependency: ${name}`);
    return deps[name];
  }, exports);
  exports.PracticeQuestionsModal({
    subjectName: 'Subject', topicTitle: 'Topic', questions, resumeFromHistory,
    onAnswer: async () => {}, onClose() {},
  });
  return { index: states[1], answers: states[2] };
}

const question = (id, selected = null) => ({
  id, question: `Question ${id}`, options: ['Right', 'Wrong'], correct_option: 'Right',
  explanation: 'Explanation', last_selected_option: selected,
});
const saved = [question(1, 'Right'), question(2, 'Wrong')];
assert.deepEqual(open([...saved, question(3), question(4)]), {
  index: 2, answers: { 1: 'Right', 2: 'Wrong' },
}, 'generating more questions must continue past saved answers, including wrong answers');
assert.deepEqual(open([question(1), question(2)]), { index: 0, answers: {} });
assert.equal(open(saved).index, 1, 'a fully answered bank opens on the last question');
assert.equal(open([question(1), question(2, 'Right')]).index, 0, 'unanswered gaps must remain accessible');
assert.deepEqual(open([...saved, question(3)], false), { index: 0, answers: {} },
  'explicit practice sessions must still start fresh');
assert.deepEqual(open([]), { index: 0, answers: {} });

const topic = readFileSync(new URL('../src/components/coding/TopicView.tsx', import.meta.url), 'utf8');
assert.match(topic, /<PracticeQuestionsModal[\s\S]*?\bresumeFromHistory\b/, 'the topic simulado must enable saved progress');
assert.match(source, /function restart\(\)\s*\{\s*setIndex\(0\);\s*setAnswers\(\{\}\);/, 'Fazer novamente must clear restored answers');
console.log('Practice resume checks passed.');
