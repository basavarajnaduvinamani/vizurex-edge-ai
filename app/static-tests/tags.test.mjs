import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { tagFor } from '../visurex_app/static/tags.mjs';

const cases = JSON.parse(await readFile(new URL('../tests/fixtures/tag_cases.json', import.meta.url)));
for (const fixture of cases) {
  test(fixture.id, () => {
    const { score, quality, critical, blind, shadow, expected } = fixture;
    assert.deepEqual(tagFor({ score, quality }, { threshold: 0.5, likely_threshold: 0.7 },
      { critical }, { blind, shadow }), expected);
  });
}
