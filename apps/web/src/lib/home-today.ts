import type { LevelAnalysis, StudyMotivation, StudyResume, StudySessionState } from '@/lib/api';
import { getActiveLocale, t, tf } from '@/lib/i18n';
import { studyLanguageInSentence } from '@/lib/study-language';

/** What the "Continuar de onde parou" button opens, and one line saying what it is. */
export interface HomeDestination {
  href: string;
  label: string;
}

/** The sentence of the blue card. `percent` is the part drawn larger. */
export interface HomeHeadline {
  lead: string;
  percent?: string;
  rest?: string;
  note: string;
  /** The same progress as a bar, with what is done. */
  bar?: { percent: number; done: string };
}

/**
 * How far the student already is in what they opened last, and one thing to
 * finish today. Only what the account really has: no subject and no level
 * means a plain invitation, never a made-up percentage.
 */
export function homeHeadline({ state, resume, level, motivation }: {
  state: StudySessionState | null;
  resume: StudyResume | null;
  level: LevelAnalysis | null;
  motivation: StudyMotivation | null | undefined;
}): HomeHeadline {
  const note = motivation?.goal_met_today
    ? t('Meta de hoje batida. Sua evolução continua!')
    : t('Finalize mais um tópico hoje, mantenha sua evolução!');
  const onLanguage = resume?.kind === 'language_lesson' || resume?.kind === 'language_review';
  const subject = onLanguage ? null : resume?.last_subject;

  if (subject && subject.topics_total > 0) {
    const left = subject.topics_total - subject.topics_done;
    if (subject.topics_done === 0) {
      return {
        lead: t('Comece seu primeiro tópico.'),
        note: tf('{subject}: finalize um tópico hoje e dê o primeiro passo!', { subject: subject.name }),
      };
    }
    // Never round an unfinished subject up to 100%, or a started one down to 0%.
    const percent = left === 0 ? 100 : Math.min(99, Math.max(1, Math.round((subject.topics_done / subject.topics_total) * 100)));
    return {
      lead: t('Você já estudou'),
      percent: `${percent}%`,
      rest: tf('de {subject}.', { subject: subject.name }),
      bar: {
        percent,
        done: subject.topics_total === 1 ? tf('{done} de 1 tópico', { done: subject.topics_done }) : tf('{done} de {total} tópicos', { done: subject.topics_done, total: subject.topics_total }),
      },
      note: left === 0
        ? t('Matéria completa! Faça um simulado e veja o que revisar.')
        : left === 1 ? t('Falta só 1 tópico. Finalize hoje, mantenha sua evolução!') : note,
    };
  }

  if (level && level.questions_answered > 0 && level.next_level_at > level.questions_answered && !level.is_manual_level) {
    const percent = Math.max(1, Math.floor((level.questions_answered / level.next_level_at) * 100));
    return {
      lead: t('Você já fez'),
      percent: `${percent}%`,
      bar: {
        percent,
        done: tf('{done} de {total} questões', { done: level.questions_answered, total: level.next_level_at }),
      },
      rest: tf('do caminho para o nível {level} de {language}.', {
        level: level.level + 1, language: studyLanguageInSentence(level.target_language),
      }),
      note: motivation?.goal_met_today ? note : t('Finalize a lição de hoje, mantenha sua evolução!'),
    };
  }
  if (onLanguage) {
    return { lead: tf('Continue sua trilha de {language}.', { language: studyLanguageInSentence(level?.target_language) }), note };
  }
  if (state?.lesson_pending) {
    return {
      lead: t('Sua lição de hoje está pronta.'),
      note: motivation?.study_streak_count ? t('Finalize a lição de hoje, mantenha sua evolução!') : t('Finalize hoje e comece sua sequência!'),
    };
  }
  return { lead: t('Sua próxima lição está pronta.'), note };
}

export interface HomeWeekDay {
  date: string;
  studied: boolean;
  today: boolean;
}

/** Monday to Sunday of the current week, with the days that had study. */
export function homeWeek(motivation: StudyMotivation): HomeWeekDay[] {
  const studied = new Set(motivation.heatmap.filter((day) => day.activities > 0).map((day) => day.date));
  // At noon UTC the calendar day is the same whatever the browser's timezone.
  const today = new Date(`${motivation.today}T12:00:00Z`);
  const monday = today.getTime() - ((today.getUTCDay() + 6) % 7) * 86_400_000;
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(monday + index * 86_400_000).toISOString().slice(0, 10);
    return { date, studied: studied.has(date), today: date === motivation.today };
  });
}

export interface HomeActivityDay {
  date: string;
  activities: number;
  today: boolean;
}

/** The last seven days, oldest first, with zero for the days without study. */
export function homeLastDays(motivation: StudyMotivation): HomeActivityDay[] {
  const activities = new Map(motivation.heatmap.map((day) => [day.date, day.activities]));
  const today = new Date(`${motivation.today}T12:00:00Z`).getTime();
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(today - (6 - index) * 86_400_000).toISOString().slice(0, 10);
    return { date, activities: activities.get(date) ?? 0, today: date === motivation.today };
  });
}

/** "S" for segunda-feira, "M" for Monday. */
export function weekdayInitial(date: string): string {
  return new Intl.DateTimeFormat(getActiveLocale(), { weekday: 'narrow', timeZone: 'UTC' }).format(new Date(`${date}T12:00:00Z`));
}

/** Lower case, no accents, single spaces: " HISTÓRIA" and "História" are one name. */
export function searchable(text: string): string {
  return text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().replace(/\s+/g, ' ').trim();
}

export interface HomeSubject {
  id: number;
  name: string;
  href: string;
  /** What the row says about progress; null when there is nothing real to say. */
  progress: string | null;
  detail: string | null;
}

/**
 * The subjects of the account, one row per name.
 *
 * Copying a course creates a second subject with the same name. The row opens
 * the copy with more studied topics; both stay in the study area.
 * The last ones studied come first, and the ones never opened go by name.
 */
export function homeSubjects(motivation: StudyMotivation | null): HomeSubject[] {
  const kept = new Map<string, StudyMotivation['subjects'][number]>();
  for (const subject of motivation?.subjects ?? []) {
    const key = searchable(subject.name);
    const other = kept.get(key);
    const best = !other || (subject.topics_done ?? 0) > (other.topics_done ?? 0) ? subject : other;
    const used = [subject.last_used_at, other?.last_used_at].filter(Boolean).sort().at(-1) ?? null;
    kept.set(key, { ...best, last_used_at: used });
  }
  return [...kept.values()]
    .sort((a, b) => (b.last_used_at ?? '').localeCompare(a.last_used_at ?? '') || a.name.localeCompare(b.name, 'pt-BR'))
    .map((subject) => {
      const readiness = motivation?.readiness.find((item) => item.subject_id === subject.id);
      const total = subject.topics_total ?? 0;
      const query = new URLSearchParams({ tab: subject.study_tab ?? 'coding', subject_id: String(subject.id) });
      if (subject.discipline_id) query.set('discipline_id', String(subject.discipline_id));
      return {
        id: subject.id,
        name: subject.name,
        href: `/study?${query}`,
        progress: readiness
          ? tf('{percent}% pronto', { percent: readiness.score })
          : total > 0
            ? tf('{percent}% estudado', { percent: Math.round(((subject.topics_done ?? 0) / total) * 100) })
            : null,
        detail: total === 0
          ? null
          : total === 1 ? tf('{done} de 1 tópico', { done: subject.topics_done ?? 0 }) : tf('{done} de {total} tópicos', { done: subject.topics_done ?? 0, total }),
      };
    });
}
