'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';

import { api, type LevelAnalysis, type Progress, type VocabularyLanguage } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { studyLanguageName } from '@/lib/study-language';

/** The level in the language, how far the next one is, and what was learned. */
export function LevelProgressCard() {
  const [progress, setProgress] = useState<Progress | null>(null);
  const [level, setLevel] = useState<LevelAnalysis | null>(null);
  const [languages, setLanguages] = useState<VocabularyLanguage[]>([]);

  useEffect(() => {
    let cancelled = false;
    api.getProgress().then((data) => { if (!cancelled) setProgress(data); }).catch(() => undefined);
    api.getChildLevel().then((data) => { if (!cancelled) setLevel(data); }).catch(() => undefined);
    api.getVocabulary({ limit: 0 }).then((data) => { if (!cancelled) setLanguages(data.languages); }).catch(() => undefined);
    return () => { cancelled = true; };
  }, []);

  if (!progress) return null;
  const next = getLevelProgress(progress, level);

  return (
    <section aria-label={t('Progresso do aluno')} className="rounded-[1.6rem] border-2 border-slate-100 bg-white/95 p-4 sm:p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-xl font-black text-slate-800" title={level?.label}>
          {tf('Nível {level}', { level: level?.level ?? progress.current_level })}
        </h2>
        {next && (
          <p className="text-sm font-semibold text-slate-600">
            {tf('{learned} de {target} questões para o nível {next}', { learned: next.answered, target: next.target, next: next.nextLevel })}
          </p>
        )}
      </div>
      {next && (
        <div
          className="mt-2 h-2.5 overflow-hidden rounded-full bg-slate-100"
          role="progressbar"
          aria-valuenow={next.percent}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={tf('Progresso para o nível {level}', { level: next.nextLevel })}
        >
          <div className="h-full rounded-full bg-primary-dark" style={{ width: `${next.percent}%` }} />
        </div>
      )}
      {languages.length > 0 && (
        <ul aria-label={t('Palavras aprendidas por idioma')} className="mt-3 space-y-1">
          {languages.map((row) => (
            <li key={row.language} className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm font-semibold text-slate-600">
              <span>{studyLanguageName(row.language)}</span>
              <span><strong className="text-slate-800">{row.learned}</strong> {tf('de {total} palavras aprendidas', { total: row.total })}</span>
            </li>
          ))}
        </ul>
      )}
      <Link href="/words" className="mt-2 inline-flex min-h-11 items-center text-sm font-bold text-primary-dark underline underline-offset-2">
        {t('Ver minhas palavras')}
      </Link>
      <p className="mt-1 text-sm font-semibold text-slate-600">
        {progress.themes_completed === 1 ? t('1 tema concluído') : tf('{count} temas concluídos', { count: progress.themes_completed })}
      </p>
    </section>
  );
}

/** Null at the top level, or when an older backend gives no target. */
function getLevelProgress(progress: Progress, level: LevelAnalysis | null) {
  if (!level || !Number.isFinite(level.next_level_at) || level.next_level_at <= 0) return null;
  const answered = level.questions_answered ?? progress.vocabulary_learned;
  return {
    answered,
    target: level.next_level_at,
    nextLevel: level.level + 1,
    percent: Math.max(0, Math.min(100, Math.round((answered / level.next_level_at) * 100))),
  };
}
