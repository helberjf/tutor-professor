import type { StudyMotivation } from './api';

/** The goal counts finished topics. Turning a page is not finishing one. */
export function dailyGoalProgress(state: Pick<StudyMotivation, 'topics_completed_today'>): number {
  return state.topics_completed_today ?? 0;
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
