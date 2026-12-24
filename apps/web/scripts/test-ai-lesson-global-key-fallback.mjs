import assert from 'node:assert/strict';
import { apiFunction, apiSource } from './support/api-source.mjs';

const endpoint = apiFunction(apiSource(), 'generate_parent_lesson');
assert.notEqual(endpoint, '', 'generate_parent_lesson endpoint should exist');

assert.doesNotMatch(
  endpoint,
  /if session_record\.user_id is not None and ai_config is None:/,
  'new user accounts should be allowed to use the server-wide AI key when no personal key is saved',
);

assert.match(
  endpoint,
  /if not phrase_generation_service\.is_configured\(ai_config\):/,
  'the endpoint should still reject generation when neither user nor server AI key is configured',
);

console.log('AI lesson global key fallback checks passed.');
