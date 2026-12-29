'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, Flag, Loader2 } from 'lucide-react';

import { REPORT_REASONS } from '@/components/report-form';
import { StatusCard } from '@/components/status-card';
import { api, type ContentReport, type RepositoryOutline } from '@/lib/api';
import { t } from '@/lib/i18n';

/** Where the administrator reads what was reported and decides whether it stays. */
export default function AdminReportsPage() {
  const [access, setAccess] = useState<'checking' | 'yes' | 'no'>('checking');
  const [status, setStatus] = useState<'open' | 'resolved'>('open');
  const [reports, setReports] = useState<ContentReport[] | null>(null);
  const [content, setContent] = useState<{ id: number; subjects: RepositoryOutline[] | null } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api.adminCheck().then((res) => setAccess(res.is_admin ? 'yes' : 'no')).catch(() => setAccess('no'));
  }, []);

  const fail = (err: unknown) => setError(err instanceof Error ? err.message : t("Não foi possível carregar as denúncias."));
  const load = useCallback(() => api.adminReports(status).then((rows) => { setReports(rows); setError(''); }), [status]);

  useEffect(() => {
    if (access !== 'yes') return;
    setReports(null);
    setContent(null);
    load().catch(fail);
  }, [access, load]);

  async function read(id: number) {
    if (content?.id === id) { setContent(null); return; }
    setContent({ id, subjects: null });
    try {
      const subjects = await api.adminReportContent(id);
      setContent((current) => (current?.id === id ? { id, subjects } : current));
    } catch (err: unknown) {
      setContent(null);
      fail(err);
    }
  }

  async function resolve(id: number, action: 'remove' | 'keep') {
    setBusy(true);
    try {
      await api.adminResolveReport(id, action);
      await load();
    } catch (err: unknown) {
      fail(err);
    } finally {
      setBusy(false);
    }
  }

  if (access !== 'yes') {
    return (
      <StatusCard
        tone={access === 'checking' ? 'loading' : 'error'}
        title={access === 'checking' ? t("Verificando acesso") : t("Acesso restrito")}
        message={access === 'checking' ? t("Confirmando permissões de administrador...") : t("Somente o administrador pode ver as denúncias.")}
        secondaryHref="/"
        secondaryLabel={t("Voltar ao início")}
      />
    );
  }

  return (
    <main className="min-h-screen px-4 py-6 md:px-10 md:py-12">
      <div className="mx-auto max-w-5xl space-y-6">
        <Link href="/admin" className="inline-flex items-center gap-2 text-sm font-bold text-primary-dark hover:text-primary">
          <ArrowLeft size={16} /> {t("Dashboard admin")}
        </Link>
        <section className="rounded-[1.75rem] border-2 border-slate-100 bg-white p-5 shadow-[0_18px_50px_rgba(15,23,42,0.08)] md:p-8">
          <h1 className="flex items-center gap-3 text-3xl font-black text-slate-800"><Flag size={26} /> {t("Denúncias")}</h1>
          <p className="mt-3 max-w-3xl text-sm font-semibold leading-6 text-slate-500">
            {t("Uma disciplina denunciada por três contas sai do repositório até você decidir. Retirar vale para todos, menos para quem já copiou.")}
          </p>
          <div className="mt-4 flex gap-2">
            {(['open', 'resolved'] as const).map((value) => (
              <button
                key={value}
                type="button"
                aria-pressed={status === value}
                onClick={() => setStatus(value)}
                className={`min-h-11 rounded-xl px-4 text-sm font-black ${status === value ? 'bg-primary-dark text-white' : 'border-2 border-slate-200 text-slate-600'}`}
              >
                {value === 'open' ? t("Abertas") : t("Resolvidas")}
              </button>
            ))}
          </div>
        </section>
        {error && <p role="alert" className="rounded-xl bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700">{error}</p>}
        {reports === null && !error && <Loader2 className="mx-auto animate-spin text-primary" />}
        {reports?.length === 0 && (
          <p className="rounded-2xl border-2 border-dashed border-slate-200 p-6 text-center text-sm font-bold text-slate-500">{t("Nenhuma denúncia aqui.")}</p>
        )}
        {reports?.map((report) => (
          <article key={report.id} className="rounded-[1.5rem] border-2 border-slate-100 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="mr-auto text-lg font-black text-slate-800">{report.target_name}</h2>
              <span className={`rounded-full px-3 py-1 text-xs font-black ${report.hidden ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'}`}>
                {report.hidden ? t("Fora do ar") : t("No ar")}
              </span>
            </div>
            <p className="mt-2 text-sm font-bold text-slate-700">
              {t(REPORT_REASONS.find((item) => item.value === report.reason)?.label ?? report.reason)}
              {' · '}{report.kind === 'course' ? t("Matéria pronta") : t("Disciplina de estudante")}
              {' · '}{new Date(`${report.created_at}Z`).toLocaleDateString('pt-BR')}
            </p>
            {report.details && <p className="mt-2 whitespace-pre-line rounded-xl bg-slate-50 p-3 text-sm text-slate-700">{report.details}</p>}
            <div className="mt-4 flex flex-wrap gap-2">
              <button type="button" onClick={() => void read(report.id)} aria-expanded={content?.id === report.id} className="min-h-11 rounded-xl border-2 border-slate-200 px-4 text-sm font-bold text-slate-600">
                {t("Ler conteúdo")}
              </button>
              <button type="button" disabled={busy} onClick={() => void resolve(report.id, 'keep')} className="min-h-11 rounded-xl border-2 border-emerald-200 px-4 text-sm font-black text-emerald-700 disabled:opacity-50">
                {t("Manter no ar")}
              </button>
              <button type="button" disabled={busy} onClick={() => void resolve(report.id, 'remove')} className="min-h-11 rounded-xl bg-rose-600 px-4 text-sm font-black text-white disabled:opacity-50">
                {t("Retirar")}
              </button>
            </div>
            {content?.id === report.id && (content.subjects === null ? <Loader2 size={18} className="mt-4 animate-spin text-primary" /> : (
              <div className="mt-4 max-h-96 space-y-4 overflow-y-auto border-t-2 border-slate-100 pt-4">
                {content.subjects.length === 0 && <p className="text-sm font-semibold text-slate-500">{t("O conteúdo não existe mais.")}</p>}
                {content.subjects.map((subject) => (
                  <div key={subject.id}>
                    <h3 className="font-black text-slate-800">{subject.name}</h3>
                    {subject.lessons.map((lesson, index) => (
                      <details key={index} className="mt-2">
                        <summary className="cursor-pointer text-sm font-bold text-slate-700">{lesson.title}</summary>
                        <p className="mt-1 whitespace-pre-line text-sm text-slate-600">{lesson.text}</p>
                      </details>
                    ))}
                  </div>
                ))}
              </div>
            ))}
          </article>
        ))}
      </div>
    </main>
  );
}
