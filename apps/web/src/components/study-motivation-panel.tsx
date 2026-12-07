'use client';

import Link from 'next/link';
import { useEffect, useMemo, useRef, useState } from 'react';
import { BellRing, BookOpenCheck, CalendarClock, Check, Gauge, Loader2, Pencil, Snowflake, TrendingDown, TrendingUp, X } from 'lucide-react';

import { api, type StudyHeatmapDay, type StudyMotivation, type StudyReadiness, type StudyWeek } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import {
  STUDY_REMINDER_CHANGED_EVENT,
  readStudyReminderPrefs,
  writeStudyReminderPrefs,
  type StudyReminderPrefs,
} from '@/lib/study-reminder';

const GOAL_OPTIONS = [3, 5, 10, 15, 20, 30];
const REMINDER_HOURS = [18, 19, 20, 21, 22];
const HEATMAP_WEEKS = 53;

/**
 * What the home page offers to keep studying: today's reading goal, the
 * countdown to each exam with the pace it asks for, a year of studied days,
 * and the evening reminder.
 */
export function StudyMotivationPanel() {
  const [state, setState] = useState<StudyMotivation | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api
      .getStudyMotivation()
      .then(setState)
      .catch(() => setFailed(true));
  }, []);

  if (failed) return null;
  if (!state) {
    return (
      <section className="mt-3 flex min-h-24 items-center justify-center rounded-[1.5rem] border-2 border-white/80 bg-white/85 p-4 sm:mt-4">
        <Loader2 size={18} className="animate-spin text-slate-400" aria-label={t('Carregando')} />
      </section>
    );
  }

  return (
    <section className="mt-3 rounded-[1.5rem] border-2 border-white/80 bg-white/85 p-4 shadow-[0_8px_24px_rgba(14,165,233,0.08)] sm:mt-4 sm:p-5">
      <p className="mb-3 text-xs font-bold uppercase tracking-[0.18em] text-slate-400">{t('Seu ritmo de estudo')}</p>
      {/* Grid items default to min-width: auto, so any long word inside one
          would stretch the column past the screen; [&>*]:min-w-0 caps them. */}
      <div className="grid gap-3 md:grid-cols-2 [&>*]:min-w-0">
        <DailyGoalCard state={state} onChange={setState} />
        <ExamCard state={state} onChange={setState} />
      </div>
      {state.readiness.length > 0 ? (
        <div className="mt-3 grid gap-3 [&>*]:min-w-0">
          {state.readiness.map((item) => <ReadinessCard key={item.subject_id} readiness={item} />)}
        </div>
      ) : null}
      {state.this_week && state.last_week ? <WeekSummary thisWeek={state.this_week} lastWeek={state.last_week} /> : null}
      <StudyHeatmap days={state.heatmap} today={state.today} />
      <StreakFreezeNote state={state} />
      <ReminderToggle />
    </section>
  );
}

