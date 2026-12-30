'use client';

import { useRef, useState, type FormEvent } from 'react';
import { Loader2, Plus } from 'lucide-react';

import { ApiError, api, type VocabularyWord } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { STUDY_LANGUAGES, studyLanguageName } from '@/lib/study-language';

export const WORD_FIELD = 'mt-1 min-h-12 w-full rounded-2xl border-2 border-slate-200 bg-white px-4 text-base font-semibold text-slate-800 outline-none focus:border-primary';

interface AddWordFormProps {
  /** The language on the screen, offered first. */
  language: string;
  onAdded: (word: VocabularyWord, language: string) => void;
  /** The word is already there: the list shows which one. */
  onDuplicate: (word: string, language: string) => void;
}

export function AddWordForm({ language, onAdded, onDuplicate }: AddWordFormProps) {
  const [word, setWord] = useState('');
  const [translation, setTranslation] = useState('');
  const [chosenLanguage, setChosenLanguage] = useState('');
  const [isHard, setIsHard] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ text: string; failed: boolean } | null>(null);
  const wordInput = useRef<HTMLInputElement>(null);

  const target = chosenLanguage || language;
  const options = STUDY_LANGUAGES.includes(language) ? STUDY_LANGUAGES : [language, ...STUDY_LANGUAGES];

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (saving) return;
    setSaving(true);
    setMessage(null);
    try {
      const saved = await api.addWord({ word_en: word, word_pt: translation, language: target, is_hard: isHard });
      setWord('');
      setTranslation('');
      setIsHard(false);
      setChosenLanguage('');
      setMessage({ text: tf('"{word}" entrou na sua lista.', { word: saved.word_en }), failed: false });
      onAdded(saved, target);
      // Ready for the next one: people add words in a row.
      wordInput.current?.focus();
    } catch (err) {
      setMessage({ text: err instanceof Error ? t(err.message) : t('Não foi possível salvar. Tente de novo.'), failed: true });
      if (err instanceof ApiError && err.status === 409) onDuplicate(word.trim(), target);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={(event) => void submit(event)} aria-labelledby="add-word-title" className="rounded-[1.6rem] border-2 border-slate-100 bg-white/95 p-4 sm:p-6">
      <h2 id="add-word-title" className="text-xl font-black text-slate-800">{t('Cadastrar palavra')}</h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <label className="block text-sm font-bold text-slate-700">
          {t('Palavra ou expressão')}
          <input ref={wordInput} value={word} onChange={(event) => setWord(event.target.value)} required maxLength={120} autoComplete="off" autoCapitalize="none" className={WORD_FIELD} />
        </label>
        <label className="block text-sm font-bold text-slate-700">
          {t('Tradução')}
          <input value={translation} onChange={(event) => setTranslation(event.target.value)} required maxLength={200} autoComplete="off" autoCapitalize="none" className={WORD_FIELD} />
        </label>
        <label className="block text-sm font-bold text-slate-700">
          {t('Idioma')}
          <select value={target} onChange={(event) => setChosenLanguage(event.target.value)} className={WORD_FIELD}>
            {options.map((value) => <option key={value} value={value}>{studyLanguageName(value)}</option>)}
          </select>
        </label>
        <label className="flex min-h-12 items-center gap-3 self-end text-sm font-bold text-slate-700">
          <input type="checkbox" checked={isHard} onChange={(event) => setIsHard(event.target.checked)} className="h-5 w-5 shrink-0" />
          {t('É difícil: quero ver mais nas revisões')}
        </label>
      </div>
      <button type="submit" disabled={saving || !word.trim() || !translation.trim()} className="app-button mt-4 w-full gap-2 bg-primary-dark hover:bg-primary-dark sm:w-auto">
        {saving ? <Loader2 size={18} className="animate-spin" aria-hidden /> : <Plus size={18} aria-hidden />}
        {t('Cadastrar palavra')}
      </button>
      {message && (
        <p role={message.failed ? 'alert' : 'status'} className={`mt-3 break-words text-sm font-bold ${message.failed ? 'text-rose-700' : 'text-emerald-700'}`}>
          {message.text}
        </p>
      )}
    </form>
  );
}
