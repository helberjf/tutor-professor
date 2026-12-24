'use client';

import { useEffect, useState } from 'react';
import { BookOpenCheck, Loader2, Pencil } from 'lucide-react';
import { api, type StudyMotivation } from '@/lib/api';
import { readingGoalProgress, DailyReadingGoalUnavailableError } from '@/lib/daily-reading-goal';
import { t, tf } from '@/lib/i18n';

type GoalUnit = 'parts' | 'topics';
const GOAL_CHANGED = 'daily-reading-goal-changed';

/** The same saved profile goal is available on the dashboard and Objectives. */
export function DailyReadingGoal() {
  const [state, setState] = useState<StudyMotivation | null>(null);
  const [failed, setFailed] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let cancelled = false;
    const refresh = () => {
      api.getStudyMotivation().then(next => {
        if (!cancelled) { setState(next); setFailed(false); }
      }).catch(error => {
        if (!cancelled) {
          setFailed(true);
          setLoadError(error instanceof DailyReadingGoalUnavailableError ? error.message : 'Não consegui carregar a meta diária.');
        }
      });
    };
    refresh();
    window.addEventListener('focus', refresh);
    window.addEventListener(GOAL_CHANGED, refresh);
    return () => {
      cancelled = true;
      window.removeEventListener('focus', refresh);
      window.removeEventListener(GOAL_CHANGED, refresh);
    };
  }, [attempt]);
  return (
    <section id="daily-reading-goal" className="scroll-mt-6 rounded-3xl border-2 border-slate-100 bg-white p-4 sm:p-5" aria-label={t('Meta diária')}>
      {failed ? (
        <div role="alert" className="text-sm font-bold text-rose-700">
          <p>{t(loadError)}</p>
          <button type="button" onClick={() => { setFailed(false); setAttempt(value => value + 1); }} className="mt-2 min-h-10 rounded-xl border px-3">{t('Tentar novamente')}</button>
        </div>
      ) : state ? <DailyGoalCard state={state} onChange={setState} /> : (
        <p role="status" className="flex items-center gap-2 text-sm font-bold text-slate-500"><Loader2 size={18} className="animate-spin" />{t('Carregando meta diária')}</p>
      )}
    </section>
  );
}

