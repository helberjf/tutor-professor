'use client';

import { useCallback, useEffect, useState } from 'react';
import { ChevronDown, KeyRound, Loader2, RotateCcw } from 'lucide-react';

import { api, type AccountStatus, type AdminProfileMetrics, type AdminStudyStreak, type AdminUser, type AdminUserMetrics, type AIProvider } from '@/lib/api';
import { formatMinutes } from '@/components/study-log/study-log-helpers';
import { getActiveLocale, t, tf } from '@/lib/i18n';

// The API refuses anything above this (AdminAICreditsSchema).
const MAX_DAILY_LIMIT = 1_000_000;

// Mirrors the badge on /admin/accounts so the two lists read the same way.
const ACCOUNT_STATUS_BADGE: Record<AccountStatus, { label: string; className: string }> = {
  pending: { label: "Aguardando aprovação", className: 'bg-amber-50 text-amber-700' },
  approved: { label: "Conta aprovada", className: 'bg-emerald-50 text-emerald-700' },
  rejected: { label: "Conta recusada", className: 'bg-rose-50 text-rose-700' },
};

function LoadingRows() {
  return (
    <div className="space-y-3">
      {[1, 2, 3].map((item) => (
        <div key={item} className="h-32 animate-pulse rounded-2xl border-2 border-slate-100 bg-slate-50" />
      ))}
    </div>
  );
}

function UserStudyStreaks({ userId }: { userId: number }) {
  const [streaks, setStreaks] = useState<AdminStudyStreak[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    api.adminListUserStudyStreaks(userId).then(
      (rows) => { if (active) setStreaks(rows); },
      () => { if (active) setFailed(true); },
    );
    return () => { active = false; };
  }, [userId]);

  if (failed) return <p role="alert">{t("Não foi possível carregar as sequências de estudo.")}</p>;
  if (!streaks) return <p role="status">{t("Carregando sequências de estudo…")}</p>;
  if (!streaks.length) return <p>{t("Esta conta ainda não tem perfis.")}</p>;

  return (
    <ul className="space-y-2">
      {streaks.map(({ profile_id, profile_name, streak_days, last_study_date }) => (
        <li key={profile_id} className="rounded-xl bg-slate-50 px-3 py-2">
          <p className="break-words font-bold">{profile_name}</p>
          <p>{tf(streak_days === 1 ? "{days} dia consecutivo" : "{days} dias consecutivos", { days: streak_days })}</p>
          <p className="text-slate-600">
            {last_study_date
              ? tf("Último estudo em {date}", {
                  date: new Date(last_study_date).toLocaleDateString(getActiveLocale(), { timeZone: 'UTC' }),
                })
              : t("Nenhum estudo registrado.")}
          </p>
        </li>
      ))}
    </ul>
  );
}

function UserStudyStreakDetails({ userId }: { userId: number }) {
  const [open, setOpen] = useState(false);
  return (
    <details
      className="mt-4 rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-700"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className="cursor-pointer font-bold">{t("Sequência de estudos")}</summary>
      {open && (
        <div className="mt-2">
          <UserStudyStreaks userId={userId} />
        </div>
      )}
    </details>
  );
}

function formatStudyDate(value: string | null) {
  return value ? new Date(value).toLocaleDateString(getActiveLocale(), { timeZone: 'UTC' }) : '—';
}

function ProfileMetrics({ metrics }: { metrics: AdminProfileMetrics }) {
  const accuracy = metrics.questions_answered
    ? `${Math.round((metrics.questions_correct / metrics.questions_answered) * 100)}%`
    : '—';
  const items: Array<[string, string | number]> = [
    [t("Dias de uso"), metrics.study_days],
    [t("Dias de uso (últimos 7)"), metrics.study_days_last_7],
    [t("Dias de uso (últimos 30)"), metrics.study_days_last_30],
    [t("Primeiro estudo"), formatStudyDate(metrics.first_study_date)],
    [t("Último estudo"), formatStudyDate(metrics.last_study_date)],
    [t("Tempo de estudo"), metrics.study_seconds > 0 && metrics.study_seconds < 60 ? '< 1 min' : formatMinutes(metrics.study_seconds / 60)],
    [t("Atividades"), metrics.activities],
    [t("Questões respondidas"), metrics.questions_answered],
    [t("Acertos"), accuracy],
    [t("Lições concluídas"), metrics.lessons_completed],
    [t("Tópicos estudados"), metrics.topics_studied],
    [t("Matérias estudadas"), metrics.subjects_studied],
    [t("Simulados concluídos"), metrics.exams_finished],
    [t("Pomodoros"), metrics.pomodoros],
  ];

  return (
    <li>
      <p className="break-words font-bold">{metrics.profile_name}</p>
      <dl className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
        {items.map(([label, value]) => (
          <div key={label} className="flex flex-col-reverse justify-end rounded-xl bg-slate-50 px-3 py-2">
            <dt className="text-xs font-bold text-slate-500">{label}</dt>
            <dd className="text-lg font-black text-slate-800">{value}</dd>
          </div>
        ))}
      </dl>
    </li>
  );
}

