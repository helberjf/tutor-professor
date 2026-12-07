/**
 * The evening study reminder, kept on this device.
 *
 * Notification permission belongs to the browser, not the account, so the
 * on/off switch and the hour live here too. The reminder fires while a tab of
 * the app is open (or the installed app is running); the browser gives a page
 * no way to wake itself later without a push server.
 */

import { t, tf } from '@/lib/i18n';

export const STUDY_REMINDER_STORAGE_KEY = 'tutor.study-reminder';
export const STUDY_REMINDER_CHANGED_EVENT = 'tutor:study-reminder-changed';
export const DEFAULT_REMINDER_HOUR = 20;

export interface StudyReminderPrefs {
  enabled: boolean;
  hour: number;
  /** Local date (YYYY-MM-DD) of the last day the reminder was dealt with. */
  lastHandled: string | null;
}

const DEFAULT_PREFS: StudyReminderPrefs = { enabled: false, hour: DEFAULT_REMINDER_HOUR, lastHandled: null };

export function readStudyReminderPrefs(): StudyReminderPrefs {
  try {
    const raw = window.localStorage.getItem(STUDY_REMINDER_STORAGE_KEY);
    if (!raw) return DEFAULT_PREFS;
    const parsed = JSON.parse(raw) as Partial<StudyReminderPrefs>;
    const hour = Number(parsed.hour);
    return {
      enabled: parsed.enabled === true,
      hour: Number.isInteger(hour) && hour >= 0 && hour <= 23 ? hour : DEFAULT_REMINDER_HOUR,
      lastHandled: typeof parsed.lastHandled === 'string' ? parsed.lastHandled : null,
    };
  } catch {
    return DEFAULT_PREFS;
  }
}

export function writeStudyReminderPrefs(prefs: StudyReminderPrefs): void {
  try {
    window.localStorage.setItem(STUDY_REMINDER_STORAGE_KEY, JSON.stringify(prefs));
  } catch {
    /* private window or blocked storage: the reminder just stays off */
  }
  window.dispatchEvent(new Event(STUDY_REMINDER_CHANGED_EVENT));
}

export function localDateKey(now: Date = new Date()): string {
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
}

/** Whether the reminder should look at today's study now. */
export function isReminderDue(prefs: StudyReminderPrefs, now: Date = new Date()): boolean {
  return prefs.enabled && now.getHours() >= prefs.hour && prefs.lastHandled !== localDateKey(now);
}

/** What to say, or null when today's study is already done. */
export function reminderMessage(state: {
  studied_today: boolean;
  study_streak_count: number;
  daily_reading_goal: number | null;
  reading_parts_today: number;
  daily_reading_goal_unit?: 'parts' | 'topics';
  topics_completed_today?: number;
  goal_met_today: boolean;
}): string | null {
  if (state.studied_today && (state.daily_reading_goal == null || state.goal_met_today)) return null;
  if (!state.studied_today && state.study_streak_count > 0) {
    return state.study_streak_count === 1
      ? t('Sua sequência de 1 dia termina à meia-noite. Bora estudar um pouco?')
      : tf('Sua sequência de {count} dias termina à meia-noite. Bora estudar um pouco?', { count: state.study_streak_count });
  }
  if (state.daily_reading_goal != null && !state.goal_met_today) {
    const topics = state.daily_reading_goal_unit === 'topics';
    const progress = topics ? state.topics_completed_today ?? 0 : state.reading_parts_today;
    const left = Math.max(state.daily_reading_goal - progress, 0);
    if (topics) return left === 1
      ? t('Falta 1 tópico para a meta de hoje.')
      : tf('Faltam {count} tópicos para a meta de hoje.', { count: left });
    return left === 1
      ? t('Falta 1 parte para a meta de leitura de hoje.')
      : tf('Faltam {count} partes para a meta de leitura de hoje.', { count: left });
  }
  return t('Você ainda não estudou hoje. Que tal começar uma sequência nova?');
}