export function DailyGoalCard({ state, onChange }: { state: StudyMotivation; onChange: (next: StudyMotivation) => void }) {
  const [editing, setEditing] = useState(false);
  const [unit, setUnit] = useState<GoalUnit>(state.daily_reading_goal_unit ?? 'parts');
  const [amount, setAmount] = useState(String(state.daily_reading_goal ?? 3));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const goal = state.daily_reading_goal;
  const savedUnit = state.daily_reading_goal_unit ?? 'parts';
  const read = readingGoalProgress(state);
  const percent = goal ? Math.min(100, Math.round((read / goal) * 100)) : 0;
  const options = unit === 'topics' ? [1, 2, 3, 5] : [3, 5, 10, 15, 20, 30];

  async function save(next: number | null) {
    if (saving) return;
    setSaving(true);
    setError('');
    try {
      onChange(await api.setDailyReadingGoal(next, unit));
      setEditing(false);
      window.dispatchEvent(new Event(GOAL_CHANGED));
    } catch (error) {
      setError(t(error instanceof DailyReadingGoalUnavailableError ? error.message : 'Não consegui salvar a meta. Tente de novo.'));
    } finally { setSaving(false); }
  }

  function startEditing() {
    setUnit(savedUnit);
    setAmount(String(goal ?? 3));
    setError('');
    setEditing(true);
  }

  return (
    <div className="rounded-2xl border border-slate-200 p-3 sm:p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-sm font-black text-slate-700">
          <BookOpenCheck size={16} className="text-emerald-600" aria-hidden />{t('Meta de leitura de hoje')}
        </h2>
        {!editing && goal ? <button type="button" onClick={startEditing} className="flex min-h-11 items-center gap-1 rounded-xl border border-slate-200 px-3 text-sm font-bold text-primary hover:bg-sky-50"><Pencil size={14} aria-hidden />{t('Alterar meta')}</button> : null}
      </div>
      {goal && !editing ? (
        <>
          <p className="mt-2 text-2xl font-black text-slate-800">{read}<span className="text-base font-bold text-slate-400"> / {goal} {t(savedUnit === 'topics' ? 'tópicos' : 'partes')}</span></p>
          <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-slate-100" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100} aria-label={t('Meta de leitura de hoje')}>
            <div className={`h-full rounded-full transition-all ${state.goal_met_today ? 'bg-emerald-500' : 'bg-sky-500'}`} style={{ width: `${percent}%` }} />
          </div>
          <p className="mt-2 text-xs font-semibold text-slate-500">
            {state.goal_met_today ? t('Meta batida! O dia já conta para a sequência.')
              : savedUnit === 'topics'
                ? goal - read === 1 ? t('Falta 1 tópico completo para a meta de hoje.') : tf('Faltam {count} tópicos completos para a meta de hoje.', { count: goal - read })
                : goal - read === 1 ? t('Falta 1 parte. Cada “Próximo” na leitura conta.') : tf('Faltam {count} partes. Cada “Próximo” na leitura conta.', { count: goal - read })}
          </p>
          {savedUnit === 'topics' ? <p className="mt-1 text-xs text-slate-500">{t('Conclua a leitura ou marque o tópico como estudado. Cada tópico conta uma vez por dia.')}</p> : null}
        </>
      ) : (
        <form className="mt-3 space-y-3" onSubmit={event => { event.preventDefault(); void save(Number(amount)); }}>
          <fieldset disabled={saving} className="space-y-3 disabled:opacity-60">
            <label className="grid gap-1 text-sm font-bold text-slate-600">
              {t('Medir a meta por')}
              <select value={unit} onChange={event => { const next = event.target.value as GoalUnit; setUnit(next); setAmount(next === 'topics' ? '1' : '3'); }} className="min-h-11 rounded-xl border-2 border-slate-200 bg-white px-3">
                <option value="parts">{t('Partes lidas')}</option>
                <option value="topics">{t('Tópicos completos')}</option>
              </select>
            </label>
            <p className="text-xs font-semibold text-slate-500">{t('Escolha uma quantidade por dia. A mesma meta aparece no dashboard, em Objetivos e na leitura.')}</p>
            <div className="flex flex-wrap gap-2" aria-label={t('Quantidades sugeridas')}>
              {options.map(option => <button key={option} type="button" onClick={() => void save(option)} className="min-h-11 min-w-11 rounded-xl border-2 border-slate-200 px-3 text-sm font-black text-slate-600 hover:border-primary hover:text-primary">{option}</button>)}
            </div>
            <label className="grid gap-1 text-sm font-bold text-slate-600">
              {t('Quantidade por dia')}
              <input type="number" required min={1} max={200} step={1} value={amount} onChange={event => setAmount(event.target.value)} className="min-h-11 w-full rounded-xl border-2 border-slate-200 px-3 sm:max-w-40" />
            </label>
            <div className="flex flex-wrap gap-2">
              <button type="submit" className="flex min-h-11 items-center gap-2 rounded-xl bg-primary-dark px-4 text-sm font-black text-white">{saving ? <Loader2 size={14} className="animate-spin" /> : null}{t('Salvar meta')}</button>
              {goal ? <button type="button" onClick={() => void save(null)} className="min-h-11 rounded-xl px-3 text-sm font-bold text-slate-500 hover:bg-slate-100">{t('Sem meta')}</button> : null}
              {editing ? <button type="button" onClick={() => { setEditing(false); setError(''); }} className="min-h-11 rounded-xl px-3 text-sm font-bold text-slate-500 hover:bg-slate-100">{t('Cancelar')}</button> : null}
            </div>
          </fieldset>
        </form>
      )}
      {error ? <p role="alert" className="mt-2 text-xs font-bold text-rose-600">{error}</p> : null}
    </div>
  );
}
