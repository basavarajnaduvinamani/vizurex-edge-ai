import { expect, test } from '@playwright/test';

test('no failed requests (favicon included) on the reviewer pages', async ({ page }) => {
  const failed = [];
  page.on('response', (r) => { if (r.status() >= 400) failed.push(r.status() + ' ' + r.url()); });
  for (const route of ['/', '/results', '/try?step=1', '/try?step=5', '/evidence', '/sources']) {
    await page.goto(route);
    await page.waitForLoadState('networkidle');
  }
  const icon = await page.request.get('/favicon.ico');
  expect(icon.status()).toBe(200);
  expect(failed).toEqual([]);
});

test('sources tables share one fixed column grid', async ({ page }) => {
  await page.goto('/sources');
  const layout = await page.locator('table.srct').evaluateAll((tables) => tables.map((t) => ({
    layout: getComputedStyle(t).tableLayout,
    cols: [...t.querySelectorAll('thead th')].map((th) => Math.round(th.getBoundingClientRect().width)),
  })));
  expect(layout.length).toBeGreaterThan(3);
  for (const t of layout) {
    expect(t.layout).toBe('fixed');
    expect(t.cols).toEqual(layout[0].cols);
  }
});

test('try-it header: Next is hidden on steps 1-4, back on step 5, also after htmx swaps', async ({ page }) => {
  await page.goto('/try?step=4');
  await expect(page.locator('header .hr .nx')).toBeHidden();
  await page.waitForFunction(() => window.htmx !== undefined);
  await page.locator('.snav').getByRole('link', { name: /Next: Inspector check/ }).click();
  await expect(page.locator('#flow')).toHaveAttribute('data-step', '5');
  await expect(page.locator('header .hr .nx')).toBeVisible();
});

test('hero run stamp opens its source row', async ({ page }) => {
  await page.goto('/');
  await page.locator('.mstamp .run').click();
  await expect(page).toHaveURL(/\/sources#k-model\.encoder_sha8$/);
  await expect(page.locator('[id="k-model.encoder_sha8"]')).toBeVisible();
});
