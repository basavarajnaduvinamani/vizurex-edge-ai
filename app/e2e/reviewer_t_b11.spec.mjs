import { readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';

// T-B11. The main server shows the state of this build (data absent where not merged yet);
// the fixture server (port + 4, see playwright.config.mjs) shows every part with its data present.
const FIX = process.env.VISUREX_FIXTURE_URL || `http://127.0.0.1:${Number(process.env.VISUREX_E2E_PORT || 8765) + 4}`;
const REPLAY = 'Replay of a recorded run — no live model';
const LIVE = 'Live run in your browser';
const expected = JSON.parse(readFileSync(new URL('../tests/fixtures/live_model/expected.json', import.meta.url)));

function watch(page, base) {
  const seen = { heavy: [], external: [] };
  page.on('request', (r) => {
    if (/\.onnx|bank\.bin|\/static\/ort\//.test(r.url())) seen.heavy.push(r.url());
    if (!r.url().startsWith(base) && !r.url().startsWith('blob:') && !r.url().startsWith('data:')) seen.external.push(r.url());
  });
  return seen;
}

test('this build: pre-registered card on top, misses gallery, nothing hidden data shows', async ({ page, baseURL }) => {
  const seen = watch(page, baseURL);
  await page.goto('/results');
  await expect(page.locator('section.prc')).toContainText('Published anyway');
  await expect(page.locator('section.prc')).toContainText('Median seed caught');
  await expect(page.locator('.mgal figure')).toHaveCount(3);
  await page.goto('/try?step=5');
  await expect(page.locator('[data-honesty]')).toHaveText(REPLAY);
  expect(seen.heavy).toEqual([]);
  expect(seen.external).toEqual([]);
});

test.describe('data present (fixture site)', () => {
  test.use({ baseURL: FIX });

  test('threshold explorer works with the keyboard and labels post-hoc positions', async ({ page }) => {
    await page.goto('/results');
    const panel = page.locator('.thx-panel[data-ds="screw"]');
    const range = panel.locator('input[type=range]');
    await expect(range).toBeVisible();
    await expect(panel.locator('svg.thx-plot')).toBeVisible();
    await expect(panel.locator('svg.thx-plot circle')).toHaveCount(18);
    await expect(panel.locator('[data-o="state"]')).toHaveText('Calibrated threshold, set on train-good images');
    const caught = await panel.locator('[data-o="caught"]').textContent();
    await range.focus();
    for (let i = 0; i < 3; i++) await page.keyboard.press('ArrowLeft');
    await expect(panel.locator('[data-o="state"]')).toHaveText('Post-hoc, for exploration');
    await expect(panel).toHaveClass(/posthoc/);
    expect(Number(await panel.locator('[data-o="caught"]').textContent())).toBeGreaterThanOrEqual(Number(caught));
    await expect(range).toHaveAttribute('aria-valuetext', /post-hoc/);
    await page.keyboard.press('End');
    await expect(panel.locator('[data-o="caught"]')).toHaveText('0');
    await expect(panel.locator('[data-o="fa"]')).toHaveText('0');
    await panel.getByRole('button', { name: 'Back to calibrated' }).click();
    await expect(panel.locator('[data-o="state"]')).toHaveText('Calibrated threshold, set on train-good images');
    await expect(panel.locator('[data-o="caught"]')).toHaveText(caught);
    // Tabs: arrow keys move between data sets.
    await page.getByRole('tab', { name: 'MVTec screw' }).focus();
    await page.keyboard.press('ArrowRight');
    await expect(page.getByRole('tab', { name: 'KolektorSDD2' })).toHaveAttribute('aria-selected', 'true');
    await expect(page.locator('.thx-panel[data-ds="ksdd2"]')).toBeVisible();
    await expect(panel).toBeHidden();
    await expect(page.locator('[data-breakdown] tbody tr')).toHaveCount(5);
    await expect(page.locator('section.lat')).toContainText('Dev laptop, scoring only, not end-to-end capture');
  });

  test('KolektorSDD2 tab with licence label', async ({ page }) => {
    await page.goto('/try?step=5');
    await page.locator('nav.parts a[data-part="ksdd2"]').click();
    await expect(page.locator('[data-licence]')).toContainText('KolektorSDD2 (CC BY-NC-SA 4.0): real production images');
    await expect(page.locator('.pick')).toHaveCount(4);
    await expect(page.locator('[data-live]')).toHaveCount(0);
  });

  test('live run: size warning first, then a real browser run; upload is out of distribution', async ({ page }) => {
    test.setTimeout(120000);
    const seen = watch(page, FIX);
    await page.goto('/try?step=5&piece=p2'); // p2: the thread-top screw
    const panel = page.locator('[data-live]');
    await expect(panel).toBeVisible();
    await expect(page.locator('[data-honesty]')).toHaveText(REPLAY);
    await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
    await expect(panel.locator('[data-live-warn]')).toContainText(/About .* MB download, use Wi-Fi\./);
    expect(seen.heavy).toEqual([]); // nothing large before the visitor confirms
    await panel.getByRole('button', { name: 'Download and run' }).click();
    // T-B14: the fixture browser run differs from the recorded score by more than the 0.001 parity bar
    // (browser and Python resize differently), so the card warns and the replay stays.
    const warn = panel.locator('[data-live-out] .warn');
    await expect(warn).toContainText('Showing the recorded replay instead', { timeout: 90000 });
    await expect(page.locator('[data-honesty]')).toHaveText(REPLAY);
    await expect(page.locator('#vimg')).not.toHaveAttribute('src', /^blob:/);
    await expect(panel.locator('[data-live-out] .verdict-live')).toHaveCount(0);
    const live = Number((await warn.textContent()).match(/Live score (\d\.\d{4})/)[1]);
    expect(Math.abs(live - expected.thread_top_000)).toBeLessThan(0.05);
    expect(seen.heavy.some((u) => u.includes('/static/ort/'))).toBe(true);
    expect(seen.heavy.some((u) => u.includes('bank.bin.part1'))).toBe(true);
    // Same image held to a recorded score it matches: the live verdict and live heatmap show.
    await panel.evaluate((el, v) => { el.dataset.recorded = String(v); }, live);
    await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
    await expect(page.locator('[data-honesty]')).toHaveText(LIVE, { timeout: 30000 });
    await expect(panel.locator('[data-live-out]')).toContainText('Matches the recorded score');
    await expect(page.locator('#vimg')).toHaveAttribute('src', /^blob:/);
    // Own photo through the drop zone's input: out of distribution, no recorded comparison, still the live chip.
    await panel.locator('[data-live-file]').setInputFiles(new URL('../visurex_app/static/demo/mvtec_screw/good_000.jpg', import.meta.url).pathname);
    await expect(panel.locator('[data-live-out]')).toContainText('Out of distribution: this model only knows MVTec screws');
    await expect(panel.locator('[data-live-out]')).toContainText('No recorded score exists for this image');
    await expect(panel.locator('[data-live-out]')).not.toContainText('Matches');
    await expect(panel.locator('[data-live-name]')).toHaveText('good_000.jpg');
    await expect(page.locator('[data-honesty]')).toHaveText(LIVE);
    // Another sample (htmx swap): back to replay; the model is loaded, so no second warning.
    await page.locator('.pick[data-id="p5"]').click(); // p5: the scratched head
    await expect(page.locator('[data-honesty]')).toHaveText(REPLAY);
    await page.locator('[data-live]').getByRole('button', { name: 'Run the model in your browser' }).click();
    await expect(page.locator('[data-live-warn]')).toBeHidden();
    const second = page.locator('[data-live] [data-live-out] .warn');
    await expect(second).toContainText('parity bar', { timeout: 30000 });
    expect(Math.abs(Number((await second.textContent()).match(/Live score (\d\.\d{4})/)[1]) - expected.scratch_head_000)).toBeLessThan(0.05);
    expect(seen.external).toEqual([]);
  });
});

test('phone: no sideways scroll with every T-B11 block present', async ({ browser }) => {
  const context = await browser.newContext({ baseURL: FIX, viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  for (const route of ['/results', '/try?step=5', '/try?step=5&part=ksdd2']) {
    await page.goto(route);
    expect(await page.evaluate(() => document.documentElement.scrollWidth), route).toBeLessThanOrEqual(390);
  }
  await context.close();
});
