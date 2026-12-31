import { tf } from '@/lib/i18n';

/**
 * Where the reader is in a lesson, with the parts to read and the questions
 * counted apart. The parts always come first, so a step past the last part
 * means all of them were read and the rest are questions.
 */
export function ReadingStepCount({ position, sections, questions }: { position: number; sections: number; questions: number }) {
  const onQuestions = position > sections;
  const parts = [
    { key: 'sections', total: sections, current: !onQuestions, label: tf('Leitura {done}/{total}', { done: Math.min(position, sections), total: sections }) },
    { key: 'questions', total: questions, current: onQuestions, label: tf('Questões {done}/{total}', { done: Math.max(position - sections, 0), total: questions }) },
  ].filter((part) => part.total > 0);

  return (
    <span data-testid="reading-step-count">
      {parts.map((part, index) => (
        <span key={part.key}>
          {index > 0 && ' · '}
          <span aria-current={part.current ? 'step' : undefined} className={`whitespace-nowrap ${part.current ? 'text-slate-900' : ''}`}>
            {part.label}
          </span>
        </span>
      ))}
    </span>
  );
}
