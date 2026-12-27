import { expect, test } from '@playwright/test';

test('try-it shows the precomputed result within 2 s on a cold load', async ({ page }) => {
  const onnx = [];
  page.on('request', (request) => { if (/\.onnx(\?|$)|ort\.min\.js|scorer\.mjs/.test(request.url())) onnx.push(request.url()); });
  const started = Date.now();
  await page.goto('/sample-check');
  await expect(page.locator('.rsample:not([hidden]) .verdict')).toHaveText('Look here: thread top', { timeout: 2000 });
  await expect(page.locator('#vimg')).toBeVisible({ timeout: 2000 });
  expect(Date.now() - started).toBeLessThan(2000);
  await expect(page.locator('.stamp .id')).toContainText('11058928');

  // Switch to a miss and to the plain photo without a reload.
  await page.getByRole('radio', { name: /Scratch head/ }).click();
  await expect(page.locator('.rsample:not([hidden]) .verdict')).toHaveText('Looks normal');
  await expect(page.locator('.rsample:not([hidden]) .out')).toHaveText('Missed');
  await page.getByRole('button', { name: 'Image' }).click();
  await expect(page.locator('#vimg')).toHaveAttribute('src', /scratch_head_000_768\.webp$/);
  await page.getByRole('radio', { name: /Scratch head/ }).press('ArrowRight');
  await expect(page.getByRole('radio', { name: /Thread side/ })).toHaveAttribute('aria-checked', 'true');
  expect(onnx).toEqual([]);
});
