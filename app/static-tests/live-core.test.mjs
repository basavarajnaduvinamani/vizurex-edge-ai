import { test } from 'node:test';
import assert from 'node:assert/strict';
import { aggregate, aggregation, distances, normalizeRows, preprocessSpec, toTensor } from '../visurex_app/static/reviewer/live-core.mjs';

test('aggregation rules from bank.json', () => {
  assert.deepEqual(aggregation('max'), { rule: 'max' });
  assert.deepEqual(aggregation({ rule: 'mean_top_k', k: 3 }), { rule: 'topk', k: 3 });
  assert.deepEqual(aggregation('mean_top_1pct'), { rule: 'topfrac', frac: 0.01, round: 'floor' });
  assert.deepEqual(aggregation({ rule: 'mean_top_frac', frac: 0.01, rounding: 'ceil' }), { rule: 'topfrac', frac: 0.01, round: 'ceil' });
  assert.deepEqual(aggregation(undefined), { rule: 'topfrac', frac: 0.01, round: 'floor' });
});

test('mean of the top 1% of 1024 patches uses 10 patches (int rounding)', () => {
  const patch = Float32Array.from({ length: 1024 }, (_, i) => i / 1024);
  const top10 = Array.from({ length: 10 }, (_, i) => (1023 - i) / 1024).reduce((a, b) => a + b) / 10;
  assert.ok(Math.abs(aggregate(patch, aggregation('mean_top_1pct')) - top10) < 1e-6);
  assert.equal(aggregate(patch, { rule: 'max' }), 1023 / 1024);
});

test('distances from the knn graph output', () => {
  const q = normalizeRows(Float32Array.from([3, 4, 1, 0]), 2);
  const b = normalizeRows(Float32Array.from([1, 0]), 2);
  // bn = |b|^2 = 1 for a unit-length bank row.
  const mins = Float32Array.from([0, 1].map((r) => 1 - 2 * (q[r * 2] * b[0] + q[r * 2 + 1] * b[1])));
  const cos = distances(mins, q, 2, true);
  assert.ok(Math.abs(cos[0] - (1 - 0.6)) < 1e-6 && Math.abs(cos[1]) < 1e-6);
  const raw = Float32Array.from([3, 4]);
  const bank = Float32Array.from([0, 0]);
  const l2 = distances(Float32Array.from([0]), raw, 2, false);
  assert.ok(Math.abs(l2[0] - 5) < 1e-6 && bank.length === 2);
});

test('preprocess: resize then centre crop, ImageNet normalisation', () => {
  const spec = preprocessSpec({ preprocess: { resize: 256, crop: 224 } });
  assert.equal(spec.width, 224);
  const { sx, sw } = spec.source(512, 512);
  assert.equal(sw, 448);
  assert.equal(sx, 32);
  const exact = preprocessSpec({ preprocess: { resize: 448 } });
  assert.deepEqual(exact.source(1024, 1024), { sx: 0, sy: 0, sw: 1024, sh: 1024 });
  const t = toTensor(Uint8Array.from([255, 0, 0, 255]), { width: 1, height: 1, mean: [0.485, 0.456, 0.406], std: [0.229, 0.224, 0.225], scale255: true });
  assert.ok(Math.abs(t[0] - (1 - 0.485) / 0.229) < 1e-5);
});
