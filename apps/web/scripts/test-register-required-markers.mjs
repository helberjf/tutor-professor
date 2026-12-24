import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const registerPage = readFileSync(new URL('../src/app/register/page.tsx', import.meta.url), 'utf8');

/**
 * Devolve a tag de abertura inteira do <Field> com aquele id, em uma linha ou
 * em varias. O que o teste garante e a marcacao de obrigatorio, entao ele nao
 * pode quebrar so porque o JSX foi reformatado.
 */
function fieldLine(id) {
  const idIndex = registerPage.indexOf(`id="${id}"`);
  assert.notEqual(idIndex, -1, `${id} field should exist`);
  const start = registerPage.lastIndexOf('<Field', idIndex);
  assert.notEqual(start, -1, `${id} should belong to a Field`);

  let depth = 0;
  for (let i = start; i < registerPage.length; i += 1) {
    const character = registerPage[i];
    if (character === '{') depth += 1;
    else if (character === '}') depth -= 1;
    else if (character === '>' && depth === 0) return registerPage.slice(start, i + 1);
  }
  return assert.fail(`${id} field tag should close`);
}

assert.match(registerPage, /required\?: boolean;/);
assert.match(registerPage, /function Field\(\{ id, label, icon, error, required = false, children \}: FieldProps\)/);
assert.match(registerPage, /aria-hidden="true"[\s\S]*\*/);

for (const id of ['first_name', 'last_name', 'email', 'password']) {
  assert.match(
    fieldLine(id),
    /\srequired(?:\s|>)/,
    `${id} should be visibly marked required`,
  );
}

// The form asks only for what an account needs; the rest belongs to the guided
// first run. Each of these once made a visitor stop before seeing the product.
assert.doesNotMatch(registerPage, /cpf|birth_date|child_name|target_language|ai_api_key/i);
assert.match(registerPage, /accept_terms: true/, 'the acceptance must reach the API');
assert.match(registerPage, /href="\/termos"/, 'the terms must be readable before accepting');
assert.match(registerPage, /href="\/privacidade"/, 'the privacy policy must be readable before accepting');
assert.match(registerPage, /<GoogleLoginButton next="\/onboarding"/);

console.log('register required marker checks passed.');
