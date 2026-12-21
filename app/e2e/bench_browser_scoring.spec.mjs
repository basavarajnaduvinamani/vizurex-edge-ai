import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('fixed test score flags a scratched sample', async ({ page }) => {
  await page.goto('/sample-check?engine=stub');
  await page.getByLabel('Generated sample').selectOption('washer/washer-scratch');
  await page.getByRole('button', { name: 'Run check' }).click();
  await expect(page.getByText('Look here', { exact: true })).toBeVisible();
  await expect(page.getByText('Fixed test scores')).toBeVisible();

  if (process.env.VISUREX_SAVE_T13 === '1') {
    const dir = resolve('../build/reports/shots/T-13');
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'desktop-generated-sample.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'mobile-generated-sample.png') });
  }
});
