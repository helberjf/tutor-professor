'use client';

import { useCallback, useEffect, useState } from 'react';
import { ClipboardList, GraduationCap, Loader2 } from 'lucide-react';

import { api, type ExamSource, type ExamSourceArea } from '@/lib/api';
import { useStudyLanguage } from '@/hooks/use-study-language';
import { t, tf } from '@/lib/i18n';
import { studyLanguageName } from '@/lib/study-language';

// The 'english' area holds the lessons of whatever language the child studies;
// its label comes from that language instead of this table.
const AREA_LABELS: Record<Exclude<ExamSourceArea, 'english'>, string> = {
  general: "Matérias",
  diverse: "Matérias (antigas)",
  coding: "Programação",
};

const AREA_ORDER: ExamSourceArea[] = ['english', 'general', 'diverse', 'coding'];

const QUESTION_COUNTS = [10, 20, 30, 50];
const DEFAULT_COUNT = 20;
// The same pace the server uses to set the clock (SECONDS_PER_QUESTION).
const MINUTES_PER_QUESTION = 2;

/** Never more than the subject has: with 4 questions the only size is 4. */
export function questionCountChoices(available: number): number[] {
  const smaller = QUESTION_COUNTS.filter((count) => count < available);
  return smaller.length === QUESTION_COUNTS.length ? smaller : [...smaller, available];
}

/** The subject the student came from or studied last, when it has questions. */
async function preferredSubjectId(): Promise<number | null> {
  const asked = Number(new URLSearchParams(window.location.search).get('subject_id'));
  if (asked > 0) return asked;
  const resume = await api.getStudyResume('curriculum').catch(() => null);
  if (!resume?.has_resume) return null;
  return Number(new URL(resume.href, 'https://study.invalid').searchParams.get('subject_id')) || null;
}

/** Curriculum subjects (programming and general) are identified by id; the other areas only have a name. */
export function examSourceKey(source: ExamSource): string {
  return source.subject_id != null ? `${source.area}:${source.subject_id}` : `${source.area}:${source.subject_name}`;
}

