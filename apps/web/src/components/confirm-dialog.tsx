'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';

import { t } from '@/lib/i18n';

interface ConfirmRequest {
  title: string;
  message: string;
  /** What the button does, as a verb: "Excluir", "Gerar aula". */
  confirmLabel: string;
  cancelLabel?: string;
  danger?: boolean;
  /** A notice has one button and nothing to cancel. */
  notice?: boolean;
}

interface Confirm {
  /** Opens the question; true when the person confirms. */
  ask: (request: ConfirmRequest) => Promise<boolean>;
  /** Closes an open question, answering no. */
  dismiss: () => void;
}

const ConfirmContext = createContext<Confirm>({ ask: () => Promise.resolve(false), dismiss: () => undefined });

/** The app's own question before something is deleted, published or paid for. */
export function useConfirm(): Confirm {
  const confirm = useContext(ConfirmContext);
  // Leaving the screen that asked answers no.
  useEffect(() => confirm.dismiss, [confirm]);
  return confirm;
}

export function ConfirmProvider({ children }: { children: ReactNode }) {
  const [request, setRequest] = useState<ConfirmRequest | null>(null);
  const answer = useRef<((value: boolean) => void) | null>(null);

  const settle = useCallback((value: boolean) => {
    answer.current?.(value);
    answer.current = null;
    setRequest(null);
  }, []);

  const confirm = useMemo<Confirm>(() => ({
    ask: (next) => new Promise<boolean>((resolve) => {
      answer.current?.(false);
      answer.current = resolve;
      setRequest(next);
    }),
    dismiss: () => settle(false),
  }), [settle]);

  return (
    <ConfirmContext.Provider value={confirm}>
      {children}
      {request && <ConfirmDialog key={request.title} request={request} onAnswer={settle} />}
    </ConfirmContext.Provider>
  );
}

function ConfirmDialog({ request, onAnswer }: { request: ConfirmRequest; onAnswer: (value: boolean) => void }) {
  const dialog = useRef<HTMLDialogElement>(null);

  // showModal puts it above every other sheet and keeps the focus inside.
  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => element?.close();
  }, []);

  return (
    <dialog
      ref={dialog}
      aria-labelledby="confirm-title"
      aria-describedby="confirm-message"
      onCancel={(event) => { event.preventDefault(); onAnswer(false); }}
      onClick={(event) => { if (event.target === event.currentTarget) onAnswer(false); }}
      className="dialog-sheet m-auto max-h-[85dvh] w-[min(28rem,calc(100vw-2rem))] overflow-hidden rounded-3xl border border-[var(--line-soft)] p-0 backdrop:bg-slate-950/60"
    >
      <div className="flex max-h-[85dvh] flex-col">
        <h2 id="confirm-title" className="break-words px-6 pt-6 text-xl font-black text-slate-800">{request.title}</h2>
        <p id="confirm-message" className="min-h-0 overflow-y-auto whitespace-pre-line break-words px-6 py-3 text-base font-medium leading-6 text-slate-600">{request.message}</p>
        <div className="flex flex-wrap-reverse gap-3 px-6 pb-6 pt-2">
          {!request.notice && (
            <button type="button" onClick={() => onAnswer(false)} className="min-h-12 flex-1 whitespace-nowrap rounded-2xl border-2 border-slate-200 px-4 font-black text-slate-700 active:scale-[0.98]">
              {request.cancelLabel ?? t('Cancelar')}
            </button>
          )}
          <button
            type="button"
            onClick={() => onAnswer(true)}
            className={`min-h-12 flex-1 whitespace-nowrap rounded-2xl px-4 font-black text-white active:scale-[0.98] ${request.danger ? 'bg-rose-700' : 'bg-primary-dark'}`}
          >
            {request.confirmLabel}
          </button>
        </div>
      </div>
    </dialog>
  );
}
