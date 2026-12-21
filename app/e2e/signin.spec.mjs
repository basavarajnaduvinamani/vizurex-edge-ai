import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('plant sign-in supports keyboard, switching, and lockout', async ({ page }) => {
  const port = Number(process.env.VISUREX_E2E_PORT || 8765) + 1;
  await page.goto(`http://localhost:${port}/signin`);
  await page.getByText('Example inspector').click();

  if (process.env.VISUREX_SAVE_T04 === '1') {
    const dir = resolve('../build/reports/shots/T-04');
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'desktop-signin.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'mobile-signin.png') });
  }

  const inspector = page.locator('details').filter({ hasText: 'Example inspector' });
  await inspector.getByLabel('PIN', { exact: true }).fill('2415');
  await inspector.getByLabel('PIN', { exact: true }).press('Enter');
  await expect(page.getByRole('heading', { name: 'Today' })).toBeVisible();
  await page.getByLabel('Switch inspector').click();
  await page.getByRole('button', { name: 'Switch inspector' }).click();
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();

  await page.getByText('Example inspector').click();
  for (let attempt = 0; attempt < 3; attempt++) {
    await inspector.getByLabel('PIN', { exact: true }).fill('0000');
    await inspector.getByRole('button', { name: 'Sign in' }).click();
  }
  await expect(page.getByRole('alert')).toHaveText('Too many tries. This tile unlocks in 1 minute.');
});
