'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowLeft, Loader2 } from 'lucide-react';

import { StatusCard } from '@/components/status-card';
import { useRequireAuth } from '@/hooks/use-require-auth';
import { api, type Vocabulary, type VocabularyFilter, type VocabularyWord } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { studyLanguageInSentence, studyLanguageName } from '@/lib/study-language';
import { AddWordForm, WORD_FIELD } from './_components/AddWordForm';
import { WordRow } from './_components/WordRow';

const FILTERS: Array<{ value: VocabularyFilter; label: string }> = [
  { value: 'all', label: 'Todas' },
  { value: 'hard', label: 'Difíceis' },
  { value: 'learning', label: 'Aprendendo' },
  { value: 'learned', label: 'Aprendidas' },
  { value: 'custom', label: 'Cadastradas por mim' },
];

interface Query { language?: string; filter: VocabularyFilter; q: string }

export default function WordsPage() {
  const authState = useRequireAuth();
  const [data, setData] = useState<Vocabulary | null>(null);
  const [query, setQuery] = useState<Query>({ filter: 'all', q: '' });
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const requestRef = useRef(0);

  // `after` continues the list from the last word shown; without it the list starts over.
  const load = useCallback(async (wanted: Query, after?: VocabularyWord) => {
    const request = ++requestRef.current;
    setLoading(true);
    setFailed(false);
    try {
      const page = await api.getVocabulary({ ...wanted, before_id: after?.id });
      if (request !== requestRef.current) return;
      setData((current) => (after && current ? { ...page, items: [...current.items, ...page.items] } : page));
    } catch {
      if (request === requestRef.current) setFailed(true);
    } finally {
      if (request === requestRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (authState.status === 'authenticated') void load(query);
  }, [authState.status, load, query]);

  // Searches when the typing stops, not at every letter.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setQuery((current) => (current.q === search.trim() ? current : { ...current, q: search.trim() }));
    }, 300);
    return () => window.clearTimeout(timer);
  }, [search]);

  function show(next: Query) {
    setSearch(next.q);
    setQuery(next);
  }

  /** Puts a saved word in its row and the hard count of its language in step. */
  function replaceWord(saved: VocabularyWord) {
    setData((current) => {
      const before = current?.items.find((item) => item.id === saved.id);
      if (!current || !before) return current;
      const change = Number(saved.is_hard) - Number(before.is_hard);
      return {
        ...current,
        items: current.items.map((item) => (item.id === saved.id ? saved : item)),
        languages: current.languages.map((row) => (row.language === current.language ? { ...row, hard: row.hard + change } : row)),
      };
    });
  }

  if (authState.status === 'server_missing' || (failed && !data)) {
    return (
      <StatusCard
        tone="offline"
        title={t('Não foi possível carregar suas palavras')}
        message={t('Tente novamente em instantes.')}
        primaryAction={<button type="button" onClick={() => void load(query)} className="app-button bg-primary-dark hover:bg-primary-dark">{t('Tentar de novo')}</button>}
        secondaryHref="/"
        secondaryLabel={t('Voltar ao início')}
      />
    );
  }
  if (!data) {
    return <StatusCard tone="loading" title={t('Abrindo suas palavras')} message={t('Contando o que você já aprendeu.')} secondaryHref="/" secondaryLabel={t('Voltar ao início')} />;
  }

  // The language studied now is always there, even before its first word.
  const languages = data.languages.some((row) => row.language === data.study_language)
    ? data.languages
    : [{ language: data.study_language, total: 0, learned: 0, hard: 0 }, ...data.languages];
  const selected = query.language ?? data.study_language;
  const narrowed = query.filter !== 'all' || query.q !== '';

  return (
    <main className="min-h-screen px-4 py-6 md:px-8 md:py-10">
      <div className="mx-auto max-w-3xl space-y-5">
        <Link href="/" className="inline-flex min-h-11 items-center gap-2 text-sm font-bold text-primary-dark"><ArrowLeft size={18} aria-hidden /> {t('Voltar')}</Link>
        <div>
          <h1 className="text-3xl font-black text-slate-800 md:text-4xl">{t('Minhas palavras')}</h1>
          <p className="mt-2 text-base font-semibold text-slate-600">
            {tf('Uma palavra conta como aprendida depois de {count} acertos seguidos na revisão. As difíceis aparecem mais.', { count: data.learned_streak })}
          </p>
        </div>

        <ul aria-label={t('Palavras aprendidas por idioma')} className="grid gap-3 sm:grid-cols-2">
          {languages.map((row) => {
            const current = row.language === selected;
            const percent = row.total ? Math.round((row.learned / row.total) * 100) : 0;
            return (
              <li key={row.language}>
                <button
                  type="button"
                  aria-pressed={current}
                  onClick={() => show({ language: row.language, filter: 'all', q: '' })}
                  className={`w-full rounded-[1.6rem] border-2 bg-white/95 p-4 text-left ${current ? 'border-primary' : 'border-slate-100'}`}
                >
                  <span className="block text-sm font-bold text-slate-600">{studyLanguageName(row.language)}</span>
                  <span className="mt-1 block text-slate-800">
                    <strong className="text-3xl font-black">{row.learned}</strong>{' '}
                    <span className="text-sm font-semibold text-slate-600">{tf('de {total} palavras aprendidas', { total: row.total })}</span>
                  </span>
                  <span aria-hidden className="mt-2 block h-2.5 overflow-hidden rounded-full bg-slate-100">
                    <span className="block h-full rounded-full bg-primary-dark" style={{ width: `${percent}%` }} />
                  </span>
                  <span className="mt-2 block text-sm font-semibold text-slate-600">
                    {row.hard === 1 ? t('1 difícil') : tf('{count} difíceis', { count: row.hard })}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>

        {selected !== data.study_language && (
          <p className="rounded-2xl bg-amber-50 px-4 py-3 text-sm font-bold text-amber-800">
            {tf('Agora você estuda {language}, e as revisões seguem esse idioma. Estas palavras voltam quando você trocar em Minha conta.', { language: studyLanguageInSentence(data.study_language) })}
          </p>
        )}

        <AddWordForm
          language={selected}
          onAdded={(_, language) => show({ language, filter: 'all', q: '' })}
          onDuplicate={(word, language) => show({ language, filter: 'all', q: word })}
        />

        <section aria-labelledby="word-list-title" className="space-y-3">
          <h2 id="word-list-title" className="text-xl font-black text-slate-800">
            {tf('Lista de {language}', { language: studyLanguageInSentence(data.language) })}
          </h2>
          <label className="block text-sm font-bold text-slate-700">
            {t('Buscar palavra ou tradução')}
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} maxLength={120} className={WORD_FIELD} />
          </label>
          <div role="group" aria-label={t('Mostrar')} className="flex flex-wrap gap-2">
            {FILTERS.map(({ value, label }) => (
              <button
                key={value}
                type="button"
                aria-pressed={query.filter === value}
                onClick={() => setQuery((current) => ({ ...current, filter: value }))}
                className={`min-h-11 rounded-full px-4 text-sm font-bold ${query.filter === value ? 'bg-primary-dark text-white' : 'border-2 border-slate-200 text-slate-600'}`}
              >
                {t(label)}
              </button>
            ))}
          </div>

          {failed && <p role="alert" className="text-sm font-bold text-rose-700">{t('Não foi possível carregar suas palavras')}. {t('Tente novamente em instantes.')}</p>}

          {data.items.length === 0 && !loading ? (
            <p className="rounded-2xl border-2 border-dashed border-slate-200 p-6 text-center text-base font-semibold text-slate-600">
              {narrowed ? t('Nenhuma palavra encontrada.') : t('Nenhuma palavra ainda. Conclua uma lição ou cadastre a primeira acima.')}
            </p>
          ) : (
            <ul aria-label={t('Palavras')} aria-busy={loading} className="space-y-2">
              {data.items.map((word) => (
                <WordRow key={word.id} word={word} learnedStreak={data.learned_streak} onChange={replaceWord} onDelete={() => void load(query)} />
              ))}
            </ul>
          )}
          {data.has_more && (
            <button type="button" onClick={() => void load(query, data.items.at(-1))} disabled={loading} className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-2xl border-2 border-slate-200 text-base font-bold text-slate-700">
              {loading && <Loader2 size={18} className="animate-spin" aria-hidden />} {t('Ver mais')}
            </button>
          )}
        </section>
      </div>
    </main>
  );
}
