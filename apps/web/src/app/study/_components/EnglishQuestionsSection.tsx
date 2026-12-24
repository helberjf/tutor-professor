'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { ClipboardList, Loader2, SpellCheck2 } from 'lucide-react';

import { StudyQuestionsPanel } from '@/components/questions/StudyQuestionsPanel';
import { api, type LessonSummary } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { lessonTitle, studyLanguageInSentence } from '@/lib/study-language';

// Keys the saved questions in the database, so it stays the same whatever the
// language studied or the language on screen.
const SUBJECT_NAME = "Inglês";

/**
 * "Modo questões" for English: pick one of the child's lessons and practise a
 * simulado built from it. Lessons are the only stable English topic, so the
 * lesson id is what the saved questions are keyed by.
 */
export function EnglishQuestionsSection({ studyLanguage, mode = 'all' }: { studyLanguage: string; mode?: 'all' | 'grammar' }) {
  const language = studyLanguageInSentence(studyLanguage);
  const [lessons, setLessons] = useState<LessonSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  // A flag rather than the message: the message names the language, which can
  // arrive after the lessons failed to load.
  const [loadFailed, setLoadFailed] = useState(false);
  const [reloadNonce, setReloadNonce] = useState(0);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      setLoadFailed(false);
      try {
        const loaded = await api.getAllLessons();
        if (!active) return;
        setLessons(loaded);
        setSelectedId((current) => loaded.some((lesson) => lesson.id === current) ? current : loaded[0]?.id ?? null);
      } catch {
        if (active) setLoadFailed(true);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [reloadNonce]);

  const selected = lessons.find((lesson) => lesson.id === selectedId) ?? null;

  return (
    <div className="space-y-6">
    {mode === 'all' && <section id="english-questions" className="app-surface scroll-mt-24 border-sky-100 p-5 md:p-7">
      <div className="flex items-center gap-2">
        <ClipboardList size={18} className="text-sky-600" />
        <h2 className="text-xl font-black text-slate-800">{t("Modo questões")}</h2>
      </div>
      <p className="mt-1 text-sm font-bold text-slate-500">
        {t("Escolha uma lição e faça um simulado de múltipla escolha sobre ela.")}
      </p>

      {loading ? (
        <p className="mt-5 inline-flex items-center gap-2 text-sm font-bold text-slate-500">
          <Loader2 className="animate-spin" size={16} /> {t("Carregando lições")}
        </p>
      ) : loadFailed ? (
        <p role="alert" className="mt-5 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">
          {tf("Não foi possível carregar as lições de {language}.", { language })}
        </p>
      ) : lessons.length === 0 ? (
        <p className="mt-5 rounded-2xl bg-slate-50 px-4 py-3 text-sm font-bold text-slate-500">
          {tf("Nenhuma lição de {language} ainda. Gere uma lição para poder montar o simulado.", { language })}
        </p>
      ) : (
        <div className="mt-5 space-y-4">
          <label className="block">
            <span className="text-sm font-black text-slate-700">{t("Lição")}</span>
            <select
              value={selectedId ?? ''}
              onChange={(event) => setSelectedId(Number(event.target.value) || null)}
              className="mt-2 min-h-12 w-full rounded-2xl border-2 border-slate-200 bg-white px-4 text-sm font-black text-slate-700 outline-none transition focus:border-primary"
            >
              {lessons.map((lesson) => (
                <option key={lesson.id} value={lesson.id}>
                  {lessonTitle(lesson.title)}
                </option>
              ))}
            </select>
          </label>

          {selected && (
            <StudyQuestionsPanel
              key={selected.id}
              tone="sky"
              target={{
                area: 'english',
                subject_name: SUBJECT_NAME,
                topic_key: String(selected.id),
                topic_title: selected.title,
              }}
              emptyHint={t("Gere questões de múltipla escolha a partir desta lição para fazer o simulado.")}
            />
          )}
        </div>
      )}
    </section>}

    <section id="english-grammar" className="app-surface scroll-mt-24 border-violet-100 p-5 md:p-7">
      <div className="flex items-center gap-2">
        <SpellCheck2 size={18} className="text-violet-600" />
        <h2 className="text-xl font-black text-slate-800">{t("Modo gramática")}</h2>
      </div>
      <p className="mt-1 text-sm font-bold text-slate-500">
        {t("Escolha uma lição e treine as estruturas das 3 frases do dia.")}
      </p>

      {loading ? (
        <p className="mt-5 inline-flex items-center gap-2 text-sm font-bold text-slate-500">
          <Loader2 className="animate-spin" size={16} /> {t("Carregando lições")}
        </p>
      ) : loadFailed ? (
        <div role="alert" className="mt-5 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">
          <p>{tf("Não foi possível carregar as lições de {language}.", { language })}</p>
          <button type="button" onClick={() => setReloadNonce((value) => value + 1)}
            className="mt-3 min-h-11 rounded-xl border-2 border-rose-300 px-4 hover:bg-rose-100">
            {t("Tentar novamente")}
          </button>
        </div>
      ) : lessons.length === 0 ? (
        <div className="mt-5 rounded-2xl bg-slate-50 px-4 py-3 text-sm font-bold text-slate-500">
          <p>{tf("Nenhuma lição de {language} ainda. Gere uma lição para poder praticar gramática.", { language })}</p>
          <Link href="/lesson" className="mt-3 inline-flex min-h-11 items-center rounded-xl bg-primary-dark px-4 text-white hover:bg-primary">
            {t("Abrir página de lições")}
          </Link>
        </div>
      ) : (
        <div className="mt-5 space-y-4">
          <label className="block">
            <span className="text-sm font-black text-slate-700">{t("Lição")}</span>
            <select
              value={selectedId ?? ''}
              onChange={(event) => setSelectedId(Number(event.target.value) || null)}
              className="mt-2 min-h-12 w-full rounded-2xl border-2 border-slate-200 bg-white px-4 text-sm font-black text-slate-700 outline-none transition focus:border-primary"
            >
              {lessons.map((lesson) => (
                <option key={lesson.id} value={lesson.id}>
                  {lessonTitle(lesson.title)}
                </option>
              ))}
            </select>
          </label>

          {selected && (
            <StudyQuestionsPanel
              key={`grammar-${selected.id}`}
              tone="sky"
              target={{
                area: 'english',
                // Identifica a materia no banco: tem de ser a mesma string para todo
                // mundo, ou o mesmo assunto vira dois conforme o idioma da tela.
                subject_name: 'Inglês - Gramática',
                topic_key: `grammar:${selected.id}`,
                topic_title: `Gramática: ${selected.title}`,
              }}
              emptyHint={t("Gere questões focadas em gramática a partir desta lição.")}
              generationContext={t("Crie questões focadas em gramática, estrutura das frases, ordem das palavras, tempos verbais e padrões de uso presentes nesta lição.")}
            />
          )}
        </div>
      )}
    </section>
    </div>
  );
}
