import Link from 'next/link';
import { ArrowRight } from 'lucide-react';

import type { LevelAnalysis, StudyMotivation } from '@/lib/api';
import { homeLastDays, weekdayInitial } from '@/lib/home-today';
import { t, tf } from '@/lib/i18n';
import { studyLanguageInSentence } from '@/lib/study-language';

/** The last seven days, and how the student is doing. Only numbers the account has. */
export function PerformanceCard({ motivation, level }: { motivation: StudyMotivation; level: LevelAnalysis | null }) {
  const days = homeLastDays(motivation);
  const most = Math.max(1, ...days.map((day) => day.activities));
  const total = days.reduce((sum, day) => sum + day.activities, 0);
  const toNextLevel = level && !level.is_manual_level ? level.next_level_at - level.questions_answered : 0;

  return (
    <section aria-labelledby="home-performance" className="home-panel home-performance">
      <div className="home-panel-head">
        <h2 id="home-performance" className="home-heading">{t('Seu desempenho')}</h2>
        <Link href="/dashboard" className="home-link">{t('Ver detalhes')} <ArrowRight size={16} aria-hidden /></Link>
      </div>
      <p className="home-small home-soft">{t('Últimos 7 dias')}</p>
      <div
        className="home-chart"
        role="img"
        aria-label={total === 1 ? t('1 atividade nos últimos 7 dias') : tf('{count} atividades nos últimos 7 dias', { count: total })}
      >
        {days.map((day) => (
          <span key={day.date} data-today={day.today || undefined}>
            <i style={{ height: `${Math.round((day.activities / most) * 100)}%` }} />
            {weekdayInitial(day.date)}
          </span>
        ))}
      </div>
      <dl className="home-numbers">
        <div>
          <dt>{total === 1 ? t('atividade em 7 dias') : t('atividades em 7 dias')}</dt>
          <dd>{total}</dd>
        </div>
        {level && level.questions_answered > 0 && (
          <div>
            <dt>{level.questions_answered === 1 ? t('questão em todas as matérias') : t('questões em todas as matérias')}</dt>
            <dd>{level.questions_answered}</dd>
          </div>
        )}
        {level && (
          <div>
            <dt>{tf('nível de {language}', { language: studyLanguageInSentence(level.target_language) })}</dt>
            <dd>{level.level}</dd>
          </div>
        )}
      </dl>
      <p className="home-small home-soft mt-2">{t('Atividade é cada aula, revisão, treino de questões ou simulado que você fez.')}</p>
      {level && toNextLevel > 0 && (
        <p className="home-small home-soft mt-2">
          {toNextLevel === 1
            ? tf('Falta 1 questão para o nível {level}.', { level: level.level + 1 })
            : tf('Faltam {count} questões para o nível {level}.', { count: toNextLevel, level: level.level + 1 })}
        </p>
      )}
    </section>
  );
}
