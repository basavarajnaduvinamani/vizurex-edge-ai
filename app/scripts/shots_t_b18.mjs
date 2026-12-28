// T-B18 screenshots, 1440x900 and 390x844: /sampling (three OC curves, phone chart, Table II-A scroll),
// /results (top with the table of contents, collapsed sections), phone nav, record, Evidence simulator.
// usage: node scripts/shots_t_b18.mjs OUTDIR BASE
import { chromium } from '@playwright/test';

const [out, BASE] = process.argv.slice(2);
const browser = await chromium.launch({ executablePath: process.env.VISUREX_CHROMIUM });
const settle = async (page) => {
  await page.waitForLoadState('load');
  await page.evaluate(() => document.querySelectorAll('img[loading=lazy]').forEach((i) => { i.loading = 'eager'; }));
  await page.waitForTimeout(500);
};
for (const [w, h] of [[1440, 900], [390, 844]]) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.goto(BASE + '/sampling'); await settle(page);
  await page.screenshot({ path: `${out}/sampling-${w}.png`, fullPage: true });
  await page.locator('section.oc').screenshot({ path: `${out}/sampling-oc-${w}.png` });
  await page.locator('section.tl').screenshot({ path: `${out}/sampling-tables-${w}.png` });
  await page.goto(BASE + '/results'); await settle(page);
  await page.screenshot({ path: `${out}/results-top-${w}.png` });
  await page.screenshot({ path: `${out}/results-${w}.png`, fullPage: true });
  for (const id of ['visa-table', 'explorer-tool', 'latency-details']) {
    await page.locator('#' + id).scrollIntoViewIfNeeded();
    await page.locator('#' + id).screenshot({ path: `${out}/results-fold-${id}-${w}.png` });
  }
  await page.locator('#latency').scrollIntoViewIfNeeded();
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${out}/results-scrolled-toc-${w}.png` });
  await page.locator('#visa-table > summary').click();
  await page.locator('#visa-table').screenshot({ path: `${out}/results-visa-open-${w}.png` });
  for (const [name, path] of [['nav-overview', '/'], ['nav-results', '/results'], ['nav-evidence', '/evidence'], ['nav-tools', '/sampling']]) {
    await page.goto(BASE + path); await settle(page);
    await page.locator('header.top').screenshot({ path: `${out}/${name}-${w}.png` });
  }
  await page.goto(BASE + '/try/record?d=rrartr'); await settle(page);
  await page.screenshot({ path: `${out}/record-${w}.png`, fullPage: true });
  await page.goto(BASE + '/evidence#sim'); await settle(page);
  await page.locator('#sim').screenshot({ path: `${out}/evidence-sim-${w}.png` });
  await page.goto(BASE + '/evidence?p=2&r=99.9&f=0.1#sim'); await settle(page);
  await page.locator('#sim').screenshot({ path: `${out}/evidence-sim-good-check-${w}.png` });
  await page.goto(BASE + '/results'); await settle(page);
  await page.locator('#prereg').screenshot({ path: `${out}/results-prereg-${w}.png` });
  await page.goto(BASE + '/'); await settle(page);
  await page.locator('footer').screenshot({ path: `${out}/home-footer-${w}.png` });
  await page.close();
}
await browser.close();
