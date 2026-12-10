import assert from 'node:assert/strict';
import {
  createInitialPomodoroState,
  formatTimer,
  finishPomodoro,
  getLocalDateKey,
  getTodaysFocusSeconds,
  getTodaysPomodoroCount,
  parseStoredPomodoroState,
  pausePomodoro,
  resolvePomodoroState,
  startPomodoro,
} from '../apps/web/src/lib/pomodoro.ts';

const start = new Date('2026-06-08T10:00:00').getTime();
const afterTenMinutes = start + 10 * 60 * 1000;
const afterTwentySixMinutes = start + 26 * 60 * 1000;

const initial = createInitialPomodoroState();
assert.equal(initial.mode, 'focus');
assert.equal(initial.running, false);
assert.equal(initial.seconds, 25 * 60);
assert.equal(formatTimer(65), '01:05');

const running = startPomodoro(initial, start);
assert.equal(running.running, true);
assert.equal(running.endsAt, start + 25 * 60 * 1000);

const stillRunning = resolvePomodoroState(running, afterTenMinutes);
assert.equal(stillRunning.running, true);
assert.equal(stillRunning.seconds, 15 * 60);
assert.equal(getTodaysPomodoroCount(stillRunning, afterTenMinutes), 0);

const completedWhileAway = resolvePomodoroState(running, afterTwentySixMinutes);
assert.equal(completedWhileAway.running, false);
assert.equal(completedWhileAway.mode, 'break');
assert.equal(completedWhileAway.seconds, 5 * 60);
assert.equal(completedWhileAway.completedByDate[getLocalDateKey(running.endsAt!)], 1);
assert.equal(getTodaysPomodoroCount(completedWhileAway, afterTwentySixMinutes), 1);

const resolvedAgain = resolvePomodoroState(completedWhileAway, afterTwentySixMinutes + 1000);
assert.equal(resolvedAgain.completedByDate[getLocalDateKey(running.endsAt!)], 1);
assert.equal(getTodaysFocusSeconds(resolvedAgain, afterTwentySixMinutes), 25 * 60);

const paused = pausePomodoro(running, start + 480_400);
const restored = parseStoredPomodoroState(JSON.stringify(paused));
const resumedAt = start + 600_000;
const resumed = startPomodoro(restored, resumedAt);
const early = finishPomodoro(pausePomodoro(resumed, resumedAt + 30_600), resumedAt + 45_000);
assert.equal(early.seconds, 25 * 60);
assert.equal(early.sessionId, null);
assert.equal(getTodaysPomodoroCount(early, resumedAt), 0);
assert.equal(getTodaysFocusSeconds(early, resumedAt), 511);
assert.deepEqual(finishPomodoro(early, resumedAt), early);
assert.equal(getTodaysFocusSeconds(parseStoredPomodoroState('{"mode":"focus"}'), resumedAt), 0);

console.log('Pomodoro state checks passed.');
