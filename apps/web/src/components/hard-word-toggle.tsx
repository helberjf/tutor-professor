'use client';

import { useState } from 'react';
import { Flag } from 'lucide-react';

import { api, type VocabularyWord } from '@/lib/api';
import { t } from '@/lib/i18n';

interface HardWordToggleProps {
  id: number;
  word: string;
  isHard: boolean;
  onChange?: (word: VocabularyWord) => void;
}

/** Marks a word as hard, so the reviews ask it more often, or takes the mark away. */
export function HardWordToggle({ id, word, isHard, onChange }: HardWordToggleProps) {
  const [marked, setMarked] = useState(isHard);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  async function toggle() {
    setSaving(true);
    setFailed(false);
    try {
      const saved = await api.updateWord(id, { is_hard: !marked });
      setMarked(saved.is_hard);
      onChange?.(saved);
    } catch {
      setFailed(true);
    } finally {
      setSaving(false);
    }
  }

  const label = marked ? t('Difícil') : t('Marcar como difícil');

  return (
    <div>
      <button
        type="button"
        aria-label={`${label}: ${word}`}
        onClick={() => void toggle()}
        disabled={saving}
        className={`inline-flex min-h-11 items-center gap-2 rounded-full border-2 px-4 py-2 text-sm font-bold transition ${
          marked ? 'border-amber-400 bg-amber-100 text-amber-800' : 'border-slate-200 text-slate-600 hover:border-amber-400'
        }`}
      >
        <Flag size={16} aria-hidden fill={marked ? 'currentColor' : 'none'} />
        {label}
      </button>
      {failed && <p role="alert" className="mt-1 text-xs font-bold text-rose-700">{t('Não foi possível salvar. Tente de novo.')}</p>}
    </div>
  );
}
