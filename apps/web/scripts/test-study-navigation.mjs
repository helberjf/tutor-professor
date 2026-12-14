import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');

const homePage = readFileSync(resolve(root, 'src/app/page.tsx'), 'utf8');
const lessonPage = readFileSync(resolve(root, 'src/app/lesson/page.tsx'), 'utf8');
// The study page was split into modules; read the whole feature.
const studyPage = [
  'src/app/study/page.tsx',
  'src/app/study/_components/CodingTab.tsx',
  'src/app/study/_components/OtherSubjectsPicker.tsx',
  'src/app/study/_components/EnglishTab.tsx',
  'src/app/study/_components/EnglishQuestionsSection.tsx',
  'src/app/study/_components/shared.tsx',
  'src/app/study/_lib/study-helpers.ts',
].map((file) => readFileSync(resolve(root, file), 'utf8')).join('\n');
const layout = readFileSync(resolve(root, 'src/app/layout.tsx'), 'utf8');
const navbar = readFileSync(resolve(root, 'src/components/navbar.tsx'), 'utf8');
const codingCurriculum = readFileSync(
  resolve(root, 'src/components/coding/CodingCurriculum.tsx'),
  'utf8',
);
const flashcardDeck = readFileSync(resolve(root, 'src/components/coding/FlashcardDeck.tsx'), 'utf8');
const leetCodeTrainer = readFileSync(resolve(root, 'src/components/coding/LeetCodeTrainer.tsx'), 'utf8');
const globals = readFileSync(resolve(root, 'src/app/globals.css'), 'utf8');

