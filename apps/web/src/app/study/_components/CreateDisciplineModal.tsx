'use client';

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';
import { Globe, Loader2, Lock, X } from 'lucide-react';

import { SharedCourseList } from '@/components/coding/SharedCourseList';
import { api, createCurriculumApi, curriculumBase, type ProgrammingSubject, type StudyDiscipline } from '@/lib/api';
import { t } from '@/lib/i18n';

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
      <div className="max-h-[90vh] w-full max-w-md overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-xl font-black text-slate-800">{t("Nova disciplina")}</h2>
          <button type="button" onClick={onClose} aria-label={t("Fechar")} className="rounded-xl p-2 text-slate-400 hover:bg-slate-100">
            <X size={20} />
          </button>
        </div>
        <p className="mb-5 text-sm font-semibold text-slate-500">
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
          <div className="flex gap-3">
            <input
              aria-label={t("Emoji da disciplina")}
              value={emoji}
              onChange={(event) => setEmoji(event.target.value)}
              placeholder="🇫🇷"
              maxLength={4}
              className="w-16 rounded-2xl border-2 border-slate-200 bg-white px-3 py-3 text-center text-xl outline-none focus:border-primary"
            />
            <input
              aria-label={t("Nome da disciplina")}
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder={t("Nome da disciplina (ex: Francês)")}
              maxLength={100}
              required
              autoFocus
              className="min-w-0 flex-1 rounded-2xl border-2 border-slate-200 bg-white px-4 py-3 font-semibold text-slate-700 outline-none focus:border-primary"
            />
          </div>
          <input
            aria-label={t("Descrição")}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder={t("Descrição (opcional)")}
            maxLength={500}
            className="w-full rounded-2xl border-2 border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 outline-none focus:border-primary"
          />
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
          <div className="flex gap-3 pt-1">
            <button type="button" onClick={onClose} className="flex-1 rounded-2xl border-2 border-slate-200 py-3 font-bold text-slate-600 hover:bg-slate-50">
              {t("Cancelar")}
            </button>
            <button
              type="submit"
              disabled={loading || !name.trim() || unanswered}
              className="flex flex-1 items-center justify-center gap-2 rounded-2xl bg-primary-dark py-3 font-black text-white hover:bg-primary-dark disabled:opacity-50"
            >
              {loading ? <Loader2 size={18} className="animate-spin" /> : t("Criar disciplina")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
