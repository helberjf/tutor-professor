'use client';

import { useEffect, useRef, useState } from 'react';
import { Flame, X } from 'lucide-react';
import { api, type Exam, type ExamAttemptStart, type ExamPaper } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { generatePaperBatches } from './paper-generation';

export function CompetitionTokenNotice() {
  return <div className="mt-2 text-sm text-amber-900"><p className="flex items-start gap-2"><Flame size={20} aria-hidden="true" className="shrink-0" /><span>{t('Maior consumo de tokens: geração e revisão independente por IA. O custo exato depende do provedor, modelo e novas tentativas.')}</span></p><p className="mt-2">{t('Ao usar os créditos do app, cada chamada de IA bem-sucedida consome crédito, incluindo geração, revisão e novas tentativas.')}</p></div>;
}

export function CompetitionPaperDialog({ exam, activeMode, activePaperId, onClose, onStart }: {
  exam: Exam; onClose: () => void; onStart: (session: ExamAttemptStart) => void;
  activeMode?: 'standard' | 'competition' | null; activePaperId?: number | null;
}) {
  const [papers, setPapers] = useState<ExamPaper[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [count, setCount] = useState(20);
  const [context, setContext] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [stopRequested, setStopRequested] = useState(false);
  const [error, setError] = useState('');
  const stop = useRef(false);
  const mounted = useRef(true);
  const dialog = useRef<HTMLDivElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const paper = papers.find((item) => item.id === selectedId);
  const startBlocked = activeMode === 'standard' || (activeMode === 'competition' && activePaperId !== paper?.id);

  useEffect(() => {
    mounted.current = true;
    const previousFocus = document.activeElement as HTMLElement | null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    closeButton.current?.focus();
    return () => {
      stop.current = true; mounted.current = false;
      document.body.style.overflow = previousOverflow;
      previousFocus?.focus();
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    void api.getExamPapers(exam.id).then((saved) => {
      if (cancelled) return;
      setPapers(saved); setSelectedId(saved[0]?.id ?? null);
    }).catch((err) => {
      if (!cancelled) setError(err instanceof Error ? err.message : t('Não foi possível carregar as provas salvas.'));
    }).finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [exam.id]);

  function saved(next: ExamPaper) {
    if (!mounted.current) return;
    setPapers((current) => [next, ...current.filter((item) => item.id !== next.id)]);
    setSelectedId(next.id);
  }

  async function create(event: React.FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true); setError('');
    try { saved(await api.createExamPaper(exam.id, { count, context })); }
    catch (err) { if (mounted.current) setError(err instanceof Error ? err.message : t('Não foi possível planejar a prova.')); }
    finally { if (mounted.current) setBusy(false); }
  }

  async function generate() {
    if (!paper || busy) return;
    stop.current = false; setStopRequested(false); setBusy(true); setGenerating(true); setError('');
    try {
      await generatePaperBatches(paper, (id) => api.advanceExamPaper(exam.id, id, {
        previous: paper, progress: saved, detached: () => !mounted.current,
        stop: () => mounted.current && stop.current,
      }), () => stop.current, saved);
    } catch (err) {
      if (mounted.current) setError(err instanceof Error ? err.message : t('Não foi possível continuar a geração. Retome a prova salva.'));
    } finally {
      if (mounted.current) { setBusy(false); setGenerating(false); }
    }
  }

  async function start() {
    if (!paper || busy || startBlocked) return;
    setBusy(true); setError('');
    try { const session = await api.startExamPaper(exam.id, paper.id); if (mounted.current) onStart(session); }
    catch (err) { if (mounted.current) setError(err instanceof Error ? err.message : t('Não foi possível começar o simulado.')); }
    finally { if (mounted.current) setBusy(false); }
  }

  function close() { stop.current = true; onClose(); }

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="competition-title" ref={dialog}
      onKeyDown={(event) => {
        if (event.key === 'Escape') { event.stopPropagation(); close(); }
        if (event.key !== 'Tab') return;
        const nodes = dialog.current?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), textarea:not(:disabled), select:not(:disabled)');
        if (!nodes?.length) return;
        const first = nodes[0], last = nodes[nodes.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
      }} className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/85 p-3 sm:p-6">
      <div className="dialog-sheet max-h-[92dvh] w-full max-w-2xl overflow-y-auto rounded-3xl p-5 text-slate-900 sm:p-7">
        <header className="flex items-start justify-between gap-3">
          <div><h2 id="competition-title" className="text-xl font-black">{t('Prova estilo concurso')}</h2><p className="text-sm text-slate-600">{exam.name}</p></div>
          <button type="button" ref={closeButton} onClick={close} aria-label={t('Fechar')} className="rounded-xl p-3"><X size={20} /></button>
        </header>
        <p className="mt-3 text-sm text-slate-600">{t('Dificuldade maior (estimada). Questões baseadas nos materiais da matéria, sem vínculo ou endosso de banca oficial.')}</p>
        <CompetitionTokenNotice />
        <p className="mt-2 text-xs text-slate-500">{t('Fechar ou parar interrompe após o lote atual. O progresso fica salvo para retomar; o lote em andamento pode consumir tokens.')}</p>
        {loading ? <p role="status" className="mt-4">{t('Carregando provas salvas...')}</p> : <>
          {papers.length > 0 && <label className="mt-4 block text-sm font-bold">{t('Provas salvas')}
            <select value={selectedId ?? ''} disabled={busy} onChange={(event) => { setSelectedId(Number(event.target.value)); setError(''); }} className="mt-1 min-h-11 w-full rounded-xl border p-2">
              {papers.map((item) => <option key={item.id} value={item.id}>{tf('Prova {id}', { id: item.id })} · {item.generated_count}/{item.question_count} · {t(item.status === 'ready' ? 'Pronta' : item.status === 'incomplete' ? 'Incompleta' : 'Planejada')}</option>)}
            </select>
          </label>}
          <form onSubmit={(event) => void create(event)} className="mt-4 space-y-3 rounded-2xl border p-4">
            <h3 className="font-black">{t('Planejar nova prova')}</h3>
            <label className="block text-sm font-bold">{t('Quantidade de questões (1 a 100)')}
              <input type="number" required min={1} max={100} value={count} disabled={busy} onChange={(event) => setCount(Number(event.target.value))} className="mt-1 min-h-11 w-full rounded-xl border p-2" />
            </label>
            <label className="block text-sm font-bold">{t('Contexto adicional (opcional)')}
              <textarea value={context} disabled={busy} maxLength={2000} onChange={(event) => setContext(event.target.value)} className="mt-1 w-full rounded-xl border p-2" />
            </label>
            <p className="text-xs text-slate-500">{t('O plano mostra a cobertura e as fontes antes de gerar questões. A quantidade deve cobrir todos os tópicos da matéria.')}</p>
            <button type="submit" disabled={busy} className="min-h-11 rounded-xl border border-indigo-300 px-4 font-black text-indigo-700 disabled:opacity-50">{t('Criar plano de cobertura')}</button>
          </form>
          {paper && <section className="mt-5 space-y-3" aria-labelledby="coverage-title">
            {paper.status === 'ready' && <p className="rounded-xl bg-emerald-50 p-3 text-sm font-bold text-emerald-800">{t('Esta prova já está pronta. Fazer ou retomar não chama a IA nem consome tokens.')}</p>}
            <h3 id="coverage-title" className="font-black">{t('Cobertura e fontes')}</h3>
            <ul className="space-y-2 text-sm">{paper.plan.map((item, index) => <li key={`${item.domain}-${index}`} className="rounded-xl bg-slate-100 p-3"><strong>{item.domain} · {item.count} {t('questões')}</strong><p className="mt-1 break-words text-slate-600">{item.source_label}</p></li>)}</ul>
            <p className="text-sm font-bold">{paper.question_count} {t('questões')} · {paper.duration_minutes} min</p>
            <progress aria-label={t('Progresso da geração')} value={paper.generated_count} max={paper.question_count} className="w-full" />
            <p role="status" className="text-sm">{tf('{count} de {total} questões salvas', { count: paper.generated_count, total: paper.question_count })}{generating && ` · ${t('Gerando e revisando...')}`}</p>
            {paper.error && <p role="alert" className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700">{t('Prova incompleta.')} {paper.error}</p>}
            {generating ? <button type="button" disabled={stopRequested} onClick={() => { stop.current = true; setStopRequested(true); }} className="min-h-11 rounded-xl border px-4 font-bold disabled:opacity-50">{t(stopRequested ? 'Parando após este lote...' : 'Parar após este lote')}</button>
              : <button type="button" disabled={busy || (paper.status === 'ready' && startBlocked)} onClick={() => void (paper.status === 'ready' ? start() : generate())} className="min-h-11 rounded-xl bg-indigo-600 px-4 font-black text-white disabled:opacity-50">{t(paper.status === 'ready' ? 'Iniciar ou retomar prova pronta' : paper.generated_count > 0 || paper.status === 'incomplete' ? 'Retomar geração com IA' : 'Gerar prova com IA')}</button>}
            {startBlocked && <p className="text-sm font-bold text-amber-800">{t('Conclua a prova em andamento antes de iniciar outra. Você pode preparar novas provas enquanto isso.')}</p>}
          </section>}
        </>}
        {busy && !generating && <p role="status" className="mt-3 text-sm">{t('Aguarde...')}</p>}
        {error && <p role="alert" className="mt-3 rounded-xl bg-rose-50 p-3 text-sm font-bold text-rose-700">{error}</p>}
      </div>
    </div>
  );
}
