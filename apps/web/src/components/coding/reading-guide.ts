/** A piece of a lesson body: either one sentence the reading guide can mark,
 *  or the whitespace between sentences, kept verbatim so `pre-wrap` still
 *  shows the paragraph breaks. */
export interface ReadingSegment {
  text: string;
  sentence: number | null;
}

// A sentence runs from its first visible character to the first ., ! , ? or …
// that is followed by whitespace (so "1.5" and "arn:aws:states:::" stay whole),
// or to the end of its line, since list items often carry no full stop.
const SENTENCE = /\S[\s\S]*?(?:[.!?…]+["'”’)\]]*(?=\s|$)|(?=\n)|$)/g;

export function splitReadingSentences(body: string): ReadingSegment[] {
  const segments: ReadingSegment[] = [];
  let cursor = 0;
  let sentence = 0;
  for (const match of body.matchAll(SENTENCE)) {
    const start = match.index ?? 0;
    if (start > cursor) segments.push({ text: body.slice(cursor, start), sentence: null });
    segments.push({ text: match[0], sentence: sentence++ });
    cursor = start + match[0].length;
  }
  if (cursor < body.length) segments.push({ text: body.slice(cursor), sentence: null });
  return segments;
}

/** Arrow keys typed into a field, or with a modifier, belong to someone else. */
export function isReadingGuideKey(event: KeyboardEvent): boolean {
  if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return false;
  if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return false;
  const target = event.target as HTMLElement | null;
  if (!target) return true;
  return !(target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName));
}
