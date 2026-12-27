import { expect, test } from '@playwright/test';

test('results shows Hardest of 15 with screw first and the KolektorSDD2 block', async ({ page }) => {
  await page.goto('/results');
  const hard = page.locator('section.hard');
  await expect(hard.getByRole('heading', { name: /Hardest of 15/ })).toBeVisible();
  const chart = hard.locator('svg.hplot.lg');
  await expect(chart).toBeVisible();
  await expect(chart.locator('g[data-cat]').first()).toHaveAttribute('data-cat', 'screw');
  await expect(chart.locator('g[data-mark="hard"]')).toContainText('hardest');
  await expect(chart.locator('g[data-mark="easy"]')).toContainText('easy contrast');
  await hard.getByText('Show as a table').click();
  await expect(hard.locator('tr[data-cat]')).toHaveCount(15);
  const ks = page.locator('section.ksdd2');
  const state = await ks.getAttribute('data-ksdd2');
  if (state === 'done') await expect(ks.locator('tr[data-cond]').first()).toBeVisible();
  else await expect(ks).toContainText('results will appear here');
});

test('phone results uses the stacked chart', async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  await page.goto('/results');
  // Every sorted-bar chart (Hardest of 15, and VisA when merged) swaps to its stacked phone form.
  for (const block of ['section.hard', 'section.visa']) {
    if (await page.locator(block).count() === 0) continue;
    await expect(page.locator(`${block} svg.hplot.sm`)).toBeVisible();
    await expect(page.locator(`${block} svg.hplot.lg`)).toBeHidden();
  }
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
  await context.close();
});

test('try-it part switcher shows only parts with a pack', async ({ page }) => {
  await page.goto('/try?step=5');
  const nav = page.locator('nav.parts');
  if (await nav.count() === 0) {
    await expect(page.getByText('Bottle (easy contrast)')).toHaveCount(0);
    return;
  }
  await nav.getByRole('link', { name: /Bottle/ }).click();
  await expect(page).toHaveURL(/part=bottle/);
  await expect(page.locator('#flow')).not.toContainText(/broken|contamination/i);
  await expect(page.locator('.honest')).toHaveCount(0);
  const n = await page.locator('.pick').count();
  await page.goto('/try?step=5&part=bottle&d=' + 'r'.repeat(n));
  await expect(page.locator('.tally .honest')).toContainText('this model misses');
});
