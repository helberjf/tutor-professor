'use client';

import { useState } from 'react';
import { ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react';

import type { StudyMotivation } from '@/lib/api';
import { t, tf } from '@/lib/i18n';
import { HomeRow } from './home-row';

const PER_PAGE = 5;

type Exam = StudyMotivation['exams'][number];

function ExamRows({ exams, id }: { exams: Exam[]; id?: string }) {
  return (
    <ul id={id} className="home-rows">
      {exams.map((exam) => (
        <HomeRow
          key={exam.subject_id}
          href="/dashboard#exam-dates"
          title={exam.subject_name}
          detail={tf('{done} de {total} tópicos estudados', { done: exam.topics_done, total: exam.topics_total })}
          meta={exam.days_left === 0 ? t('Hoje') : exam.days_left === 1 ? t('Amanhã') : tf('{count} dias', { count: exam.days_left })}
        />
      ))}
    </ul>
  );
}

/** The five nearest exams; the others open below them, five at a time. */
export function ExamList({ exams }: { exams: Exam[] }) {
  const [open, setOpen] = useState(false);
  const [page, setPage] = useState(1);
  const others = exams.slice(PER_PAGE);
  const pages = Math.ceil(others.length / PER_PAGE);

  return (
    <section aria-labelledby="home-exams" className="home-panel">
      <h2 id="home-exams" className="home-heading">{t('Próximas provas')}</h2>
      <ExamRows exams={exams.slice(0, PER_PAGE)} />
      {others.length > 0 && (
        <button
          type="button"
          onClick={() => { setOpen(!open); setPage(1); }}
          aria-expanded={open}
          aria-controls={open ? 'home-more-exams' : undefined}
          className="home-link mt-2"
        >
          {open ? t('Mostrar menos') : others.length === 1 ? t('Ver mais 1 prova') : tf('Ver mais {count} provas', { count: others.length })}
          <ChevronDown size={16} aria-hidden className={open ? 'rotate-180' : ''} />
        </button>
      )}
      {open && (
        <>
          <ExamRows id="home-more-exams" exams={others.slice((page - 1) * PER_PAGE, page * PER_PAGE)} />
          {pages > 1 && (
            <div className="mt-2 flex items-center justify-between gap-2">
              <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)} className="home-link disabled:pointer-events-none disabled:opacity-40">
                <ChevronLeft size={16} aria-hidden /> {t('Anterior')}
              </button>
              <p role="status" className="home-small home-soft text-center">{tf('Página {page} de {total}', { page, total: pages })}</p>
              <button type="button" disabled={page === pages} onClick={() => setPage(page + 1)} className="home-link disabled:pointer-events-none disabled:opacity-40">
                {t('Próxima')} <ChevronRight size={16} aria-hidden />
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
