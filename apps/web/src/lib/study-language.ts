import { getActiveLocale, t, tf } from '@/lib/i18n';

// The language a child studies, chosen at signup. The value is what the API
// stores; `label` is the Portuguese name, translated by t() like any other
// text; `nativeName` is how the language writes its own name.
const STUDY_LANGUAGE_NAMES: Record<string, { label: string; nativeName: string }> = {
  English: { label: 'Inglês', nativeName: 'English' },
  French: { label: 'Francês', nativeName: 'Français' },
  Spanish: { label: 'Espanhol', nativeName: 'Español' },
  German: { label: 'Alemão', nativeName: 'Deutsch' },
  Italian: { label: 'Italiano', nativeName: 'Italiano' },
  Russian: { label: 'Russo', nativeName: 'Русский' },
};

export const DEFAULT_STUDY_LANGUAGE = 'English';

/** Every language the app teaches, as the API stores it. */
export const STUDY_LANGUAGES = Object.keys(STUDY_LANGUAGE_NAMES);

function namesFor(language: string | null | undefined) {
  return STUDY_LANGUAGE_NAMES[language ?? ''] ?? null;
}

/** "Francês" in Portuguese, "French" in English. Unknown values show as stored. */
export function studyLanguageName(language: string | null | undefined): string {
  const names = namesFor(language);
  if (names) return t(names.label);
  return language?.trim() || t(STUDY_LANGUAGE_NAMES[DEFAULT_STUDY_LANGUAGE].label);
}

/**
 * The name as it sits inside a sentence: Portuguese writes language names in
 * lower case ("lição de francês"), English capitalises them ("French lesson").
 */
export function studyLanguageInSentence(language: string | null | undefined): string {
  const name = studyLanguageName(language);
  return getActiveLocale() === 'pt-BR' ? name.toLocaleLowerCase('pt-BR') : name;
}

/**
 * The screens that hold only the language being studied. "Questões" or
 * "Revisão" alone reads as any subject, so every button that opens one of them
 * says the language.
 */
const LANGUAGE_SCREENS = {
  '/quiz': 'Questões de {language}',
  '/review': 'Revisão de {language}',
  '/quick-review': 'Revisão rápida de {language}',
  '/chat': 'Tutor IA de {language}',
  '/grammar': 'Gramática de {language}',
  '/books': 'Livros de {language}',
  '/lesson/history': 'Histórico de lições de {language}',
} as const;

export type LanguageScreen = keyof typeof LANGUAGE_SCREENS;

/** "francês", or "idiomas" while the language is not known: a button never guesses it. */
export function languageOnButton(language: string | null | undefined): string {
  return language ? studyLanguageInSentence(language) : t('idiomas');
}

/** "Questões de francês", or "Questões de idiomas". */
export function languageScreenName(screen: LanguageScreen, language: string | null | undefined): string {
  return tf(LANGUAGE_SCREENS[screen], { language: languageOnButton(language) });
}

/**
 * Lessons made before the title was translated are stored as "English de hoje -
 * Dia 7". They read like the others, without rewriting anybody's rows.
 */
export function lessonTitle(title: string): string {
  const [language] = title.split(' de hoje', 1);
  const names = namesFor(language);
  return names && title.length > language.length ? names.label + title.slice(language.length) : title;
}

/** "Français" whatever the app's language, like the "English" the tab always showed. */
export function studyLanguageNativeName(language: string | null | undefined): string {
  return namesFor(language)?.nativeName ?? (language?.trim() || STUDY_LANGUAGE_NAMES[DEFAULT_STUDY_LANGUAGE].nativeName);
}
