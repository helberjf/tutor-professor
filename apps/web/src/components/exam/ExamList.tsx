'use client';

import { useCallback, useEffect, useState } from 'react';
import { ClipboardList, Loader2, Medal, Play, Timer, Trophy } from 'lucide-react';

import { formatClock } from '@/components/questions/use-countdown';
import { api, type Exam, type ExamAttemptStart, type ExamOverview } from '@/lib/api';

import { ExamRunner } from './ExamRunner';
import { SubjectExamBuilder } from './SubjectExamBuilder';
import { t, tf } from '@/lib/i18n';
import { CompetitionPaperDialog, CompetitionTokenNotice } from './CompetitionPaperDialog';
import { ExamGenerationForm } from './ExamGenerationForm';

/** The simulado mode: build one from any subject, sit it, see the percentage at the end. */
export function ExamList() {
  const [exams, setExams] = useState<ExamOverview[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [startError, setStartError] = useState('');
  const [startingId, setStartingId] = useState<number | null>(null);
  const [notice, setNotice] = useState('');
  const [session, setSession] = useState<ExamAttemptStart | null>(null);
  const [competitionExam, setCompetitionExam] = useState<Exam | null>(null);

  const load = useCallback(async (quiet = false) => {
    if (!quiet) setLoading(true);
    setLoadError('');
    try {
      setExams(await api.getExams());
    } catch {
      setLoadError(t("Não foi possível carregar os simulados."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function start(examId: number, paperId?: number) {
    setStartingId(examId);
    setStartError('');
    try {
      setSession(await (paperId == null ? api.startExamAttempt(examId) : api.startExamPaper(examId, paperId)));
    } catch (err) {
      setStartError(err instanceof Error ? err.message : t("Não foi possível começar o simulado."));
    } finally {
      setStartingId(null);
    }
  }

  if (session) {
    return (
      <ExamRunner
        start={session}
        onClose={() => {
          setSession(null);
          void load();
        }}
      />
    );
  }

  return (
    <div className="space-y-5">
      {/* Outside the loading branch, so its confirmation survives the list reload. */}
      <SubjectExamBuilder onCreated={async (examId, created) => { setNotice(created); await start(examId); void load(true); }} />
      {notice && <p role="status" className="rounded-2xl bg-amber-50 px-4 py-3 text-sm font-bold text-amber-800">{notice}</p>}
      <ExamCards
        exams={exams}
        loading={loading}
        loadError={loadError}
        startError={startError}
        startingId={startingId}
        onRetry={() => void load()}
        onStart={(examId) => void start(examId)}
        onResumeCompetition={(examId, paperId) => void start(examId, paperId)}
        onCompetition={setCompetitionExam}
        onGenerated={() => void load(true)}
      />
      {competitionExam && <CompetitionPaperDialog exam={competitionExam} activeMode={exams.find((item) => item.exam.id === competitionExam.id)?.active_mode} activePaperId={exams.find((item) => item.exam.id === competitionExam.id)?.active_paper_id} onClose={() => setCompetitionExam(null)} onStart={(next) => { setCompetitionExam(null); setSession(next); }} />}
    </div>
  );
}

function ExamCards({
  exams,
  loading,
  loadError,
  startError,
  startingId,
  onRetry,
  onStart,
  onResumeCompetition,
  onCompetition,
  onGenerated,
}: {
  exams: ExamOverview[];
  loading: boolean;
  loadError: string;
  startError: string;
  startingId: number | null;
  onRetry: () => void;
  onStart: (examId: number) => void;
  onResumeCompetition: (examId: number, paperId: number) => void;
  onCompetition: (exam: Exam) => void;
  onGenerated: () => void;
}) {
  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <Loader2 className="animate-spin text-indigo-500" size={30} />
      </div>
    );
  }

  if (loadError) {
    return (
      <div role="alert" className="rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">
        <p>{loadError}</p>
        <button
          type="button"
          onClick={onRetry}
          className="mt-2 min-h-11 rounded-xl bg-rose-700 px-4 text-sm font-black text-white hover:bg-rose-700"
        >
          {t("Tentar de novo")}
        </button>
      </div>
    );
  }

  if (exams.length === 0) {
    return (
      <div className="rounded-3xl border-2 border-dashed border-slate-200 bg-white px-6 py-12 text-center">
        <p className="font-black text-slate-600">{t("Nenhum simulado ainda.")}</p>
        <p className="mt-1 text-sm text-slate-400">
          {t("Escolha uma matéria acima para montar o primeiro. O simulado usa um acervo separado do modo questões, feito para você medir como está indo.")}
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {startError && (
        <p role="alert" className="rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">
          {startError}
        </p>
      )}

      {exams.map(({
        exam,
        pool_size: poolSize,
        best_score_percent: best,
        attempts_count: attempts,
        active_attempt_id: activeId,
        active_seconds_remaining: activeLeft,
        mistakes_count: mistakesCount,
        error_history: history,
        active_mode: activeMode,
        active_paper_id: activePaperId,
      }) => {
        const drawn = Math.min(poolSize, exam.question_count);
        const thin = poolSize < exam.question_count;
        const open = activeId !== null;
        return (
          <article key={exam.id} className="rounded-3xl border-2 border-slate-100 bg-white p-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <h3 className="flex items-center gap-2 text-lg font-black text-slate-800">
                  <ClipboardList size={18} className="text-indigo-500" />
                  {exam.name}
                </h3>
                <div className="mt-2 flex flex-wrap items-center gap-3 text-sm font-bold text-slate-500">
                  <span className="inline-flex items-center gap-1.5">
                    <Play size={14} /> {drawn === 1 ? t('1 questão') : tf('{count} questões', { count: drawn })}
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <Timer size={14} /> {exam.duration_minutes} min
                  </span>
                  {best !== null && (
                    <span className="inline-flex items-center gap-1.5 text-emerald-700">
                      <Trophy size={14} /> melhor: {best}%
                    </span>
                  )}
                  {attempts > 0 && <span>{attempts === 1 ? t('1 tentativa') : tf('{count} tentativas', { count: attempts })}</span>}
                </div>
                {thin && (
                  <p className="mt-2 text-xs font-bold text-amber-700">
                    {tf('Este simulado pede {wanted} questões e o acervo tem {available}. A prova sai com {available}.', { wanted: exam.question_count, available: poolSize })}
                  </p>
                )}
                {open && (
                  <p className="mt-2 text-xs font-black text-indigo-700">
                    {t("Simulado em andamento")} · {t(activeMode === 'competition' ? 'Prova estilo concurso' : 'Prova normal')}
                    {activeLeft !== null && activeLeft > 0
                      ? ` · ${formatClock(activeLeft)} restantes`
                      : ' · o tempo acabou, abra para ver o resultado'}
                  </p>
                )}
              </div>
            </div>
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              <section className="rounded-2xl border border-indigo-200 bg-indigo-50 p-4">
                <h4 className="flex items-center gap-2 font-black text-indigo-900"><ClipboardList size={20} aria-hidden="true" />{t('Prova normal')}</h4>
                <p className="my-2 text-sm text-slate-700">{t('Usa questões salvas do acervo normal. Iniciar ou retomar não usa IA nem consome tokens.')}</p>
                <p className="mb-3 text-xs text-slate-600">{t('Acervo normal:')} {poolSize} {t('questões')}</p>
                <button
                type="button"
                onClick={() => onStart(exam.id)}
                disabled={startingId !== null || poolSize === 0 || (open && activeMode === 'competition')}
                className={`flex min-h-12 items-center justify-center gap-2 rounded-2xl px-6 font-black text-white disabled:opacity-50 ${
                  open ? 'bg-emerald-600 hover:bg-emerald-700' : 'bg-indigo-600 hover:bg-indigo-700'
                }`}
              >
                {startingId === exam.id ? <Loader2 size={18} className="animate-spin" /> : <Play size={18} />}
                {open && activeMode !== 'competition' ? t("Continuar simulado") : t("Fazer simulado")}
              </button>
              </section>
              <section className="rounded-2xl border border-amber-200 bg-amber-50 p-4">
                <h4 className="flex items-center gap-2 font-black text-amber-900"><Medal size={22} aria-hidden="true" />{t('Prova estilo concurso')}</h4>
                <p className="mt-2 text-sm text-slate-700">{t('Dificuldade maior (estimada), com cobertura dos tópicos e revisão independente.')}</p>
                <CompetitionTokenNotice />
                {open && activeMode === 'competition' && activePaperId != null && <button type="button" disabled={startingId !== null} onClick={() => onResumeCompetition(exam.id, activePaperId)} className="mt-3 min-h-12 rounded-2xl bg-emerald-700 px-4 font-black text-white disabled:opacity-50">{t('Continuar prova estilo concurso')}</button>}
                <button type="button" disabled={startingId !== null} onClick={() => onCompetition(exam)} className="mt-3 min-h-12 rounded-2xl bg-amber-800 px-4 font-black text-white disabled:opacity-50">{t('Ver provas e planejar')}</button>
              </section>
            </div>
            <ExamGenerationForm examId={exam.id} mistakesCount={mistakesCount ?? 0} onGenerated={onGenerated} />
            {(history ?? []).length > 0 && <section className="mt-4 rounded-2xl bg-slate-50 p-4">
              <h4 className="font-black text-slate-700">{t('Histórico de erros por modo')}</h4>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">{(['standard', 'competition'] as const).map((mode) => {
                const modeHistory = (history ?? []).filter((item) => item.mode === mode).sort((a, b) => Date.parse(b.finished_at) - Date.parse(a.finished_at));
                const change = modeHistory.length > 1 ? Math.round((modeHistory[0].error_percent - modeHistory[1].error_percent) * 100) / 100 : null;
                return <div key={mode}>
                <h5 className="text-sm font-bold">{t(mode === 'standard' ? 'Prova normal' : 'Prova estilo concurso')}</h5>
                {change != null && <p className={`mt-1 text-xs font-bold ${change > 0 ? 'text-rose-700' : change < 0 ? 'text-emerald-700' : 'text-slate-600'}`}>{tf('Variação dos erros: {delta} p.p. em relação à prova anterior.', { delta: change > 0 ? `+${change}` : change })}</p>}
                <ol className="mt-1 space-y-1 text-xs text-slate-600">{modeHistory.map((item) => <li key={item.attempt_id}><time dateTime={item.finished_at}>{new Date(item.finished_at).toLocaleDateString()}</time> · {tf('{errors} de {total} erradas', { errors: item.errors, total: item.total })} · {item.error_percent}%</li>)}</ol>
              </div>;
              })}</div>
            </section>}
          </article>
        );
      })}
    </div>
  );
}
