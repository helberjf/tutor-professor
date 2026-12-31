import type { ExamPaper } from '@/lib/api';

/** Only called by an explicit user action. Every advance persists one bounded batch. */
export async function generatePaperBatches(
  initial: ExamPaper,
  advance: (paperId: number) => Promise<ExamPaper>,
  stopped: () => boolean,
  onSaved: (paper: ExamPaper) => void,
): Promise<ExamPaper> {
  let current = initial;
  while (current.status !== 'ready' && !stopped()) {
    const next = await advance(current.id);
    onSaved(next);
    if (stopped() || next.status === 'incomplete') return next;
    if (next.status !== 'ready' && next.generated_count <= current.generated_count) {
      throw new Error('Generation made no progress.');
    }
    current = next;
  }
  return current;
}
