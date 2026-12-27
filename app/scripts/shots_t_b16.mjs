// T-B16 screenshots, 1440x900 and 390x844, full page: the new tools and every view the integration changed.
// usage: node scripts/shots_t_b16.mjs OUTDIR BASE [FIX]
import { chromium } from '@playwright/test';

const [out, BASE, FIX] = process.argv.slice(2);
const browser = await chromium.launch({ executablePath: process.env.VISUREX_CHROMIUM });
const pages = [
  ['evidence', '/evidence'], ['evidence-sim-preset', '/evidence?p=2&r=90&f=5#sim'],
  ['sampling', '/sampling'], ['sampling-small-lot', '/sampling?lot=5&aql=0.65&bounds=screw'],
  ['model', '/model'], ['record', '/try/record?d=rrartr'], ['try5-done', '/try?step=5&piece=p1&d=rrartr'],
  ['results', '/results'], ['try5-ksdd2', '/try?step=5&part=ksdd2'], ['try5-testset', '/try?step=5&set=test'],
  ['try5-testset-ksdd2', '/try?step=5&set=test&part=ksdd2'], ['sources', '/sources'],
];
for (const [w, h] of [[1440, 900], [390, 844]]) {
  for (const [name, path] of pages) {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    console.log(name, w, new Date().toISOString());
    await page.goto(BASE + path);
    await page.waitForLoadState('load');
    await page.evaluate(() => document.querySelectorAll('img[loading=lazy]').forEach((i) => { i.loading = 'eager'; }));
    await page.waitForTimeout(600);
    await page.evaluate(() => Promise.all([...document.images].map((i) => (i.complete ? 0 : Promise.race([i.decode().catch(() => 0), new Promise((r) => setTimeout(r, 3000))])))));
    await page.screenshot({ path: `${out}/${name}-${w}.png`, fullPage: true });
    await page.close();
  }
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  // The simulator and the planner after a change in the browser (no reload).
  await page.goto(BASE + '/evidence#sim');
  await page.locator('input[type=number][data-for=r]').fill('99');
  await page.locator('#sim').screenshot({ path: `${out}/evidence-sim-live-${w}.png` });
  await page.goto(BASE + '/sampling');
  await page.locator('#lot').fill('300');
  await page.locator('#aql').selectOption('2.5');
  await page.locator('input[value=screw]').check();
  await page.screenshot({ path: `${out}/sampling-live-${w}.png`, fullPage: true });
  if (FIX) {
    await page.goto(FIX + '/try?step=5&piece=p2');
    await page.getByRole('button', { name: 'Run the model in your browser' }).click();
    await page.getByRole('button', { name: 'Download and run' }).click();
    await page.locator('[data-live-out]').waitFor({ state: 'visible', timeout: 90000 });
    await page.screenshot({ path: `${out}/fixture-live-run-${w}.png`, fullPage: true });
  }
  await page.close();
}
await browser.close();
