// T-B18: the third OC curve (inspector reviews flags) and the simulator takeaway, same rules as the server.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { acceptProbability, ladderTakeaway, observedRate, observedRateReviewed, ocPoints, trustLadder } from '../visurex_app/static/reviewer/tools.mjs';

test('reviewed rate: false alarms cleared, misses escape', () => {
  assert.equal(observedRateReviewed(0.02, 0.7), 0.02 * 0.7);
  assert.equal(observedRateReviewed(0, 0.7), 0);
  for (const p of [0.005, 0.02, 0.04]) {
    const perfect = acceptProbability(p, 200, 5);
    const review = acceptProbability(observedRateReviewed(p, 0.727), 200, 5);
    const flags = acceptProbability(observedRate(p, 0.727, 0.027), 200, 5);
    assert.ok(review >= perfect && perfect >= flags);
  }
  const pts = ocPoints(200, 5, 0.727, 0, 0.07);
  assert.equal(pts[0][1], 1);
});

test('takeaway only below 1%, "today’s measured bounds" only at a sourced bound', () => {
  const measured = [[0.727, 0.027]];
  const t = trustLadder(0.01, 0.727, 0.027);
  assert.ok(t.joint < 0.01);
  assert.equal(ladderTakeaway(t.joint, 0.727, 0.027, measured), 'At today\u2019s measured bounds, a check would not reach Assisting yet; it first needs a higher catch rate or fewer false alarms. The bar is strict on purpose.');
  assert.match(ladderTakeaway(t.joint, 0.5, 0.1, measured), /^At these rates, /);
  assert.equal(ladderTakeaway(0.01, 0.727, 0.027, measured), '');
  assert.equal(ladderTakeaway(trustLadder(0.02, 0.999, 0.001).joint, 0.999, 0.001, measured), '');
});
