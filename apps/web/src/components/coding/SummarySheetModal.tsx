'use client';

import { createPortal } from 'react-dom';
import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, BookOpen, Check, Copy, Loader2, Pencil, Sparkles, Volume2, X } from 'lucide-react';
import { speakWithBrowserVoice, stopBrowserSpeech } from '@/lib/browser-speech';
import { t } from '@/lib/i18n';
import { ReadingFontControls, useReadingFontSize } from './ReadingFontControls';

interface SummarySheetModalProps {
  subjectName: string;
  heading: string;
  scopeLabel: string;
  content: string;
  onClose: () => void;
  onRegenerate: () => void;
  regenerating: boolean;
  /** Progress line while the subject sheet fills topic by topic. */
  progress?: string;
  error?: string;
  enableReadingMode?: boolean;
  /** Provided only where editing has a single owner: the topic sheet. */
  onSave?: (content: string) => Promise<void>;
  /** When the stored sheet was last written, so a reused sheet reads as reused. */
  updatedAt?: string | null;
  /** Mirrors UpdateTopicSummarySchema.content on the API, which refuses more. */
  maxLength?: number;
}

/** Keep in step with UpdateTopicSummarySchema.content (max_length=4000) so the
 *  reader is stopped here, with their text still on screen, instead of losing a
 *  long paste to a 422 after pressing Salvar. */
export const SUMMARY_MAX_LENGTH = 4000;

