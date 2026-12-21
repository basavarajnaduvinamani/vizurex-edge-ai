import { mkdir, stat } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('plant lot register exports the decided lot as Excel', async ({ page }) => {
  const port = Number(process.env.VISUREX_E2E_PORT || 8765) + 3;
  await page.goto(`http://localhost:${port}/signin`);
  await page.getByText('Example lead', { exact: true }).click();
  const lead = page.locator('details').filter({ hasText: 'Example lead' });
  await lead.getByLabel('PIN', { exact: true }).fill('5124');
  await lead.getByRole('button', { name: 'Sign in' }).click();
  await page.getByRole('link', { name: 'Open lot register' }).click();
  await expect(page.getByRole('link', { name: 'LOT-DECISION' })).toBeVisible();
  await page.getByText('More', { exact: true }).click();
  const downloaded = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Export Excel' }).click();
  const download = await downloaded;
  expect(download.suggestedFilename()).toMatch(/^lot-register-\d{4}-\d{2}-\d{2}\.xlsx$/);
  expect((await stat(await download.path())).size).toBeGreaterThan(0);

  if (process.env.VISUREX_SAVE_T08 === '1') {
    const imageDir = resolve('../build/reports/shots/T-08');
    const fileDir = resolve('e2e/screens/T-08');
    await mkdir(imageDir, { recursive: true });
    await mkdir(fileDir, { recursive: true });
    await download.saveAs(resolve(fileDir, 'sample-register.xlsx'));
    await page.getByText('More', { exact: true }).click();
    await page.screenshot({ path: resolve(imageDir, 'desktop-register.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(imageDir, 'mobile-register.png') });
  }
});
