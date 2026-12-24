/**
 * Runs the script tests while Vercel builds the site, so a push that breaks one
 * of them does not go live. GitHub Actions runs them too, but the site is
 * published whether or not Actions ran.
 */
import { spawn } from 'node:child_process';
import { readdirSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { fileURLToPath } from 'node:url';

const directory = fileURLToPath(new URL('.', import.meta.url));
// These two open a browser, which the build machine does not have.
const NEEDS_BROWSER = new Set(['test-exam-generation-browser.mjs', 'test-subject-print.mjs']);

const waiting = readdirSync(directory).filter((name) => /^test-.*\.mjs$/.test(name) && !NEEDS_BROWSER.has(name));
if (waiting.length === 0) throw new Error('no script test was found');
const total = waiting.length;
const failed = [];

function run(name) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [directory + name], { cwd: directory + '..', timeout: 120_000 });
    let output = '';
    child.stdout.on('data', (chunk) => { output += chunk; });
    child.stderr.on('data', (chunk) => { output += chunk; });
    child.on('error', (error) => { output += error; });
    child.on('close', (code) => {
      if (code !== 0) {
        failed.push(name);
        console.error(`FAIL ${name}\n${output.trim().split('\n').slice(-40).join('\n')}`);
      }
      resolve();
    });
  });
}

async function worker() {
  for (let name = waiting.shift(); name; name = waiting.shift()) await run(name);
}

await Promise.all(Array.from({ length: Math.min(4, availableParallelism()) }, worker));
console.log(`${total - failed.length} of ${total} script tests passed`);
if (failed.length > 0) process.exit(1);