/** "Salvo em 6 de set, 14:32" — short enough to sit in the header subtitle. */
function formatSavedAt(value: string): string | null {
  const parsed = new Date(value.endsWith('Z') || value.includes('+') ? value : `${value}Z`);
  if (Number.isNaN(parsed.getTime())) return null;
  return parsed.toLocaleString('pt-BR', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

/** One rendered line of the sheet. The AI answers in Markdown so the text can
 *  be pasted into Notion; here it only needs the handful of marks the prompt
 *  actually asks for - headings and bullets. */
function SheetLine({ line }: { line: string }) {
  // The prompt asks for plain bullets, so ** only shows up as stray emphasis.
  const plain = (text: string) => text.replace(/\*\*/g, '');

  if (line.startsWith('# ')) {
    return <h3 className="mt-6 text-[1.5em] font-black leading-tight text-slate-900 first:mt-0">{plain(line.slice(2))}</h3>;
  }
  if (line.startsWith('## ')) {
    return <h4 className="mt-6 border-b-2 border-slate-100 pb-1 text-[1.15em] font-black text-slate-800">{plain(line.slice(3))}</h4>;
  }
  if (line.startsWith('### ')) {
    return <h5 className="mt-4 text-[1em] font-black text-slate-700">{plain(line.slice(4))}</h5>;
  }
  if (/^[-*] /.test(line)) {
    return (
      <p className="mt-2 flex gap-2 text-[0.95em] font-medium leading-relaxed text-slate-700">
        <span aria-hidden className="text-primary">•</span>
        <span>{plain(line.slice(2))}</span>
      </p>
    );
  }
  if (!line.trim()) return <div className="h-2" />;
  return <p className="mt-3 text-[0.95em] font-medium leading-relaxed text-slate-700">{plain(line)}</p>;
}

export function SummarySheetModal({
  subjectName,
  heading,
  scopeLabel,
  content,
  onClose,
  onRegenerate,
  regenerating,
  progress,
  error,
  enableReadingMode = false,
  onSave,
  updatedAt,
  maxLength = SUMMARY_MAX_LENGTH,
}: SummarySheetModalProps) {
  const [copied, setCopied] = useState(false);
  const [draft, setDraft] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [readingMode, setReadingMode] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [speechError, setSpeechError] = useState('');
  const speechRequest = useRef(0);
  const readingFont = useReadingFontSize();

  // A re-generated sheet replaces what the editor was holding.
  useEffect(() => {
    setDraft(null);
    setCopied(false);
  }, [content]);

  useEffect(() => {
    if (!readingMode) return;
    return () => {
      speechRequest.current += 1;
      stopBrowserSpeech();
    };
  }, [readingMode]);

  // The whole point of the sheet is being short, so show how short it came out.
  const words = content.split(/\s+/).filter(Boolean).length;
  const readingMinutes = Math.max(1, Math.round(words / 200));
  const savedAt = updatedAt ? formatSavedAt(updatedAt) : null;
  const draftLength = draft?.length ?? 0;
  const overLimit = draftLength > maxLength;

  function toggleReadingMode() {
    setSpeaking(false);
    setSpeechError('');
    setReadingMode(!readingMode);
  }

  async function handleSpeak() {
    const request = ++speechRequest.current;
    if (speaking) {
      stopBrowserSpeech();
      setSpeaking(false);
      return;
    }

    const text = content.split('\n')
      .map((line) => line.replace(/^(?:#{1,3}|[-*])\s+/, '').replace(/\*\*/g, '').trim())
      .filter(Boolean)
      .map((line) => /[.!?]$/.test(line) ? line : `${line}.`)
      .join(' ');
    setSpeechError('');
    setSpeaking(true);
    const spoken = await speakWithBrowserVoice(text, 0.95, 'pt-BR').catch(() => false);
    if (request !== speechRequest.current) return;
    setSpeaking(false);
    if (!spoken) setSpeechError(t("Não consegui tocar o áudio neste navegador."));
  }

  async function handleCopy() {
    if (!navigator.clipboard) return;
    await navigator.clipboard.writeText(content);
    setCopied(true);
  }

  async function handleSave() {
    if (draft === null || !onSave) return;
    setSaving(true);
    try {
      await onSave(draft);
      setDraft(null);
    } finally {
      setSaving(false);
    }
  }

  // Portalled to <body>: inside the page a transformed or scrolled
  // ancestor shifted the "fixed" sheet and let the header peek through.
  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="summary-sheet-title"
      className={`fixed inset-0 flex min-h-[100dvh] items-stretch justify-center bg-slate-950/80 ${readingMode ? 'z-[60]' : 'z-50 sm:items-center sm:p-3 lg:p-4'}`}
    >
      {/* Reading mode takes the whole screen; otherwise a card with a margin. */}
      <div className={`flex h-[100dvh] min-h-0 w-full flex-col dialog-sheet text-slate-900 ${readingMode ? '' : 'shadow-2xl sm:h-[calc(100dvh-1.5rem)] sm:rounded-3xl lg:h-[calc(100dvh-2rem)]'}`}>
        <header className="shrink-0 border-b border-slate-200 px-5 pb-4 pt-[calc(1rem_+_env(safe-area-inset-top))] sm:px-7 sm:pt-4">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-xs font-black uppercase tracking-widest text-primary">{subjectName}</p>
              <h2 id="summary-sheet-title" className="mt-1 text-xl font-black leading-tight text-slate-900 sm:text-2xl">
                {heading}
              </h2>
              <p className="mt-1 text-sm font-bold text-slate-500">
                {readingMode ? scopeLabel : (
                  <>{t("Só o que cai na prova ·")} {scopeLabel} · {words} {t("palavras ·")} {readingMinutes} min de leitura</>
                )}
              </p>
              {savedAt && !readingMode && (
                <p className="mt-1 text-xs font-bold text-slate-400">
                  {t("Resumo salvo em")} {savedAt} {t("— reaproveitado sem gastar créditos de IA.")}
                </p>
              )}
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label={t("Fechar resumo")}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-slate-200 text-slate-500 hover:bg-slate-100"
            >
              <X size={18} />
            </button>
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-2">
            {enableReadingMode && draft === null && (
              <button
                type="button"
                onClick={toggleReadingMode}
                disabled={regenerating}
                className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-slate-200 px-3 py-2 text-xs font-black text-slate-600 transition hover:border-primary hover:bg-sky-50 hover:text-primary disabled:opacity-50"
              >
                {readingMode ? <ArrowLeft size={15} /> : <BookOpen size={15} />}
                {readingMode ? t("Sair do modo leitura") : t("Modo leitura")}
              </button>
            )}
            {readingMode ? (
              <>
                <ReadingFontControls {...readingFont} />
                <button
                  type="button"
                  onClick={() => void handleSpeak()}
                  className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-slate-200 px-3 py-2 text-xs font-black text-slate-600 transition hover:border-primary hover:bg-sky-50 hover:text-primary"
                >
                  <Volume2 size={15} />
                  {speaking ? t("Parar áudio") : t("Ouvir texto")}
                </button>
              </>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => void handleCopy()}
                  className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-slate-200 px-3 py-2 text-xs font-black text-slate-600 transition hover:border-primary hover:bg-sky-50 hover:text-primary"
                >
                  <Copy size={15} />
                  {copied ? 'Copiado!' : t("Copiar para Notion")}
                </button>
                {onSave && draft === null && (
                  <button
                    type="button"
                    onClick={() => setDraft(content)}
                    className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-slate-200 px-3 py-2 text-xs font-black text-slate-600 transition hover:border-primary hover:bg-sky-50 hover:text-primary"
                  >
                    <Pencil size={15} />
                    {t("Editar")}
                  </button>
                )}
                {onSave && draft !== null && (
                  <>
                    <button
                      type="button"
                      onClick={() => void handleSave()}
                      disabled={saving || !draft.trim() || overLimit}
                      className="inline-flex min-h-11 items-center gap-2 rounded-2xl bg-primary-dark px-3 py-2 text-xs font-black text-white hover:bg-primary-dark disabled:opacity-50"
                    >
                      {saving ? <Loader2 size={15} className="animate-spin" /> : <Check size={15} />}
                      {saving ? 'Salvando...' : t("Salvar")}
                    </button>
                    <button
                      type="button"
                      onClick={() => setDraft(null)}
                      className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-slate-200 px-3 py-2 text-xs font-black text-slate-600 hover:bg-slate-100"
                    >
                      {t("Cancelar")}
                    </button>
                  </>
                )}
                <button
                  type="button"
                  onClick={onRegenerate}
                  disabled={regenerating || draft !== null}
                  className="inline-flex min-h-11 items-center gap-2 rounded-2xl border border-violet-200 px-3 py-2 text-xs font-black text-violet-700 transition hover:border-violet-400 hover:bg-violet-50 disabled:opacity-50"
                >
                  {regenerating ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
                  {regenerating ? 'Gerando...' : t("Gerar de novo")}
                </button>
              </>
            )}
          </div>
          {/* Editing is easy to miss, and the sheet is the reader's to own —
              they may prefer their own wording, or one written elsewhere. */}
          {onSave && draft === null && !readingMode && (
            <p className="mt-3 rounded-2xl bg-sky-50 px-4 py-2 text-xs font-bold leading-5 text-sky-800">
              {t("Dica: toque em")} <span className="font-black">{t("Editar")}</span> {t("para escrever o resumo do seu jeito — ou colar um que você fez em outro lugar, como o ChatGPT. O que você salvar é o que passa a valer aqui e no resumo da matéria.")}
            </p>
          )}
          {progress && (
            <p className="mt-3 flex items-center gap-2 rounded-2xl bg-slate-50 px-4 py-2 text-xs font-bold text-slate-600">
              <Loader2 size={14} className="animate-spin" />
              {progress}
            </p>
          )}
          {error && (
            <p role="alert" className="mt-3 rounded-2xl bg-rose-50 px-4 py-2 text-xs font-bold text-rose-700">{error}</p>
          )}
          {speechError && (
            <p role="alert" className="mt-3 rounded-2xl bg-rose-50 px-4 py-2 text-xs font-bold text-rose-700">{speechError}</p>
          )}
        </header>

        <main
          className="min-h-0 flex-1 overflow-y-auto px-5 pt-6 pb-[calc(1.5rem_+_env(safe-area-inset-bottom))] sm:px-8 sm:pb-6 lg:px-12 lg:py-10"
          style={readingMode ? { fontSize: readingFont.fontSize } : undefined}
        >
          <article className="mx-auto w-full max-w-[72ch] break-words">
            {draft === null ? (
              content
                .split('\n')
                .map((line, index) => <SheetLine key={index} line={line} />)
            ) : (
              <>
                <p className="mb-3 rounded-2xl bg-sky-50 px-4 py-3 text-xs font-bold leading-5 text-sky-800">
                  {t("Escreva do seu jeito ou cole um resumo pronto — do ChatGPT, por exemplo. Aceita Markdown:")} <span className="font-mono">##</span> {t("para títulos e")}{' '}
                  <span className="font-mono">-</span> {t("para tópicos.")}
                </p>
                <textarea
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  rows={24}
                  aria-label={t("Editar o resumo")}
                  aria-invalid={overLimit}
                  aria-describedby="summary-length-counter"
                  className={`w-full resize-y rounded-2xl border-2 bg-white px-4 py-3 font-mono text-sm leading-relaxed text-slate-700 outline-none ${
                    overLimit ? 'border-rose-400 focus:border-rose-500' : 'border-slate-200 focus:border-primary'
                  }`}
                />
                <p
                  id="summary-length-counter"
                  role={overLimit ? 'alert' : undefined}
                  className={`mt-2 text-right text-xs font-bold ${overLimit ? 'text-rose-600' : 'text-slate-400'}`}
                >
                  {draftLength.toLocaleString('pt-BR')} / {maxLength.toLocaleString('pt-BR')} caracteres
                  {overLimit && ` — corte ${(draftLength - maxLength).toLocaleString('pt-BR')} para poder salvar`}
                </p>
              </>
            )}
          </article>
        </main>
      </div>
    </div>,
    document.body,
  );
}
