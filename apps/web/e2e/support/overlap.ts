import type { Page } from '@playwright/test';

/**
 * Controls that sit on top of each other, as a finger or a mouse would find them.
 *
 * Two checks: no two controls of the page share the same place, and every control
 * can be scrolled to a position where nothing covers it. A bar that floats over
 * the page (header, bottom shortcuts) has to be free all the time.
 */
export async function findOverlaps(page: Page): Promise<string[]> {
  return page.evaluate(async () => {
    const CONTROLS = 'a[href], button, input:not([type="hidden"]), select, textarea, summary, [role="button"], [role="tab"]';
    const FIELDS = 'input, select, textarea';
    const problems = new Set<string>();
    type Box = { left: number; top: number; right: number; bottom: number };

    const nameOf = (element: Element) => {
      const text = (element.getAttribute('aria-label') || (element as HTMLElement).innerText || element.id || element.className.toString()).trim();
      return `${element.tagName.toLowerCase()} "${text.replace(/\s+/g, ' ').slice(0, 48)}"`;
    };
    /** A link in the middle of a text has one box per line; the rest has one. */
    const linesOf = (element: Element): DOMRect[] => (
      getComputedStyle(element).display === 'inline' ? [...element.getClientRects()] : [element.getBoundingClientRect()]
    );
    /** What is left of the element after its scrolling and clipping parents. */
    const boxOf = (element: Element, box = linesOf(element)[0]): Box | null => {
      if (!box) return null;
      const seen: Box = { left: box.left, top: box.top, right: box.right, bottom: box.bottom };
      for (let parent = element.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
        const style = getComputedStyle(parent);
        if (style.overflowX === 'visible' && style.overflowY === 'visible') continue;
        const clip = parent.getBoundingClientRect();
        seen.left = Math.max(seen.left, clip.left); seen.right = Math.min(seen.right, clip.right);
        seen.top = Math.max(seen.top, clip.top); seen.bottom = Math.min(seen.bottom, clip.bottom);
      }
      return seen.right - seen.left > 8 && seen.bottom - seen.top > 8 ? seen : null;
    };
    const floats = (element: Element) => {
      for (let node: Element | null = element; node; node = node.parentElement) {
        if (getComputedStyle(node).position === 'fixed') return true;
      }
      return false;
    };
    const belongs = (hit: Element | null, element: Element) => Boolean(hit && (
      element === hit || element.contains(hit) || (hit.closest('label') && [...((element as HTMLInputElement).labels ?? [])].includes(hit.closest('label')!))
    ));
    /** The element that covers this one, or null when it can be pressed all over. */
    const coverOf = (element: Element, box: Box): Element | null => {
      for (const [x, y] of [[0.5, 0.5], [0.15, 0.25], [0.85, 0.25], [0.15, 0.75], [0.85, 0.75]]) {
        // A button inside a field, such as "show password", is meant to be there.
        if (element.matches(FIELDS) && x > 0.5) continue;
        const hit = document.elementFromPoint(box.left + (box.right - box.left) * x, box.top + (box.bottom - box.top) * y);
        if (!belongs(hit, element) && hit && !hit.contains(element)) return hit;
      }
      return null;
    };

    const controls = [...document.querySelectorAll(CONTROLS)].filter((element) =>
      !element.closest('.skip-link, nextjs-portal') && element.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && boxOf(element));

    // 1. Same place, whatever is painted on top. Floating ones are measured apart:
    //    they move over the page while it scrolls.
    for (const group of [controls.filter(floats), controls.filter((element) => !floats(element))]) {
      const boxes = group.flatMap((element) => linesOf(element).map((line) => ({ element, box: boxOf(element, line)! })).filter(({ box }) => box));
      boxes.forEach((first, index) => boxes.slice(index + 1).forEach((second) => {
        if (first.element === second.element || first.element.contains(second.element) || second.element.contains(first.element)) return;
        if (first.element.matches(FIELDS) || second.element.matches(FIELDS)) return;
        const width = Math.min(first.box.right, second.box.right) - Math.max(first.box.left, second.box.left);
        const height = Math.min(first.box.bottom, second.box.bottom) - Math.max(first.box.top, second.box.top);
        if (width > 1 && height > 1) problems.add(`${nameOf(first.element)} e ${nameOf(second.element)} ocupam o mesmo lugar (${Math.round(width)}x${Math.round(height)})`);
      }));
    }

    // 2. Free at some point of the scroll; the floating ones, at every point.
    const waiting = new Map<Element, string>(controls.filter((element) => !floats(element)).map((element) => [element, 'nunca aparece inteiro']));
    const floating = controls.filter(floats);
    const step = Math.max(120, Math.round(innerHeight * 0.4));
    const last = Math.max(0, document.documentElement.scrollHeight - innerHeight);
    for (let top = 0; ; top = Math.min(last, top + step)) {
      window.scrollTo({ top, behavior: 'instant' });
      await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
      for (const element of floating) {
        const box = boxOf(element);
        const cover = box && coverOf(element, box);
        if (cover) problems.add(`${nameOf(element)}, que flutua, fica embaixo de ${nameOf(cover)}`);
      }
      for (const element of [...waiting.keys()]) {
        const box = boxOf(element);
        if (!box || box.top < 0 || box.bottom > innerHeight) continue;
        const cover = coverOf(element, box);
        if (cover) waiting.set(element, `coberto por ${nameOf(cover)}`); else waiting.delete(element);
      }
      if (top >= last) break;
    }
    for (const [element, reason] of waiting) {
      // Taller than the screen: it cannot be seen whole, and that is not an overlap.
      if (reason === 'nunca aparece inteiro') continue;
      problems.add(`${nameOf(element)}: ${reason}`);
    }
    window.scrollTo({ top: 0, behavior: 'instant' });
    return [...problems];
  });
}

/** Words of the page cut in two lines, as "Administrativ-o" in a narrow row. */
export async function findBrokenWords(page: Page) {
  return page.evaluate(() => {
    const broken = new Set<string>();
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode as Text;
      const parent = node.parentElement;
      if (!parent || parent.closest('script, style, pre, code, [aria-hidden="true"], nextjs-portal') || !parent.checkVisibility()) continue;
      for (const match of node.data.matchAll(/[\p{L}\p{N}]{3,}/gu)) {
        const range = document.createRange();
        range.setStart(node, match.index);
        range.setEnd(node, match.index + match[0].length);
        const tops = new Set([...range.getClientRects()].filter(rect => rect.width > 0).map(rect => Math.round(rect.top)));
        if (tops.size > 1) broken.add(match[0]);
      }
    }
    return [...broken];
  });
}

/**
 * A picture of the whole page as one tall screen. Playwright's `fullPage` keeps
 * the bars where they were in the small window, over buttons that are free on
 * the real screen.
 */
export async function printWholePage(page: Page, path: string) {
  const size = page.viewportSize()!;
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  await page.setViewportSize({ width: size.width, height: await page.evaluate(() => document.documentElement.scrollHeight) });
  await page.screenshot({ path });
  await page.setViewportSize(size);
}
