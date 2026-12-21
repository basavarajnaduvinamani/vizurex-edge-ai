import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('lead records a completed restore drill', async ({ page }) => {
  const port = Number(process.env.VISUREX_E2E_PORT || 8765) + 1;
  await page.goto(`http://localhost:${port}/signin`);
  await page.getByText('Example lead', { exact: true }).click();
  const lead = page.locator('details').filter({ hasText: 'Example lead' });
  await lead.getByLabel('PIN', { exact: true }).fill('5124');
  await lead.getByRole('button', { name: 'Sign in' }).click();
  await page.getByRole('link', { name: 'Backups', exact: true }).click();
  await expect(page.getByText('No backup yet. Run one before the first lot.')).toBeVisible();
  await expect(page.getByText('Last restore drill: No drill recorded')).toBeVisible();
  await page.getByRole('button', { name: 'Record restore drill' }).click();
  await expect(page.getByText('Last restore drill: No drill recorded')).toHaveCount(0);
  if (process.env.VISUREX_SAVE_T09 === '1') {
    const dir = resolve('../build/reports/shots/T-09');
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'desktop-backups.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'mobile-backups.png') });
  }
});
