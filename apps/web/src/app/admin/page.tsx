'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  ArrowLeft,
  ArrowRight,
  Bell,
  BookOpen,
  CheckCircle2,
  Clock3,
  Coins,
  Flag,
  KeyRound,
  LayoutDashboard,
  ShieldAlert,
  Server,
  UserCheck,
  UserPlus,
  Users,
} from 'lucide-react';

import { api, type AdminNotificationType, type AdminOverview, type AdminSystemHealth } from '@/lib/api';
import { StatusCard } from '@/components/status-card';
import { t } from '@/lib/i18n';

const NOTIFICATION_META: Record<
  AdminNotificationType,
  { label: string; icon: typeof Bell; className: string; iconClassName: string }
> = {
  account_approval_requested: {
    label: "Nova conta aguardando aprovação",
    icon: Clock3,
    className: 'border-amber-100 bg-amber-50/70',
    iconClassName: 'bg-amber-100 text-amber-700',
  },
  account_approved: {
    label: "Conta aprovada",
    icon: CheckCircle2,
    className: 'border-emerald-100 bg-emerald-50/70',
    iconClassName: 'bg-emerald-100 text-emerald-700',
  },
  account_rejected: {
    label: "Acesso recusado",
    icon: ShieldAlert,
    className: 'border-rose-100 bg-rose-50/70',
    iconClassName: 'bg-rose-100 text-rose-700',
  },
};

/** What still has to be configured on the server before strangers can become customers. */
const READINESS: { key: 'email' | 'google_login' | 'payments' | 'payment_notifications'; label: string }[] = [
  { key: 'email', label: 'Envio de e-mails' },
  { key: 'google_login', label: 'Entrar com Google' },
  { key: 'payments', label: 'Pagamentos' },
  { key: 'payment_notifications', label: 'Avisos do Mercado Pago' },
];

