import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('sample workspace loads with local type and tokens', async ({ page }) => {
  const errors = [];
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', (error) => errors.push(error.message));

  const response = await page.goto('/welcome');
  expect(response.status()).toBe(200);
  await expect(page.locator('[data-demo-band]')).toBeVisible();
  await expect(page.locator('body')).toHaveCSS('font-family', /IBM Plex Sans/);
  await page.evaluate(() => document.fonts.ready);
  expect(await page.evaluate(() => document.fonts.check('16px "IBM Plex Sans"'))).toBe(true);
  expect(await page.locator('html').evaluate(
    (node) => getComputedStyle(node).getPropertyValue('--paper').trim(),
  )).toBe('#f4f6f6');
  expect(errors).toEqual([]);

  if (process.env.VISUREX_SAVE_T02 === '1') {
    const dir = resolve('e2e/screens/T-02');
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'home.png') });
  }
});
