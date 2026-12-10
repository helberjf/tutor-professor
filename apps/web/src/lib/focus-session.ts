/**
 * The focus session riding on the current pomodoro, kept on this device.
 *
 * The pomodoro itself lives in localStorage (see pomodoro.ts); this is the
 * goal set before it started, the times the learner left the screen while it
 * ran and the thoughts parked for later. The server keeps a copy so the week
 * summary can count them; this copy is what survives a reload mid-pomodoro.
 */

export const FOCUS_SESSION_STORAGE_KEY = 'tutor.focus-session.v1';
export const FOCUS_SESSION_CHANGED_EVENT = 'tutor:focus-session-changed';
export const MAX_THOUGHTS = 50;

export type FocusOutcome = 'done' | 'partial' | 'not';

export interface FocusSessionState {
  /** Server id, or null while the create request has not answered. */
  serverId: number | null;
  /** The pomodoro sessionId this focus session belongs to. */
  pomodoroSessionId: string;
  goal: string;
  leaves: number;
  awayMs: number;
  /** When the learner left the screen, while they are still away. */
  leftAt: number | null;
  thoughts: string[];
  /** 'review' once the pomodoro finished and the outcome is still unanswered. */
  status: 'active' | 'review';
  /** In review: true when the pomodoro ran to the end, false when it was dropped. */
  finished?: boolean;
}

function isFocusSessionState(value: unknown): value is FocusSessionState {
  if (!value || typeof value !== 'object') return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.pomodoroSessionId === 'string'
    && typeof item.goal === 'string'
    && typeof item.leaves === 'number'
    && typeof item.awayMs === 'number'
    && Array.isArray(item.thoughts)
    && (item.status === 'active' || item.status === 'review')
  );
}

export function readFocusSession(): FocusSessionState | null {
  try {
    const raw = window.localStorage.getItem(FOCUS_SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!isFocusSessionState(parsed)) return null;
    return {
      ...parsed,
      serverId: typeof parsed.serverId === 'number' ? parsed.serverId : null,
      leftAt: typeof parsed.leftAt === 'number' ? parsed.leftAt : null,
      thoughts: parsed.thoughts.map(String).slice(0, MAX_THOUGHTS),
      finished: parsed.finished === true,
    };
  } catch {
    return null;
  }
}

export function writeFocusSession(state: FocusSessionState | null): void {
  try {
    if (state) window.localStorage.setItem(FOCUS_SESSION_STORAGE_KEY, JSON.stringify(state));
    else window.localStorage.removeItem(FOCUS_SESSION_STORAGE_KEY);
  } catch {
    /* blocked storage: focus mode simply does not persist across reloads */
  }
  window.dispatchEvent(new Event(FOCUS_SESSION_CHANGED_EVENT));
}

export function startFocusSession(pomodoroSessionId: string, goal: string): FocusSessionState {
  const state: FocusSessionState = {
    serverId: null,
    pomodoroSessionId,
    goal: goal.trim().slice(0, 200),
    leaves: 0,
    awayMs: 0,
    leftAt: null,
    thoughts: [],
    status: 'active',
  };
  writeFocusSession(state);
  return state;
}

/** The learner switched away from the app: start the clock on the absence. */
export function markLeft(state: FocusSessionState, now = Date.now()): FocusSessionState {
  return state.leftAt === null ? { ...state, leftAt: now } : state;
}

/** The learner is back: one more leave, and the time away added up. */
export function markReturned(state: FocusSessionState, now = Date.now()): FocusSessionState {
  if (state.leftAt === null) return state;
  return { ...state, leaves: state.leaves + 1, awayMs: state.awayMs + Math.max(0, now - state.leftAt), leftAt: null };
}

export function addThought(state: FocusSessionState, thought: string): FocusSessionState {
  const text = thought.trim().slice(0, 300);
  if (!text || state.thoughts.length >= MAX_THOUGHTS) return state;
  return { ...state, thoughts: [...state.thoughts, text] };
}

export function awayMinutes(state: Pick<FocusSessionState, 'awayMs'>): number {
  return Math.round(state.awayMs / 60000);
}
