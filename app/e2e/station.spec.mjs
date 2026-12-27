import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('lead runs the sample re-placement trial', async ({ page }) => {
  await page.goto('/welcome');
  await page.getByRole('button', { name: /Sign in as Meera/ }).click();
  await page.getByText('More', { exact: true }).click();
  await page.getByRole('link', { name: 'Station', exact: true }).click();
  await page.getByRole('link', { name: 'Run sample re-placement test' }).click();
  await page.getByRole('button', { name: 'Compare sample scores' }).click();
  await expect(page.getByRole('status')).toHaveText('Passed');
  await page.getByText('View a failed sample trial').click();
  await expect(page.getByText('The bench moves the score more than the defect does.', { exact: false })).toBeVisible();
  if (process.env.VISUREX_SAVE_T15 === '1') {
    const dir = resolve('../build/reports/shots/T-15');
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'desktop-station.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'mobile-station.png') });
  }
});