function DailyGoalCard({ state, onChange }: { state: StudyMotivation; onChange: (next: StudyMotivation) => void }) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const goal = state.daily_reading_goal;
  const read = state.reading_parts_today;
  const percent = goal ? Math.min(100, Math.round((read / goal) * 100)) : 0;

  async function save(next: number | null) {
    setSaving(true);
    setError('');
    try {
      onChange(await api.setDailyReadingGoal(next));
      setEditing(false);
    } catch {
      setError(t('Não consegui salvar a meta. Tente de novo.'));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="rounded-2xl border border-slate-200 p-3 sm:p-4">
      <div className="flex items-center justify-between gap-2">
        <p className="flex items-center gap-2 text-sm font-black text-slate-700">
          <BookOpenCheck size={16} className="text-emerald-600" aria-hidden />
          {t('Meta de leitura de hoje')}
        </p>
        {goal && !editing ? (
          <button
            type="button"
            onClick={() => setEditing(true)}
            className="flex min-h-9 items-center gap-1 rounded-xl px-2 text-xs font-bold text-slate-500 hover:bg-slate-100 hover:text-primary"
          >
            <Pencil size={13} aria-hidden /> {t('Mudar')}
          </button>
        ) : null}
      </div>

      {goal && !editing ? (
        <>
          <p className="mt-2 text-2xl font-black text-slate-800">
            {read}
            <span className="text-base font-bold text-slate-400"> / {goal} {t('partes')}</span>
          </p>
          <div
            className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-slate-100"
            role="progressbar"
            aria-valuenow={percent}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label={t('Meta de leitura de hoje')}
          >
            <div
              className={`h-full rounded-full transition-all duration-700 ${state.goal_met_today ? 'bg-emerald-500' : 'bg-gradient-to-r from-sky-400 to-emerald-500'}`}
              style={{ width: `${percent}%` }}
            />
          </div>
          <p className="mt-2 text-xs font-semibold text-slate-500">
            {state.goal_met_today
              ? t('Meta batida! O dia já conta para a sequência.')
              : goal - read === 1
                ? t('Falta 1 parte. Cada “Próximo” na leitura conta.')
                : tf('Faltam {count} partes. Cada “Próximo” na leitura conta.', { count: goal - read })}
          </p>
        </>
      ) : (
        <div className="mt-2">
          <p className="text-xs font-semibold text-slate-500">
            {t('Quantas partes de aula você quer ler por dia? Bater a meta conta para a sequência.')}
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {GOAL_OPTIONS.map((option) => (
              <button
                key={option}
                type="button"
                disabled={saving}
                onClick={() => void save(option)}
                className={`min-h-10 min-w-10 rounded-xl border-2 px-3 text-sm font-black transition disabled:opacity-50 ${
                  option === goal
                    ? 'border-emerald-500 bg-emerald-50 text-emerald-700'
                    : 'border-slate-200 text-slate-600 hover:border-primary hover:text-primary'
                }`}
              >
                {option}
              </button>
            ))}
            {goal ? (
              <button
                type="button"
                disabled={saving}
                onClick={() => void save(null)}
                className="min-h-10 rounded-xl px-3 text-xs font-bold text-slate-500 hover:bg-slate-100 disabled:opacity-50"
              >
                {t('Sem meta')}
              </button>
            ) : null}
            {editing ? (
              <button
                type="button"
                onClick={() => setEditing(false)}
                aria-label={t('Cancelar')}
                className="flex min-h-10 min-w-10 items-center justify-center rounded-xl text-slate-400 hover:bg-slate-100"
              >
                <X size={16} />
              </button>
            ) : null}
          </div>
        </div>
      )}
      {error ? <p role="alert" className="mt-2 text-xs font-bold text-rose-600">{error}</p> : null}
    </div>
  );
}

function formatExamDate(value: string): string {
  const [year, month, day] = value.split('-').map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(undefined, { day: '2-digit', month: 'short', year: 'numeric' });
}

