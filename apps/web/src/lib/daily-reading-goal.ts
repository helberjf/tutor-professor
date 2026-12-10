import type { StudyMotivation } from './api';

/** Page turns advance parts goals only. Topics require a saved completion. */
export function readingGoalProgress(
  state: Pick<StudyMotivation, 'daily_reading_goal_unit' | 'reading_parts_today' | 'topics_completed_today'>,
  newParts = 0,
): number {
  return state.daily_reading_goal_unit === 'topics'
    ? state.topics_completed_today ?? 0
    : state.reading_parts_today + Math.max(0, newParts);
}

export const DAILY_READING_GOAL_UPDATE_REQUIRED = 'O servidor precisa ser atualizado para usar metas por tópicos. A meta não foi alterada.';

export class DailyReadingGoalUnavailableError extends Error {
  constructor(message = DAILY_READING_GOAL_UPDATE_REQUIRED) {
    super(message);
    this.name = 'DailyReadingGoalUnavailableError';
  }
}

/** Old APIs ignore the unit on writes. Detect them before sending a change. */
export function requireDailyReadingGoalSupport<T extends {
  daily_reading_goal_unit?: unknown;
  topics_completed_today?: unknown;
}>(state: T): T {
  if ((state.daily_reading_goal_unit !== 'parts' && state.daily_reading_goal_unit !== 'topics')
      || typeof state.topics_completed_today !== 'number'
      || !Number.isInteger(state.topics_completed_today) || state.topics_completed_today < 0) {
    throw new DailyReadingGoalUnavailableError();
  }
  return state;
}