function UserMetrics({ user }: { user: AdminUser }) {
  const [metrics, setMetrics] = useState<AdminUserMetrics | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    api.adminGetUserMetrics(user.id).then(
      (result) => { if (active) setMetrics(result); },
      () => { if (active) setFailed(true); },
    );
    return () => { active = false; };
  }, [user.id]);

  if (failed) return <p role="alert">{t("Não foi possível carregar as métricas de uso.")}</p>;
  if (!metrics) return <p role="status">{t("Carregando métricas de uso…")}</p>;

  return (
    <div className="space-y-4">
      <p className="text-slate-600">
        {/* The API stores UTC without a suffix; the Z keeps the local time right. */}
        {metrics.last_seen_at
          ? tf("Último acesso em {date}", { date: new Date(`${metrics.last_seen_at}Z`).toLocaleString(getActiveLocale(), { dateStyle: 'short', timeStyle: 'short' }) })
          : t("Sem sessão ativa: último acesso não disponível.")}
        {' · '}
        {tf("Gerações de IA: {count}", { count: user.ai_credits.total_used })}
      </p>
      {metrics.profiles.length ? (
        <ul className="space-y-4">
          {metrics.profiles.map((profile) => <ProfileMetrics key={profile.profile_id} metrics={profile} />)}
        </ul>
      ) : <p>{t("Esta conta ainda não tem perfis.")}</p>}
    </div>
  );
}

function UserMetricsDetails({ user }: { user: AdminUser }) {
  const [open, setOpen] = useState(false);
  return (
    <details
      className="mt-3 rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-700"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className="cursor-pointer font-bold">{t("Métricas de uso")}</summary>
      {open && (
        <div className="mt-2">
          <UserMetrics user={user} />
        </div>
      )}
    </details>
  );
}

function DailyLimitForm({ user, saving, onSave }: {
  user: AdminUser;
  saving: boolean;
  onSave: (limit: number) => void;
}) {
  const { daily_limit, credits, used, unlimited } = user.ai_credits;
  const [value, setValue] = useState(String(daily_limit));
  useEffect(() => setValue(String(daily_limit)), [daily_limit]);

  if (unlimited) {
    return <p className="mt-4 text-sm font-bold text-slate-500">{t("Créditos: ilimitado")}</p>;
  }

  const limit = /^\d+$/.test(value.trim()) ? Number(value) : null;
  return (
    <form
      className="mt-4 flex flex-wrap items-end gap-3 rounded-xl bg-slate-50 p-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (limit !== null && limit <= MAX_DAILY_LIMIT) onSave(limit);
      }}
    >
      <label className="text-sm font-black text-slate-700">
        {t("Limite diário de IA")}
        <input
          type="number"
          inputMode="numeric"
          min={0}
          max={MAX_DAILY_LIMIT}
          required
          value={value}
          onChange={(event) => setValue(event.target.value)}
          className="mt-1 block w-32 rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-bold text-slate-700"
        />
      </label>
      <button
        type="submit"
        disabled={saving || limit === null || limit === daily_limit}
        className="inline-flex items-center justify-center gap-2 rounded-xl border-2 border-emerald-200 bg-emerald-50 px-4 py-2 text-sm font-black text-emerald-700 hover:border-emerald-300 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {t("Salvar limite")}
      </button>
      <p className="pb-2 text-xs font-bold text-slate-500">
        {tf("Hoje: {used} usados, {credits} restantes", { used, credits })}
      </p>
    </form>
  );
}

