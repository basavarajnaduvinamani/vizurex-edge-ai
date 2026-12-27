import { expect, test } from '@playwright/test';
import { createRequire } from 'node:module';

// T-B16 tools in a real browser: the trust-ladder simulator, the lot-sampling planner, the inspection record and
// the model card. Live updates without a reload, no sideways scroll at 390 px, axe 0 serious or critical, CLS.
const AXE = createRequire(import.meta.url).resolve('axe-core/axe.min.js');
const PAGES = ['/evidence', '/sampling', '/sampling?lot=5&aql=0.65&bounds=screw', '/model', '/try/record?d=rrartr',
  '/try?step=5&piece=p1&d=rrartr'];

test('simulator updates live and keeps the numbers in the address', async ({ page }) => {
  await page.goto('/evidence#sim');
  const joint = page.locator('[data-out=joint]');
  const before = await joint.textContent();
  await page.locator('input[type=number][data-for=r]').fill('99');
  await page.locator('input[type=number][data-for=f]').fill('0.5');
  await expect(joint).not.toHaveText(before);
  const r = 0.99 ** 29 * 0.995 ** 59;
  await expect(joint).toHaveText(`${(r * 100).toFixed(1)}%`);
  await expect(page.locator('#sim-r')).toHaveValue('99');
  expect(page.url()).toContain('r=99');
  await page.locator('#sim-p').fill('2');
  await expect(page.locator('[data-out=pieces]')).toHaveText('1,450');
  // The same address without JavaScript gives the same numbers (server).
  const again = await (await page.request.get(page.url().split('#')[0])).text();
  expect(again).toContain('>1,450<');
});

test('planner: lot and AQL give the table plan, the curve redraws, arrows explained', async ({ page }) => {
  await page.goto('/sampling');
  await expect(page.locator('[data-out=n]')).toHaveText('200');
  await expect(page.locator('[data-out=ac]')).toHaveText('5');
  const d0 = await page.locator('svg.oc-lg [data-curve=seen]').getAttribute('d');
  await page.locator('#lot').fill('1000');
  await page.locator('#aql').selectOption('0.15');
  await expect(page.locator('[data-out=code]')).toHaveText('J');
  await expect(page.locator('[data-out=n]')).toHaveText('80');
  await expect(page.locator('[data-out=ac]')).toHaveText('0');
  await page.locator('#aql').selectOption('0.40'); // J at 0.40: down arrow to K (n 125, 1/2)
  await expect(page.locator('[data-out=arrow]')).toContainText('code letter K');
  await expect(page.locator('[data-out=n]')).toHaveText('125');
  await page.locator('input[value=screw]').check();
  await expect(page.locator('svg.oc-lg [data-curve=seen]')).not.toHaveAttribute('d', d0);
  await expect(page.locator('[data-tl] tr[data-letter=K][data-on] td.cur')).toHaveCount(1);
  await expect(page.locator('[data-ti] tr[data-letter=J][data-on]')).toHaveCount(1);
  await page.locator('#lot').fill('3');
  await expect(page.locator('[data-out=full]')).toBeVisible();
  await expect(page.locator('.banner')).toContainText('VisureX changes who looks at a sampled piece, never n or Ac.');
});

test('inspection record: from the finished check to the record and its CSV', async ({ page }) => {
  await page.goto('/try?step=5&piece=p1&d=rrartr');
  await page.getByRole('link', { name: 'Inspection record' }).click();
  await expect(page.locator('h1')).toHaveText('Inspection record');
  await expect(page.locator('tr[data-piece]')).toHaveCount(6);
  await expect(page.locator('[data-print]')).toBeVisible();
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('link', { name: 'Download CSV' }).click()]);
  expect(download.suggestedFilename()).toMatch(/^visurex-demo-record-screw-\d{4}-\d\d-\d\d\.csv$/);
});

test('model card is reachable from Results and Sources', async ({ page }) => {
  await page.goto('/results');
  await page.getByRole('link', { name: 'Model card' }).click();
  await expect(page.locator('h1')).toHaveText('Model card');
  await page.goto('/sources');
  await page.getByRole('link', { name: 'Model card' }).first().click();
  await expect(page).toHaveURL(/\/model$/);
});

async function axe(page) {
  await page.addScriptTag({ path: AXE });
  return page.evaluate(async () => {
    const result = await window.axe.run(document, { resultTypes: ['violations'] });
    return result.violations.filter((v) => ['serious', 'critical'].includes(v.impact))
      .map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`);
  });
}

for (const [width, height] of [[1440, 900], [390, 844]]) {
  test(`tools: axe clean, no sideways scroll, layout shift under budget at ${width}x${height}`, async ({ browser, baseURL }) => {
    test.setTimeout(120000);
    const context = await browser.newContext({ baseURL, viewport: { width, height }, bypassCSP: true, reducedMotion: 'reduce' });
    const page = await context.newPage();
    await page.addInitScript(() => {
      window.__cls = 0;
      new PerformanceObserver((list) => { for (const e of list.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
        .observe({ type: 'layout-shift', buffered: true });
    });
    const found = [];
    for (const url of PAGES) {
      await page.goto(url);
      await page.waitForLoadState('load');
      await page.waitForTimeout(500);
      for (const issue of await axe(page)) found.push(`${url}: ${issue}`);
      expect(await page.evaluate(() => document.scrollingElement.scrollWidth), url).toBeLessThanOrEqual(width);
      expect(await page.evaluate(() => window.__cls), url).toBeLessThan(0.05);
    }
    expect(found).toEqual([]);
    await context.close();
  });
}
