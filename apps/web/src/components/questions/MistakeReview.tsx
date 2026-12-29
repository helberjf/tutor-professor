'use client';

import { useState } from 'react';
import { Loader2, RotateCcw } from 'lucide-react';

import { t } from '@/lib/i18n';
import { buildMistakeQueue, type PracticeCandidate } from '@/lib/question-queue';
import { PracticeQuestionsModal, type PracticeQuestion } from './PracticeQuestionsModal';

type Candidate = PracticeQuestion & PracticeCandidate;

export function MistakeReview({
  subjectName, topicTitle, source, onAnswer, disabled,
}: {
  subjectName: string;
  topicTitle: string;
  source: Candidate[] | (() => Promise<Candidate[]>);
  onAnswer: (id: number, option: string) => Promise<unknown>;
  disabled?: boolean;
}) {
  // Freeze the round. A correct answer updates the parent bank immediately,
  // but the learner still needs to see that question's explanation.
  const [round, setRound] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const local = Array.isArray(source) ? buildMistakeQueue(source) : null;

  async function start() {
    if (typeof source !== 'function') {
      setRound(buildMistakeQueue(source));
      return;
    }
    setMessage('');
    setLoading(true);
    try {
      const mistakes = buildMistakeQueue(await source());
      if (!mistakes.length) setMessage(t('Nenhum erro pendente nesta matéria.'));
      setRound(mistakes);
    } catch {
      setMessage(t('Não foi possível carregar os erros. Tente novamente.'));
    } finally {
      setLoading(false);
    }
  }

  if (local?.length === 0 && !round.length) return null;
  return (
    <div className="mt-3">
      <button
        type="button"
        onClick={start}
        disabled={disabled || loading}
        className="flex min-h-11 w-full items-center justify-center gap-2 rounded-2xl border-2 border-rose-200 bg-rose-50 px-4 py-2 text-sm font-black text-rose-800 hover:bg-rose-100 disabled:opacity-50 sm:w-auto dark:border-rose-400/30 dark:bg-rose-400/10 dark:text-rose-200"
      >
        {loading ? <Loader2 size={16} className="animate-spin" /> : <RotateCcw size={16} />}
        {local ? t('Revisar erros') : t('Revisar erros da matéria')}
        {local && <span>({local.length})</span>}
      </button>
      {message && <p role="status" className="mt-2 text-sm font-bold text-slate-600">{message}</p>}
      {round.length > 0 && (
        <PracticeQuestionsModal
          subjectName={subjectName}
          topicTitle={topicTitle}
          questions={round}
          reviewMistakes
          onAnswer={onAnswer}
          onClose={() => setRound([])}
        />
      )}
    </div>
  );
}
