'use client';

import { useEffect, useRef } from 'react';

/**
 * Position a new study destination after its content has rendered. With
 * `holdOpening`, the destination the page opened on stays where it is: only
 * what the student does next moves the screen.
 */
export function useStudyContentScroll<T extends HTMLElement>(destination: string, ready = true, holdOpening = false) {
  const targetRef = useRef<T>(null);
  const openingRef = useRef<string | null>(holdOpening ? destination : null);

  useEffect(() => {
    if (!ready) return;
    const isOpening = openingRef.current === destination;
    openingRef.current = null;
    if (isOpening) return;
    const frame = window.requestAnimationFrame(() => {
      targetRef.current?.scrollIntoView({ block: 'start', behavior: 'auto' });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [destination, ready]);

  return targetRef;
}
