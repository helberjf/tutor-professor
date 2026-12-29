'use client';

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';
import { Globe, Loader2, Lock, X } from 'lucide-react';

import { SharedCourseList } from '@/components/coding/SharedCourseList';
import { api, createCurriculumApi, curriculumBase, type ProgrammingSubject, type StudyDiscipline } from '@/lib/api';
import { t } from '@/lib/i18n';

const inputClass = 'mt-1 min-h-12 w-full rounded-2xl border-2 border-slate-300 bg-white px-4 text-base font-semibold text-slate-800 outline-none focus:border-primary';

/** "Criar nova disciplina": Francês, Direito... Its subjects are created inside it. */
export function CreateDisciplineModal({
  onClose,
  onCreated,
  onOpenRepository,
}: {
  onClose: () => void;
  onOpenRepository: () => void;
  onCreated: (discipline: StudyDiscipline) => void;
}) {
  const curriculum = useMemo(() => createCurriculumApi(curriculumBase('general')), []);
  const [name, setName] = useState('');
  const [emoji, setEmoji] = useState('');
  const [description, setDescription] = useState('');
  // Nothing is chosen for the student: publishing has to be their answer.
  const [isPublic, setIsPublic] = useState<boolean | null>(null);
  const [canPublish, setCanPublish] = useState<boolean | null>(null);
  const [publicCount, setPublicCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    api.getRepository()
      .then((repository) => {
        if (cancelled) return;
        setCanPublish(repository.can_publish);
        setPublicCount(repository.items.length);
      })
      // Without an answer nobody is asked, and the discipline stays private.
      .catch(() => { if (!cancelled) setCanPublish(false); });
    return () => { cancelled = true; };
  }, []);

  const unanswered = canPublish === null || (canPublish && isPublic === null);

  // Why the button is off, said next to it.
  const missing = !name.trim()
    ? t('Escreva o nome para criar a disciplina.')
    : canPublish && isPublic === null
      ? t('Escolha se ela será pública ou só sua.')
      : canPublish === null
        ? t('Conferindo as opções da sua conta.')
        : '';

  // A ready subject brings its discipline along: open that one.
  async function handleAdded(subjects: ProgrammingSubject[]) {
    try {
      const discipline = (await api.getStudyDisciplines()).find((item) => item.id === subjects[0]?.discipline_id);
      if (discipline) onCreated(discipline);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("Não foi possível abrir a disciplina."));
    }
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!name.trim() || unanswered) return;
    setLoading(true);
    setError('');
    try {
      const discipline = await api.createStudyDiscipline({
        name: name.trim(),
        icon_emoji: emoji.trim() || undefined,
        description: description.trim() || undefined,
        is_public: canPublish === true && isPublic === true,
      });
      onCreated(discipline);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t("Não foi possível criar a disciplina."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div role="dialog" aria-modal="true" aria-labelledby="create-discipline-title" className="flex max-h-[90dvh] w-full max-w-md flex-col overflow-hidden rounded-3xl bg-white shadow-2xl">
        <div className="flex shrink-0 items-center justify-between px-6 pb-2 pt-4">
          <h2 id="create-discipline-title" className="text-xl font-black text-slate-800">{t("Nova disciplina")}</h2>
          <button type="button" onClick={onClose} aria-label={t("Fechar")} className="flex h-11 w-11 items-center justify-center rounded-xl text-slate-600 hover:bg-slate-100">
            <X size={20} />
          </button>
        </div>
        <div className="min-h-0 overflow-y-auto px-6 pb-6">
        <p className="mb-5 text-sm font-semibold text-slate-600">
          {t("Uma disciplina reúne matérias, como Programação reúne Python e React. Depois de criar, adicione as matérias dela.")}
        </p>
        <SharedCourseList
          curriculum={curriculum}
          query={name}
          disabled={loading}
          onAdded={(subjects) => void handleAdded(subjects)}
        />
        {publicCount > 0 && (
          <button
            type="button"
            onClick={onOpenRepository}
            className="mb-5 flex min-h-12 w-full items-center justify-center gap-2 rounded-2xl border-2 border-slate-200 px-4 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <Globe size={17} /> {t("Ver disciplinas de outros estudantes")}
          </button>
        )}
        <form onSubmit={handleSubmit} className="space-y-4">
          <label className="block text-sm font-bold text-slate-800">
            {t("Nome da disciplina")}
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder={t("Ex.: Francês")}
              maxLength={60}
              required
              autoFocus
              className={inputClass}
            />
          </label>
          <label className="block text-sm font-bold text-slate-800">
            {t("Descrição (opcional)")}
            <input value={description} onChange={(event) => setDescription(event.target.value)} maxLength={500} className={inputClass} />
          </label>
          <label className="block text-sm font-bold text-slate-800">
            {t("Emoji da disciplina (opcional)")}
            <input value={emoji} onChange={(event) => setEmoji(event.target.value)} maxLength={4} className={inputClass} />
          </label>
          {canPublish && (
            <fieldset>
              <legend className="mb-2 text-sm font-black text-slate-800">{t("Quer deixar esta disciplina pública?")}</legend>
              <div className="grid grid-cols-2 gap-2">
                {([[true, t("Sim, pública"), Globe], [false, t("Não, só minha"), Lock]] as const).map(([value, label, Icon]) => (
                  <label
                    key={label}
                    className={`flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-2xl border-2 px-3 text-sm font-bold focus-within:ring-2 focus-within:ring-primary ${
                      isPublic === value ? 'border-primary bg-primary-light text-primary-dark' : 'border-slate-200 text-slate-600'
                    }`}
                  >
                    <input type="radio" name="visibility" className="sr-only" checked={isPublic === value} onChange={() => setIsPublic(value)} />
                    <Icon size={16} /> {label}
                  </label>
                ))}
              </div>
              <p className="mt-2 text-xs font-medium leading-5 text-slate-500">
                {t("Pública: outros adultos podem ver e copiar as aulas, questões e flashcards, sem o seu nome. Anotações e progresso nunca aparecem. Você pode mudar depois, mas quem já copiou fica com a cópia.")}{' '}
                <Link href="/termos#disciplinas-abertas" target="_blank" className="font-bold text-primary-dark underline">{t("Ver as regras")}</Link>
              </p>
            </fieldset>
          )}
          {error && <p className="rounded-2xl bg-rose-50 px-4 py-2 text-sm font-bold text-rose-700">{error}</p>}
          {missing && <p id="create-discipline-missing" className="text-sm font-semibold text-slate-600">{missing}</p>}
          <div className="flex gap-3 pt-1">
            <button type="button" onClick={onClose} className="min-h-12 flex-1 rounded-2xl border-2 border-slate-200 py-3 font-bold text-slate-700 hover:bg-slate-50">
              {t("Cancelar")}
            </button>
            <button
              type="submit"
              disabled={loading || Boolean(missing)}
              title={missing || undefined}
              aria-describedby={missing ? 'create-discipline-missing' : undefined}
              className="flex min-h-12 flex-1 items-center justify-center gap-2 rounded-2xl bg-primary-dark py-3 font-black text-white hover:bg-primary-dark disabled:opacity-50"
            >
              {loading ? <Loader2 size={18} className="animate-spin" /> : t("Criar disciplina")}
            </button>
          </div>
        </form>
        </div>
      </div>
    </div>
  );
}