function formatNotificationDate(value: string) {
  return new Date(value).toLocaleString('pt-BR', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function AdminDashboardPage() {
  const [checkDone, setCheckDone] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [openReports, setOpenReports] = useState(0);
  const [systemHealth, setSystemHealth] = useState<AdminSystemHealth | null>(null);

  useEffect(() => {
    api.adminCheck()
      .then(async (res) => {
        setIsAdmin(res.is_admin);
        if (res.is_admin) {
          const [nextOverview, nextHealth] = await Promise.all([
            api.adminOverview().catch(() => null),
            api.adminSystemHealth().catch(() => null),
          ]);
          setOverview(nextOverview);
          setSystemHealth(nextHealth);
          api.adminReports('open').then((rows) => setOpenReports(rows.length)).catch(() => undefined);
        }
      })
      .catch(() => setIsAdmin(false))
      .finally(() => setCheckDone(true));
  }, []);

  if (!checkDone) {
    return (
      <StatusCard
        tone="loading"
        title={t("Verificando acesso")}
        message={t("Confirmando permissões de administrador...")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  if (!isAdmin) {
    return (
      <StatusCard
        tone="error"
        title={t("Acesso restrito")}
        message={t("Esta área e exclusiva para o administrador configurado no backend.")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  const pending = overview?.pending_users ?? 0;
  const metrics = [
    {
      label: t("Aguardando aprovação"),
      value: pending,
      icon: <UserCheck size={18} />,
      highlight: pending > 0,
    },
    { label: t("Contas aprovadas"), value: overview?.approved_users ?? 0, icon: <Users size={18} /> },
    { label: t("Cadastros em 7 dias"), value: overview?.signups_last_7_days ?? 0, icon: <UserPlus size={18} /> },
    { label: t("Contas com IA liberada"), value: overview?.ai_authorized_users ?? 0, icon: <KeyRound size={18} /> },
    {
      label: t("Contas sem créditos"),
      value: overview?.out_of_credit_users ?? 0,
      icon: <Coins size={18} />,
      highlight: (overview?.out_of_credit_users ?? 0) > 0,
    },
    { label: t("Créditos de IA gastos"), value: overview?.ai_credits_spent ?? 0, icon: <Coins size={18} /> },
  ];

  const cards = [
    {
      href: '/admin/accounts',
      title: t("Aprovação de contas"),
      description: t("Liberar, recusar ou apagar contas e seus dados relacionados."),
      icon: <UserCheck size={22} />,
      badge: pending > 0 ? `${pending} na fila` : null,
    },
    {
      href: '/admin/users',
      title: t("Usuários"),
      description: t("Listar contas cadastradas e autorizar o uso da IA para cada usuário."),
      icon: <Users size={22} />,
      badge: null,
    },
    {
      href: '/admin/reports',
      title: t("Denúncias"),
      description: t("Ler o que foi denunciado nas disciplinas públicas e nas matérias prontas, e decidir se fica."),
      icon: <Flag size={22} />,
      badge: openReports > 0 ? `${openReports}` : null,
    },
    {
      href: '/admin/learn',
      title: t("Conteúdo admin"),
      description: t("Acessar módulos, flashcards e editor de estudos administrativos."),
      icon: <BookOpen size={22} />,
      badge: null,
    },
  ];

  return (
    <main className="min-h-screen px-4 py-6 md:px-10 md:py-12">
      <div className="mx-auto max-w-5xl space-y-6">
        <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-primary-dark hover:text-primary">
          <ArrowLeft size={16} /> {t("Início")}
        </Link>

        <section className="rounded-[1.75rem] border-2 border-slate-100 bg-white p-5 shadow-[0_18px_50px_rgba(15,23,42,0.08)] md:p-8">
          <div className="flex items-center gap-3">
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary-light text-primary-dark">
              <LayoutDashboard size={24} />
            </span>
            <div>
              <p className="text-xs font-black uppercase tracking-[0.18em] text-slate-400">{t("Admin")}</p>
              <h1 className="text-3xl font-black text-slate-800 md:text-4xl">{t("Dashboard administrativo")}</h1>
            </div>
          </div>
          <p className="mt-4 max-w-2xl text-sm font-semibold leading-6 text-slate-500">
            {t("Área separada para aprovar contas novas, gerenciar usuários, autorização de IA e conteúdos internos.")}
          </p>

          <div className="mt-6 flex flex-wrap items-end justify-between gap-2">
            <div>
              <p className="text-xs font-black uppercase tracking-[0.18em] text-primary-dark">{t("Resumo da operação")}</p>
              <h2 className="mt-1 text-xl font-black text-slate-800">{t("Visão geral")}</h2>
            </div>
            <span className="text-xs font-bold text-slate-400">{t("Dados atuais")}</span>
          </div>

          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {metrics.map((metric) => (
              <div
                key={t(metric.label)}
                className={`rounded-2xl border-2 p-4 ${
                  metric.highlight ? 'border-amber-200 bg-amber-50' : 'border-slate-100 bg-slate-50'
                }`}
              >
                <span
                  className={`flex h-9 w-9 items-center justify-center rounded-xl ${
                    metric.highlight ? 'bg-amber-100 text-amber-700' : 'bg-white text-primary-dark'
                  }`}
                >
                  {metric.icon}
                </span>
                <p className="mt-3 text-3xl font-black text-slate-800">{metric.value}</p>
                <p className="mt-1 text-xs font-black uppercase tracking-wide text-slate-400">{t(metric.label)}</p>
              </div>
            ))}
          </div>

          {pending > 0 ? (
            <Link
              href="/admin/accounts"
              className="mt-4 inline-flex items-center gap-2 rounded-xl bg-primary-dark px-4 py-2 text-sm font-black text-white transition hover:bg-primary-dark"
            >
              <UserCheck size={16} />
              {t("Revisar")} {pending} {pending === 1 ? 'conta' : 'contas'} agora
            </Link>
          ) : null}
        </section>

        <section className="rounded-[1.5rem] border-2 border-slate-100 bg-white p-5 shadow-sm md:p-6">
          <div className="flex items-center gap-3">
            <span className={`flex h-10 w-10 items-center justify-center rounded-xl ${
              systemHealth?.status === 'ok' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'
            }`}>
              <Server size={19} />
            </span>
            <div>
              <p className="text-xs font-black uppercase tracking-[0.18em] text-slate-400">{t("Saúde do sistema")}</p>
              <h2 className="text-xl font-black text-slate-800">
                {systemHealth?.status === 'ok' ? t("API e banco operacionais") : t("Não foi possível confirmar o sistema")}
              </h2>
            </div>
          </div>
          <p className="mt-3 text-sm font-semibold text-slate-500">
            {systemHealth
              ? `Banco: ${systemHealth.database}. Verificado em ${formatNotificationDate(systemHealth.timestamp)}.`
              : t("Atualize a página ou confira os logs do servidor.")}
          </p>
          {systemHealth?.email ? (
            <ul className="mt-4 grid gap-2 sm:grid-cols-2" aria-label={t("Pronto para receber clientes")}>
              {READINESS.map((item) => {
                const ready = systemHealth[item.key] === 'ok';
                return (
                  <li key={item.key} className="flex min-h-11 items-center gap-2 rounded-xl border-2 border-slate-100 px-3 text-sm font-bold text-slate-700">
                    {ready ? <CheckCircle2 aria-hidden size={17} className="text-emerald-600" /> : <ShieldAlert aria-hidden size={17} className="text-amber-600" />}
                    {t(item.label)}
                    <span className="ml-auto text-xs font-black text-slate-500">{ready ? t("Ligado") : t("Falta configurar")}</span>
                  </li>
                );
              })}
            </ul>
          ) : null}
          <Link href="/connect" className="mt-4 inline-flex text-sm font-black text-primary-dark hover:text-primary">
            {t("Configuração técnica do backend")}
          </Link>
        </section>

        <section className="rounded-[1.5rem] border-2 border-slate-100 bg-white p-5 shadow-sm md:p-6">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary-light text-primary-dark">
                <Bell size={19} />
              </span>
              <div>
                <p className="text-xs font-black uppercase tracking-[0.18em] text-slate-400">{t("Acompanhe o movimento")}</p>
                <h2 className="text-xl font-black text-slate-800">{t("Últimas notificações")}</h2>
              </div>
            </div>
            <Link
              href="/admin/accounts"
              className="inline-flex items-center gap-1 text-sm font-black text-primary-dark hover:text-primary"
            >
              {t("Ver contas")} <ArrowRight size={15} />
            </Link>
          </div>

          <div className="mt-4 space-y-2">
            {(overview?.recent_notifications ?? []).map((notification) => {
              const meta = NOTIFICATION_META[notification.type];
              const Icon = meta.icon;
              return (
                <Link
                  key={notification.id}
                  href="/admin/accounts"
                  className={`flex items-center gap-3 rounded-xl border-2 px-3 py-3 transition hover:border-primary ${meta.className}`}
                >
                  <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${meta.iconClassName}`}>
                    <Icon size={17} />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm font-black text-slate-700">{t(meta.label)}</span>
                    <span className="block truncate text-xs font-bold text-slate-500">
                      {notification.user_name} · {notification.user_email}
                    </span>
                  </span>
                  <time dateTime={notification.occurred_at} className="shrink-0 text-xs font-bold text-slate-400">
                    {formatNotificationDate(notification.occurred_at)}
                  </time>
                </Link>
              );
            })}
            {(overview?.recent_notifications ?? []).length === 0 ? (
              <p className="rounded-xl border-2 border-dashed border-slate-200 px-4 py-5 text-center text-sm font-bold text-slate-500">
                {t("Nenhuma movimentação de conta recente.")}
              </p>
            ) : null}
          </div>
        </section>

        <section className="grid gap-4 md:grid-cols-2">
          {cards.map((card) => (
            <Link
              key={card.href}
              href={card.href}
              className="rounded-[1.5rem] border-2 border-slate-100 bg-white p-5 shadow-sm transition hover:border-primary hover:shadow-md"
            >
              <div className="flex items-start justify-between gap-3">
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-slate-100 text-primary-dark">
                  {card.icon}
                </span>
                {card.badge ? (
                  <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-black text-amber-700">
                    {card.badge}
                  </span>
                ) : null}
              </div>
              <h2 className="mt-4 text-xl font-black text-slate-800">{t(card.title)}</h2>
              <p className="mt-2 text-sm font-semibold leading-6 text-slate-500">{t(card.description)}</p>
            </Link>
          ))}
        </section>
      </div>
    </main>
  );
}
