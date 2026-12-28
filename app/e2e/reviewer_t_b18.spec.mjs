import { expect, test } from '@playwright/test';

// T-B18 round-3 panel fixes in a real browser: three OC curves redraw live (both charts), phone chart and
// Table II-A scroll, Results table of contents and folds, phone nav fits at 390 px, simulator takeaway.

test('planner: three curves redraw live; the reviewed curve accepts bad lots at least as often', async ({ page }) => {
  await page.goto('/sampling');
  const lg = page.locator('svg.oc-lg');
  const before = await lg.locator('[data-curve=review]').getAttribute('d');
  await page.locator('input[value=screw]').check();
  await expect(lg.locator('[data-curve=review]')).not.toHaveAttribute('d', before);
  await expect(page.locator('svg.oc-sm [data-curve=review]')).toHaveAttribute('d', /^M/);
  await expect(page.locator('[data-out=good_lot_review]')).toHaveText('100.0%');
  const [perfect, review] = await Promise.all(['aql_perfect', 'aql_review'].map((k) => page.locator(`[data-out=${k}]`).textContent()));
  expect(parseFloat(review)).toBeGreaterThanOrEqual(parseFloat(perfect));
  await expect(page.locator('.plan3')).toContainText('100.0%'); // T-B19: one percentage format
  await expect(page.locator('.plan3')).not.toContainText(/\b1\s+in\s+1\b/);
});

test.describe('phone 390', () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test('OC chart is at least 300 px tall with readable ticks; Table II-A scrolls inside its wrapper', async ({ page }) => {
    await page.goto('/sampling');
    await expect(page.locator('svg.oc-lg')).toBeHidden();
    const sm = page.locator('svg.oc-sm');
    const box = await sm.boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(300);
    const tick = await sm.locator('[data-xticks] text').first().boundingBox();
    expect(tick.height).toBeGreaterThanOrEqual(11);
    const wrap = page.locator('.tiias');
    await expect(wrap).toHaveAttribute('tabindex', '0');
    await expect(page.locator('.scrollhint')).toBeVisible();
    const sizes = await wrap.evaluate((el) => [el.scrollWidth, el.clientWidth, el.querySelector('table').offsetWidth]);
    expect(sizes[2]).toBeGreaterThanOrEqual(640);
    expect(sizes[0]).toBeGreaterThan(sizes[1]);
    expect(await page.evaluate(() => document.scrollingElement.scrollWidth)).toBeLessThanOrEqual(390);
  });

  for (const path of ['/', '/results', '/try', '/evidence', '/sampling', '/model']) {
    test(`nav fits or scrolls to the current link: ${path}`, async ({ page }) => {
      await page.goto(path);
      const nav = page.locator('header.top nav.main');
      const navBox = await nav.boundingBox();
      for (const a of await nav.locator('a').all()) {
        const b = await a.boundingBox();
        expect(b.x).toBeGreaterThanOrEqual(navBox.x - 1);
        expect(b.x + b.width).toBeLessThanOrEqual(Math.min(390, navBox.x + navBox.width) + 1);
      }
      await expect(nav.getByRole('link', { name: 'Tools' })).toBeInViewport({ ratio: 1 });
    });
  }

  test('Results: chip row stays on top while scrolling and marks the section in view', async ({ page }) => {
    await page.goto('/results');
    const toc = page.locator('nav.toc');
    await page.locator('#latency').scrollIntoViewIfNeeded();
    await page.mouse.wheel(0, 10);
    await expect(toc).toBeInViewport();
    expect((await toc.boundingBox()).y).toBeLessThanOrEqual(1);
  });
});

test('Results: table of contents jumps to sections and folds open with their headline', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/results');
  const toc = page.locator('nav.toc');
  await expect(toc).toBeVisible();
  const tocBox = await toc.boundingBox();
  expect(tocBox.x).toBeGreaterThan(1000); // side rail on desktop
  await toc.getByRole('link', { name: 'VisA smoke run' }).click();
  await expect(page.locator('#visa h2')).toBeInViewport();
  await expect(toc.getByRole('link', { name: 'VisA smoke run' })).toHaveAttribute('aria-current', 'location');
  const fold = page.locator('#visa-table');
  await expect(fold).not.toHaveAttribute('open', '');
  await expect(fold.locator('summary')).toContainText('macro AUROC');
  await expect(fold.locator('table')).toBeHidden();
  await fold.locator('summary').click();
  await expect(fold.locator('table')).toBeVisible();
  await expect(page.locator('#latency-details summary')).toContainText('ms on');
  await expect(page.locator('#explorer-tool summary')).toContainText('defects caught');
  // A link to a fold opens it.
  await page.goto('/results#latency-details');
  await expect(page.locator('#latency-details table')).toBeVisible();
});

test('Evidence: takeaway under a pass chance below 1%, gone for a near-perfect check', async ({ page }) => {
  await page.goto('/evidence#sim');
  const tk = page.locator('[data-out=takeaway]');
  await expect(tk).toHaveText('At today\u2019s measured bounds, a check would not reach Assisting yet; it first needs a higher catch rate or fewer false alarms. The bar is strict on purpose.');
  await page.locator('input[type=number][data-for=r]').fill('60');
  await expect(tk).toHaveText(/^At these rates, /);
  await page.locator('input[type=number][data-for=r]').fill('99.9');
  await page.locator('input[type=number][data-for=f]').fill('0.1');
  await expect(tk).toBeHidden();
});

test('record: model stamp per row', async ({ page }) => {
  await page.goto('/try/record?d=rrartr');
  await expect(page.locator('th', { hasText: 'Model stamp' })).toBeVisible();
  await expect(page.locator('td[data-model-stamp]').first()).toHaveText('ViT-S/14 · 448\u00a0px · k=16 (run 11058928)');
});
