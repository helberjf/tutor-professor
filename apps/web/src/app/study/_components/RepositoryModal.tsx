'use client';

import { useEffect, useRef, useState } from 'react';
import { Check, ChevronDown, ChevronLeft, ChevronRight, Flag, Loader2, Plus, X } from 'lucide-react';

import { ReportForm } from '@/components/report-form';
import { api, type Repository, type RepositoryDiscipline, type RepositoryOutline, type StudyDiscipline } from '@/lib/api';
import { t, tf } from '@/lib/i18n';

/** Disciplines other students published: look inside, copy, or report. */
export function RepositoryModal({ onClose, onAdded }: {
  onClose: () => void;
  onAdded: (discipline: StudyDiscipline) => void;
}) {
  // Together, so that typing goes back to the first page in one request.
  const [{ query, page }, setWanted] = useState({ query: '', page: 1 });
  const [paging, setPaging] = useState(false);
  const listRef = useRef<HTMLDivElement>(null);
  const [repository, setRepository] = useState<Repository | null>(null);
  const [error, setError] = useState('');
  const [open, setOpen] = useState<{ id: number; subjects: RepositoryOutline[] | null } | null>(null);
  const [reporting, setReporting] = useState<number | null>(null);
  const [progress, setProgress] = useState<{ id: number; done: number; total: number } | null>(null);

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      api.getRepository(query, page)
        .then((data) => {
          if (cancelled) return;
          setRepository(data);
          setError('');
          listRef.current?.scrollTo({ top: 0 });
        })
        .catch((err: unknown) => {
          if (!cancelled) setError(err instanceof Error ? err.message : t("Não foi possível abrir o repositório."));
        })
        .finally(() => { if (!cancelled) setPaging(false); });
    }, query && page === 1 ? 300 : 0);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [query, page]);

  function goTo(next: number) {
    setPaging(true);
    setOpen(null);
    setReporting(null);
    setWanted({ query, page: next });
  }

  async function look(id: number) {
    if (open?.id === id) { setOpen(null); return; }
    setOpen({ id, subjects: null });
    try {
      const subjects = await api.getRepositoryDiscipline(id);
      setOpen((current) => (current?.id === id ? { id, subjects } : current));
    } catch (err: unknown) {
      setOpen(null);
      setError(err instanceof Error ? err.message : t("Não foi possível abrir a disciplina."));
    }
  }

  async function add(item: RepositoryDiscipline) {
    const pending = item.subjects.filter((subject) => !subject.added);
    setError('');
    try {
      let disciplineId: number | null | undefined;
      // The app lists the newest subject first, so the first one goes in last.
      for (const [index, subject] of [...pending].reverse().entries()) {
        setProgress({ id: item.id, done: index, total: pending.length });
        disciplineId = (await api.addRepositorySubject(item.id, subject.id)).discipline_id;
      }
      const mine = (await api.getStudyDisciplines()).find((discipline) => discipline.id === disciplineId);
      if (mine) onAdded(mine);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("Não foi possível adicionar a disciplina."));
      // Part of it may have gone in: show what is left to add.
      api.getRepository(query, page).then(setRepository).catch(() => undefined);
    } finally {
      setProgress(null);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div role="dialog" aria-modal="true" aria-label={t("Repositório de disciplinas")} className="flex max-h-[90vh] w-full max-w-2xl flex-col rounded-3xl bg-white p-5 shadow-2xl sm:p-6">
        <div className="mb-1 flex items-center justify-between">
          <h2 className="text-xl font-black text-slate-800">{t("Repositório de disciplinas")}</h2>
          <button type="button" onClick={onClose} aria-label={t("Fechar")} className="flex h-11 w-11 items-center justify-center rounded-xl text-slate-500 hover:bg-slate-100">
            <X size={20} />
          </button>
        </div>
        <p className="mb-4 text-sm font-semibold text-slate-500">
          {t("Criadas por outros estudantes, sem revisão nossa. Adicionar faz uma cópia sua e não usa IA.")}
        </p>
        {repository?.can_browse !== false && (
          <input
            type="search"
            aria-label={t("Buscar no repositório")}
            value={query}
            onChange={(event) => setWanted({ query: event.target.value, page: 1 })}
            placeholder={t("Buscar disciplina ou matéria")}
            maxLength={100}
            className="mb-4 min-h-12 w-full rounded-2xl border-2 border-slate-200 bg-white px-4 font-semibold text-slate-700 outline-none focus:border-primary"
          />
        )}
        {error && <p role="alert" className="mb-3 rounded-xl bg-rose-50 px-3 py-2 text-sm font-bold text-rose-700">{error}</p>}
        <div ref={listRef} aria-busy={paging} className="min-h-24 flex-1 space-y-3 overflow-y-auto">
          {repository === null && !error && <Loader2 className="mx-auto mt-6 animate-spin text-primary" />}
          {repository && !repository.can_browse && (
            <p className="rounded-2xl bg-slate-50 p-4 text-sm font-semibold text-slate-600">
              {t("O repositório é aberto só para perfis de adultos. As matérias prontas continuam disponíveis em Nova disciplina.")}
            </p>
          )}
          {repository?.can_browse && repository.items.length === 0 && (
            <p className="rounded-2xl bg-slate-50 p-4 text-sm font-semibold text-slate-600">
              {query ? t("Nada encontrado com esse nome.") : t("Nenhuma disciplina de outros estudantes ainda. As suas não aparecem aqui para você.")}
            </p>
          )}
          {repository?.items.map((item) => {
            const pending = item.subjects.filter((subject) => !subject.added).length;
            const lessons = item.subjects.reduce((sum, subject) => sum + subject.lesson_count, 0);
            const adding = progress?.id === item.id;
            const isOpen = open?.id === item.id;
            return (
              <article key={item.id} className="rounded-2xl border-2 border-slate-200 p-4">
                <h3 className="font-black text-slate-800">{item.icon_emoji ? `${item.icon_emoji} ` : ''}{item.name}</h3>
                {item.description && <p className="mt-1 text-sm font-medium text-slate-600">{item.description}</p>}
                <p className="mt-1 text-xs font-bold text-slate-500">
                  {item.subjects.length === 1 ? t("1 matéria") : tf("{n} matérias", { n: item.subjects.length })}{', '}
                  {lessons === 1 ? t("1 aula") : tf("{n} aulas", { n: lessons })}
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {pending === 0 ? (
                    <span className="flex min-h-11 items-center gap-1 px-2 text-sm font-bold text-emerald-700"><Check size={16} /> {t("Adicionada")}</span>
                  ) : (
                    <button
                      type="button"
                      disabled={progress !== null}
                      onClick={() => void add(item)}
                      aria-label={`${t("Adicionar")} ${item.name}`}
                      className="flex min-h-11 items-center gap-2 rounded-xl bg-primary-dark px-4 text-sm font-black text-white disabled:opacity-50"
                    >
                      {adding ? <Loader2 size={16} className="animate-spin" /> : <Plus size={16} />}
                      {adding && progress ? tf("Adicionando {n} de {total}", { n: progress.done + 1, total: progress.total }) : t("Adicionar")}
                    </button>
                  )}
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => void look(item.id)}
                    className="flex min-h-11 items-center gap-1 rounded-xl border-2 border-slate-200 px-3 text-sm font-bold text-slate-600"
                  >
                    {t("Ver aulas")} <ChevronDown size={16} className={isOpen ? 'rotate-180' : ''} />
                  </button>
                  <button
                    type="button"
                    onClick={() => setReporting(reporting === item.id ? null : item.id)}
                    aria-label={tf("Denunciar {name}", { name: item.name })}
                    className="flex min-h-11 items-center gap-1 rounded-xl px-3 text-sm font-bold text-slate-500 hover:bg-slate-100"
                  >
                    <Flag size={15} /> {t("Denunciar")}
                  </button>
                </div>
                {reporting === item.id && (
                  <ReportForm kind="discipline" targetId={item.id} name={item.name} onClose={() => setReporting(null)} />
                )}
                {isOpen && (open.subjects === null ? <Loader2 size={18} className="mt-3 animate-spin text-primary" /> : (
                  <div className="mt-3 space-y-3 border-t-2 border-slate-100 pt-3">
                    {open.subjects.map((subject) => (
                      <div key={subject.id}>
                        <p className="text-sm font-black text-slate-700">{subject.name}</p>
                        <ol className="mt-1 list-decimal pl-5 text-sm font-medium text-slate-600">
                          {subject.lessons.map((lesson, index) => <li key={index}>{lesson.title}</li>)}
                        </ol>
                      </div>
                    ))}
                  </div>
                ))}
              </article>
            );
          })}
        </div>
        {repository && repository.total_pages > 1 && (
          <nav aria-label={t("Páginas do repositório")} className="mt-3 flex items-center justify-between gap-3 border-t-2 border-slate-100 pt-3">
            <button
              type="button"
              disabled={paging || progress !== null || repository.page <= 1}
              onClick={() => goTo(repository.page - 1)}
              className="flex min-h-11 items-center gap-1 rounded-xl border-2 border-slate-200 px-3 text-sm font-black text-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ChevronLeft size={17} /> {t("Anterior")}
            </button>
            <p role="status" className="text-center text-sm font-bold text-slate-600">
              {tf("Página {page} de {total}", { page: repository.page, total: repository.total_pages })}
            </p>
            <button
              type="button"
              disabled={paging || progress !== null || repository.page >= repository.total_pages}
              onClick={() => goTo(repository.page + 1)}
              className="flex min-h-11 items-center gap-1 rounded-xl bg-primary-dark px-3 text-sm font-black text-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              {t("Próxima")} <ChevronRight size={17} />
            </button>
          </nav>
        )}
      </div>
    </div>
  );
}
