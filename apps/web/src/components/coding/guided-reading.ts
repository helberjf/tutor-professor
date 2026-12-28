import { type ReadingSegment } from './reading-guide';

export const GUIDED_READING_SPEEDS = [80, 110, 140, 170, 200, 230, 260, 300, 350, 400] as const;
export const DEFAULT_GUIDED_READING_SPEED = 170;

export interface GuidedWord {
  /** Index in the segment list, which is also the index of its <span>. */
  segment: number;
  start: number;
  end: number;
  sentence: number;
  /** Where the word ends in the whole text, measured in average words. */
  until: number;
}

/**
 * Every word of the text with the share of the reading time it takes. Long
 * words and full stops take longer, as they do for the eyes, but the shares
 * always add up to the word count, so the chosen words per minute stays true.
 */
export function buildGuidedWords(segments: ReadingSegment[]): GuidedWord[] {
  const words: GuidedWord[] = [];
  const weights: number[] = [];
  segments.forEach((segment, index) => {
    if (segment.sentence === null) return;
    for (const match of segment.text.matchAll(/\S+/g)) {
      const start = match.index ?? 0;
      const word = match[0];
      const pause = /[.!?…]["'”’)\]]*$/.test(word) ? 0.8 : /[,;:]$/.test(word) ? 0.35 : 0;
      words.push({ segment: index, start, end: start + word.length, sentence: segment.sentence, until: 0 });
      weights.push(0.5 + Math.min(word.length, 24) * 0.1 + pause);
    }
  });
  const total = weights.reduce((sum, weight) => sum + weight, 0);
  let until = 0;
  words.forEach((word, index) => {
    until += (weights[index] * words.length) / total;
    word.until = until;
  });
  return words;
}

/** The word being read at a position, and how much of it has been read (0–1). */
export function guidedWordAt(words: GuidedWord[], position: number): { index: number; fraction: number } {
  if (words.length === 0) return { index: -1, fraction: 0 };
  let low = 0;
  let high = words.length - 1;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (words[middle].until > position) high = middle;
    else low = middle + 1;
  }
  const from = low === 0 ? 0 : words[low - 1].until;
  const fraction = (position - from) / (words[low].until - from);
  return { index: low, fraction: Math.min(Math.max(fraction, 0), 1) };
}

/** Where a sentence starts, on the same scale as `until`. */
export function guidedSentenceStart(words: GuidedWord[], sentence: number): number {
  const index = words.findIndex((word) => word.sentence >= sentence);
  return index <= 0 ? 0 : words[index - 1].until;
}

const SAMPLES_PER_LOOP = 14;
export const SPIRAL_LOOPS = 3;
// Longer than any line of text; what falls before the line is clipped away.
const TRAIL = 6000;

/**
 * The trail of the arrow: a straight line that turns into a few loops, like the
 * wire of a notebook, and ends at x = SPIRAL_LOOPS * pitch, where the tip goes.
 */
export function spiralPath(centerY: number, radius: number, pitch: number): string {
  let path = `M${-TRAIL} ${centerY.toFixed(1)}`;
  for (let sample = 0; sample <= SPIRAL_LOOPS * SAMPLES_PER_LOOP; sample += 1) {
    const turns = sample / SAMPLES_PER_LOOP;
    // A quarter turn ahead, so both ends meet the straight line at its height.
    const angle = (turns + 0.25) * Math.PI * 2;
    const x = turns * pitch + radius - radius * Math.sin(angle);
    const y = centerY - radius * Math.cos(angle);
    path += `L${x.toFixed(1)} ${y.toFixed(1)}`;
  }
  return path;
}
