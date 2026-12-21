import assert from 'node:assert/strict';
import { access } from 'node:fs/promises';
import { test } from 'node:test';

test('base style and tokens exist', async () => {
  await access(new URL('../visurex_app/static/tokens.css', import.meta.url));
  await assert.doesNotReject(access(new URL('../visurex_app/static/app.css', import.meta.url)));
});