function ExamCard({ state, onChange }: { state: StudyMotivation; onChange: (next: StudyMotivation) => void }) {
  const [editing, setEditing] = useState(false);
  const [subjectId, setSubjectId] = useState<number | ''>('');
  const [examDate, setExamDate] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  function startEditing(id?: number) {
    const subject = state.subjects.find((item) => item.id === id) ?? state.subjects[0];
    setSubjectId(subject?.id ?? '');
    setExamDate(subject?.exam_date ?? '');
    setError('');
    setEditing(true);
  }

  async function save(date: string | null) {
    if (subjectId === '') return;
    setSaving(true);
    setError('');
    try {
      onChange(await api.setSubjectExamDate(subjectId, date));
      setEditing(false);
    } catch {
      setError(t('Não consegui salvar a data. Tente de novo.'));
    } finally {
      setSaving(false);
    }
  }

  const header = (
    <p className="flex items-center gap-2 text-sm font-black text-slate-700">
      <CalendarClock size={16} className="text-violet-600" aria-hidden />
      {t('Contagem para a prova')}
    </p>
  );

  if (editing) {
    return (
      <div className="rounded-2xl border border-slate-200 p-3 sm:p-4">
        {header}
        <form
          className="mt-2 grid gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            if (examDate) void save(examDate);
          }}
        >
          <label className="grid gap-1 text-xs font-bold text-slate-500">
            {t('Matéria')}
            <select
              value={subjectId}
              onChange={(event) => {
                const id = Number(event.target.value);
                setSubjectId(id);
                setExamDate(state.subjects.find((item) => item.id === id)?.exam_date ?? '');
              }}
              className="min-h-11 rounded-xl border-2 border-slate-200 bg-white px-3 text-sm font-bold text-slate-700"
            >
              {state.subjects.map((subject) => (
                <option key={subject.id} value={subject.id}>{subject.name}</option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-xs font-bold text-slate-500">
            {t('Data da prova')}
            <input
              type="date"
              required
              min={state.today}
              value={examDate}
              onChange={(event) => setExamDate(event.target.value)}
              className="min-h-11 rounded-xl border-2 border-slate-200 bg-white px-3 text-sm font-bold text-slate-700"
            />
          </label>
          <div className="flex flex-wrap gap-2">
            <button
              type="submit"
              disabled={saving || !examDate}
              className="flex min-h-11 items-center gap-2 rounded-xl bg-violet-600 px-4 text-sm font-black text-white hover:bg-violet-700 disabled:opacity-50"
            >
              {saving ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />} {t('Salvar')}
            </button>
            {state.subjects.find((item) => item.id === subjectId)?.exam_date ? (
              <button
                type="button"
                disabled={saving}
                onClick={() => void save(null)}
                className="min-h-11 rounded-xl px-3 text-sm font-bold text-rose-600 hover:bg-rose-50 disabled:opacity-50"
              >
                {t('Remover data')}
              </button>
            ) : null}
            <button
              type="button"
              onClick={() => setEditing(false)}
              className="min-h-11 rounded-xl px-3 text-sm font-bold text-slate-500 hover:bg-slate-100"
            >
              {t('Cancelar')}
            </button>
          </div>
          {error ? <p role="alert" className="text-xs font-bold text-rose-600">{error}</p> : null}
        </form>
      </div>
    );
  }

  if (state.exams.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 p-3 sm:p-4">
        {header}
        {state.subjects.length === 0 ? (
          <p className="mt-2 text-xs font-semibold text-slate-500">
            {t('Crie uma matéria em')} <Link href="/study" className="font-black text-primary underline">{t('Estudos')}</Link>{' '}
            {t('para marcar a data da prova dela.')}
          </p>
        ) : (
          <>
            <p className="mt-2 text-xs font-semibold text-slate-500">
              {t('Marque a data da prova e veja quantos dias faltam e quantos tópicos por dia fecham a matéria.')}
            </p>
            <button
              type="button"
              onClick={() => startEditing()}
              className="mt-2 min-h-11 rounded-xl border-2 border-violet-200 bg-violet-50 px-4 text-sm font-black text-violet-700 hover:bg-violet-100"
            >
              {t('Definir data da prova')}
            </button>
          </>
        )}
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-slate-200 p-3 sm:p-4">
      <div className="flex items-center justify-between gap-2">
        {header}
        <button
          type="button"
          onClick={() => startEditing()}
          className="flex min-h-9 items-center gap-1 rounded-xl px-2 text-xs font-bold text-slate-500 hover:bg-slate-100 hover:text-primary"
        >
          <Pencil size={13} aria-hidden /> {t('Datas')}
        </button>
      </div>
      <ul className="mt-2 grid gap-3">
        {state.exams.map((exam) => {
          const percent = exam.topics_total ? Math.round((exam.topics_done / exam.topics_total) * 100) : 0;
          const remaining = exam.topics_total - exam.topics_done;
          return (
            <li key={exam.subject_id}>
              <button
                type="button"
                onClick={() => startEditing(exam.subject_id)}
                className="w-full rounded-xl text-left hover:bg-slate-50"
              >
                <p className="flex flex-wrap items-baseline gap-x-2">
                  <span className="text-2xl font-black text-slate-800">
                    {exam.days_left === 0 ? t('Hoje!') : exam.days_left === 1 ? t('Amanhã') : tf('{count} dias', { count: exam.days_left })}
                  </span>
                  <span className="min-w-0 break-words text-sm font-bold text-slate-600">{exam.subject_name}</span>
                  <span className="text-xs font-semibold text-slate-400">· {formatExamDate(exam.exam_date)}</span>
                </p>
                <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                  <div className="h-full rounded-full bg-violet-500 transition-all duration-700" style={{ width: `${percent}%` }} />
                </div>
                <p className="mt-1 text-xs font-semibold text-slate-500">
                  {tf('{done} de {total} tópicos estudados', { done: exam.topics_done, total: exam.topics_total })}
                  {' · '}
                  {remaining <= 0
                    ? t('tudo estudado, agora é revisar')
                    : exam.topics_per_day === 1
                      ? t('1 tópico por dia fecha a matéria')
                      : tf('{count} tópicos por dia fecham a matéria', { count: exam.topics_per_day })}
                </p>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function parseDay(value: string): Date {
  const [year, month, day] = value.split('-').map(Number);
  return new Date(year, month - 1, day);
}

function dayKey(value: Date): string {
  return `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}-${String(value.getDate()).padStart(2, '0')}`;
}

/** 0 (nothing) to 4 (a heavy day); reading parts weigh less than whole activities. */
function heatLevel(day: StudyHeatmapDay | undefined): number {
  if (!day) return 0;
  const score = day.activities + day.reading_parts / 5;
  if (score <= 0) return 0;
  if (score < 2) return 1;
  if (score < 4) return 2;
  if (score < 7) return 3;
  return 4;
}

const HEAT_CLASSES = [
  'bg-slate-100 dark:bg-slate-800',
  'bg-emerald-100 dark:bg-emerald-900',
  'bg-emerald-300 dark:bg-emerald-700',
  'bg-emerald-500 dark:bg-emerald-500',
  'bg-emerald-700 dark:bg-emerald-300',
];

function StudyHeatmap({ days, today }: { days: StudyHeatmapDay[]; today: string }) {
  const scroller = useRef<HTMLDivElement | null>(null);
  const byDate = useMemo(() => new Map(days.map((day) => [day.date, day])), [days]);
  const { weeks, studiedDays } = useMemo(() => {
    const end = parseDay(today);
    // Columns are weeks starting on Sunday; the last column holds today.
    const start = new Date(end);
    start.setDate(end.getDate() - end.getDay() - (HEATMAP_WEEKS - 1) * 7);
    const columns: Array<Array<{ key: string; future: boolean }>> = [];
    const cursor = new Date(start);
    for (let week = 0; week < HEATMAP_WEEKS; week += 1) {
      const column = [];
      for (let weekday = 0; weekday < 7; weekday += 1) {
        column.push({ key: dayKey(cursor), future: cursor > end });
        cursor.setDate(cursor.getDate() + 1);
      }
      columns.push(column);
    }
    const studied = days.filter((day) => day.activities > 0 || day.reading_parts > 0).length;
    return { weeks: columns, studiedDays: studied };
  }, [days, today]);

  useEffect(() => {
    // On a phone the grid is wider than the screen: start at today, not a year ago.
    const element = scroller.current;
    if (element) element.scrollLeft = element.scrollWidth;
  }, [weeks]);

  return (
    <div className="mt-4">
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-black text-slate-700">{t('Seu ano de estudo')}</p>
        <p className="text-xs font-semibold text-slate-500">
          {studiedDays === 1 ? t('1 dia estudado') : tf('{count} dias estudados', { count: studiedDays })}
        </p>
      </div>
      <div ref={scroller} className="overflow-x-auto pb-1">
        <div className="flex w-max gap-[3px]" role="img" aria-label={tf('{count} dias estudados', { count: studiedDays })}>
          {weeks.map((week) => (
            <div key={week[0].key} className="flex flex-col gap-[3px]">
              {week.map((cell) => {
                if (cell.future) return <span key={cell.key} className="h-[11px] w-[11px]" />;
                const day = byDate.get(cell.key);
                const label = day
                  ? tf('{date}: {activities} atividades, {parts} partes lidas', {
                      date: parseDay(cell.key).toLocaleDateString(),
                      activities: day.activities,
                      parts: day.reading_parts,
                    })
                  : parseDay(cell.key).toLocaleDateString();
                return (
                  <span
                    key={cell.key}
                    title={label}
                    className={`h-[11px] w-[11px] rounded-[3px] ${HEAT_CLASSES[heatLevel(day)]} ${cell.key === today ? 'ring-1 ring-sky-500' : ''}`}
                  />
                );
              })}
            </div>
          ))}
        </div>
      </div>
      <div className="mt-1 flex items-center justify-end gap-1 text-[0.65rem] font-semibold text-slate-400">
        {t('menos')}
        {HEAT_CLASSES.map((className) => (
          <span key={className} className={`h-[9px] w-[9px] rounded-[2px] ${className}`} />
        ))}
        {t('mais')}
      </div>
    </div>
  );
}

function ReminderToggle() {
  const [prefs, setPrefs] = useState<StudyReminderPrefs | null>(null);
  const [permission, setPermission] = useState<NotificationPermission | 'unsupported'>('default');

  useEffect(() => {
    const sync = () => setPrefs(readStudyReminderPrefs());
    sync();
    setPermission('Notification' in window ? Notification.permission : 'unsupported');
    window.addEventListener(STUDY_REMINDER_CHANGED_EVENT, sync);
    return () => window.removeEventListener(STUDY_REMINDER_CHANGED_EVENT, sync);
  }, []);

  if (!prefs || permission === 'unsupported') return null;

  async function toggle(enabled: boolean) {
    if (!prefs) return;
    if (enabled && Notification.permission !== 'granted') {
      const result = await Notification.requestPermission();
      setPermission(result);
      if (result !== 'granted') return;
    }
    writeStudyReminderPrefs({ ...prefs, enabled });
  }

  const active = prefs.enabled && permission === 'granted';

  return (
    <div className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-2xl bg-slate-50 px-3 py-2.5 dark:bg-slate-800/60">
      <BellRing size={16} className={active ? 'text-amber-500' : 'text-slate-400'} aria-hidden />
      <label className="flex min-h-10 flex-1 cursor-pointer items-center gap-2 text-sm font-bold text-slate-700">
        <input
          type="checkbox"
          checked={active}
          onChange={(event) => void toggle(event.target.checked)}
          className="h-4 w-4 accent-amber-500"
        />
        {t('Me lembrar à noite se eu não tiver estudado')}
      </label>
      {active ? (
        <select
          value={prefs.hour}
          onChange={(event) => writeStudyReminderPrefs({ ...prefs, hour: Number(event.target.value), lastHandled: null })}
          aria-label={t('Horário do lembrete')}
          className="min-h-10 rounded-xl border-2 border-slate-200 bg-white px-2 text-sm font-bold text-slate-700"
        >
          {REMINDER_HOURS.map((hour) => (
            <option key={hour} value={hour}>{`${hour}h`}</option>
          ))}
        </select>
      ) : null}
      {permission === 'denied' ? (
        <p className="basis-full text-xs font-semibold text-rose-600">
          {t('As notificações estão bloqueadas neste navegador. Libere nas configurações do site.')}
        </p>
      ) : active ? (
        <p className="basis-full text-xs font-semibold text-slate-500">
          {t('O aviso aparece neste aparelho quando o app estiver aberto a partir desse horário.')}
        </p>
      ) : null}
    </div>
  );
}

function readinessTone(score: number): { bar: string; label: string } {
  if (score >= 85) return { bar: 'bg-emerald-500', label: t('Pronto para a prova') };
  if (score >= 65) return { bar: 'bg-sky-500', label: t('Quase lá') };
  if (score >= 40) return { bar: 'bg-amber-500', label: t('No caminho') };
  return { bar: 'bg-rose-500', label: t('Começando') };
}

function topicHref(readiness: StudyReadiness, topicId: number): string {
  return readiness.study_tab === 'coding'
    ? `/study?tab=coding&subject_id=${readiness.subject_id}&topic_id=${topicId}`
    : `/study?tab=${readiness.study_tab}`;
}

/** How close the subject looks to a pass, and the topics to study next. */
function ReadinessCard({ readiness }: { readiness: StudyReadiness }) {
  const tone = readinessTone(readiness.score);
  const weakDomain = readiness.domains.find((domain) => domain.percent < (readiness.passing_percent ?? 72));
  return (
    <div className="min-w-0 rounded-2xl border border-slate-200 p-3 sm:p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="flex min-w-0 items-center gap-2 break-words text-sm font-black text-slate-700">
          <Gauge size={16} className="shrink-0 text-sky-600" aria-hidden />
          {tf('Prontidão: {name}', { name: readiness.subject_name })}
        </p>
        <p className="text-xs font-bold text-slate-500">{tone.label}</p>
      </div>
      <p className="mt-2 text-2xl font-black text-slate-800">{readiness.score}%</p>
      <div
        className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-100"
        role="progressbar"
        aria-valuenow={readiness.score}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={tf('Prontidão: {name}', { name: readiness.subject_name })}
      >
        <div className={`h-full rounded-full transition-all duration-700 ${tone.bar}`} style={{ width: `${readiness.score}%` }} />
      </div>
      <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs font-semibold text-slate-500">
        <li>{tf('{percent}% da matéria estudada', { percent: readiness.coverage_percent })}</li>
        <li>
          {readiness.practice_accuracy_percent === null
            ? t('nenhuma questão respondida')
            : tf('{percent}% de acerto em {count} respostas', { percent: readiness.practice_accuracy_percent, count: readiness.practice_answers })}
        </li>
        {readiness.last_exam_score !== null ? (
          <li>{tf('último simulado: {score}% (aprova com {passing}%)', { score: readiness.last_exam_score, passing: readiness.passing_percent ?? 72 })}</li>
        ) : null}
      </ul>
      {weakDomain ? (
        <p className="mt-2 text-xs font-bold text-amber-700">
          {tf('Domínio mais fraco nos simulados: {name} ({percent}%)', { name: weakDomain.name, percent: weakDomain.percent })}
        </p>
      ) : null}
      {readiness.next_topics.length > 0 ? (
        <div className="mt-3">
          <p className="text-xs font-black uppercase tracking-[0.14em] text-slate-400">{t('Estude a seguir')}</p>
          <ul className="mt-1 grid gap-1">
            {readiness.next_topics.map((topic) => (
              <li key={topic.topic_id}>
                <Link
                  href={topicHref(readiness, topic.topic_id)}
                  className="flex min-h-10 flex-col items-start justify-between gap-0.5 rounded-xl px-2 py-1.5 text-sm font-bold text-slate-700 hover:bg-slate-50 hover:text-primary sm:flex-row sm:items-center sm:gap-2"
                >
                  {/* Without min-w-0 a flex item never shrinks below its text, and
                      one long topic title widened the whole home on a phone. */}
                  <span className="line-clamp-2 min-w-0 max-w-full break-words sm:flex-1" title={topic.title}>{topic.title}</span>
                  <span className="shrink-0 text-xs font-semibold text-slate-400">
                    {topic.accuracy_percent !== null
                      ? tf('{percent}% de acerto', { percent: topic.accuracy_percent })
                      : t('ainda não estudado')}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      <p className="mt-2 text-[0.7rem] font-semibold text-slate-400">
        {t('Mistura simulados recentes, acerto nas questões e quanto da matéria já foi estudado, sempre contra a nota de aprovação.')}
      </p>
    </div>
  );
}

const WEEK_ROWS: Array<{ key: keyof StudyWeek; label: string }> = [
  { key: 'study_days', label: 'Dias estudados' },
  { key: 'reading_parts', label: 'Partes lidas' },
  { key: 'pomodoros', label: 'Pomodoros' },
  { key: 'activities', label: 'Atividades' },
];

/** This week against the last one, so progress (or a slide) is visible early. */
function WeekSummary({ thisWeek, lastWeek }: { thisWeek: StudyWeek; lastWeek: StudyWeek }) {
  const goalsRate = thisWeek.focus_sessions ? Math.round((thisWeek.focus_goals_met / thisWeek.focus_sessions) * 100) : null;
  const leavesPerSession = thisWeek.focus_sessions ? (thisWeek.focus_leaves / thisWeek.focus_sessions).toFixed(1) : null;
  return (
    <div className="mt-3 rounded-2xl border border-slate-200 p-3 sm:p-4">
      <p className="text-sm font-black text-slate-700">{t('Esta semana x semana passada')}</p>
      <dl className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
        {WEEK_ROWS.map(({ key, label }) => {
          const now = Number(thisWeek[key]);
          const before = Number(lastWeek[key]);
          const Icon = now >= before ? TrendingUp : TrendingDown;
          return (
            <div key={key} className="rounded-xl bg-slate-50 px-3 py-2 dark:bg-slate-800/60">
              <dt className="text-[0.7rem] font-bold text-slate-500">{t(label)}</dt>
              <dd className="flex items-baseline gap-1.5">
                <span className="text-xl font-black text-slate-800">{now}</span>
                <span className={`flex items-center gap-0.5 text-xs font-bold ${now >= before ? 'text-emerald-600' : 'text-rose-600'}`}>
                  <Icon size={12} aria-hidden />
                  {tf('antes {count}', { count: before })}
                </span>
              </dd>
            </div>
          );
        })}
      </dl>
      {goalsRate !== null ? (
        <p className="mt-2 text-xs font-semibold text-slate-500">
          {tf('Foco: {met} de {total} objetivos cumpridos ({rate}%), {leaves} saídas da tela por pomodoro.', {
            met: thisWeek.focus_goals_met,
            total: thisWeek.focus_sessions,
            rate: goalsRate,
            leaves: leavesPerSession ?? '0',
          })}
        </p>
      ) : null}
    </div>
  );
}

function formatShortDay(value: string): string {
  const [year, month, day] = value.split('-').map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(undefined, { weekday: 'short', day: '2-digit', month: '2-digit' });
}

/** The weekly day off: whether it is still available and which days it saved. */
function StreakFreezeNote({ state }: { state: StudyMotivation }) {
  const saved = state.streak_frozen_days;
  return (
    <p className="mt-3 flex items-start gap-2 text-xs font-semibold text-slate-500">
      <Snowflake size={14} className="mt-0.5 shrink-0 text-sky-500" aria-hidden />
      <span>
        {state.freeze_available_this_week
          ? t('Folga da semana disponível: faltar um dia não quebra a sequência.')
          : t('Folga desta semana já usada: faltar mais um dia quebra a sequência.')}
        {saved.length > 0
          ? ` ${tf('A folga salvou a sequência em: {days}.', { days: saved.slice(0, 3).map(formatShortDay).join(', ') })}`
          : ''}
      </span>
    </p>
  );
}
