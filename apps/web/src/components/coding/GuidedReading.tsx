'use client';

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { Minus, Pause, Play, Plus, RotateCcw, X } from 'lucide-react';
import { t, tf } from '@/lib/i18n';
import {
  buildGuidedWords, DEFAULT_GUIDED_READING_SPEED, GUIDED_READING_SPEEDS, guidedSentenceStart, guidedWordAt, SPIRAL_LOOPS, spiralPath,
} from './guided-reading';
import { type ReadingSegment } from './reading-guide';

const SPEED_STORAGE_KEY = 'english-kids-tutor.guided-reading-speed';
// A tab left in the background must not skip ahead when it comes back.
const MAX_FRAME_MS = 100;

// In font sizes, so the arrow grows with the text.
const SPIRAL_HEIGHT = 0.7;
const SPIRAL_PITCH = 0.45;

type GuidedStatus = 'off' | 'running' | 'paused' | 'done';
/** One stretch of a word on one line, relative to the text wrapper. */
interface WordBox { left: number; width: number; bottom: number; line: number; lineLeft: number }

/**
 * Guided reading: an arrow runs under the words at reading speed, pulling a
 * small spiral and a line behind it, and the page follows. The position lives in a ref and the drawing is updated
 * directly, so React only renders again when the sentence changes.
 */