assert.match(navbar, /Tutor and Professor/, 'navbar should show the new app name');
assert.doesNotMatch(navbar, /Tutor de idiomas/, 'navbar should not keep the old Tutor de idiomas label');
assert.match(layout, /title: 'Tutor and Professor'/, 'browser metadata should use Tutor and Professor as the app title');
assert.match(layout, /description: 'Tutor and Professor/, 'browser metadata should describe the new brand');

// The second CTA opens the lessons page, which is where studying a language
// starts. It used to build a queue (/session) instead: a student who came to
// study French had to recognise a queue as the way in. The queue is still one
// click away, from the study area and from "Continuar de onde parou".
assert.match(
  homePage,
  /href="\/lesson"[\s\S]*?t\("Idiomas"\)/,
  'home page study CTA should open the lessons page',
);
assert.match(
  homePage,
  /href="\/study\?tab=diverse"[\s\S]*?Estudar outras matérias/,
  'home page should open the study area on Outras Disciplinas',
);
assert.match(
  homePage,
  /href=\{resumeDestination\.href\}[\s\S]*?Continuar de onde parou/,
  'home page should continue from the exact saved study destination',
);
assert.match(
  homePage,
  /if \(state\?\.has_session && state\.remaining > 0\)[\s\S]*?href: '\/session'/,
  'home page should fall back to the open guided session when no saved destination is available',
);
assert.match(navbar, /href: '\/study'/, 'the navbar should still reach the study planner');
assert.doesNotMatch(layout, /<BottomNav/, 'the header menu is the only global navigation on phones');
for (const [path, label] of [['/quiz', 'Questões'], ['/exams', 'Simulados'], ['/objectives', 'Objetivos'], ['/study-log', 'Controle de estudos']]) {
  assert.ok(navbar.includes(`href: '${path}', label: '${label}'`), `the menu should link to ${label}`);
}
assert.match(homePage, /Vamos aprender tudo do seu jeito/, 'home hero should represent every supported subject');
assert.doesNotMatch(homePage, /story-dots/, 'home hero should not use the white dotted background pattern');
assert.match(homePage, /mx-auto max-w-6xl/, 'home page should use a wider responsive shell');
assert.match(homePage, /rounded-\[1\.75rem\][\s\S]*bg-white/, 'home hero should use a high-contrast readable surface');
assert.match(homePage, /text-\[1\.7rem\][\s\S]*sm:text-4xl[\s\S]*md:text-5xl/, 'home hero headline should scale from mobile upward');
assert.match(homePage, /grid-cols-1[\s\S]*sm:grid-cols-2[\s\S]*lg:grid-cols-3/, 'home activity cards should be one column on narrow screens');
assert.doesNotMatch(homePage, /grid-cols-2 gap-4 md:grid-cols-2/, 'home activity cards should not force two columns on mobile');
assert.match(lessonPage, /lesson-level-banner/, 'lesson level banner should use a theme-aware contrast class');

assert.match(
  studyPage,
  /href="\/lesson"[\s\S]*?(Começar lição|Ir para lição|Continuar lição)|(?:Começar lição|Ir para lição|Continuar lição)[\s\S]*?href="\/lesson"/,
  'study page should include a large lesson CTA linking to /lesson',
);
assert.match(
  studyPage,
  /activeTab === 'english'\s*&&\s*\(\s*<Link[\s\S]*?href="\/lesson"[\s\S]*?<\/Link>\s*\)/,
  'study page lesson CTA should only render while the English tab is active',
);
assert.match(
  studyPage,
  /window\.location\.hash[\s\S]*?scrollIntoView/,
  'study page should scroll to English hash targets after async tab content renders',
);

assert.match(
  studyPage,
  /type CodingMode = 'reading' \| 'flashcards'/,
  'study coding tab should define reading and flashcards modes',
);
assert.match(studyPage, /Modo leitura/, 'study coding tab should expose reading mode');
assert.match(studyPage, /Modo flashcards/, 'study coding tab should expose flashcards mode');

assert.match(
  codingCurriculum,
  /focusMode\?: CodingFocusMode/,
  'coding curriculum should accept a focus mode prop',
);
assert.match(
  codingCurriculum,
  /focusMode === 'flashcards'/,
  'coding curriculum should route flashcards mode into flashcard decks',
);
assert.match(codingCurriculum, /leetcode-trainer-card/, 'LeetCode trainer card should use a theme-aware surface class');
assert.match(flashcardDeck, /study-mode-tabs/, 'flashcard deck tabs should use a theme-aware tab shell');
assert.match(flashcardDeck, /study-mode-tab-idle/, 'inactive flashcard deck tabs should use theme-aware text and hover states');
assert.match(flashcardDeck, /role="dialog"/, 'active flashcard study card should render as a modal dialog');
assert.match(flashcardDeck, /aria-modal="true"/, 'flashcard study modal should announce modal behavior');
assert.match(flashcardDeck, /h-\[100dvh\][\s\S]*sm:max-w-3xl/, 'flashcard study modal should fill mobile and center with max width on desktop');
assert.match(flashcardDeck, /Fechar tela cheia dos flashcards/, 'flashcard study modal should include a small X close button');
assert.match(
  flashcardDeck,
  /const nextCounts = \{ \.\.\.counts, \[rating\]: counts\[rating\] \+ 1 \}/,
  'flashcard study should compute the next rating tally before completing the session',
);
assert.match(
  flashcardDeck,
  /setCompletedCounts\(nextCounts\)/,
  'flashcard study should freeze final rating counts before showing the completion summary',
);
assert.match(
  flashcardDeck,
  /const finalCounts = completedCounts \?\? counts/,
  'flashcard completion summary should render the frozen final rating counts',
);
assert.match(globals, /\.study-mode-tabs/, 'theme CSS should define the flashcard deck tab shell');
assert.match(globals, /\.leetcode-trainer-card/, 'theme CSS should define the LeetCode trainer card surface');
assert.match(leetCodeTrainer, /leetcode-result-output/, 'LeetCode example output should use a theme-aware readable result class');
assert.match(globals, /\.lesson-level-banner/, 'theme CSS should define the lesson level banner surface');
assert.match(globals, /\.leetcode-result-output/, 'theme CSS should define the LeetCode result output surface');

console.log('study navigation tests passed');
