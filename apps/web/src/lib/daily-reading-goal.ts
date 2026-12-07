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
