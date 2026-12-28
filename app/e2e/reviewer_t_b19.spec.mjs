import { expect, test } from '@playwright/test';

// T-B19 round-4 panel fixes in a real browser. The fixture server (port + 4) carries the fixture model.
const FIX = process.env.VISUREX_FIXTURE_URL || `http://127.0.0.1:${Number(process.env.VISUREX_E2E_PORT || 8765) + 4}`;
const REPLAY = 'Replay of a recorded run — no live model';
const LIVE = 'Live run in your browser';

test.describe('fixture model', () => {
  test.use({ baseURL: FIX });

  test('live run: chip, parity line and EXP stamp switch together, both ways', async ({ page }) => {
    test.setTimeout(120000);
    await page.goto('/try?step=5&piece=p2');
    const panel = page.locator('[data-live]');
    const chip = page.locator('[data-honesty]');
    const parity = panel.locator('[data-parity]');
    const stamp = page.locator('[data-model-stamp]');
    const replayParity = await parity.innerHTML();
    const replayStamp = await stamp.innerHTML();
    await expect(chip).toHaveText(REPLAY);
    await expect(stamp).toContainText('Exploratory model, not a claim.');
    // Live: parity passes, so all three say live.
    await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
    await panel.getByRole('button', { name: 'Download and run' }).click();
    await expect(chip).toHaveText(LIVE, { timeout: 90000 });
    await expect(page.locator('#flow')).toHaveAttribute('data-run', 'live');
    await expect(parity).toHaveAttribute('data-state', 'live');
    await expect(parity).toContainText(/Parity passed for this run: the live score differs from the recorded score by \d\.\d{4} \(bar 0\.001\)/);
    await expect(stamp).toHaveAttribute('data-state', 'live');
    await expect(stamp).toContainText('Exploratory model, run live in this browser, not a claim.');
    await expect(stamp).toContainText(/live run on (WebGPU|WASM)/);
    await expect(stamp.locator('abbr.xm')).toHaveText('EXP');
    // Replay: held to a recorded score it misses by more than the bar, all three go back together.
    await panel.evaluate((el) => { el.dataset.recorded = String(Number(el.dataset.recorded) + 0.01); });
    await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
    await expect(panel.locator('[data-live-out] .warn')).toContainText('Showing the recorded replay instead', { timeout: 30000 });
    await expect(chip).toHaveText(REPLAY);
    await expect(page.locator('#flow')).toHaveAttribute('data-run', 'replay');
    await expect(parity).toHaveAttribute('data-state', 'replay');
    expect(await parity.innerHTML()).toBe(replayParity);
    expect(await stamp.innerHTML()).toBe(replayStamp);
  });
});

test('Try step 5: an empty heatmap says so', async ({ page }) => {
  await page.goto('/try?step=5&sample=thread_side_000&reveal=1&view=heat');
  await expect(page.locator('[data-heat-note]')).toHaveText('No patch above threshold');
  await page.goto('/try?step=5&sample=thread_top_000&reveal=1&view=heat');
  await expect(page.locator('[data-heat-note]')).toHaveText('Coloured: patches above the threshold');
});

test('print: every lazy image loads before printing', async ({ page }) => {
  await page.goto('/results');
  const lazy = page.locator('img[loading="lazy"]');
  expect(await lazy.count()).toBeGreaterThan(0);
  await page.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
  await expect(lazy).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => [...document.images].every((i) => i.complete && i.naturalWidth > 0))).toBe(true);
});

test('Results contents: the label stays with the list while scrolling (desktop)', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/results');
  await page.locator('#method').scrollIntoViewIfNeeded();
  await page.mouse.wheel(0, -200);
  const label = page.locator('nav.toc .toc-h');
  const list = page.locator('nav.toc ol');
  await expect(label).toBeInViewport();
  const [l, o] = [await label.boundingBox(), await list.boundingBox()];
  expect(l.y).toBeGreaterThanOrEqual(0);
  expect(o.y - (l.y + l.height)).toBeLessThan(20);
});

test('sampling: one percentage format, also after the planner recalculates', async ({ page }) => {
  await page.goto('/sampling');
  await page.locator('#lot').fill('1200');
  await page.locator('#lot').dispatchEvent('input');
  await page.locator('#aql').selectOption('0.65');
  const texts = await page.locator('.planr output:not([data-out="aql_shown"]), [data-oc].oc-lg text').allTextContents();
  const pcts = texts.join(' ').match(/\d+(\.\d+)?%/g) || [];
  expect(pcts.length).toBeGreaterThan(5);
  for (const p of pcts) expect(p, p).toMatch(/^\d+\.\d%$/);
});

test('Overview: best result line links to the Results anchors', async ({ page }) => {
  await page.goto('/');
  const best = page.locator('[data-best]');
  await expect(best).toContainText('Best exploratory result so far: KolektorSDD2 (real production images)');
  await best.getByRole('link', { name: 'The pre-registered screw test missed its bar.' }).click();
  await expect(page).toHaveURL(/\/results#prereg$/);
  await expect(page.locator('#prereg')).toBeInViewport();
});