/** Turns any subject that already has questions into a simulado and opens it. */
export function SubjectExamBuilder({ onCreated }: { onCreated: (examId: number, notice: string) => Promise<void> }) {
  const studyLanguage = useStudyLanguage();
  const [sources, setSources] = useState<ExamSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [selectedKey, setSelectedKey] = useState('');
  const [chosenCount, setChosenCount] = useState(DEFAULT_COUNT);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const loadSources = useCallback(async () => {
    setLoadError('');
    try {
      const [loaded, subjectId] = await Promise.all([api.getExamSources(), preferredSubjectId()]);
      const first = loaded.find((source) => subjectId !== null && source.subject_id === subjectId) ?? loaded[0];
      setSources(loaded);
      setSelectedKey(first ? examSourceKey(first) : '');
    } catch {
      setLoadError(t("Não foi possível carregar as matérias."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSources();
  }, [loadSources]);

  const selected = sources.find((source) => examSourceKey(source) === selectedKey) ?? null;
  const choices = questionCountChoices(selected?.question_count ?? 0);
  const questionCount = Math.min(chosenCount, choices[choices.length - 1]);

  async function buildExam() {
    if (!selected) return;
    setBusy(true);
    setError('');
    try {
      const result = await api.createExamFromSubject({
        area: selected.area,
        subject_id: selected.subject_id,
        subject_name: selected.subject_name,
        question_count: questionCount,
      });
      await onCreated(
        result.exam.id,
        result.skipped === 0
          ? ''
          : result.skipped === 1
            ? t('1 questão incompleta ficou de fora do simulado.')
            : tf('{count} questões incompletas ficaram de fora do simulado.', { count: result.skipped }),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Não foi possível montar o simulado."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-3xl border border-[var(--line-strong)] bg-[var(--surface-strong)] p-5 sm:p-6">
      <div className="flex items-start gap-3">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-700">
          <GraduationCap size={24} aria-hidden />
        </span>
        <div className="min-w-0">
          <h3 className="text-lg font-black text-slate-800">{t("Simulado de uma matéria")}</h3>
          <p className="mt-1 max-w-2xl text-sm font-medium leading-6 text-slate-600">
            {t("Qualquer matéria que já tem questões vira uma prova cronometrada. Gerou questões novas? Atualize o simulado para incluir.")}
          </p>
        </div>
      </div>

      {loading ? (
        <div className="mt-4 flex items-center gap-2 text-sm font-bold text-slate-500">
          <Loader2 size={16} className="animate-spin" /> {t("Carregando matérias...")}
        </div>
      ) : loadError ? (
        <p role="alert" className="mt-4 text-sm font-bold text-rose-700">
          {loadError}
        </p>
      ) : sources.length === 0 ? (
        <p className="mt-4 rounded-2xl bg-white px-4 py-3 text-sm font-bold text-slate-500">
          {t("Nenhuma matéria tem questões ainda. Gere questões em Estudar e volte aqui para montar o simulado.")}
        </p>
      ) : (
        <div className="mt-5 grid min-w-0 gap-4 border-t border-[var(--line-soft)] pt-5 sm:grid-cols-[minmax(0,1fr)_10rem] xl:grid-cols-[minmax(0,1fr)_10rem_auto] xl:items-end">
          <label className="min-w-0 text-sm font-bold text-slate-700">
            {t("Matéria")}
            <select
              value={selectedKey}
              onChange={(event) => setSelectedKey(event.target.value)}
              className="mt-1 block min-h-12 w-full rounded-2xl border-2 border-slate-200 bg-white px-3 text-sm font-bold normal-case tracking-normal text-slate-800"
            >
              {AREA_ORDER.map((area) => {
                const inArea = sources.filter((source) => source.area === area);
                if (inArea.length === 0) return null;
                return (
                  <optgroup key={area} label={area === 'english' ? studyLanguageName(studyLanguage) : t(AREA_LABELS[area])}>
                    {inArea.map((source) => (
                      <option key={examSourceKey(source)} value={examSourceKey(source)}>
                        {source.subject_name} · {source.question_count === 1 ? t('1 questão') : tf('{count} questões', { count: source.question_count })}
                        {source.exam_id !== null ? ' · já tem simulado' : ''}
                      </option>
                    ))}
                  </optgroup>
                );
              })}
            </select>
          </label>
          <label className="min-w-0 text-sm font-bold text-slate-700">
            {t("Questões por prova")}
            <select
              value={questionCount}
              onChange={(event) => setChosenCount(Number(event.target.value))}
              className="mt-1 block min-h-12 w-full rounded-2xl border-2 border-slate-200 bg-white px-3 text-sm font-bold normal-case tracking-normal text-slate-800"
            >
              {choices.map((count) => (
                <option key={count} value={count}>
                  {count}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={() => void buildExam()}
            disabled={busy || !selected}
            className="flex min-h-12 items-center justify-center gap-2 rounded-2xl bg-indigo-600 px-6 text-sm font-bold text-white transition hover:bg-indigo-700 disabled:opacity-50 sm:col-span-2 xl:col-span-1"
          >
            {busy ? <Loader2 size={18} className="animate-spin" /> : <ClipboardList size={18} />}
            {selected?.exam_id != null ? t("Atualizar simulado e começar") : t("Criar simulado e começar")}
          </button>
          <p className="text-sm font-semibold text-slate-600 sm:col-span-2 xl:col-span-3">
            {tf('Cerca de {minutes} min, com o tempo na tela. Questão em branco conta como erro.', { minutes: questionCount * MINUTES_PER_QUESTION })}
          </p>
        </div>
      )}

      {error && (
        <p role="alert" className="mt-3 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">
          {error}
        </p>
      )}
    </section>
  );
}