export function useGuidedReading(segments: ReadingSegment[], onSentence: (sentence: number) => void) {
  const [status, setStatus] = useState<GuidedStatus>('off');
  const [speedIndex, setSpeedIndex] = useState<number>(GUIDED_READING_SPEEDS.indexOf(DEFAULT_GUIDED_READING_SPEED));
  const words = useMemo(() => buildGuidedWords(segments), [segments]);
  const wrapperRef = useRef<HTMLDivElement | null>(null);
  const textRef = useRef<HTMLParagraphElement | null>(null);
  const trailRef = useRef<SVGSVGElement | null>(null);
  const arrowRef = useRef<SVGPathElement | null>(null);
  const position = useRef(0);
  const layout = useRef<{ boxes: WordBox[][]; fontSize: number }>({ boxes: [], fontSize: 16 });
  const drawnLine = useRef(-1);
  const drawnSentence = useRef(-1);
  const speed = GUIDED_READING_SPEEDS[speedIndex];
  const active = status !== 'off';

  useEffect(() => {
    try {
      const stored = GUIDED_READING_SPEEDS.findIndex((value) => String(value) === window.localStorage.getItem(SPEED_STORAGE_KEY));
      if (stored >= 0) setSpeedIndex(stored);
    } catch {
      // The default speed still works when storage is unavailable.
    }
  }, []);

  // Another text: leave before a frame can apply the old position to it.
  useLayoutEffect(() => {
    position.current = 0;
    setStatus('off');
  }, [words]);

  function changeSpeed(delta: number) {
    const next = Math.min(Math.max(speedIndex + delta, 0), GUIDED_READING_SPEEDS.length - 1);
    setSpeedIndex(next);
    try {
      window.localStorage.setItem(SPEED_STORAGE_KEY, String(GUIDED_READING_SPEEDS[next]));
    } catch {
      // The current reading still uses the selected speed.
    }
  }

  const draw = useCallback(() => {
    const { boxes, fontSize } = layout.current;
    const { index, fraction } = guidedWordAt(words, position.current);
    const wordBoxes = boxes[index];
    if (!wordBoxes?.length) return;

    // A long word can break across lines: walk its pieces by width.
    let left = wordBoxes.reduce((sum, box) => sum + box.width, 0) * fraction;
    let box = wordBoxes[0];
    for (const piece of wordBoxes) {
      box = piece;
      if (left <= piece.width) break;
      left -= piece.width;
    }
    const tip = box.left + Math.min(left, box.width);
    const top = box.bottom - fontSize * 0.05;
    const drawn = tip - box.lineLeft;

    // The nested <svg> starts with the text line and clips its content, so the
    // line grows while the spiral travels in one piece with the arrow.
    const trail = trailRef.current;
    trail?.setAttribute('x', String(box.lineLeft));
    trail?.setAttribute('y', String(top));
    trail?.setAttribute('width', String(drawn));
    trail?.firstElementChild?.setAttribute('transform', `translate(${drawn - SPIRAL_LOOPS * SPIRAL_PITCH * fontSize} 0)`);
    arrowRef.current?.setAttribute('transform', `translate(${tip} ${top + (SPIRAL_HEIGHT * fontSize) / 2}) scale(${fontSize})`);

    if (drawnLine.current !== box.line) {
      drawnLine.current = box.line;
      const scroller = wrapperRef.current?.closest('main');
      if (scroller && wrapperRef.current) {
        const view = scroller.getBoundingClientRect();
        const y = wrapperRef.current.getBoundingClientRect().top + box.bottom - view.top;
        // The page only moves when the line leaves the comfortable middle.
        if (y < view.height * 0.15 || y > view.height * 0.6) {
          const reduceMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
          scroller.scrollTo({ top: scroller.scrollTop + y - view.height * 0.35, behavior: reduceMotion ? 'auto' : 'smooth' });
        }
      }
    }
    const { sentence } = words[index];
    if (drawnSentence.current !== sentence) {
      drawnSentence.current = sentence;
      onSentence(sentence);
    }
  }, [onSentence, words]);

  const measure = useCallback(() => {
    const wrapper = wrapperRef.current;
    const text = textRef.current;
    if (!wrapper || !text) return;
    const origin = wrapper.getBoundingClientRect();
    let line = -1;
    let lineBottom = 0;
    let lineLeft = 0;
    const range = document.createRange();
    const boxes = words.map((word) => {
      const node = text.children[word.segment]?.firstChild;
      if (!node) return [];
      range.setStart(node, word.start);
      range.setEnd(node, word.end);
      return Array.from(range.getClientRects()).map((rect): WordBox => {
        const left = rect.left - origin.left;
        const bottom = rect.bottom - origin.top;
        if (line < 0 || Math.abs(lineBottom - bottom) > rect.height / 2) {
          line += 1;
          lineBottom = bottom;
          lineLeft = left;
        }
        return { left, width: rect.width, bottom, line, lineLeft };
      });
    });
    const fontSize = parseFloat(getComputedStyle(text).fontSize) || 16;
    layout.current = { boxes, fontSize };
    const trail = trailRef.current;
    trail?.setAttribute('height', String(SPIRAL_HEIGHT * fontSize));
    trail?.firstElementChild?.setAttribute('d', spiralPath((SPIRAL_HEIGHT * fontSize) / 2, fontSize * 0.25, SPIRAL_PITCH * fontSize));
    trail?.firstElementChild?.setAttribute('stroke-width', String(Math.max(fontSize * 0.1, 1.6)));
    drawnLine.current = -1;
    draw();
  }, [draw, words]);

  // Font size, window size and rotation all move the words.
  useEffect(() => {
    if (!active || !textRef.current) return;
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(textRef.current);
    return () => observer.disconnect();
  }, [active, measure]);

  useEffect(() => {
    if (status !== 'running') return;
    let frame = 0;
    let previous: number | null = null;
    const total = words.length;
    function tick(now: number) {
      const elapsed = previous === null ? 0 : Math.min(now - previous, MAX_FRAME_MS);
      previous = now;
      position.current = Math.min(position.current + (elapsed * speed) / 60_000, total);
      draw();
      if (position.current >= total) setStatus((current) => (current === 'running' ? 'done' : current));
      else frame = window.requestAnimationFrame(tick);
    }
    frame = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(frame);
  }, [draw, speed, status, words]);

  const start = useCallback((sentence = 0) => {
    if (words.length === 0) return;
    position.current = guidedSentenceStart(words, sentence);
    drawnLine.current = -1;
    drawnSentence.current = -1;
    setStatus('running');
  }, [words]);

  const stop = useCallback(() => setStatus('off'), []);
  const toggle = useCallback(() => {
    setStatus((current) => (current === 'running' ? 'paused' : current === 'paused' ? 'running' : current));
  }, []);

  /** The arrow keys jump between sentences without leaving the guided mode. */
  const seek = useCallback((sentence: number) => {
    position.current = guidedSentenceStart(words, sentence);
    setStatus((current) => (current === 'done' ? 'paused' : current));
    draw();
  }, [draw, words]);

  // The space bar pauses and continues, unless it belongs to a focused control.
  useEffect(() => {
    if (status !== 'running' && status !== 'paused') return;
    function handleKey(event: KeyboardEvent) {
      if (event.key !== ' ' || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      const target = event.target as HTMLElement | null;
      if (target?.closest?.('button, a, input, textarea, select, [contenteditable="true"]')) return;
      event.preventDefault();
      if (!event.repeat) toggle();
    }
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [status, toggle]);

  return {
    status, active, speed, wordCount: words.length,
    canSlowDown: speedIndex > 0, canSpeedUp: speedIndex < GUIDED_READING_SPEEDS.length - 1,
    changeSpeed, start, stop, toggle, seek,
    wrapperRef, textRef, trailRef, arrowRef,
  };
}

type GuidedReadingState = ReturnType<typeof useGuidedReading>;

export function GuidedReadingArrow({ guided }: { guided: GuidedReadingState }) {
  if (!guided.active) return null;
  return (
    <svg data-testid="guided-reading-arrow" aria-hidden className="pointer-events-none absolute inset-0 h-full w-full overflow-visible text-primary">
      <svg ref={guided.trailRef}>
        <path fill="none" stroke="currentColor" strokeLinecap="round" />
      </svg>
      {/* The tip, drawn for a 1px font and scaled to the reader's size. */}
      <path ref={guided.arrowRef} d="M-0.08 -0.32L0.46 0L-0.08 0.32Z" fill="currentColor" />
    </svg>
  );
}

export function GuidedReadingStart({ guided, sentence }: { guided: GuidedReadingState; sentence: number }) {
  if (guided.active || guided.wordCount === 0) return null;
  return (
    <button
      type="button"
      onClick={(event) => {
        // Otherwise the space bar would belong to a button that just vanished.
        event.currentTarget.blur();
        guided.start(Math.max(sentence, 0));
      }}
      className="inline-flex min-h-11 shrink-0 items-center gap-2 rounded-2xl bg-primary-dark px-4 py-2 text-xs font-black text-white"
    >
      <Play size={15} fill="currentColor" />
      {t('Iniciar leitura guiada')}
    </button>
  );
}

const ROUND_BUTTON = 'flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-slate-200 text-slate-600 transition hover:bg-slate-100 hover:text-primary disabled:cursor-not-allowed disabled:opacity-35';

/** Stays above the footer, so pausing never needs scrolling back up. */
export function GuidedReadingBar({ guided }: { guided: GuidedReadingState }) {
  if (!guided.active) return null;
  const done = guided.status === 'done';
  const running = guided.status === 'running';
  return (
    <div role="group" aria-label={t('Leitura guiada')} className="shrink-0 border-t border-slate-200 dialog-sheet px-3 py-2 sm:px-7">
      <div className="mx-auto flex w-full max-w-[72ch] items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => (done ? guided.start() : guided.toggle())}
          className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-primary-dark px-3 py-2 text-xs font-black text-white sm:px-4 sm:text-sm"
        >
          {done ? <RotateCcw size={16} /> : running ? <Pause size={16} fill="currentColor" /> : <Play size={16} fill="currentColor" />}
          {done ? t('Ler de novo') : running ? t('Pausar') : t('Continuar')}
        </button>
        {done ? (
          <p role="status" className="min-w-0 flex-1 text-center text-xs font-bold text-emerald-700 sm:text-sm">{t('Você leu esta parte até o fim!')}</p>
        ) : (
          <div className="flex items-center gap-1 sm:gap-2">
            <button type="button" onClick={() => guided.changeSpeed(-1)} disabled={!guided.canSlowDown} aria-label={t('Ler mais devagar')} title={t('Ler mais devagar')} className={ROUND_BUTTON}>
              <Minus size={16} />
            </button>
            <span aria-live="polite" className="w-[5.5rem] text-center text-xs font-black leading-tight text-slate-600">
              {tf('{speed} palavras/min', { speed: guided.speed })}
            </span>
            <button type="button" onClick={() => guided.changeSpeed(1)} disabled={!guided.canSpeedUp} aria-label={t('Ler mais rápido')} title={t('Ler mais rápido')} className={ROUND_BUTTON}>
              <Plus size={16} />
            </button>
          </div>
        )}
        <button type="button" onClick={guided.stop} aria-label={t('Sair da leitura guiada')} title={t('Sair da leitura guiada')} className={ROUND_BUTTON}>
          <X size={17} />
        </button>
      </div>
    </div>
  );
}
