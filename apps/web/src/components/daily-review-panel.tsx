'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowRight, CalendarDays, CheckCircle2, Layers, X } from 'lucide-react';
import {
  api, createCurriculumApi, curriculumBase, type DailyCard, type DailyReviews, type DeckRating,
} from '@/lib/api';
import { getActiveLocale, t, tf } from '@/lib/i18n';

const primary = 'inline-flex min-h-11 items-center justify-center gap-2 rounded-2xl bg-teal-700 px-5 py-3 text-sm font-black text-white hover:bg-teal-800 disabled:opacity-50';
const secondary = 'min-h-11 rounded-xl border border-slate-200 px-4 py-2 text-sm font-bold hover:bg-slate-100 disabled:opacity-50';

function localTime(iso: string) {
  // Older deck and language endpoints return naive UTC timestamps.
  return new Date(/(Z|[+-]\d\d:\d\d)$/.test(iso) ? iso : iso + 'Z')
    .toLocaleString(getActiveLocale(), { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

export function DailyReviewPanel({ onReviewed }: { onReviewed?: () => void }) {
  const [data, setData] = useState<DailyReviews>();
  const [round, setRound] = useState<DailyCard[]>([]);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState(false);
  const request = useRef(0);

  const load = useCallback(async (practice = false) => {
    const id = ++request.current;
    if (practice) setStarting(true);
    try {
      const result = await api.dailyReviews(practice);
      if (id !== request.current) return;
      setData(result);
      setError(false);
      if (practice) setRound(result.cards);
    } catch {
      if (id === request.current) setError(true);
    } finally {
      if (practice) setStarting(false);
    }
  }, []);

  useEffect(() => { void load(); }, [load]);
  useEffect(() => {
    if (round.length || starting) return;
    const refresh = () => { if (!document.hidden) void load(); };
    window.addEventListener('focus', refresh);
    const delay = data?.upcoming ? Date.parse(data.upcoming) - Date.now() + 500 : Infinity;
    const timer = window.setTimeout(refresh, Math.min(300000, Math.max(5000, delay)));
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('focus', refresh);
    };
  }, [data, starting, round, load]);

  const peak = Math.max(1, ...(data?.forecast.map((d) => d.count) ?? []));
  return (
    <section id="daily-reviews" aria-labelledby="daily-title" className="app-surface scroll-mt-20 rounded-3xl border border-slate-200 bg-white p-5 text-slate-800 md:p-7">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h2 id="daily-title" className="flex items-center gap-2 text-xl font-black">
          <Layers className="text-teal-700" /> {t('Revisões do dia')}
        </h2>
        {data && data.available > 0 && (
          <button className={primary} disabled={starting} onClick={() => void load(true)}>
            {t('Revisar agora')} ({Math.min(data.available, 12)}) <ArrowRight size={17} />
          </button>
        )}
      </div>
      {error ? (
        <p role="alert" className="mt-3 text-sm text-rose-700">{t('Não foi possível carregar as revisões.')} <button className="font-bold underline" onClick={() => void load()}>{t('Tentar novamente')}</button></p>
      ) : !data && <p role="status">{t('Carregando')}</p>}
      {data && <>
        <div className="mt-5 grid gap-6 md:grid-cols-2">
          <div>
            <dl className="grid grid-cols-3 gap-2 text-sm font-bold">
              {[[t('Hoje'), data.today, 'bg-teal-50 text-teal-900'], [t('Atrasadas'), data.overdue, 'bg-orange-50 text-orange-900'], [t('Mais tarde'), data.later, 'bg-slate-100 text-slate-700']].map(([label, count, color]) =>
                <div key={label} className={`flex flex-col-reverse rounded-2xl px-2 py-4 text-center ${color}`}>
                  <dt className="text-xs">{label}</dt><dd className="text-3xl font-black tabular-nums">{count}</dd>
                </div>)}
            </dl>
            <p className="mt-3 text-sm text-slate-600">
              {data.available > 0 ? t('As revisões mais antigas vêm primeiro.')
                : data.upcoming ? tf('Próxima revisão em {date}', { date: localTime(data.upcoming) })
                : t('Tudo em dia. Continue estudando para agendar novas revisões.')}
            </p>
            {data.available < data.today + data.overdue && <p className="mt-1 text-xs">{t('Alguns cartões atingiram o limite diário do baralho.')}</p>}
          </div>
          <div>
            <h3 className="flex items-center gap-2 text-sm font-black"><CalendarDays size={16} />{t('Próximos 7 dias')}</h3>
            <ol className="mt-2 grid grid-cols-7 gap-1 text-center text-xs font-bold">
              {data.forecast.map(({ date, count }) => {
                const day = new Date(date + 'T12:00:00');
                return <li key={date} className="flex flex-col justify-end gap-1">
                  <span className="tabular-nums">{count}</span>
                  <div className="mx-auto w-3/5 max-w-9 rounded-t-md bg-teal-600" style={{ height: count ? 6 + count / peak * 42 : 2, opacity: count ? 1 : 0.2 }} />
                  <time dateTime={date} className="text-slate-600">{day.toLocaleDateString(getActiveLocale(), { weekday: 'short' })}<br />{day.getDate()}</time>
                </li>;
              })}
            </ol>
          </div>
        </div>
        <div className="mt-5 grid gap-5 border-t border-slate-200 pt-4 md:grid-cols-2">
          <div>
            <h3 className="text-sm font-black">{t('Retenção estimada por matéria')}</h3>
            <p className="mt-1 text-xs text-slate-500">{t('Probabilidade média de lembrar agora, estimada pelo FSRS.')}</p>
            <ul className="mt-3 max-h-56 space-y-3 overflow-auto">
              {data.retention.map(({ subject, percent, count }) => <li key={subject}>
                <div className="mb-1 flex justify-between gap-3 text-sm font-bold"><span className="break-words">{subject} ({count})</span><span>{percent}%</span></div>
                <div className="h-1.5 rounded-full bg-slate-100"><div className="h-full rounded-full bg-teal-600" style={{ width: percent + '%' }} /></div>
              </li>)}
            </ul>
            {!data.retention.length && <p className="text-sm">{t('A estimativa aparece após a primeira resposta.')}</p>}
          </div>
          <div>
            <h3 className="text-sm font-black">{t('Questões mais difíceis')}</h3>
            {!data.hardest.length && <p className="mt-2 text-sm">{t('Responda questões para identificar dificuldades.')}</p>}
            {data.hardest.map(({ subject, prompt, difficulty }, i) => (
              <details key={i} className="mt-2 text-sm">
                <summary className="cursor-pointer text-slate-700"><b className="text-orange-800">{difficulty}/10</b> · {subject} · {prompt.length > 64 ? prompt.slice(0, 64) + '…' : prompt}</summary>
                <p className="mt-1 whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-3">{prompt}</p>
              </details>
            ))}
          </div>
        </div>
      </>}
      {round.length > 0 && <ReviewRound cards={round} close={() => {
        setRound([]);
        void load();
        onReviewed?.();
      }} />}
    </section>
  );
}

async function submit(card: DailyCard, choices: string[], grade: DeckRating) {
  const curriculum = createCurriculumApi(curriculumBase(card.track || 'programming'));
  const correct = grade !== 'again';
  switch (card.kind) {
    case 'exam': return api.reviewExam(card.id, choices);
    case 'topic': return curriculum.submitCodingTopicQuestionAttempt(card.id, { selected_option: choices[0] });
    case 'study': return api.submitStudyQuestionAttempt(card.id, { selected_option: choices[0] });
    case 'deck': return curriculum.submitDeckAttempt({ review_item_id: card.id, rating: grade });
    case 'lesson_question': return api.submitReviewAttempt({ card_type: 'lesson_question', lesson_question_id: card.id, correct });
    case 'vocabulary': return api.submitReviewAttempt({ card_type: 'vocabulary', review_item_id: card.id, word_en: card.prompt, word_pt: card.answer!, correct });
  }
}

function ReviewRound({ cards, close }: { cards: DailyCard[]; close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [index, setIndex] = useState(0);
  const [choices, setChoices] = useState<string[]>([]);
  const [revealed, setRevealed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState<{ correct: string[]; explanation?: string; next?: string }>();
  const card = cards[index];
  const count = card.choose ?? 1;
  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);

  async function save(grade: DeckRating) {
    if (saving || feedback) return;
    setSaving(true);
    setError('');
    try {
      const result = await submit(card, choices, grade);
      setFeedback({ correct: 'explanation' in result ? result.correct : card.correct ?? [],
        explanation: 'explanation' in result ? result.explanation : card.explanation, next: result.next_review ?? undefined });
    } catch (err) {
      setError(err instanceof Error ? err.message : t('Não foi possível salvar. Tente novamente.'));
    } finally {
      setSaving(false);
    }
  }

  function next() {
    if (index + 1 === cards.length) return close();
    setIndex(index + 1);
    setChoices([]);
    setRevealed(false);
    setFeedback(undefined);
    dialog.current?.scrollTo(0, 0);
  }

  return <dialog ref={dialog} aria-labelledby="daily-question" onCancel={(event) => { event.preventDefault(); if (!saving) close(); }}
    className="m-auto max-h-[90dvh] w-[94vw] max-w-2xl rounded-3xl bg-white p-5 text-slate-800 shadow-2xl backdrop:bg-slate-950/70 md:p-8">
    <div className="flex items-center justify-between gap-3">
      <p className="text-sm font-black text-teal-800">{card.subject} · {index + 1}/{cards.length}</p>
      <button className={secondary} disabled={saving} onClick={close} aria-label={t('Fechar')}><X size={18} /></button>
    </div>
    <h3 id="daily-question" className="my-5 whitespace-pre-wrap break-words text-lg font-bold">{card.prompt}</h3>
    {card.options ? <div className="space-y-3">
      {count > 1 && <p>{tf('Selecione {count} alternativas.', { count })}</p>}
      {card.options.map((choice) => {
        const picked = choices.includes(choice);
        const right = feedback?.correct.includes(choice);
        return <button key={choice} disabled={saving || !!feedback || (!picked && count > 1 && choices.length >= count)} aria-pressed={picked}
          onClick={() => setChoices(picked ? choices.filter((s) => s !== choice) : count === 1 ? [choice] : [...choices, choice])}
          className={`flex w-full items-center justify-between gap-2 rounded-xl border-2 p-3 text-left text-sm font-semibold ${right ? 'border-teal-600 bg-teal-50' : picked ? feedback ? 'border-rose-500 bg-rose-50' : 'border-blue-600 bg-blue-50' : 'border-slate-200'}`}>
          {choice}{right && <CheckCircle2 className="shrink-0 text-teal-700" size={18} />}
        </button>;
      })}
      {!feedback && <button className={primary} disabled={saving || choices.length !== count} onClick={() => void save('good')}>{t('Confirmar resposta')}</button>}
    </div> : !revealed ? <button className={primary} onClick={() => setRevealed(true)}>{t('Mostrar resposta')}</button> : <>
      <p className="mb-4 whitespace-pre-wrap break-words rounded-2xl bg-slate-50 p-4">{card.answer}</p>
      {!feedback && <div className="flex flex-wrap gap-2">
        {(['again', 'hard', 'good', 'easy'] as const).map((rating, i) =>
          (card.kind === 'deck' || rating === 'again' || rating === 'good') &&
          <button key={rating} disabled={saving} className={secondary} onClick={() => void save(rating)}>
            {t(['Errei', 'Difícil', 'Bom', 'Fácil'][i])}
          </button>)}
      </div>}
    </>}
    {error && <p role="alert" className="mt-3 text-rose-700">{error}</p>}
    {feedback && <div role="status" className="mt-4 space-y-3 text-sm">
      {card.options && <b>{choices.every((value) => feedback.correct.includes(value)) ? t('Resposta correta!') : t('Confira a resposta correta em verde.')}</b>}
      {feedback.explanation && <p>{feedback.explanation}</p>}
      {feedback.next && <p className="font-bold text-teal-800">{tf('Próxima revisão em {date}', { date: localTime(feedback.next) })}</p>}
      <button className={primary} onClick={next}>{index + 1 === cards.length ? t('Concluir revisão') : t('Próxima')} <ArrowRight size={16} /></button>
    </div>}
  </dialog>;
}
