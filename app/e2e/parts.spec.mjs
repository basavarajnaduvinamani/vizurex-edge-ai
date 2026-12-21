import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('QA lead imports a parts list and adds a check', async ({ page }) => {
  const port = Number(process.env.VISUREX_E2E_PORT || 8765) + 1;
  await page.goto(`http://localhost:${port}/signin`);
  await page.getByText('Example lead').click();
  const lead = page.locator('details').filter({ hasText: 'Example lead' });
  await lead.getByLabel('PIN', { exact: true }).fill('5124');
  await lead.getByRole('button', { name: 'Sign in' }).click();
  await page.getByRole('link', { name: 'Import parts' }).click();
  await page.getByLabel('Parts CSV').setInputFiles(resolve('tests/fixtures/parts_180.csv'));
  await page.getByRole('button', { name: 'Preview import' }).click();
  await expect(page.getByText('Preview of 10 of 180 parts.')).toBeVisible();
  await page.getByRole('button', { name: 'Confirm parts' }).click();
  await expect(page.getByText('180 parts', { exact: true })).toBeVisible();

  const save = process.env.VISUREX_SAVE_T05 === '1';
  const dir = resolve('../build/reports/shots/T-05');
  if (save) {
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'desktop-parts.png') });
  }
  await page.getByRole('link', { name: 'BRK-1001' }).click();
  await page.getByLabel('Check name').fill('Edge damage');
  await page.getByRole('button', { name: 'Add check' }).click();
  await expect(page.getByText('Edge damage, eye')).toBeVisible();
  if (save) {
    await page.screenshot({ path: resolve(dir, 'desktop-part.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'mobile-part.png') });
  }
});
