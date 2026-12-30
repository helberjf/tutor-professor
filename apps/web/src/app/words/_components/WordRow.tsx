'use client';

import { useState, type FormEvent } from 'react';
import { Pencil, Trash2 } from 'lucide-react';

import { useConfirm } from '@/components/confirm-dialog';
import { HardWordToggle } from '@/components/hard-word-toggle';
import { api, type VocabularyWord } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { WORD_FIELD } from './AddWordForm';

interface WordRowProps {
  word: VocabularyWord;
  learnedStreak: number;
  onChange: (word: VocabularyWord) => void;
  onDelete: (word: VocabularyWord) => void;
}

function statusText(word: VocabularyWord, learnedStreak: number) {
  if (word.status === 'learned') return t('Aprendida');
  if (word.status === 'new') return t('Ainda não revisada');
  return tf('Aprendendo: {streak} de {target} acertos seguidos', { streak: word.streak, target: learnedStreak });
}

const ICON_BUTTON = 'inline-flex h-11 w-11 items-center justify-center rounded-full border-2 border-slate-200 text-slate-600 transition';

export function WordRow({ word, learnedStreak, onChange, onDelete }: WordRowProps) {
  const confirm = useConfirm();
  const [draft, setDraft] = useState<{ word: string; translation: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await action();
    } catch (err) {
      setError(err instanceof Error ? t(err.message) : t('Não foi possível salvar. Tente de novo.'));
    } finally {
      setBusy(false);
    }
  }

  function save(event: FormEvent) {
    event.preventDefault();
    if (!draft || busy) return;
    void run(async () => {
      onChange(await api.updateWord(word.id, { word_en: draft.word, word_pt: draft.translation }));
      setDraft(null);
    });
  }

  async function remove() {
    const confirmed = await confirm.ask({
      title: tf('Excluir "{word}"?', { word: word.word_en }),
      message: t('A palavra sai da lista e das revisões, junto com os acertos dela.'),
      confirmLabel: t('Excluir'),
      danger: true,
    });
    if (!confirmed) return;
    void run(async () => {
      await api.deleteWord(word.id);
      onDelete(word);
    });
  }

  return (
    <li className="rounded-2xl border-2 border-slate-100 bg-white/95 p-4">
      {draft ? (
        <form onSubmit={save} className="grid gap-3 sm:grid-cols-2">
          <label className="block text-sm font-bold text-slate-700">
            {t('Palavra ou expressão')}
            <input autoFocus value={draft.word} onChange={(event) => setDraft({ ...draft, word: event.target.value })} required maxLength={120} className={WORD_FIELD} />
          </label>
          <label className="block text-sm font-bold text-slate-700">
            {t('Tradução')}
            <input value={draft.translation} onChange={(event) => setDraft({ ...draft, translation: event.target.value })} required maxLength={200} className={WORD_FIELD} />
          </label>
          <div className="flex gap-2 sm:col-span-2">
            <button type="submit" disabled={busy} className="min-h-11 rounded-full bg-primary-dark px-5 text-sm font-bold text-white">{t('Salvar')}</button>
            <button type="button" onClick={() => { setDraft(null); setError(''); }} className="min-h-11 rounded-full border-2 border-slate-200 px-5 text-sm font-bold text-slate-600">{t('Cancelar')}</button>
          </div>
        </form>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="min-w-0 flex-1 basis-56">
            <p className="break-words text-lg font-black leading-snug text-slate-800">{word.word_en}</p>
            <p className="break-words text-base font-semibold text-slate-600">{word.word_pt}</p>
            <p className={`mt-1 text-sm font-semibold ${word.status === 'learned' ? 'text-emerald-700' : 'text-slate-600'}`}>
              {statusText(word, learnedStreak)}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <HardWordToggle id={word.id} word={word.word_en} isHard={word.is_hard} onChange={onChange} />
            {word.is_custom && (
              <>
                <button type="button" onClick={() => setDraft({ word: word.word_en, translation: word.word_pt })} disabled={busy} aria-label={tf('Editar: {word}', { word: word.word_en })} className={`${ICON_BUTTON} hover:border-primary hover:text-primary`}>
                  <Pencil size={18} aria-hidden />
                </button>
                <button type="button" onClick={() => void remove()} disabled={busy} aria-label={tf('Excluir: {word}', { word: word.word_en })} className={`${ICON_BUTTON} hover:border-rose-300 hover:text-rose-700`}>
                  <Trash2 size={18} aria-hidden />
                </button>
              </>
            )}
          </div>
        </div>
      )}
      {error && <p role="alert" className="mt-2 text-sm font-bold text-rose-700">{error}</p>}
    </li>
  );
}
