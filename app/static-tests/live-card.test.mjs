// T-B14: the live result card (parity fallback) and the live heatmap (smooth inferno overlay).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { INFERNO, PARITY_LIMIT, bilinear, heatOverlay, inferno, liveReport, uploadProblem } from '../visurex_app/static/reviewer/live-core.mjs';

const base = { threshold: 0.2157, ep: 'wasm', ms: 812 };

test('recorded image within the parity bar: live verdict and the match line', () => {
  const r = liveReport({ ...base, kind: 'sample', score: 0.17247, recorded: '0.1724' });
  assert.equal(r.fallback, false);
  assert.ok(r.diff <= PARITY_LIMIT);
  assert.match(r.lines[0][1], /^Looks normal · live score 0\.1725 vs threshold 0\.2157$/);
  assert.match(r.lines[1][1], /Matches the recorded score 0\.1724 for this image/);
  assert.ok(!r.lines.some(([cls]) => cls === 'warn'));
});

test('recorded image off by more than the bar: visible warning, fall back to the replay', () => {
  const r = liveReport({ ...base, kind: 'sample', score: 0.1812, recorded: 0.1724 });
  assert.equal(r.fallback, true);
  assert.equal(r.lines[0][0], 'warn');
  assert.match(r.lines[0][1], /differs from the recorded score 0\.1724 by 0\.0088, more than the 0\.001 parity bar\. Showing the recorded replay instead/);
  // No live verdict is shown when the run falls back.
  assert.ok(!r.lines.some(([cls]) => cls.startsWith('verdict-live')));
  // Exactly at the bar still matches.
  assert.equal(liveReport({ ...base, kind: 'sample', score: 0.5, recorded: 0.501 }).fallback, false);
  assert.equal(liveReport({ ...base, kind: 'sample', score: 0.5, recorded: 0.5011 }).fallback, true);
});

test('upload or image without a recorded score: no recorded comparison at all', () => {
  for (const r of [liveReport({ ...base, kind: 'upload', score: 0.4, recorded: 0.1724, name: 'bolt.jpg' }),
    liveReport({ ...base, kind: 'sample', score: 0.4, recorded: undefined })]) {
    assert.equal(r.fallback, false);
    const text = r.lines.map(([, t]) => t).join(' ');
    assert.doesNotMatch(text, /recorded score 0\.|Matches|differs/);
    assert.match(text, /No recorded score exists for this image/);
    assert.match(r.lines[0][1], /^Look here · live score 0\.4000/);
  }
});

test('inferno palette: same end stops as the recorded overlays and the heat key', () => {
  assert.deepEqual(inferno(0), [0, 0, 4]);
  assert.deepEqual(inferno(1), [252, 255, 164]);
  assert.deepEqual(inferno(5 / 9), INFERNO[5]);
  assert.deepEqual(inferno(-1), inferno(0));
  assert.deepEqual(inferno(2), inferno(1));
});

test('bilinear upsample is smooth between patches, not blocks', () => {
  const map = bilinear(Float32Array.from([0, 1, 0, 1]), [2, 2], 8, 8);
  const row = Array.from(map.slice(0, 8));
  assert.equal(row[0], 0);
  assert.equal(row[7], 1);
  for (let i = 1; i < 8; i++) assert.ok(row[i] >= row[i - 1]);
  assert.ok(new Set(row.map((v) => v.toFixed(3))).size >= 6, 'many distinct levels across the row');
});

test('overlay: transparent under the threshold, inferno at up to 45% alpha above it, soft edge', () => {
  const rgba = heatOverlay(Float32Array.from([0.1, 0.1, 0.1, 0.9]), [2, 2], 16, 16, 0.5);
  const px = (x, y) => Array.from(rgba.slice(4 * (y * 16 + x), 4 * (y * 16 + x) + 4));
  assert.equal(px(0, 0)[3], 0);
  assert.deepEqual(px(15, 15), [...inferno(1), Math.round(0.45 * 255)]);
  const alphas = new Set();
  for (let i = 3; i < rgba.length; i += 4) alphas.add(rgba[i]);
  const sorted = [...alphas].sort((a, b) => a - b);
  assert.equal(sorted[0], 0);
  assert.equal(sorted[sorted.length - 1], 115);
  assert.ok(sorted.length > 4, 'alpha ramps up at the edge');
  // Nothing at or under the threshold is coloured.
  const map = bilinear(Float32Array.from([0.1, 0.1, 0.1, 0.9]), [2, 2], 16, 16);
  for (let i = 0; i < map.length; i++) if (map[i] <= 0.5) assert.equal(rgba[4 * i + 3], 0);
});

test('upload rules: image types and a size limit', () => {
  assert.equal(uploadProblem({ type: 'image/png', size: 2e6 }), '');
  assert.match(uploadProblem({ type: 'application/pdf', size: 10 }), /JPG, PNG or WebP/);
  assert.match(uploadProblem({ type: 'image/jpeg', size: 12e6 }), /limit is 10 MB/);
  assert.match(uploadProblem(null), /No file/);
});
