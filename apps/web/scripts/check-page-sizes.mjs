// What each page makes a phone download before it works, measured on the last
// `pnpm build`. Fails when a page passes its limit, so weight is added on purpose.
import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

const LIMIT_KB = 150;
// Heavier today for a reason of their own.
const LIMITS = { '/study': 165, '/study-log': 155 };

const build = new URL('../.next/', import.meta.url);
const { pages } = JSON.parse(readFileSync(new URL('app-build-manifest.json', build), 'utf8'));
const sizes = new Map();
const size = file => {
  if (!sizes.has(file)) sizes.set(file, gzipSync(readFileSync(new URL(file, build))).length / 1000);
  return sizes.get(file);
};

const report = Object.entries(pages)
  .filter(([name]) => name.endsWith('/page'))
  .map(([name, files]) => ({
    page: name.replace(/\/page$/, '') || '/',
    kb: files.filter(file => file.endsWith('.js')).reduce((total, file) => total + size(file), 0),
  }))
  .sort((left, right) => right.kb - left.kb);

const heavy = report.filter(({ page, kb }) => kb > (LIMITS[page] ?? LIMIT_KB));
for (const { page, kb } of heavy.length ? heavy : report.slice(0, 5)) {
  console.log(`${kb.toFixed(0).padStart(4)} kB  ${page}  (limite ${LIMITS[page] ?? LIMIT_KB})`);
}
if (heavy.length) {
  console.error('Página acima do limite. Carregue sob demanda (next/dynamic) ou aumente o limite de propósito.');
  process.exit(1);
}
console.log(`${report.length} páginas dentro do limite.`);
