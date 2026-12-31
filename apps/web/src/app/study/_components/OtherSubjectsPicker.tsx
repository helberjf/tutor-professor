'use client';

import { useState } from 'react';
import { ChevronDown, ChevronRight, Code2, Globe, History, Layers, Loader2, Lock, Plus, Trash2 } from 'lucide-react';

import type { StudyDiscipline } from '@/lib/api';
import { t as translate } from '@/lib/i18n';

/** What the picker points at: programming, or one of the other disciplines. */
export type DisciplineSelection = 'coding' | `discipline:${number}` | '';

/**
 * The "Matérias" tab opens one discipline at a time. Programming is one of
 * them (with its LeetCode trainer); Francês or Direito are others, created
 * here, and each holds its own subjects the way programming holds Python.
 */
export function OtherSubjectsPicker({
  disciplines, selectedValue, codingEnabled, loading = false, onSelect, onCreateDiscipline, onDeleteDiscipline,
  onOpenRepository, onToggleVisibility, visibilityBusy = false, visibilityNote = '',
  lastSubjectName = '', onOpenLastSubject,
}: {
  disciplines: StudyDiscipline[];
  selectedValue: DisciplineSelection;
  codingEnabled: boolean;
  loading?: boolean;
  onSelect: (value: DisciplineSelection) => void;
  onCreateDiscipline: () => void;
  /** Present when the selected entry is a discipline that can be removed. */
  onDeleteDiscipline?: () => void;
  onOpenRepository: () => void;
  /** Present when the student may publish the selected discipline or take it back. */
  onToggleVisibility?: () => void;
  visibilityBusy?: boolean;
  visibilityNote?: string;
  lastSubjectName?: string;
  /** Present when there is a subject studied before to go back to. */
  onOpenLastSubject?: () => void;
}) {
  const empty = disciplines.length === 0 && !codingEnabled;
  const selected = disciplines.find((item) => selectedValue === `discipline:${item.id}`);
  // Public or private is rarely changed, so it waits behind the arrow of each discipline.
  const [optionsFor, setOptionsFor] = useState<number | null>(null);
  const hasOptions = Boolean(selected && !selected.is_blocked && onToggleVisibility && !loading);
  const optionsOpen = hasOptions && optionsFor === selected?.id;
  return (
    <div className="discipline-picker mb-6 rounded-3xl p-4 sm:p-5">
      <div className="mb-1 flex items-center justify-between gap-3">
        <label htmlFor="other-subjects-picker" className="min-w-0 text-sm font-black text-slate-800">
          {translate("Disciplina")}
        </label>
        <button
          type="button"
          onClick={onOpenRepository}
          className="flex h-9 shrink-0 items-center gap-1.5 rounded-xl border-2 border-slate-200 bg-white px-2.5 text-xs font-bold text-slate-700 hover:border-primary"
        >
          <Globe size={14} /> {translate("Repositório")}
        </button>
      </div>
      <p id="discipline-picker-hint" className="mb-4 text-sm font-medium text-slate-500">
        {translate("A disciplina é o grupo, como Direito ou Francês. As matérias ficam dentro dela.")}
      </p>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative min-w-0 flex-1">
          <span aria-hidden className="discipline-picker-icon pointer-events-none absolute left-3 top-1/2 z-10 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-xl text-xl">
            {loading ? <Loader2 size={20} className="animate-spin" />
              : selected?.icon_emoji || (selectedValue === 'coding' ? <Code2 size={22} /> : <Layers size={22} />)}
          </span>
          <select
            id="other-subjects-picker"
            aria-label={translate("Abrir lista de disciplinas")}
            aria-describedby="discipline-picker-hint"
            aria-busy={loading}
            value={selectedValue}
            disabled={empty || loading}
            onChange={(event) => onSelect(event.target.value as DisciplineSelection)}
            className="discipline-picker-select min-h-16 w-full min-w-0 cursor-pointer appearance-none truncate rounded-2xl py-5 pl-16 pr-12 text-base font-black outline-none transition disabled:cursor-default sm:text-lg"
          >
            {selectedValue === '' && (
              <option value="">{loading ? translate("Carregando") : empty ? translate("Nenhuma disciplina ainda") : translate("Escolha uma disciplina")}</option>
            )}
            {disciplines.map((discipline) => (
              <option key={discipline.id} value={`discipline:${discipline.id}`}>
                {discipline.icon_emoji ? `${discipline.icon_emoji} ` : ''}{discipline.name}
              </option>
            ))}
            {codingEnabled ? <option value="coding">{translate("Programação")}</option> : null}
          </select>
          <ChevronDown
            size={18}
            aria-hidden
            className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-primary"
          />
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={onCreateDiscipline}
            aria-label={translate("Criar nova disciplina")}
            className="discipline-picker-create flex min-h-12 flex-1 shrink-0 items-center justify-center gap-2 rounded-2xl px-2 text-sm font-bold transition sm:flex-none sm:px-4"
          >
            <Plus size={18} /> {translate("Nova disciplina")}
          </button>
          {onDeleteDiscipline && !loading && (
            <button
              type="button"
              onClick={onDeleteDiscipline}
              aria-label={translate("Excluir disciplina")}
              title={translate("Excluir disciplina")}
              className="flex min-h-12 w-12 shrink-0 items-center justify-center rounded-2xl border-2 border-rose-200 bg-white text-rose-700 transition hover:border-rose-300 hover:bg-rose-50 hover:text-rose-600"
            >
              <Trash2 size={16} />
            </button>
          )}
          {hasOptions && (
            <button
              type="button"
              onClick={() => setOptionsFor(optionsOpen ? null : selected?.id ?? null)}
              aria-label={translate("Mais opções")}
              title={translate("Mais opções")}
              aria-expanded={optionsOpen}
              aria-controls="discipline-options"
              className="flex min-h-12 w-12 shrink-0 items-center justify-center rounded-2xl border-2 border-slate-200 bg-white text-slate-700 transition hover:border-primary"
            >
              <ChevronDown size={18} aria-hidden className={`transition-transform ${optionsOpen ? 'rotate-180' : ''}`} />
            </button>
          )}
        </div>
      </div>
      {selected?.is_blocked ? (
        <p className="mt-3 text-sm font-bold text-rose-700">{translate("Retirada do repositório pela moderação. Continua disponível para você.")}</p>
      ) : null}
      {optionsOpen && (
        <div id="discipline-options" className="mt-3">
          <button
            type="button"
            disabled={visibilityBusy}
            onClick={onToggleVisibility}
            className="flex min-h-12 w-full items-center justify-center gap-2 rounded-2xl border-2 border-slate-200 bg-white px-4 text-sm font-bold text-slate-700 transition hover:border-primary disabled:opacity-50"
          >
            {visibilityBusy ? <Loader2 size={16} className="animate-spin" /> : selected?.is_public ? <Globe size={16} /> : <Lock size={16} />}
            {selected?.is_public ? translate("Pública. Deixar privada") : translate("Privada. Deixar pública")}
          </button>
          {visibilityNote && <p role="status" className="mt-2 text-sm font-semibold text-slate-600">{visibilityNote}</p>}
        </div>
      )}
      {onOpenLastSubject && (
        <button
          type="button"
          onClick={onOpenLastSubject}
          className="mt-3 flex min-h-14 w-full items-center gap-3 rounded-2xl bg-primary-dark px-4 py-2 text-left text-white transition hover:bg-sky-800"
        >
          <History size={20} aria-hidden className="shrink-0" />
          <span className="min-w-0 flex-1">
            <span className="block text-xs font-bold leading-4 text-white/85">{translate("Última matéria estudada")}</span>
            <span title={lastSubjectName} className="block truncate text-base font-black leading-6">{lastSubjectName}</span>
          </span>
          <ChevronRight size={20} aria-hidden className="shrink-0" />
        </button>
      )}
    </div>
  );
}
