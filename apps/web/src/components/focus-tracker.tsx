'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Check, Copy, Lightbulb, Target, X } from 'lucide-react';

import { api } from '@/lib/api';
import {
  FOCUS_SESSION_CHANGED_EVENT,
  addThought,
  awayMinutes,
  markLeft,
  markReturned,
  readFocusSession,
  writeFocusSession,
  type FocusOutcome,
  type FocusSessionState,
} from '@/lib/focus-session';
import { t, tf } from '@/lib/i18n';
import { POMODORO_STORAGE_KEY, parseStoredPomodoroState, resolvePomodoroState } from '@/lib/pomodoro';

// A glance at the clock or a notification is not leaving to do something else.
const MIN_AWAY_MS = 2000;
const SYNC_DELAY_MS = 1500;

type Phase = 'none' | 'tracking' | 'paused' | 'review';

function pomodoroPhase(focus: FocusSessionState): { phase: Phase; finished: boolean } {
  if (focus.status === 'review') return { phase: 'review', finished: focus.finished === true };
  const pomodoro = resolvePomodoroState(
    parseStoredPomodoroState(window.localStorage.getItem(POMODORO_STORAGE_KEY)),
    Date.now(),
  );
  if (pomodoro.countedSessionIds.includes(focus.pomodoroSessionId)) return { phase: 'review', finished: true };
  if (pomodoro.sessionId === focus.pomodoroSessionId) {
    return { phase: pomodoro.running && pomodoro.mode === 'focus' ? 'tracking' : 'paused', finished: false };
  }
  // Reset or switched to a break before the end: the pomodoro was dropped.
  return { phase: 'review', finished: false };
}

/**
 * Focus mode, on every page: counts the times the learner leaves the app while
 * a focus pomodoro runs, keeps a box for stray thoughts, and when the pomodoro
 * ends asks whether the goal set before it was met.
 */
/** Where the reading modal (TopicView) offers the bulb a place in its footer. */
const BULB_SLOT_ID = 'focus-bulb-slot';

