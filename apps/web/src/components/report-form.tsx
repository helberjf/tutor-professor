'use client';

import { useState } from 'react';
import { Loader2 } from 'lucide-react';

import { api, type ContentReportReason } from '@/lib/api';
import { t, tf } from '@/lib/i18n';

export const REPORT_REASONS: { value: ContentReportReason; label: string }[] = [
  { value: 'wrong', label: 'Conteúdo errado' },
  { value: 'offensive', label: 'Ofensivo ou impróprio' },
  { value: 'personal_data', label: 'Mostra dados pessoais' },
  { value: 'copyright', label: 'Copiado sem autorização' },
  { value: 'other', label: 'Outro motivo' },
];

/** Tells the administrator that something other people can see should not be there. */
export function ReportForm({ kind, targetId, name, onClose }: {
  kind: 'discipline' | 'course';
  targetId: number;
  name: string;
  onClose: () => void;
}) {
  const [reason, setReason] = useState<ContentReportReason>('wrong');
  const [details, setDetails] = useState('');
  const [state, setState] = useState<'idle' | 'sending' | 'sent'>('idle');
  const [error, setError] = useState('');

  async function send() {
    setState('sending');
    setError('');
    try {
      await api.reportContent({ kind, target_id: targetId, reason, details: details.trim() || undefined });
      setState('sent');
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("Não foi possível enviar a denúncia."));
      setState('idle');
    }
  }

  if (state === 'sent') {
    return (
      <p role="status" className="mt-2 rounded-xl bg-emerald-50 px-3 py-2 text-sm font-bold text-emerald-800">
        {t("Denúncia enviada. Obrigado por avisar.")}
      </p>
    );
  }

  return (
    <div role="group" aria-label={tf("Denunciar {name}", { name })} className="mt-2 space-y-2 rounded-xl border-2 border-slate-200 bg-white p-3">
      <select
        aria-label={t("Motivo da denúncia")}
        value={reason}
        onChange={(event) => setReason(event.target.value as ContentReportReason)}
        className="min-h-11 w-full rounded-xl border-2 border-slate-200 bg-white px-3 text-sm font-semibold text-slate-700"
      >
        {REPORT_REASONS.map((item) => <option key={item.value} value={item.value}>{t(item.label)}</option>)}
      </select>
      <textarea
        aria-label={t("Detalhes da denúncia")}
        value={details}
        onChange={(event) => setDetails(event.target.value)}
        placeholder={t("O que está errado e em qual aula? (opcional)")}
        maxLength={500}
        rows={2}
        className="w-full rounded-xl border-2 border-slate-200 bg-white px-3 py-2 text-sm text-slate-700"
      />
      {error && <p role="alert" className="text-sm font-bold text-rose-700">{error}</p>}
      <div className="flex gap-2">
        <button type="button" onClick={onClose} className="min-h-11 flex-1 rounded-xl border-2 border-slate-200 text-sm font-bold text-slate-600">
          {t("Cancelar")}
        </button>
        <button
          type="button"
          disabled={state === 'sending'}
          onClick={() => void send()}
          className="flex min-h-11 flex-1 items-center justify-center rounded-xl bg-rose-600 text-sm font-black text-white disabled:opacity-50"
        >
          {state === 'sending' ? <Loader2 size={16} className="animate-spin" /> : t("Enviar")}
        </button>
      </div>
    </div>
  );
}