export function AdminUsersPanel() {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [providers, setProviders] = useState<AIProvider[]>([]);
  const [loading, setLoading] = useState(true);
  const [savingUserId, setSavingUserId] = useState<number | null>(null);
  const [message, setMessage] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);
  const [forms, setForms] = useState<Record<number, { provider: string; model: string; base_url: string; api_key: string }>>({});

  const loadUsers = useCallback(async () => {
    setLoading(true);
    try {
      const [userList, providerList] = await Promise.all([
        api.adminListUsers(),
        api.getAIProviders(),
      ]);
      setUsers(userList);
      setProviders(providerList);
      setForms(Object.fromEntries(userList.map((user) => [
        user.id,
        {
          provider: user.ai_settings.provider,
          model: user.ai_settings.model,
          base_url: user.ai_settings.base_url ?? '',
          api_key: '',
        },
      ])));
      setMessage(null);
    } catch (error) {
      setMessage({
        tone: 'error',
        text: error instanceof Error ? error.message : t("Não foi possível carregar usuários."),
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  function updateForm(userId: number, field: 'provider' | 'model' | 'base_url' | 'api_key', value: string) {
    setForms((current) => ({
      ...current,
      [userId]: {
        ...(current[userId] ?? {
          provider: 'gemini',
          model: 'gemini-3.1-flash-lite',
          base_url: '',
          api_key: '',
        }),
        [field]: value,
      },
    }));
  }

  async function saveUserSettings(user: AdminUser) {
    const form = forms[user.id];
    if (!form) return;
    if (!user.ai_settings.has_api_key && !form.api_key.trim()) {
      setMessage({ tone: 'error', text: t("Cole a chave de API antes de salvar para este usuário.") });
      return;
    }

    setSavingUserId(user.id);
    setMessage(null);
    try {
      const saved = await api.adminSaveUserAISettings(user.id, {
        provider: form.provider,
        model: form.model,
        base_url: form.base_url.trim() || undefined,
        use_global_key: false,
        ...(form.api_key.trim() ? { api_key: form.api_key.trim() } : {}),
      });
      setUsers((current) => current.map((item) => (
        item.id === user.id ? { ...item, ai_settings: saved } : item
      )));
      setForms((current) => ({
        ...current,
        [user.id]: {
          provider: saved.provider,
          model: saved.model,
          base_url: saved.base_url ?? '',
          api_key: '',
        },
      }));
      setMessage({ tone: 'success', text: `Chave de IA salva para ${user.email}.` });
    } catch (error) {
      setMessage({
        tone: 'error',
        text: error instanceof Error ? error.message : t("Não foi possível salvar a chave de IA."),
      });
    } finally {
      setSavingUserId(null);
    }
  }

  async function saveDailyLimit(user: AdminUser, limit: number) {
    setSavingUserId(user.id);
    setMessage(null);
    try {
      const saved = await api.adminSetUserAICredits(user.id, { daily_limit: limit });
      setUsers((current) => current.map((item) => (item.id === user.id ? saved : item)));
      setMessage({
        tone: 'success',
        text: tf("Limite diário de {email}: {limit}", { email: user.email, limit: saved.ai_credits.daily_limit }),
      });
    } catch (error) {
      setMessage({
        tone: 'error',
        text: error instanceof Error ? error.message : t("Não foi possível mudar os créditos."),
      });
    } finally {
      setSavingUserId(null);
    }
  }

  async function revokeUserAI(user: AdminUser) {
    setSavingUserId(user.id);
    setMessage(null);
    try {
      const saved = await api.adminRevokeUserAI(user.id);
      setUsers((current) => current.map((item) => (
        item.id === user.id ? { ...item, ai_settings: saved } : item
      )));
      setForms((current) => ({
        ...current,
        [user.id]: {
          provider: saved.provider,
          model: saved.model,
          base_url: saved.base_url ?? '',
          api_key: '',
        },
      }));
      setMessage({
        tone: 'success',
        text: `${user.email} perdeu o acesso a IA. A conta continua funcionando no app.`,
      });
    } catch (error) {
      setMessage({
        tone: 'error',
        text: error instanceof Error ? error.message : t("Não foi possível revogar o acesso a IA."),
      });
    } finally {
      setSavingUserId(null);
    }
  }

  async function authorizeUserWithGlobalKey(user: AdminUser) {
    const form = forms[user.id] ?? {
      provider: user.ai_settings.provider,
      model: user.ai_settings.model,
      base_url: user.ai_settings.base_url ?? '',
      api_key: '',
    };

    setSavingUserId(user.id);
    setMessage(null);
    try {
      const saved = await api.adminSaveUserAISettings(user.id, {
        provider: form.provider,
        model: form.model,
        base_url: form.base_url.trim() || undefined,
        use_global_key: true,
      });
      setUsers((current) => current.map((item) => (
        item.id === user.id ? { ...item, ai_settings: saved } : item
      )));
      setForms((current) => ({
        ...current,
        [user.id]: {
          provider: saved.provider,
          model: saved.model,
          base_url: saved.base_url ?? '',
          api_key: '',
        },
      }));
      setMessage({ tone: 'success', text: `${user.email} autorizado a usar a chave global do servidor.` });
    } catch (error) {
      setMessage({
        tone: 'error',
        text: error instanceof Error ? error.message : t("Não foi possível autorizar o uso da IA."),
      });
    } finally {
      setSavingUserId(null);
    }
  }

  if (loading) {
    return <LoadingRows />;
  }

  const activeUsers = users.filter((user) => user.status !== 'rejected');
  const rejectedUsers = users.filter((user) => user.status === 'rejected');

  function renderUser(user: AdminUser) {
    const form = forms[user.id] ?? {
      provider: user.ai_settings.provider,
      model: user.ai_settings.model,
      base_url: user.ai_settings.base_url ?? '',
      api_key: '',
    };
    const provider = providers.find((item) => item.id === form.provider);
    const saving = savingUserId === user.id;

    return (
      <article key={user.id} className="rounded-2xl border-2 border-slate-100 bg-white p-4 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h3 className="text-lg font-black text-slate-800">{user.first_name} {user.last_name}</h3>
            <p className="break-all text-sm font-bold text-slate-500">{user.email}</p>
            <p className="mt-1 text-xs font-bold text-slate-400">
              {t("Login:")} {user.auth_provider} {t("- Criado em")} {new Date(user.created_at).toLocaleDateString('pt-BR')}
            </p>
            <p className={`mt-2 inline-flex items-center rounded-full px-3 py-1 text-xs font-black ${ACCOUNT_STATUS_BADGE[user.status].className}`}>
              {ACCOUNT_STATUS_BADGE[user.status].label}
            </p>
          </div>
          <span className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-black ${
            user.ai_settings.has_api_key || user.ai_settings.use_global_key ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'
          }`}>
            <KeyRound size={13} />
            {user.ai_settings.use_global_key
              ? t("Autorizado pela chave global")
              : user.ai_settings.has_api_key
                ? `Chave ${user.ai_settings.api_key_preview ?? 'salva'}`
                : t("Sem autorização")}
          </span>
        </div>

        <UserStudyStreakDetails userId={user.id} />
        <UserMetricsDetails user={user} />
        {user.ai_settings.use_global_key && !user.is_admin ? (
          <DailyLimitForm
            user={user}
            saving={saving}
            onSave={(limit) => void saveDailyLimit(user, limit)}
          />
        ) : null}

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <label className="text-sm font-black text-slate-700">
            {t("Provedor")}
            <select
              value={form.provider}
              onChange={(event) => {
                const nextProvider = event.target.value;
                const selectedProvider = providers.find((item) => item.id === nextProvider);
                updateForm(user.id, 'provider', nextProvider);
                if (selectedProvider) updateForm(user.id, 'model', selectedProvider.default_model);
              }}
              className="mt-1 w-full rounded-xl border-2 border-slate-200 bg-white px-3 py-2 text-sm font-bold text-slate-700"
            >
              {providers.map((item) => (
                <option key={item.id} value={item.id}>{t(item.label)}</option>
              ))}
            </select>
          </label>
          <label className="text-sm font-black text-slate-700">
            {t("Modelo")}
            <input
              value={form.model}
              onChange={(event) => updateForm(user.id, 'model', event.target.value)}
              className="mt-1 w-full rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-bold text-slate-700"
            />
          </label>
          <label className="text-sm font-black text-slate-700 md:col-span-2">
            {t("Base URL")}
            <input
              value={form.base_url}
              onChange={(event) => updateForm(user.id, 'base_url', event.target.value)}
              placeholder={provider?.requires_base_url ? t("URL obrigatória para este provedor") : 'Opcional'}
              className="mt-1 w-full rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-bold text-slate-700"
            />
          </label>
          <label className="text-sm font-black text-slate-700 md:col-span-2">
            {t("Nova chave API")}
            <input
              type="password"
              value={form.api_key}
              onChange={(event) => updateForm(user.id, 'api_key', event.target.value)}
              placeholder={t("Cole a nova chave")}
              autoComplete="new-password"
              className="mt-1 w-full rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-bold text-slate-700"
            />
          </label>
        </div>

        <div className="mt-4 flex flex-col gap-2 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={() => authorizeUserWithGlobalKey(user)}
            disabled={saving}
            className="inline-flex items-center justify-center gap-2 rounded-xl border-2 border-emerald-200 bg-emerald-50 px-4 py-2 text-sm font-black text-emerald-700 hover:border-emerald-300 hover:bg-emerald-100 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {saving ? <Loader2 size={15} className="animate-spin" /> : <KeyRound size={15} />}
            {t("Autorizar IA")}
          </button>
          {user.ai_settings.use_global_key || user.ai_settings.has_api_key ? (
            <button
              type="button"
              onClick={() => void revokeUserAI(user)}
              disabled={saving}
              className="inline-flex items-center justify-center gap-2 rounded-xl border-2 border-slate-200 px-4 py-2 text-sm font-black text-slate-600 hover:border-slate-300 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {saving ? <Loader2 size={15} className="animate-spin" /> : <KeyRound size={15} />}
              {t("Revogar IA")}
            </button>
          ) : null}
          <button
            type="button"
            onClick={() => void saveUserSettings(user)}
            disabled={saving}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-primary-dark px-4 py-2 text-sm font-black text-white hover:bg-primary-dark disabled:cursor-not-allowed disabled:opacity-60"
          >
            {saving ? <Loader2 size={15} className="animate-spin" /> : <KeyRound size={15} />}
            {saving ? 'Salvando...' : t("Salvar chave")}
          </button>
        </div>
      </article>
    );
  }
  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-black uppercase tracking-wide text-primary-dark">{t("Usuários")}</p>
          <h2 className="text-2xl font-black text-slate-800">{t("Autorizar IA por conta")}</h2>
          <p className="mt-1 text-sm font-semibold text-slate-500">
            {t("Autorize uma conta criada a usar a chave global do servidor ou salve uma chave própria para ela.")}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadUsers()}
          className="inline-flex items-center justify-center gap-2 rounded-xl border-2 border-slate-200 px-3 py-2 text-sm font-black text-slate-600 hover:border-primary hover:text-primary-dark"
        >
          <RotateCcw size={15} /> {t("Atualizar")}
        </button>
      </div>

      {message ? (
        <p
          role={message.tone === 'error' ? 'alert' : 'status'}
          className={`rounded-xl px-4 py-3 text-sm font-bold ${
            message.tone === 'error' ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'
          }`}
        >
          {message.text}
        </p>
      ) : null}

      {activeUsers.map(renderUser)}

      {users.length === 0 ? (
        <p className="rounded-2xl border-2 border-dashed border-slate-200 p-6 text-center text-sm font-bold text-slate-500">
          {t("Nenhum usuário cadastrado ainda.")}
        </p>
      ) : null}

      {rejectedUsers.length > 0 ? (
        <details className="group/rejected rounded-2xl border-2 border-slate-100 bg-slate-50">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-4 text-sm font-black text-slate-700 [&::-webkit-details-marker]:hidden">
            {t("Histórico de contas recusadas")} ({rejectedUsers.length})
            <ChevronDown size={16} className="shrink-0 transition-transform group-open/rejected:rotate-180" />
          </summary>
          <div className="space-y-4 px-3 pb-4 sm:px-4">{rejectedUsers.map(renderUser)}</div>
        </details>
      ) : null}
    </div>
  );
}
