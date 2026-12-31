import type { ProgrammingSubject, StudyDiscipline, StudyResume } from '@/lib/api';

/** The subject behind the "Última matéria estudada" button. */
export interface LastSubject {
  tab: 'diverse' | 'coding';
  disciplineId: number | null;
  subjectId: number;
  name: string;
}

function positiveId(value: string | null) {
  const id = Number(value);
  return Number.isInteger(id) && id > 0 ? id : null;
}

/** Reads the server's bookmark; null when it does not name a subject of this page. */
export function readLastSubject(resume: Pick<StudyResume, 'has_resume' | 'href' | 'label'>): LastSubject | null {
  if (!resume.has_resume) return null;
  const url = new URL(resume.href, 'https://study.invalid');
  if (url.origin !== 'https://study.invalid' || url.pathname !== '/study') return null;
  const tab = url.searchParams.get('tab');
  const subjectId = positiveId(url.searchParams.get('subject_id'));
  if ((tab !== 'diverse' && tab !== 'coding') || subjectId === null || !resume.label) return null;
  return { tab, disciplineId: positiveId(url.searchParams.get('discipline_id')), subjectId, name: resume.label };
}

/** The same answer for a subject that was just opened, without asking the server. */
export function toLastSubject(
  subject: Pick<ProgrammingSubject, 'id' | 'name' | 'track' | 'discipline_id'>,
): LastSubject {
  return {
    tab: subject.track === 'general' ? 'diverse' : 'coding',
    disciplineId: subject.discipline_id ?? null,
    subjectId: subject.id,
    name: subject.name,
  };
}

/** Programming needs its module on, and a discipline may be gone since the last visit. */
export function canOpenLastSubject(
  subject: LastSubject,
  disciplines: Pick<StudyDiscipline, 'id'>[],
  codingEnabled: boolean,
) {
  return subject.tab === 'coding' ? codingEnabled : disciplines.some((item) => item.id === subject.disciplineId);
}
