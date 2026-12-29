'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import { BookOpen, ChevronDown } from 'lucide-react';

import type { StudyMotivation } from '@/lib/api';
import { homeSubjects, searchable } from '@/lib/home-today';
import { t, tf } from '@/lib/i18n';
import { HomeTile, type HomeTone } from './feature-grid';
import { HomeRow } from './home-row';

const VISIBLE = 3;
const TONES: HomeTone[] = ['sky', 'violet', 'teal', 'orange'];

/** The last three subjects studied in short rows; the rest by search or on request. */
export function SubjectList({ motivation }: { motivation: StudyMotivation | null }) {
  const [query, setQuery] = useState('');
  const [all, setAll] = useState(false);
  const subjects = useMemo(() => homeSubjects(motivation), [motivation]);
  const wanted = searchable(query);
  const found = wanted ? subjects.filter((subject) => searchable(subject.name).includes(wanted)) : subjects;
  const shown = all || wanted ? found : found.slice(0, VISIBLE);

  return (
    <section aria-labelledby="home-subjects" className="home-panel">
      <div className="home-panel-head">
        <h2 id="home-subjects" className="home-heading">{t('Suas matérias')}</h2>
        <Link href="/study?tab=diverse" className="home-link">{t('Abrir matérias')}</Link>
      </div>
      {subjects.length > VISIBLE && (
        <label className="home-small mt-2 block">
          {t('Buscar matéria')}
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={tf('Entre as suas {count} matérias', { count: subjects.length })}
            className="home-field"
          />
        </label>
      )}
      <ul className="home-rows home-subject-rows">
        {shown.map((subject) => (
          <HomeRow
            key={subject.id}
            href={subject.href}
            title={subject.name}
            detail={subject.detail}
            meta={subject.progress}
            icon={<HomeTile icon={BookOpen} tone={TONES[subject.id % TONES.length]} />}
          />
        ))}
        {subjects.length === 0 && (
          <HomeRow
            href="/study?tab=diverse"
            title={t('Criar a primeira matéria')}
            detail={t('Escreva um tema e a IA monta a aula')}
          />
        )}
      </ul>
      <p role="status" className="home-small home-soft">
        {wanted && found.length === 0 ? <span className="mt-4 block">{tf('Nenhuma matéria com “{name}”.', { name: query.trim() })}</span> : null}
      </p>
      {!wanted && found.length > VISIBLE && (
        <button type="button" onClick={() => setAll((value) => !value)} aria-expanded={all} className="home-link mt-2">
          {all ? t('Mostrar menos') : tf('Ver todas as {count}', { count: found.length })}
          <ChevronDown size={16} aria-hidden className={all ? 'rotate-180' : ''} />
        </button>
      )}
    </section>
  );
}
