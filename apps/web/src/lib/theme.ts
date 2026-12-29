export type ThemePreference = 'system' | 'light' | 'dark';
export type ResolvedTheme = 'light' | 'dark';

export const THEME_STORAGE_KEY = 'english-kids-tutor.theme-preference';

/** What a person sees before choosing. Who picked light or system keeps the choice. */
export const DEFAULT_THEME = 'dark' satisfies ThemePreference;

/** The browser's own bar follows the page. */
export const THEME_BAR_COLORS: Record<ResolvedTheme, string> = { light: '#0EA5E9', dark: '#0F172A' };

export const THEME_OPTIONS: Array<{ value: ThemePreference; label: string }> = [
  { value: 'system', label: 'Sistema' },
  { value: 'light', label: 'Claro' },
  { value: 'dark', label: 'Escuro' },
];

export function normalizeThemePreference(value?: unknown): ThemePreference {
  if (typeof value !== 'string') return DEFAULT_THEME;
  const normalized = value.trim().toLowerCase();
  if (normalized === 'light' || normalized === 'dark' || normalized === 'system') {
    return normalized;
  }
  return DEFAULT_THEME;
}

export function resolveThemePreference(preference: ThemePreference, systemPrefersDark: boolean): ResolvedTheme {
  if (preference === 'system') return systemPrefersDark ? 'dark' : 'light';
  return preference;
}
