'use client';

import { useEffect, useState } from 'react';
import {
  finishPomodoro, parseStoredPomodoroState, pausePomodoro, POMODORO_STORAGE_KEY,
  resetPomodoro, resolvePomodoroState, startPomodoro, type PomodoroState,
} from '@/lib/pomodoro';

export function readFocusTimer() {
  const saved = parseStoredPomodoroState(window.localStorage.getItem(POMODORO_STORAGE_KEY));
  const current = resolvePomodoroState(saved);
  if (saved.running && !current.running) saveFocusTimer(current);
  return current;
}

function saveFocusTimer(state: PomodoroState) {
  window.localStorage.setItem(POMODORO_STORAGE_KEY, JSON.stringify(state));
}

export function useFocusTimer() {
  const [state, setState] = useState<PomodoroState | null>(null);
  const [storageError, setStorageError] = useState(false);

  useEffect(() => {
    function refresh() {
      try {
        const current = readFocusTimer();
        setState(previous => previous && JSON.stringify(previous) === JSON.stringify(current) ? previous : current);
      } catch {
        setStorageError(true);
      }
    }
    refresh();
    const timer = window.setInterval(refresh, 1000);
    window.addEventListener('storage', refresh);
    document.addEventListener('visibilitychange', refresh);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('storage', refresh);
      document.removeEventListener('visibilitychange', refresh);
    };
  }, []);

  function change(action: 'toggle' | 'finish' | 'switch') {
    try {
      const current = readFocusTimer();
      const next = action === 'finish'
        ? finishPomodoro(current)
        : action === 'switch'
        ? resetPomodoro(finishPomodoro(current), current.mode === 'focus' ? 'break' : 'focus')
        : current.running ? pausePomodoro(current) : startPomodoro(current);
      saveFocusTimer(next);
      setState(next);
      setStorageError(false);
      return true;
    } catch {
      setStorageError(true);
      return false;
    }
  }

  return { state, change, storageError };
}
