'use client';

import { useEffect, useState } from 'react';
import { Check, Flag, Loader2, Plus } from 'lucide-react';

import { ReportForm } from '@/components/report-form';
import type { CurriculumApi, ProgrammingSubject, SharedCourse } from '@/lib/api';
import { t, tf } from '@/lib/i18n';

/** Case and accents must not hide a match: typing without accents still finds "História". */
function fold(text: string): string {
  return Array.from(text.normalize('NFD'))
    .filter((char) => { const code = char.codePointAt(0) ?? 0; return code < 0x300 || code > 0x36f; })
    .join('').toLowerCase().trim();
}

/**
 * Subjects of the shared collection, ready to be added with their lessons,
 * questions and flashcards. Offered before the student creates one by hand,
 * because copying uses no AI. Renders nothing while there is nothing to offer.
 */
export function SharedCourseList({
  curriculum, query = '', discipline, disabled = false, onAdded,
}: {
  curriculum: CurriculumApi;
  /** What the student is typing: narrows the list to what matches. */
  query?: string;
  /** Only this discipline's subjects; every discipline when absent. */
  discipline?: string;
  disabled?: boolean;
  onAdded: (subjects: ProgrammingSubject[]) => void;
}) {
  const [courses, setCourses] = useState<SharedCourse[]>([]);
  const [progress, setProgress] = useState<{ group: string; done: number; total: number } | null>(null);
  const [error, setError] = useState('');
  const [reporting, setReporting] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    // Without the collection the form below still works, so a failure stays silent.
    curriculum.getSharedCourses().then((items) => { if (!cancelled) setCourses(items); }).catch(() => {});
    return () => { cancelled = true; };
  }, [curriculum]);

  async function add(group: string, items: SharedCourse[]) {
    setError('');
    const created: ProgrammingSubject[] = [];
    try {
      // The app lists the newest subject first, so the first of the course goes in last.
      for (const course of [...items].reverse()) {
        setProgress({ group, done: created.length, total: items.length });
        created.push(await curriculum.addSharedCourse(course.id));
        setCourses((current) => current.map((item) => (item.id === course.id ? { ...item, added: true } : item)));
      }
      onAdded(created.reverse());
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("Não foi possível adicionar a matéria pronta."));
    } finally {
      setProgress(null);
    }
  }

  const wanted = fold(query);
  const shown = courses.filter((course) =>
    (discipline === undefined || fold(course.discipline_name) === fold(discipline))
    && (!wanted || fold(`${course.discipline_name} ${course.subject_name}`).includes(wanted)));
  // Once everything on the list was added there is nothing left to offer.
  if (progress === null && shown.every((course) => course.added)) return null;

  const groups = new Map<string, SharedCourse[]>();
  for (const course of shown) groups.set(course.discipline_name, [...(groups.get(course.discipline_name) ?? []), course]);
  const busy = disabled || progress !== null;

  return (
    <section aria-label={t("Matérias prontas")} className="mb-5 rounded-2xl border-2 border-emerald-200 bg-emerald-50 p-4 dark:bg-emerald-400/10">
      <h3 className="text-sm font-black text-emerald-800 dark:text-emerald-100">{t("Matérias prontas")}</h3>
      <p className="mt-0.5 text-xs font-medium text-emerald-700 dark:text-emerald-200">
        {t("Já vêm com aulas, questões e flashcards. Adicionar não usa IA.")}
      </p>
      <div className="mt-3 max-h-64 space-y-4 overflow-y-auto">
        {Array.from(groups, ([name, items]) => {
          const pending = items.filter((course) => !course.added);
          return (
            <div key={name || 'programming'}>
              {name && (
                <p className="mb-1 text-sm font-black text-slate-700">
                  {items[0].discipline_emoji ? `${items[0].discipline_emoji} ` : ''}{name}
                </p>
              )}
              {pending.length > 1 && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void add(name, pending)}
                  className="mb-2 flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl bg-primary-dark px-4 text-sm font-black text-white disabled:opacity-50"
                >
                  {progress?.group === name && progress.total > 1 ? (
                    <><Loader2 size={16} className="animate-spin" /> {tf("Adicionando {n} de {total}...", { n: progress.done + 1, total: progress.total })}</>
                  ) : (
                    <><Plus size={16} /> {tf("Adicionar todas ({n})", { n: pending.length })}</>
                  )}
                </button>
              )}
              <ul className="space-y-1">
                {items.map((course) => (
                  <li key={course.id} className="rounded-xl bg-white px-3 py-2">
                    <div className="flex items-center gap-2">
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-bold text-slate-700">
                        {course.icon_emoji ? `${course.icon_emoji} ` : ''}{course.subject_name}
                      </span>
                      <span className="block text-xs font-medium text-slate-500">
                        {tf("{lessons} aulas, {questions} questões", { lessons: course.topic_count, questions: course.question_count })}
                      </span>
                    </span>
                    {course.added ? (
                      <span className="flex items-center gap-1 text-xs font-bold text-emerald-700"><Check size={14} /> {t("Adicionada")}</span>
                    ) : (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void add(name, [course])}
                        aria-label={`${t("Adicionar")} ${course.subject_name}`}
                        className="flex min-h-11 min-w-11 items-center justify-center rounded-xl border-2 border-emerald-200 text-emerald-700 hover:bg-emerald-50 disabled:opacity-50"
                      >
                        <Plus size={16} />
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setReporting(reporting === course.id ? null : course.id)}
                      aria-label={tf("Denunciar {name}", { name: course.subject_name })}
                      title={t("Denunciar")}
                      className="flex min-h-11 min-w-11 items-center justify-center rounded-xl text-slate-500 hover:bg-slate-100"
                    >
                      <Flag size={15} />
                    </button>
                    </div>
                    {reporting === course.id && (
                      <ReportForm kind="course" targetId={course.id} name={course.subject_name} onClose={() => setReporting(null)} />
                    )}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
      {error && <p role="alert" className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-sm font-bold text-rose-700">{error}</p>}
    </section>
  );
}
