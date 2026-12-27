import { test } from 'node:test';
import assert from 'node:assert/strict';
import { countsAt, positions, pct, fmt } from '../visurex_app/static/reviewer/explorer.mjs';

const scores = [[0.1, 0], [0.2, 0], [0.25, 1], [0.3, 1], [0.15, 1]];

test('a score above the threshold is flagged, equal is not', () => {
  assert.deepEqual(countsAt(scores, 0.2), { good: 2, defect: 3, caught: 2, falseAlarms: 0, recall: 2 / 3, faRate: 0 });
  assert.equal(countsAt(scores, 0.25).caught, 1);
  assert.equal(countsAt(scores, 0).falseAlarms, 2);
});

test('positions cover every count change and include the calibrated threshold', () => {
  const steps = positions(scores, 0.22);
  assert.ok(steps.includes(0.22));
  assert.deepEqual([...steps].sort((a, b) => a - b), steps);
  assert.equal(countsAt(scores, steps[0]).caught, 3);
  assert.equal(countsAt(scores, steps.at(-1)).caught, 0);
});

test('formatting matches results.json displays', () => {
  assert.equal(pct(0.4705882), '47.1%');
  assert.equal(fmt(0.2156924), '0.2157');
});
