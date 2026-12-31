'use client';

import { useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { DailyReadingGoal } from '@/components/daily-reading-goal';
import { useRouter } from 'next/navigation';
import { ArrowLeft } from 'lucide-react';
import { api, type StudyDashboard, ApiError } from '@/lib/api';
import { ActivityLogSection } from '@/components/activity-log-section';
import { DashboardOverview } from '@/components/dashboard-overview';
import { LevelProgressCard } from '@/components/level-progress-card';
import { ObjectivesProgressCard } from '@/components/objectives-progress-card';
import { StudyMotivationPanel } from '@/components/study-motivation-panel';
import { StudyStartSection } from '@/components/study-start-section';
import { StatusCard } from '@/components/status-card';
import { t } from '@/lib/i18n';
import { useFocusTimer } from '@/hooks/use-focus-timer';
import { formatTimer, getTodaysFocusSeconds } from '@/lib/pomodoro';

// The review session comes with it, and most visits only read the summary.
const DailyReviewPanel = dynamic(() => import('@/components/daily-review-panel').then((m) => m.DailyReviewPanel), {
  ssr: false,
  loading: () => <section id="daily-reviews" aria-busy="true" className="app-surface min-h-40 scroll-mt-20 rounded-3xl border border-slate-200 bg-white" />,
});

type GateState = 'loading' | 'authenticated' | 'unauthenticated' | 'server_missing';

export default function DashboardPage() {
  const router = useRouter();
  const [gateState, setGateState] = useState<GateState>('loading');
  const [dashboard, setDashboard] = useState<StudyDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { state: pomodoroState } = useFocusTimer();
  const focusReady = pomodoroState !== null;
  const [revision, setRevision] = useState(0);

  // Links from the home point at a section that only exists after the load.
  useEffect(() => {
    if (loading || !focusReady || !window.location.hash) return;
    document.getElementById(window.location.hash.slice(1))?.scrollIntoView({ block: 'start' });
  }, [loading, focusReady]);

  useEffect(() => {
    let cancelled = false;

    // Both answers are needed before anything can render, and neither depends on
    // the other — asking in sequence just stacked two round trips onto a screen
    // that has not drawn a single pixel yet.
    const adminCheck = api.adminCheck().catch(() => ({ is_admin: false, email: '' }));

    api.getUserMe()
      .then(async () => {
        const adminResult = await adminCheck;
        if (cancelled) return;
        if (adminResult.is_admin) {
          router.replace('/admin');
          return;
        }
        setGateState('authenticated');
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.code === 'unconfigured') {
          setGateState('server_missing');
        } else {
          setGateState('unauthenticated');
        }
      })

    return () => {
      cancelled = true;
    };
  }, [router]);

  useEffect(() => {
    if (gateState !== 'authenticated') return;
    let cancelled = false;
    let requestId = 0;

    if (!revision) setLoading(true);
    const loadDashboard = async () => {
      const currentRequest = ++requestId;
      try {
        const data = await api.getStudyDashboard();
        if (!cancelled && currentRequest === requestId) {
          setDashboard(data);
          setError(null);
        }
      } catch (err) {
        if (!cancelled && currentRequest === requestId) setError(err instanceof ApiError ? err.message : t("Não foi possível carregar o dashboard."));
      } finally {
        if (!cancelled && currentRequest === requestId) setLoading(false);
      }
    };
    void loadDashboard();
    const refresh = () => {
      if (document.visibilityState === 'visible') void loadDashboard();
    };
    window.addEventListener('focus', refresh);
    document.addEventListener('visibilitychange', refresh);

    return () => {
      cancelled = true;
      window.removeEventListener('focus', refresh);
      document.removeEventListener('visibilitychange', refresh);
    };
  }, [gateState, revision]);

  if (gateState === 'loading') {
    return <StatusCard tone="loading" title={t("Carregando")} message={t("Verificando acesso ao dashboard...")} />;
  }

  if (gateState === 'server_missing') {
    return (
      <StatusCard
        tone="offline"
        title={t("Servidor não disponível")}
        message={t("O sistema está temporariamente indisponível. Tente novamente em instantes.")}
        primaryAction={<Link href="/offline" className="app-button bg-primary-dark hover:bg-primary-dark">{t("Ver status")}</Link>}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (gateState === 'unauthenticated') {
    return (
      <StatusCard
        tone="empty"
        title={t("Área restrita")}
        message={t("Entre com sua conta para ver o dashboard.")}
        primaryAction={<Link href="/login?next=%2Fdashboard" className="app-button bg-primary-dark hover:bg-primary-dark">{t("Entrar")}</Link>}
        secondaryHref="/study"
        secondaryLabel={t("Ir para estudos")}
      />
    );
  }

  if (loading) {
    return (
      <div className="min-h-screen px-3 py-5 sm:px-4 sm:py-6 md:px-8 md:py-10">
        <div className="mx-auto max-w-6xl">
          <p className="text-sm font-semibold text-slate-500">{t("Carregando dashboard...")}</p>
        </div>
      </div>
    );
  }

  if (error && !dashboard) {
    return (
      <div className="min-h-screen px-3 py-5 sm:px-4 sm:py-6 md:px-8 md:py-10">
        <div className="mx-auto max-w-6xl rounded-[1.6rem] border-2 border-rose-200 bg-white p-6 text-rose-700">
          {error}
        </div>
      </div>
    );
  }

  return (
    <main className="min-h-screen px-3 py-5 sm:px-4 sm:py-6 md:px-8 md:py-10">
      <div className="mx-auto max-w-6xl space-y-6">
        <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-primary-dark hover:text-primary md:text-base">
          <ArrowLeft size={18} /> {t("Voltar")}
        </Link>

        <section className="rounded-[1.75rem] border-2 border-slate-100 bg-white p-5 shadow-[0_18px_50px_rgba(15,23,42,0.08)] md:p-8">
          <h1 className="text-2xl font-black text-slate-800 sm:text-3xl md:text-4xl">{t("Resumo de estudos")}</h1>
        </section>

        {error && <p role="alert" className="rounded-2xl border border-rose-200 bg-white px-4 py-3 text-sm font-bold text-rose-700">{error}</p>}

        <StudyStartSection key={revision} />
        <DailyReviewPanel onReviewed={() => setRevision((v) => v + 1)} />

        <LevelProgressCard />

        <DailyReadingGoal />

        <StudyMotivationPanel />

        {pomodoroState && (
          <section id="focus-time" className="app-surface scroll-mt-20 rounded-2xl p-4">
            <h2 className="font-bold text-slate-800">{t('Tempo de foco hoje')}</h2>
            <p className="mt-1 text-xl font-black tabular-nums text-primary-dark">{formatTimer(getTodaysFocusSeconds(pomodoroState))}</p>
            <p className="mt-1 text-xs text-slate-600">{t('Sessões de foco registradas neste navegador.')}</p>
          </section>
        )}

        <ObjectivesProgressCard />

        <ActivityLogSection />

        <section className="rounded-[1.6rem] border-2 border-slate-100 bg-white/95 p-5 shadow-[0_18px_50px_rgba(15,23,42,0.08)] md:p-6">
          <DashboardOverview dashboard={dashboard} pomodoroState={pomodoroState ?? { completedByDate: {} }} />
        </section>
      </div>
    </main>
  );
}
