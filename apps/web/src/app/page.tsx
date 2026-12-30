'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import {
  ArrowRight, BarChart3, BookA, BookMarked, Bot, Brain, CalendarDays, Check, ClipboardList, Code2, Flame, HelpCircle,
  Languages, Library, NotebookPen, Play, Sparkles, Target, Trophy, Zap,
} from 'lucide-react';

import { BrandLogo } from '@/components/brand-logo';
import { DemoButton } from '@/components/demo-access';
import { HomeBottomNav } from '@/components/home/bottom-nav';
import { ContinueCard } from '@/components/home/continue-card';
import { FeatureGrid, type HomeFeature } from '@/components/home/feature-grid';
import { HomeFocusTimer } from '@/components/home/focus-timer';
import { GoalCard } from '@/components/home/goal-card';
import { HomeRow } from '@/components/home/home-row';
import { PerformanceCard } from '@/components/home/performance-card';
import { SubjectList } from '@/components/home/subject-list';
import { PublicLanding } from '@/components/public-landing';
import { SiteFooter } from '@/components/site-footer';
import { ApiError, api, hasStoredSession, type LevelAnalysis, type StudyMotivation, type StudyResume, type StudySessionState } from '@/lib/api';
import { getApiConnectionDetails, refreshRuntimeBackendConfig, subscribeToApiBaseUrlChange } from '@/lib/api-config';
import { homeHeadline } from '@/lib/home-today';
import { t, tf } from '@/lib/i18n';
import { languageScreenName, studyLanguageNativeName } from '@/lib/study-language';

type HomeStatus = 'loading' | 'authenticated' | 'unauthenticated' | 'server_missing';
type HomeProgress = Awaited<ReturnType<typeof api.getProgress>>;

