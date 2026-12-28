import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('welcome guides a sample sign-in, capture, decision and sign-out', async ({ page }) => {
  await page.goto('/welcome');
  await expect(page.getByText('public sample PIN 1111', { exact: false })).toBeVisible();
  if (process.env.VISUREX_SAVE_T11 === '1') {
    const dir = resolve('../build/reports/shots/T-11');
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'desktop-welcome.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'mobile-welcome.png') });
  }
  await page.getByText('More people', { exact: true }).click();
  await page.getByRole('button', { name: /Sign in as Asha/ }).click();
  await page.goto('/bench/LOT-DEMO-01');
  await expect(page.getByRole('heading', { name: /Lot L-115/ })).toBeVisible();
  await page.getByRole('button', { name: 'Capture sample piece' }).click();
  await expect(page.getByRole('button', { name: /Okay/ }).first()).toBeVisible();
  await page.goto('/decision/L-115');
  await expect(page.getByRole('heading', { name: /Lot decision/ })).toBeVisible();
  await page.getByLabel('Switch person').click();
  await page.getByRole('button', { name: 'Sign out' }).click();
  // Since T-B3 "/" is the reviewer overview; the demo welcome lives at /welcome.
  await expect(page).toHaveURL(/\/$/);
  await page.goto('/welcome');
  await expect(page.getByRole('heading', { name: 'Try the demo' })).toBeVisible();
});
