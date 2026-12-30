import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');

const homePage = readFileSync(resolve(root, 'src/app/page.tsx'), 'utf8');
const continueCard = readFileSync(resolve(root, 'src/components/home/continue-card.tsx'), 'utf8');
const homeStyles = readFileSync(resolve(root, 'src/app/home.css'), 'utf8');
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
const helpPage = readFileSync(resolve(root, 'src/components/help-page-content.tsx'), 'utf8');
const mistakeReview = readFileSync(resolve(root, 'src/components/questions/MistakeReview.tsx'), 'utf8');

assert.match(navbar, /Tutor Professor/, 'navbar should show the new app name');
assert.doesNotMatch(navbar, /Tutor de idiomas/, 'navbar should not keep the old Tutor de idiomas label');
assert.match(layout, /title: 'Tutor Professor'/, 'browser metadata should use Tutor Professor as the app title');
assert.match(layout, /description: 'Tutor Professor/, 'browser metadata should describe the new brand');

// The help step about mistakes sent students to the language review, which does
// not hold them. They live inside each subject, behind the button it names.
assert.match(
  helpPage,
  /title: 'Revise'[^\n]*"Revisar erros da matéria"[^\n]*href: '\/study\?tab=diverse'/,
  'the help step about mistakes should name the button and open the subjects',
);
assert.match(mistakeReview, /t\('Revisar erros da matéria'\)/, 'the button named in the help page should exist');

// The second CTA opens the lessons page, which is where studying a language
// starts. It used to build a queue (/session) instead: a student who came to
// study French had to recognise a queue as the way in. The queue is still one
// click away, from the study area and from "Continuar de onde parou".
assert.match(
  homePage,
  /cardHref\('\/lesson'\)[\s\S]{0,200}t\('Idiomas'\)/,
  'home page study CTA should open the lessons page',
);
assert.match(
  homePage,
  /cardHref\('\/study\?tab=diverse'\)[^>]*t\('Matérias'\)/,
  'home page should open the study area on Matérias',
);
assert.match(
  continueCard,
  /resumeDestination \? \{ \.\.\.resumeDestination, title: t\('Continuar de onde parou'\)[\s\S]*?href=\{primary\.href\}/,
  'home page should continue from the exact saved study destination',
);
assert.match(
  homePage,
  /if \(state\?\.has_session && state\.remaining > 0\)[\s\S]*?href: '\/session'/,
  'home page should fall back to the open guided session when no saved destination is available',
);
assert.match(navbar, /href: '\/study'/, 'the navbar should still reach the study planner');
assert.doesNotMatch(layout, /<BottomNav/, 'the header menu is the only global navigation on phones');
for (const [path, label] of [['/exams', 'Simulados'], ['/objectives', 'Objetivos'], ['/study-log', 'Controle de estudos']]) {
  assert.ok(navbar.includes(`href: '${path}', label: '${label}'`), `the menu should link to ${label}`);
}
// "Questões" alone reads as any subject; these screens only hold the studied language.
for (const path of ['/quiz', '/review', '/quick-review', '/chat', '/grammar', '/books', '/lesson/history']) {
  assert.ok(navbar.includes(`href: '${path}', icon`), `the menu should name ${path} after the studied language`);
}
assert.doesNotMatch(homePage, /Outras [dD]isciplinas/, 'Matérias and Outras disciplinas were the same page under two names');
assert.match(homePage, /Estude, teste, revise/, 'the home should say what the app does: study, test, review');
for (const [href, label] of [['/study?tab=diverse', 'Estudar outras matérias'], ['/lesson', 'Idiomas']]) {
  assert.ok(continueCard.includes(`href="${href}"`) && continueCard.includes(`t('${label}')`), `the first block should always offer ${label}`);
}
assert.doesNotMatch(homePage + continueCard, /\p{Extended_Pictographic}/u, 'the home should use line icons, not emojis');
const homeSizes = new Set([...homeStyles.matchAll(/font-size:\s*([^;]+);/g)].map((match) => match[1].trim()));
// Five at a time, with 32px only for the studied percentage; the headline of a visitor is 40px on a phone and 56px on a wide screen.
assert.ok(homeSizes.size <= 6, `the home should keep to five type sizes, found ${[...homeSizes].join(', ')}`);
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
