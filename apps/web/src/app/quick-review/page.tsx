'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { ArrowLeft, CheckCircle2, Loader2, Volume2, XCircle, Zap } from 'lucide-react';

import { HardWordToggle } from '@/components/hard-word-toggle';
import { StatusCard } from '@/components/status-card';
import { CelebrationOverlay } from '@/components/celebration';
import { ApiError, api, type ReviewSession, type VocabularyReviewCard } from '@/lib/api';
import { useRequireAuth } from '@/hooks/use-require-auth';
import { playAudioWithFallback } from '@/lib/browser-speech';
import { t } from '@/lib/i18n';

export default function QuickReviewPage() {
  const authState = useRequireAuth();
  const [session, setSession] = useState<ReviewSession<VocabularyReviewCard> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  const [correctCount, setCorrectCount] = useState(0);
  const [audioLoading, setAudioLoading] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [showCelebration, setShowCelebration] = useState(false);

  async function loadSession() {
    setLoading(true);
    setCompleted(false);
    setSelectedOption(null);
    setCurrentIndex(0);
    setCorrectCount(0);
    setError(null);
    setShowCelebration(false);
    try {
      const data = await api.getReviewSession(15, { vocabularyOnly: true });
      setSession(data);
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(t("Não foi possível carregar a revisão.")));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (authState.status === 'authenticated') {
      void loadSession();
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authState.status]);

  async function playAudio(text: string) {
    setAudioLoading(true);
    try {
      const data = await api.speak(text);
      await playAudioWithFallback(
        data.audio_url ? api.getAudioUrl(data.audio_url) : null,
        data.fallback_text || text,
        1.0,
        data.lang,
      );
    } catch {
      // silent
    } finally {
      setAudioLoading(false);
    }
  }

  async function handleSelect(option: string) {
    if (!session || selectedOption || submitting) return;

    const card = session.items[currentIndex];
    const isCorrect = option === card.word_pt;
    setSelectedOption(option);
    setSubmitting(true);
    if (isCorrect) setCorrectCount((v) => v + 1);

    try {
      await api.submitReviewAttempt({
        card_type: 'vocabulary',
        review_item_id: card.review_item_id,
        word_en: card.word_en,
        word_pt: card.word_pt,
        correct: isCorrect,
      });
    } catch {
      // best-effort
    } finally {
      setSubmitting(false);
    }
  }

  function handleNext() {
    if (!session) return;
    if (currentIndex < session.items.length - 1) {
      setCurrentIndex((v) => v + 1);
      setSelectedOption(null);
    } else {
      setShowCelebration(true);
      setCompleted(true);
    }
  }

  // ─── Auth guards ──────────────────────────────────────────────────────────

  if (authState.status === 'loading' || authState.status === 'unauthenticated') {
    return (
      <StatusCard
        tone="loading"
        title={t("Verificando acesso")}
        message={t("Confirmando seu cadastro...")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }
  if (authState.status === 'server_missing') {
    return (
      <StatusCard
        tone="offline"
        title={t("Servidor não disponível")}
        message={t("O sistema está temporariamente indisponível. Tente novamente em instantes.")}
        primaryAction={
          <Link href="/offline" className="app-button bg-primary-dark hover:bg-primary-dark">{t("Ver status")}</Link>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  // ─── Loading / error ──────────────────────────────────────────────────────

  if (loading) {
    return (
      <StatusCard
        tone="loading"
        title={t("Preparando as palavras")}
        message={t("O tutor está selecionando as palavras para revisar agora.")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (error?.isUnconfigured) {
    return (
      <StatusCard
        tone="offline"
        title={t("Tutor temporariamente indisponível")}
        message={t("Não foi possível carregar a revisão agora. Tente novamente em instantes.")}
        primaryAction={
          <Link href="/offline" className="app-button bg-primary-dark hover:bg-primary-dark">{t("Ver status")}</Link>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (error?.isOffline) {
    return (
      <StatusCard
        tone="offline"
        title={t("Sem conexão com o tutor")}
        message={t("Não foi possível carregar a revisão agora. Tente novamente em instantes.")}
        primaryAction={
          <button onClick={() => void loadSession()} className="app-button bg-brand-orange hover:bg-secondary-dark">
            {t("Tentar de novo")}
          </button>
        }
        secondaryHref="/offline"
        secondaryLabel={t("Trocar conexão")}
      />
    );
  }

  if (error) {
    return (
      <StatusCard
        tone="error"
        title={t("Não foi possível carregar")}
        message={error.message}
        primaryAction={
          <button onClick={() => void loadSession()} className="app-button bg-brand-pink hover:bg-pink-500">
            {t("Tentar de novo")}
          </button>
        }
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (!session || session.items.length === 0) {
    return (
      <StatusCard
        tone="empty"
        title={t("Nenhuma palavra para revisar")}
        message={t("Termine uma lição ou cadastre palavras suas. Elas aparecerão aqui para revisão rápida.")}
        primaryAction={<Link href="/words" className="app-button bg-primary-dark hover:bg-primary-dark">{t("Cadastrar palavras")}</Link>}
        secondaryHref="/lesson"
        secondaryLabel={t("Começar uma lição")}
      />
    );
  }

  // ─── Completed ────────────────────────────────────────────────────────────

  if (completed) {
    const total = session.items.length;
    const pct = Math.round((correctCount / total) * 100);
    return (
      <>
        <CelebrationOverlay show={showCelebration} />
        <main className="flex min-h-screen items-center justify-center px-4 py-10">
          <div className="mx-auto w-full max-w-sm">
            <div className="app-surface border-accent/60 p-6 text-center md:p-8 celebrate-pop">
              <div className="mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-full bg-accent-light">
                <CheckCircle2 className="text-accent-dark" size={44} />
              </div>
              <p className="app-tag text-xs">{t("Revisão Rápida")}</p>
              <h1 className="mt-3 text-3xl font-black text-slate-800">
                {pct >= 80 ? 'Incrível!' : pct >= 50 ? t("Muito bem!") : t("Continue praticando!")}
              </h1>
              <p className="mt-2 text-lg text-slate-600">
                <span className="font-black text-slate-800">{correctCount}</span> de{' '}
                <span className="font-black text-slate-800">{total}</span> corretas
              </p>
              <div className="mt-4 h-3 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-accent transition-all duration-700"
                  style={{ width: `${pct}%` }}
                />
              </div>
              <p className="mt-2 text-sm font-bold text-slate-500">{pct}% de acerto</p>
              <div className="mt-7 flex flex-col gap-3">
                <button
                  onClick={() => void loadSession()}
                  className="app-button w-full justify-center bg-primary-dark hover:bg-primary-dark"
                >
                  {t("Revisar de novo")}
                </button>
                <Link
                  href="/"
                  className="rounded-full border-2 border-slate-200 px-5 py-3.5 text-center text-base font-bold text-slate-600 transition hover:border-primary hover:text-primary"
                >
                  {t("Voltar ao início")}
                </Link>
              </div>
            </div>
          </div>
        </main>
      </>
    );
  }

  // ─── Main card ────────────────────────────────────────────────────────────

  const card: VocabularyReviewCard = session.items[currentIndex];
  const total = session.items.length;
  const progressWidth = ((currentIndex + 1) / total) * 100;
  const options = card.options.slice(0, 3);

  return (
    <main className="flex min-h-screen flex-col px-4 py-6 md:px-8 md:py-8">
      <div className="mx-auto w-full max-w-sm">

        {/* Nav */}
        <div className="mb-5 flex items-center justify-between">
          <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-primary-dark hover:text-primary">
            <ArrowLeft size={18} /> {t("Sair")}
          </Link>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-700">
              <Zap size={12} /> {t("Revisão Rápida")}
            </span>
            <span className="app-tag text-xs">{currentIndex + 1}/{total}</span>
          </div>
        </div>

        {/* Progress */}
        <div className="mb-4 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-primary-dark transition-all duration-500"
            style={{ width: `${progressWidth}%` }}
          />
        </div>

        {/* Score pills */}
        <div className="mb-4 flex justify-center gap-3">
          <span className="rounded-full bg-accent-light px-3 py-1 text-xs font-bold text-accent-dark">
            ✓ {correctCount} certas
          </span>
          <span className="rounded-full bg-rose-50 px-3 py-1 text-xs font-bold text-rose-600">
            ✗ {currentIndex - correctCount} erradas
          </span>
        </div>

        {/* Card */}
        <div className="app-surface border-primary/30 p-6 md:p-8">
          {/* English word + audio */}
          <div className="flex items-start justify-between gap-3">
            <div className="flex-1">
              <p className="text-xs font-bold uppercase tracking-widest text-slate-400">{t("O que significa?")}</p>
              <h1 className="mt-2 text-4xl font-black leading-tight text-slate-800 md:text-5xl">
                {card.word_en}
              </h1>
            </div>
            <button
              onClick={() => void playAudio(card.word_en)}
              disabled={audioLoading}
              className="mt-1 inline-flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-primary-dark text-white shadow-[0_8px_20px_rgba(14,165,233,0.30)] transition active:scale-95 hover:bg-primary-dark disabled:opacity-60"
              aria-label={`Ouvir: ${card.word_en}`}
            >
              {audioLoading ? <Loader2 size={20} className="animate-spin" /> : <Volume2 size={20} />}
            </button>
          </div>

          <div className="my-5 h-px bg-slate-100" />

          {/* Options */}
          <div className="flex flex-col gap-3">
            {options.map((option) => {
              const chosen = selectedOption === option;
              const isCorrect = option === card.word_pt;
              let cls = 'rounded-2xl border-2 px-4 py-4 text-left text-lg font-bold transition active:scale-[.98] w-full ';

              if (!selectedOption) {
                cls += 'border-slate-200 bg-white hover:border-primary hover:bg-primary-light cursor-pointer';
              } else if (isCorrect) {
                cls += 'border-accent bg-accent-light text-accent-dark';
              } else if (chosen) {
                cls += 'border-rose-300 bg-rose-50 text-rose-700';
              } else {
                cls += 'border-slate-100 bg-slate-50 text-slate-400';
              }

              return (
                <button
                  key={option}
                  onClick={() => void handleSelect(option)}
                  disabled={Boolean(selectedOption) || submitting}
                  className={cls}
                >
                  <span className="flex items-center gap-2">
                    {selectedOption && isCorrect && <CheckCircle2 size={18} className="shrink-0 text-accent-dark" />}
                    {selectedOption && chosen && !isCorrect && <XCircle size={18} className="shrink-0 text-rose-600" />}
                    {option}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Feedback + Next */}
          {selectedOption && (
            <div className="mt-5">
              <p className={`text-center text-base font-black ${selectedOption === card.word_pt ? 'text-accent-dark' : 'text-rose-600'}`}>
                {selectedOption === card.word_pt
                  ? t("🎉 Acertou!")
                  : `💪 Era: "${card.word_pt}"`}
              </p>
              <button
                onClick={handleNext}
                disabled={submitting}
                className={`mt-4 flex w-full items-center justify-center rounded-2xl py-4 text-lg font-black text-white shadow-md transition active:scale-[.98] disabled:opacity-60 ${
                  selectedOption === card.word_pt ? 'bg-accent hover:bg-accent-dark' : 'bg-primary-dark hover:bg-primary-dark'
                }`}
              >
                {currentIndex < total - 1 ? t("Próxima →") : t("Ver resultado")}
              </button>
            </div>
          )}
        </div>

        <div className="mt-4 flex justify-center">
          <HardWordToggle key={card.review_item_id} id={card.review_item_id} word={card.word_en} isHard={card.is_hard} />
        </div>
      </div>
    </main>
  );
}
