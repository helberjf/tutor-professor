'use client';

import { useEffect, useState } from 'react';
import { t, tf } from '@/lib/i18n';

const FONT_SIZES = [14, 16, 18, 21, 24] as const;
const DEFAULT_FONT_INDEX = 1;
const FONT_STORAGE_KEY = 'english-kids-tutor.reading-font-index';

export function useReadingFontSize() {
  const [fontIndex, setFontIndex] = useState(DEFAULT_FONT_INDEX);

  useEffect(() => {
    // Wait until mount to read the preference without changing the first client render.
    try {
      const stored = window.localStorage.getItem(FONT_STORAGE_KEY);
      if (!stored?.trim()) return;
      const index = Number(stored);
      if (Number.isInteger(index) && index >= 0 && index < FONT_SIZES.length) {
        setFontIndex(index);
      }
    } catch {
      // The default still works when storage is unavailable.
    }
  }, []);

  function changeFontSize(delta: number) {
    const next = Math.min(Math.max(fontIndex + delta, 0), FONT_SIZES.length - 1);
    setFontIndex(next);
    try {
      window.localStorage.setItem(FONT_STORAGE_KEY, String(next));
    } catch {
      // The current reading session still uses the selected size.
    }
  }

  return {
    fontSize: FONT_SIZES[fontIndex],
    canShrink: fontIndex > 0,
    canGrow: fontIndex < FONT_SIZES.length - 1,
    changeFontSize,
  };
}

export function ReadingFontControls({ fontSize, canShrink, canGrow, changeFontSize }: ReturnType<typeof useReadingFontSize>) {
  return (
    <div className="flex shrink-0 items-center rounded-xl border border-slate-200 sm:rounded-2xl">
      <button
        type="button"
        onClick={() => changeFontSize(-1)}
        disabled={!canShrink}
        aria-label={t("Diminuir tamanho da letra")}
        title={t("Diminuir tamanho da letra")}
        className="flex h-10 w-8 items-center justify-center rounded-l-xl text-xs font-black text-slate-600 transition hover:bg-slate-100 hover:text-primary disabled:cursor-not-allowed disabled:opacity-35 sm:h-11 sm:w-9 sm:rounded-l-2xl lg:h-10"
      >
        A<span className="text-[0.6rem]">−</span>
      </button>
      <span className="sr-only" aria-live="polite">{tf("Texto em {size} pixels", { size: fontSize })}</span>
      <button
        type="button"
        onClick={() => changeFontSize(1)}
        disabled={!canGrow}
        aria-label={t("Aumentar tamanho da letra")}
        title={t("Aumentar tamanho da letra")}
        className="flex h-10 w-8 items-center justify-center rounded-r-xl border-l border-slate-200 text-sm font-black text-slate-600 transition hover:bg-slate-100 hover:text-primary disabled:cursor-not-allowed disabled:opacity-35 sm:h-11 sm:w-9 sm:rounded-r-2xl lg:h-10"
      >
        A<span className="text-[0.6rem]">+</span>
      </button>
    </div>
  );
}