export function FocusTracker() {
  const [focus, setFocus] = useState<FocusSessionState | null>(null);
  const [phase, setPhase] = useState<Phase>('none');
  const [boxOpen, setBoxOpen] = useState(false);
  const [draft, setDraft] = useState('');
  const [mounted, setMounted] = useState(false);
  // The reading modal's footer slot, when a lesson is open: the bulb docks
  // there instead of floating over the text.
  const [slot, setSlot] = useState<HTMLElement | null>(null);
  const syncTimer = useRef<number | null>(null);
  const creating = useRef(false);

  const update = useCallback((next: FocusSessionState | null) => {
    writeFocusSession(next);
    setFocus(next);
  }, []);

  // Read the stored session and decide what phase the pomodoro is in.
  useEffect(() => {
    setMounted(true);
    const refresh = () => {
      const current = readFocusSession();
      if (!current) {
        setFocus(null);
        setPhase('none');
        return;
      }
      const next = pomodoroPhase(current);
      let state = current;
      if (next.phase !== 'tracking' && state.leftAt !== null) state = markReturned(state);
      if (next.phase === 'review' && state.status !== 'review') {
        state = { ...state, status: 'review', finished: next.finished };
      }
      if (state !== current) writeFocusSession(state);
      // Reread every second: keep the same object unless something changed, or
      // the server sync below would be postponed forever.
      setFocus((previous) => (previous && JSON.stringify(previous) === JSON.stringify(state) ? previous : state));
      setPhase(next.phase);
    };
    refresh();
    const timer = window.setInterval(refresh, 1000);
    window.addEventListener(FOCUS_SESSION_CHANGED_EVENT, refresh);
    window.addEventListener('storage', refresh);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener(FOCUS_SESSION_CHANGED_EVENT, refresh);
      window.removeEventListener('storage', refresh);
    };
  }, []);

  // Follow the reading modal opening and closing.
  useEffect(() => {
    const find = () => setSlot(document.getElementById(BULB_SLOT_ID));
    find();
    const observer = new MutationObserver(find);
    observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, []);

  // Count the absences while the focus clock is running.
  useEffect(() => {
    if (phase !== 'tracking') return;
    const left = () => {
      const current = readFocusSession();
      if (current) writeFocusSession(markLeft(current));
    };
    const back = () => {
      const current = readFocusSession();
      if (!current || current.leftAt === null) return;
      const away = Date.now() - current.leftAt;
      writeFocusSession(away < MIN_AWAY_MS ? { ...current, leftAt: null } : markReturned(current));
    };
    const onVisibility = () => (document.visibilityState === 'hidden' ? left() : back());
    // Coming back after a reload while away still counts as one leave.
    if (document.visibilityState === 'visible' && document.hasFocus()) back();
    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('blur', left);
    window.addEventListener('focus', back);
    return () => {
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('blur', left);
      window.removeEventListener('focus', back);
    };
  }, [phase]);

  // Create the server copy once, then keep its counters and thoughts in step.
  useEffect(() => {
    if (!focus) return;
    if (focus.serverId === null) {
      if (creating.current) return;
      creating.current = true;
      api
        .createFocusSession(focus.goal, 25 * 60)
        .then((created) => {
          const current = readFocusSession();
          if (current && current.pomodoroSessionId === focus.pomodoroSessionId) {
            writeFocusSession({ ...current, serverId: created.id });
          }
        })
        .catch(() => undefined)
        .finally(() => {
          creating.current = false;
        });
      return;
    }
    if (syncTimer.current !== null) window.clearTimeout(syncTimer.current);
    const id = focus.serverId;
    const payload = { leave_count: focus.leaves, away_seconds: Math.round(focus.awayMs / 1000), thoughts: focus.thoughts };
    syncTimer.current = window.setTimeout(() => {
      void api.updateFocusSession(id, payload).catch(() => undefined);
    }, SYNC_DELAY_MS);
    return () => {
      if (syncTimer.current !== null) window.clearTimeout(syncTimer.current);
    };
  }, [focus]);

  // A dropped pomodoro with nothing parked has nothing to review: close it quietly.
  useEffect(() => {
    if (phase === 'review' && focus && focus.finished !== true && focus.thoughts.length === 0) {
      void finish(null);
    }
    // finish reads the stored session itself; phase and focus decide when.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, focus]);

  function saveThought() {
    const current = readFocusSession();
    if (!current || !draft.trim()) return;
    update(addThought(current, draft));
    setDraft('');
  }

  const finished = focus?.finished === true;

  async function finish(outcome: FocusOutcome | null) {
    const current = readFocusSession();
    const ranToTheEnd = current?.finished === true;
    if (current?.serverId) {
      try {
        await api.updateFocusSession(current.serverId, {
          leave_count: current.leaves,
          away_seconds: Math.round(current.awayMs / 1000),
          thoughts: current.thoughts,
          // A dropped pomodoro is not study time: only a finished one is ended.
          ...(ranToTheEnd ? { ended: true, ...(outcome ? { outcome } : {}) } : {}),
        });
      } catch {
        /* the local review closes anyway; the summary misses one pomodoro */
      }
    }
    setBoxOpen(false);
    update(null);
    setPhase('none');
  }

  const nothingToReview = phase === 'review' && !finished && (focus?.thoughts.length ?? 0) === 0;
  if (!mounted || !focus || phase === 'none' || nothingToReview) return null;

  if (phase === 'review') {
    return createPortal(
      <div className="fixed inset-0 z-[80] flex items-end justify-center bg-slate-950/60 p-3 sm:items-center" role="dialog" aria-modal="true" aria-labelledby="focus-review-title">
        <div className="dialog-sheet w-full max-w-md rounded-3xl p-5 shadow-2xl">
          <h2 id="focus-review-title" className="text-lg font-black text-slate-900">
            {finished ? t('Pomodoro concluído') : t('Pomodoro interrompido')}
          </h2>
          {focus.goal ? (
            <p className="mt-2 flex items-start gap-2 text-sm font-bold text-slate-700">
              <Target size={16} className="mt-0.5 shrink-0 text-sky-600" aria-hidden />
              {focus.goal}
            </p>
          ) : null}
          <p className="mt-2 text-sm font-semibold text-slate-500">
            {focus.leaves === 0
              ? t('Você não saiu da tela nenhuma vez. Foco total!')
              : focus.leaves === 1
                ? tf('Você saiu da tela 1 vez ({minutes} min fora).', { minutes: awayMinutes(focus) })
                : tf('Você saiu da tela {count} vezes ({minutes} min fora).', { count: focus.leaves, minutes: awayMinutes(focus) })}
          </p>

          {focus.thoughts.length > 0 ? (
            <div className="mt-4 rounded-2xl bg-amber-50 p-3">
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs font-black uppercase tracking-[0.14em] text-amber-700">{t('Pensamentos para depois')}</p>
                <button
                  type="button"
                  onClick={() => void navigator.clipboard?.writeText(focus.thoughts.map((item) => `- ${item}`).join('\n')).catch(() => undefined)}
                  className="flex min-h-11 items-center gap-1 rounded-xl px-2 text-xs font-bold text-amber-700 hover:bg-amber-100"
                >
                  <Copy size={13} aria-hidden /> {t('Copiar')}
                </button>
              </div>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm font-semibold text-slate-700">
                {focus.thoughts.map((thought, index) => <li key={`${index}-${thought}`}>{thought}</li>)}
              </ul>
            </div>
          ) : null}

          {finished && focus.goal ? (
            <>
              <p className="mt-4 text-sm font-black text-slate-800">{t('Você cumpriu o objetivo?')}</p>
              <div className="mt-2 grid grid-cols-3 gap-2">
                {([
                  ['done', t('Sim')],
                  ['partial', t('Em parte')],
                  ['not', t('Não')],
                ] as const).map(([value, label]) => (
                  <button
                    key={value}
                    type="button"
                    onClick={() => void finish(value)}
                    className={`min-h-11 rounded-xl text-sm font-black transition ${
                      value === 'done'
                        ? 'bg-emerald-600 text-white hover:bg-emerald-700'
                        : 'border-2 border-slate-200 text-slate-600 hover:border-primary hover:text-primary'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <button
              type="button"
              onClick={() => void finish(null)}
              className="mt-4 min-h-11 w-full rounded-xl bg-sky-600 text-sm font-black text-white hover:bg-sky-700"
            >
              {t('Fechar')}
            </button>
          )}
        </div>
      </div>,
      document.body,
    );
  }

  // Docked between "Anterior" and "Próximo" in a lesson and in the focus line
  // of the home; elsewhere a corner above the bottom navigation. The box opens
  // upwards from the bulb, except at the top of the home, where only below fits.
  const docked = slot !== null && slot.isConnected;
  const opensDown = docked && slot?.dataset.opens === 'down';
  return createPortal(
    <div className={docked ? 'relative' : 'fixed bottom-[calc(5.5rem_+_env(safe-area-inset-bottom))] right-3 z-[70] md:bottom-24 md:right-6'}>
      {boxOpen ? (
        <div
          className={`dialog-sheet absolute ${opensDown ? 'top-full mt-2' : 'bottom-full mb-2'} z-[70] w-[min(22rem,calc(100vw-2rem))] rounded-2xl p-3 shadow-2xl ${docked && !opensDown ? 'left-1/2 -translate-x-1/2' : 'right-0'}`}
          role="dialog"
          aria-label={t('Caixa de pensamentos')}
        >
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              {focus.goal ? (
                <p className="truncate text-xs font-black text-slate-700" title={focus.goal}>{tf('Objetivo: {goal}', { goal: focus.goal })}</p>
              ) : null}
              <p className="text-[0.7rem] font-semibold text-slate-500">
                {phase === 'paused' ? t('Pomodoro pausado') : tf('Saídas da tela: {count}', { count: focus.leaves })}
              </p>
            </div>
            <button type="button" onClick={() => setBoxOpen(false)} aria-label={t('Fechar')} className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-slate-400 hover:bg-slate-100">
              <X size={16} />
            </button>
          </div>
          <form
            className="mt-2 flex gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              saveThought();
            }}
          >
            <input
              autoFocus
              value={draft}
              maxLength={300}
              onChange={(event) => setDraft(event.target.value)}
              placeholder={t('Anote e volte ao estudo')}
              aria-label={t('Pensamento para depois')}
              className="min-h-11 min-w-0 flex-1 rounded-xl border-2 border-slate-200 bg-white px-3 text-sm font-semibold text-slate-700"
            />
            <button type="submit" disabled={!draft.trim()} aria-label={t('Guardar pensamento')} className="flex min-h-11 min-w-11 items-center justify-center rounded-xl bg-amber-700 text-white hover:bg-amber-800 disabled:opacity-50">
              <Check size={16} />
            </button>
          </form>
          {focus.thoughts.length > 0 ? (
            <ul className="mt-2 max-h-32 list-disc space-y-0.5 overflow-y-auto pl-5 text-xs font-semibold text-slate-600">
              {focus.thoughts.map((thought, index) => <li key={`${index}-${thought}`}>{thought}</li>)}
            </ul>
          ) : (
            <p className="mt-2 text-[0.7rem] font-semibold text-slate-400">{t('Eles aparecem de novo quando o pomodoro acabar.')}</p>
          )}
        </div>
      ) : null}
      <button
        type="button"
        onClick={() => setBoxOpen((open) => !open)}
        aria-expanded={boxOpen}
        title={t('Anotar um pensamento para depois')}
        aria-label={t('Anotar um pensamento para depois')}
        className="relative flex h-11 w-11 items-center justify-center rounded-full border border-amber-200 bg-amber-50 text-amber-600 shadow-lg hover:bg-amber-100"
      >
        <Lightbulb size={18} />
        {focus.thoughts.length > 0 ? (
          <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-amber-700 px-1 text-[0.65rem] font-black text-white">
            {focus.thoughts.length}
          </span>
        ) : null}
      </button>
    </div>,
    docked && slot ? slot : document.body,
  );
}
