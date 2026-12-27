// T-B16: the browser tools compute the same numbers as visurex_app/reviewer/sampling.py.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { acceptProbability, binomCdf, count, lotPlan, observedRate, ocPoints, pct, times, trustLadder } from '../visurex_app/static/reviewer/tools.mjs';

const py = JSON.parse(readFileSync(new URL('./fixtures/tools_expected.json', import.meta.url)));
const close = (a, b, tol = 1e-9) => assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} vs ${b}`);

test('binomial CDF matches the Python exact sum', () => {
  close(binomCdf(5, 200, 0.01), py.cdf[0]);
  close(binomCdf(21, 1250, 0.02), py.cdf[1]);
  close(binomCdf(0, 59, 0.05), py.cdf[2]);
  assert.equal(binomCdf(-1, 5, 0.5), 0);
  assert.equal(binomCdf(5, 5, 0.5), 1);
  assert.equal(acceptProbability(0, 200, 5), 1);
});

test('trust ladder matches Python and the closed forms', () => {
  const t = trustLadder(0.01, 0.727, 0.027);
  close(t.pieces, py.tl.pieces); close(t.passDefects, py.tl.pass_defects); close(t.passGood, py.tl.pass_good);
  close(t.joint, py.tl.joint); close(t.attempts, py.tl.attempts);
  close(trustLadder(0.01, 0.9, 0.05).joint, 0.9 ** 29 * 0.95 ** 59);
  assert.equal(trustLadder(0.02, 1, 0).attempts, 1);
});

test('OC curve with imperfect inspection matches Python', () => {
  const pts = ocPoints(200, 5, 0.425, 0.111);
  close(pts[10][0], py.oc[0]); close(pts[10][1], py.oc[1]);
  close(observedRate(0.1, 0.8, 0.02), 0.1 * 0.8 + 0.9 * 0.02);
});

test('lot plan lookup follows arrows on the embedded table', () => {
  assert.deepEqual(lotPlan(py.table, 5000, '1.0'), { code: 'L', letter: 'L', n: 200, ac: 5, re: 6, arrow: '', full: false, lot: 5000 });
  const up = lotPlan(py.table, 20, '6.5'); // code C at 6.5: down arrow to D
  assert.equal(up.code, 'C'); assert.equal(up.letter, 'D'); assert.equal(up.n, 8); assert.equal(up.ac, 1); assert.equal(up.arrow, 'down');
  const small = lotPlan(py.table, 5, '0.65');
  assert.equal(small.full, true); assert.equal(small.n, 5);
  assert.equal(lotPlan(py.table, 1, '1.0'), null);
  assert.equal(lotPlan(py.table, 100, '10'), null);
});

test('number formats match the server', () => {
  assert.equal(pct(0.0473), '4.7%'); assert.equal(pct(0.00005), '< 0.1%'); assert.equal(pct(1), '100.0%');
  assert.equal(count(2900), '2,900'); assert.equal(count(Infinity), 'never');
  assert.equal(times(2.5), '2.5'); assert.equal(times(51234.4), '51,234'); assert.equal(times(2e6), 'over a million');
});
