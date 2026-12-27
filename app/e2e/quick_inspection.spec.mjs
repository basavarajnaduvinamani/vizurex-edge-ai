import { expect, test } from '@playwright/test';

test('sample inspection retakes a dark photo and saves the human call to lot history', async ({ page }) => {
  await page.goto('/welcome');
  await page.getByRole('link', { name: 'Sample inspection', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Sample inspection' })).toBeVisible();
  await page.getByLabel('Product').selectOption('bracket');
  await page.getByLabel('Sample photo').selectOption('dark');
  await page.getByRole('button', { name: 'Run sample check' }).click();
  await expect(page.getByRole('heading', { name: 'Retake photo' })).toBeVisible();
  await page.getByRole('button', { name: 'Retake sample photo' }).click();
  await expect(page.getByRole('heading', { name: 'Looks normal' })).toBeVisible();
  await page.getByLabel('Your decision').selectOption('Okay');
  await page.getByRole('button', { name: 'Save to lot history' }).click();
  const saved = page.getByRole('row').filter({ hasText: 'DEMO-Q001' });
  await expect(saved).toContainText('Mounting bracket');
  await expect(saved).toContainText('Okay');
  await expect(saved.getByRole('cell').last()).toHaveText('2');
  await page.reload();
  await expect(saved).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
