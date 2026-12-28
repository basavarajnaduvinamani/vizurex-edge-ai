import { writeFile } from 'node:fs/promises';
import { expect, test } from '@playwright/test';

test('browser ONNX scores match the generated release pack', async ({ page }) => {
  await page.goto('/sample-check/classic');
  const output = await page.evaluate(async () => {
    const manifest = await fetch('/static/demo-pack/manifest.json').then((response) => response.json());
    const { scoreSample } = await import('/static/scorer.mjs');
    const results = [];
    for (const view of Object.values(manifest.views)) {
      for (const [id, sample] of Object.entries(view.samples)) {
        const got = await scoreSample(manifest, view, sample);
        results.push({ id, expected: sample.score, browser: got.score, elapsed_ms: got.latency_ms });
      }
    }
    return results;
  });
  expect(output).toHaveLength(6);
  for (const sample of output) {
    expect(Math.abs(sample.browser - sample.expected)).toBeLessThanOrEqual(0.001);
  }
  if (process.env.VISUREX_PARITY_OUTPUT) {
    await writeFile(process.env.VISUREX_PARITY_OUTPUT, JSON.stringify(output, null, 2) + '\n');
  }
});
