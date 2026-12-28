// T-B15 screenshots (finish polish), 1440x900 and 390x844, full page. Servers: this build (BASE), the fixture site (FIX,
// e2e/fixture_site.py) and the hosted build (HOSTED, VISUREX_HOSTED=1).
// usage: node scripts/shots_t_b15.mjs OUTDIR BASE FIX HOSTED
import { chromium } from '@playwright/test';

const [out, BASE, FIX, HOSTED] = process.argv.slice(2);
const browser = await chromium.launch({ executablePath: process.env.VISUREX_CHROMIUM });

async function settle(page) {
  await page.evaluate(() => document.querySelectorAll('img[loading=lazy]').forEach((i) => { i.loading = 'eager'; }));
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => Promise.all([...document.images].map((i) => (i.complete ? 0 : i.decode().catch(() => 0)))));
}

async function shot(page, name, w) {
  await settle(page);
  await page.screenshot({ path: `${out}/${name}-${w}.png`, fullPage: true });
}

async function liveRun(page) {
  const panel = page.locator('[data-live]');
  await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
  await panel.getByRole('button', { name: 'Download and run' }).click();
  await panel.locator('[data-live-out]').waitFor({ state: 'visible', timeout: 90000 });
  return panel;
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const pages = [['overview', BASE + '/'], ['results', BASE + '/results'], ['sources', BASE + '/sources'],
    ['evidence', BASE + '/evidence'], ...[1, 2, 3, 4, 5].map((n) => [`try-step${n}`, `${BASE}/try?step=${n}`]),
    ['try-step5-revealed', BASE + '/try?step=5&piece=p3&d=rrartr'], ['hosted-404', HOSTED + '/no-such-page'],
    ['hosted-bench-redirect', HOSTED + '/bench'], ['fixture-results', FIX + '/results'],
    ['fixture-try-step5-live-card', FIX + '/try?step=5&piece=p2'],
    ['testset-blind-grid', FIX + '/try?step=5&set=test'],
    ['testset-decided-tally', FIX + '/try?step=5&set=test&t=t006&td=001r003a006r009a012a017r'],
    ['testset-page2', FIX + '/try?step=5&set=test&pg=2&td=001r003a'],
    ['testset-ksdd2', FIX + '/try?step=5&part=ksdd2&set=test&t=t002&td=001r002a'],
    ['try-step5-all-decided', BASE + '/try?step=5&piece=p1&d=rrartr'], ['try-step5-bottle', BASE + '/try?step=5&part=bottle'],
    ['hosted-overview', HOSTED + '/']];
  for (const [name, url] of pages) {
    await page.goto(url);
    await shot(page, name, w);
  }
  // Focus after an htmx decision lands on the revealed label.
  await page.goto(BASE + '/try?step=5&piece=p2');
  await page.getByRole('button', { name: 'Reject' }).click();
  await page.locator('[data-truth]:not([data-truth=hidden])').waitFor();
  await shot(page, 'try-step5-after-decision-focus', w);
  await page.goto(BASE + '/results');
  await page.emulateMedia({ media: 'print' });
  await shot(page, 'results-print', w);
  await page.emulateMedia({ media: 'screen' });
  if (w === 390) {
    await page.goto(FIX + '/results');
    await page.locator('label[for="mc-breakdown"]').click();
    await shot(page, 'phone-results-table-open', w);
  }
  // Live run on a recorded image: the fixture model is off by more than the parity bar -> warning, replay stays.
  await page.goto(FIX + '/try?step=5&piece=p2');
  const panel = await liveRun(page);
  await panel.locator('.warn').waitFor();
  await panel.scrollIntoViewIfNeeded();
  await shot(page, 'live-fallback-warning', w);
  // Same image held to a matching score: live verdict and the smooth live heatmap.
  const live = Number((await panel.locator('.warn').textContent()).match(/Live score (\d\.\d{4})/)[1]);
  await panel.evaluate((el, v) => { el.dataset.recorded = String(v); }, live);
  await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
  await page.locator('[data-honesty].is-live').waitFor({ timeout: 30000 });
  await shot(page, 'live-match-heatmap', w);
  // Upload through the drop zone.
  await panel.locator('[data-live-file]').setInputFiles(new URL('../visurex_app/static/demo/mvtec_screw/manipulated_front_000.jpg', import.meta.url).pathname);
  await panel.locator('[data-live-out] .ood').waitFor({ timeout: 30000 });
  await shot(page, 'live-upload-result', w);
  // Drop zone focused with the keyboard, before any run.
  const fresh = await browser.newPage({ viewport: { width: w, height: h } });
  await fresh.goto(FIX + '/try?step=5&piece=p4');
  await fresh.locator('[data-live-file]').focus();
  await fresh.locator('[data-live-drop]').scrollIntoViewIfNeeded();
  await shot(fresh, 'upload-dropzone-focus', w);
  await fresh.close();
  await page.close();
}
await browser.close();
