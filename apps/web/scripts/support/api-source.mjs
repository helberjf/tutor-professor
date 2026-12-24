/**
 * The API's source as one text, for tests that check a rule rather than a file.
 *
 * Routes used to live in main.py and now live in routers/, so a test that read
 * only main.py stopped finding them. Decorators are written the way main.py had
 * them, and each file keeps its order.
 */
import { readFileSync, readdirSync } from 'node:fs';

const api = new URL('../../../api/', import.meta.url);

export function apiSource() {
  const routers = readdirSync(new URL('routers/', api))
    .filter((name) => name.endsWith('.py'))
    .sort()
    .map((name) => `routers/${name}`);
  return ['main.py', 'deps.py', ...routers]
    .map((name) => readFileSync(new URL(name, api), 'utf8'))
    .join('\n')
    .replaceAll('\r\n', '\n')
    .replaceAll('@router.', '@app.');
}

/** One Python function, from its `def` to the next top-level statement. */
export function apiFunction(source, name) {
  const start = source.indexOf(`\ndef ${name}(`);
  if (start === -1) return '';
  const rest = source.slice(start + 1);
  const end = rest.slice(1).search(/\n(?:@|def |class |async def |[A-Za-z_]+ ?=)/);
  return end === -1 ? rest : rest.slice(0, end + 1);
}
