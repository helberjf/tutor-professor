'use client';

import { useId, useState } from 'react';
import { api } from '@/lib/api';
import { t, tf } from '@/lib/i18n';

export function ExamGenerationForm({ examId, mistakesCount, attemptId, onGenerated }: {
  examId: number; mistakesCount: number; attemptId?: number; onGenerated?: () => void;
}) {
  const id = useId();
  const [mode, setMode] = useState<'new' | 'mistakes'>(attemptId != null && mistakesCount > 0 ? 'mistakes' : 'new');
  const [count, setCount] = useState(5);
  const [context, setContext] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  async function generate(event: React.FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true); setError(''); setSuccess('');
    try {
      const result = await api.generateExamQuestions(examId, { mode, count, context, ...(mode === 'mistakes' && attemptId ? { attempt_id: attemptId } : {}) });
      setSuccess(tf('{count} questões criadas. Acervo normal: {pool}.', { count: result.created, pool: result.pool_size }));
      onGenerated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('Não foi possível gerar as questões.'));
    } finally { setBusy(false); }
  }

  return (
    <details className="mt-4 rounded-2xl border border-slate-200 p-4">
      <summary className="cursor-pointer font-black text-indigo-700">{t(attemptId != null && mistakesCount > 0 ? 'Gerar questões com base nestes erros' : 'Gerar questões com IA')}</summary>
      <form onSubmit={(event) => void generate(event)} className="mt-4 space-y-3">
        <p className="text-sm text-slate-600">{t('Esta ação usa IA e consome tokens. As questões aprovadas entram no acervo normal.')}</p>
        <label htmlFor={`${id}-mode`} className="block text-sm font-bold">{t('Tipo de prática')}</label>
        <select id={`${id}-mode`} value={mode} disabled={busy} onChange={(event) => setMode(event.target.value as 'new' | 'mistakes')} className="min-h-11 w-full rounded-xl border p-2">
          <option value="new">{t('Questões novas')}</option>
          <option value="mistakes" disabled={mistakesCount === 0}>{t('Focar nos meus erros')}</option>
        </select>
        {mistakesCount === 0 && <p className="text-xs text-slate-500">{t('Conclua uma prova com erros para usar a prática focada.')}</p>}
        <label htmlFor={`${id}-count`} className="block text-sm font-bold">{t('Quantidade de questões (1 a 20)')}</label>
        <input id={`${id}-count`} type="number" required min={1} max={20} value={count} disabled={busy} onChange={(event) => setCount(Number(event.target.value))} className="min-h-11 w-full rounded-xl border p-2" />
        <label htmlFor={`${id}-context`} className="block text-sm font-bold">{t('Contexto adicional (opcional)')}</label>
        <textarea id={`${id}-context`} maxLength={2000} value={context} disabled={busy} onChange={(event) => setContext(event.target.value)} className="w-full rounded-xl border p-2" />
        {error && <p role="alert" className="text-sm font-bold text-rose-700">{error}</p>}
        {success && <p role="status" className="text-sm font-bold text-emerald-700">{success}</p>}
        <button type="submit" disabled={busy || (mode === 'mistakes' && mistakesCount === 0)} className="min-h-11 rounded-xl bg-indigo-600 px-4 font-black text-white disabled:opacity-50">{busy ? t('Gerando questões...') : t('Gerar questões com IA')}</button>
      </form>
    </details>
  );
}
