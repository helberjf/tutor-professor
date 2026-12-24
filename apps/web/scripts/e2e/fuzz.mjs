// Sets the variable on every shell, which `E2E_FUZZ=1 playwright` does not.
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { join, dirname } from 'node:path';

const cli = join(dirname(createRequire(import.meta.url).resolve('@playwright/test/package.json')), 'cli.js');
const result = spawnSync(process.execPath, [cli, 'test', 'e2e/fuzz', '--project=chromium', '--workers=2', ...process.argv.slice(2)], {
  stdio: 'inherit',
  env: { ...process.env, E2E_FUZZ: '1', E2E_COMPILED: '1' },
});
process.exit(result.status ?? 1);