export default function HomePage() {
  const [firstName, setFirstName] = useState('');
  const [progress, setProgress] = useState<HomeProgress | null>(null);
  // undefined while it loads, null when the server did not answer.
  const [motivation, setMotivation] = useState<StudyMotivation | null | undefined>(undefined);
  const [level, setLevel] = useState<LevelAnalysis | null>(null);
  // What is still open in the study queue, so the first screen can offer to
  // continue it instead of asking the student to find their way back to it.
  const [sessionState, setSessionState] = useState<StudySessionState | null>(null);
  const [studyResume, setStudyResume] = useState<StudyResume | null>(null);
  const [status, setStatus] = useState<HomeStatus>('loading');
  const [oneTapHome, setOneTapHome] = useState(false);
  const [codingEnabled, setCodingEnabled] = useState(false);
  const [connection, setConnection] = useState(() => getApiConnectionDetails());

  useEffect(() => {
    const syncConnection = () => setConnection(getApiConnectionDetails());
    syncConnection();
    void refreshRuntimeBackendConfig().then(syncConnection);
    return subscribeToApiBaseUrlChange(syncConnection);
  }, []);

  useEffect(() => {
    if (connection.source === 'missing') {
      setStatus('server_missing');
      return;
    }

    // Somebody who never signed in here is a visitor: show the page now instead
    // of after the server answers, which on a cold start takes seconds.
    setStatus(hasStoredSession() ? 'loading' : 'unauthenticated');
    api
      .getUserMe()
      .then((profile) => {
        setFirstName(profile.first_name.trim().split(/\s+/)[0]);
        setOneTapHome(profile.experiments?.includes('one_tap_home') ?? false);
        setCodingEnabled(profile.modules?.coding === true);
        // Heavier than the rest, so the headline and the button do not wait for it.
        api.getStudyMotivation().then(setMotivation).catch(() => setMotivation(null));
        return Promise.all([
          api.getProgress().catch(() => null),
          api.getChildLevel().catch(() => null),
          // Reading the queue state creates nothing, so it is safe on load.
          api.getStudySessionState().catch(() => null),
          // The server bookmark works across devices and may point outside the queue.
          api.getStudyResume().catch(() => null),
        ]).then(([progressData, levelData, queueState, resumeData]) => {
          setProgress(progressData);
          setLevel(levelData);
          setSessionState(queueState);
          setStudyResume(resumeData);
          setStatus('authenticated');
        });
      })
      .catch((err) => {
        if (err instanceof ApiError && err.code === 'unconfigured') {
          setStatus('server_missing');
        } else if (err instanceof ApiError && err.code === 'offline') {
          setStatus('server_missing');
        } else {
          // 401 or other → not authenticated
          setStatus('unauthenticated');
        }
      });
  }, [connection.source]);

  const serverMissing = status === 'server_missing';
  const isAuthenticated = status === 'authenticated';
  const isUnauthenticated = status === 'unauthenticated';
  // Only a missing server (or a status we do not know yet) makes a card dead.
  // Being logged out does not: the card sends you through the login and brings
  // you back to it, which beats a card that looks fine and does nothing.
  const cardsDisabled = serverMissing || status === 'loading';
  const cardHref = (href: string) =>
    isUnauthenticated ? `/login?next=${encodeURIComponent(href)}` : href;
  const hasOpenSession = Boolean(sessionState?.has_session && sessionState.remaining > 0);
  const savedDestination = getResumeDestination(studyResume, sessionState);
  // An open session already is the "Continuar" button.
  const oneTap = oneTapHome && !hasOpenSession;
  const resumeDestination = oneTap ? null : savedDestination;
  const nextStep = oneTap
    ? { href: '/session', title: t('Estudar agora'), label: t('Treino do dia: revisões e questões, uma por vez') }
    : sessionState?.lesson_pending
      ? { href: '/lesson', title: t('Começar a lição de hoje'), label: '' }
      : null;
  const headline = homeHeadline({ state: sessionState, resume: studyResume, level, motivation });
  const pendingQuestions = sessionState?.pending_questions ?? 0;
  const dueReview = sessionState?.due_review ?? 0;
  const exams = (motivation?.exams ?? []).filter((exam) => exam.days_left >= 0);
  const difficultWords = progress?.difficult_words ?? [];
  const streak = progress?.study_streak_count ?? 0;

  const studyLanguage = level?.target_language;
  const review: HomeFeature = {
    href: cardHref('/review'), title: languageScreenName('/review', studyLanguage), detail: t('Pratique o que aprendeu'), icon: Brain, tone: 'emerald',
    badge: dueReview > 0 ? tf('{count} para revisar', { count: dueReview }) : null,
  };
  const exam: HomeFeature = { href: cardHref('/exams'), title: t('Simulados'), detail: t('Teste o que você estudou, com gabarito'), icon: Trophy, tone: 'violet' };
  const questions: HomeFeature = {
    href: cardHref('/quiz'), title: languageScreenName('/quiz', studyLanguage), detail: t('Responda e veja a explicação'), icon: ClipboardList, tone: 'sky',
  };
  const tutor: HomeFeature = { href: cardHref('/chat'), title: languageScreenName('/chat', studyLanguage), detail: t('Tire dúvidas a qualquer hora'), icon: Bot, tone: 'rose' };
  const subjects: HomeFeature = { href: cardHref('/study?tab=diverse'), title: t('Matérias'), detail: t('Qualquer assunto: escreva o tema e a IA cria as aulas'), icon: Library, tone: 'indigo' };
  const language: HomeFeature = {
    href: cardHref('/lesson'), title: isAuthenticated ? studyLanguageNativeName(studyLanguage) : t('Idiomas'),
    detail: t('Aprenda as frases de hoje'), icon: Languages, tone: 'rose',
    badge: level ? tf('Nível {level}', { level: level.level }) : null,
  };
  const quickReview: HomeFeature = { href: cardHref('/quick-review'), title: languageScreenName('/quick-review', studyLanguage), detail: t('Relembre palavras em segundos'), icon: Zap, tone: 'amber' };
  const studyLog: HomeFeature = { href: cardHref('/study-log'), title: t('Controle de estudos'), detail: t('Registre o que estudou e revise pelas fichas'), icon: NotebookPen, tone: 'orange' };
  const otherFeatures: HomeFeature[] = [
    ...(codingEnabled
      ? [{ href: cardHref('/study?tab=coding'), title: t('Programação'), detail: t('Aulas, exercícios e flashcards de código'), icon: Code2, tone: 'slate' } satisfies HomeFeature]
      : []),
    {
      href: cardHref('/session'), title: t('Treino do dia'), detail: t('Suas revisões e questões de hoje, uma por vez'), icon: Play, tone: 'teal',
      // Questions of every subject, which are answered here and not in the language quiz.
      badge: pendingQuestions === 1 ? t('1 questão') : pendingQuestions > 1 ? tf('{count} questões', { count: pendingQuestions }) : null,
    },
    { href: cardHref('/words'), title: t('Minhas palavras'), detail: t('Cadastre palavras e veja quantas já aprendeu'), icon: BookA, tone: 'amber' },
    { href: cardHref('/books'), title: languageScreenName('/books', studyLanguage), detail: t('Leia histórias no idioma que você estuda'), icon: BookMarked, tone: 'violet' },
    { href: cardHref('/study'), title: t('Planejamento'), detail: t('Planeje e registre seu foco'), icon: CalendarDays, tone: 'teal' },
    { href: cardHref('/objectives'), title: t('Objetivos'), detail: t('Defina aonde quer chegar e acompanhe o alcance'), icon: Target, tone: 'cyan' },
    { href: cardHref('/dashboard'), title: t('Meu progresso'), detail: t('Veja as métricas e acompanhe sua evolução'), icon: BarChart3, tone: 'slate' },
    { href: '/ajuda', title: t('Ajuda'), detail: t('Como estudar, testar e revisar aqui'), icon: HelpCircle, tone: 'slate' },
  ];

  return (
    <main className="home" data-visitor={isUnauthenticated || undefined}>
      {/* Hero */}
      {status === 'loading' ? (
        <div role="status" aria-label={t('Carregando')} className="home-top">
          <span className="home-skeleton h-16 w-64" />
          <span className="home-skeleton home-skeleton-hero" />
        </div>
      ) : isUnauthenticated ? (
        <section className="home-intro">
          <div className="home-enter">
            <p className="home-tag home-tag-pill"><Sparkles size={16} aria-hidden />{t('Seu tutor pessoal com IA')}</p>
            <h1 className="home-display">{t('Aprenda mais,')} <span>{t('do seu jeito.')}</span></h1>
            <p className="home-soft">
              {t('Estude, teste, revise: termine uma aula, faça um simulado criado com IA sobre ela e veja, com gabarito, o que falta revisar.')}
            </p>
            <div className="home-actions">
              <Link href="/register" className="home-button">{t('Começar grátis')} <ArrowRight size={16} aria-hidden /></Link>
              <DemoButton buttonClassName="home-button-quiet" />
              <Link href="/login" className="home-button-quiet">
                {t("Entrar")}
              </Link>
            </div>
          </div>
          <div className="home-scene home-enter-late" aria-hidden="true">
            <BrandLogo light />
            <span className="home-float"><Sparkles size={20} />{t('Tutor com IA')}</span>
            <span className="home-float"><Check size={20} />{t('Lição concluída')}</span>
          </div>
        </section>
      ) : (
        <div className="home-top">
          <header className="home-greeting">
            <div className="home-hello">
              <h1 className="home-title">
                {serverMissing ? t('O que você estudou está salvo.') : firstName ? tf('Olá, {name}!', { name: firstName }) : t('Olá!')}
              </h1>
              {serverMissing && <p className="home-soft">{t("O tutor está temporariamente indisponível. Tente novamente em instantes.")}</p>}
              {progress && (
                <p className="home-streak">
                  <Flame size={16} strokeWidth={2} aria-hidden />
                  {streak === 0 ? t('Comece sua sequência hoje') : streak === 1 ? t('1 dia seguido') : tf('{count} dias seguidos', { count: streak })}
                </p>
              )}
            </div>
            {!serverMissing && <HomeFocusTimer />}
          </header>
          {serverMissing ? (
            <div><Link href="/offline" className="home-button">{t("Ver status")}</Link></div>
          ) : (
            <ContinueCard headline={headline} resumeDestination={resumeDestination} action={nextStep} motivation={motivation} />
          )}
        </div>
      )}

      <FeatureGrid
        title={isUnauthenticated ? t('Tudo para o seu aprendizado') : t('Acesso rápido')}
        intro={isUnauthenticated ? t('Escolha o que estudar e acompanhe seu progresso.') : undefined}
        first={isUnauthenticated ? [subjects, exam, review, tutor] : [review, exam, questions, language, quickReview, studyLog]}
        rest={isUnauthenticated ? [questions, language, ...otherFeatures, quickReview, studyLog] : [subjects, tutor, ...otherFeatures]}
        disabled={cardsDisabled}
      >
        {/* Account area link — hidden while logged out, where it only led to a
            login wall for an area a visitor has nothing to do in yet. */}
        {isAuthenticated && (
          <div>
            <Link href="/account" className="home-link mt-2">{t("Área da conta")}</Link>
          </div>
        )}
      </FeatureGrid>

      {isAuthenticated && (
        <>
          <GoalCard motivation={motivation} />
          {motivation && (
            <div className="home-split">
              <SubjectList motivation={motivation} />
              <PerformanceCard motivation={motivation} level={level} />
            </div>
          )}
          {(exams.length > 0 || difficultWords.length > 0) && <div className="home-panels">
            {exams.length > 0 && (
              <section aria-labelledby="home-exams" className="home-panel">
                <h2 id="home-exams" className="home-heading">{t('Próximas provas')}</h2>
                <ul className="home-rows">
                  {exams.map((item) => (
                    <HomeRow
                      key={item.subject_id}
                      href="/dashboard#exam-dates"
                      title={item.subject_name}
                      detail={tf('{done} de {total} tópicos estudados', { done: item.topics_done, total: item.topics_total })}
                      meta={item.days_left === 0 ? t('Hoje') : item.days_left === 1 ? t('Amanhã') : tf('{count} dias', { count: item.days_left })}
                    />
                  ))}
                </ul>
              </section>
            )}
            {difficultWords.length > 0 && (
              <section aria-labelledby="para-revisar" className="home-panel">
                <h2 id="para-revisar" className="home-heading">{t('Para revisar hoje')}</h2>
                <p className="home-small home-soft">{t('Palavras que você mais errou')}</p>
                <div className="home-chips">
                  {difficultWords.map((word) => (
                    <Link key={word} href="/review" className="home-chip">{word}</Link>
                  ))}
                </div>
              </section>
            )}
          </div>}
          <HomeBottomNav language={studyLanguage} />
        </>
      )}

      {/* A visitor reaches the end of the page here, after everything above. */}
      {isUnauthenticated && (
        <>
          <PublicLanding />
          <SiteFooter />
        </>
      )}
    </main>
  );
}

/** "Faltam 4 itens - Revisão": what the continue button is promising. */
function describeRemaining(state: StudySessionState | null): string {
  if (!state || state.remaining <= 0) return '';
  const items = state.remaining === 1 ? t('Falta 1 item') : tf('Faltam {count} itens', { count: state.remaining });
  return state.next_label ? `${items} · ${state.next_label}` : items;
}

/**
 * Prefer the cross-device bookmark. During a staggered deployment, an older
 * API may not expose it yet; the guided-session state must still keep the
 * Continue button working instead of silently disappearing.
 */
function getResumeDestination(
  resume: StudyResume | null,
  state: StudySessionState | null,
): { href: string; label: string } | null {
  if (resume?.has_resume && resume.href) {
    const label = resume.label || describeRemaining(state);
    // The practice carries only the name of its next card, which alone looks like a topic of the subject.
    return { href: resume.href, label: resume.kind === 'guided_session' ? tf('Treino do dia: {next}', { next: label }) : label };
  }
  if (state?.has_session && state.remaining > 0) {
    return { href: '/session', label: describeRemaining(state) };
  }
  if (resume?.last_subject) return { href: resume.last_subject.href, label: resume.last_subject.name };
  return null;
}
