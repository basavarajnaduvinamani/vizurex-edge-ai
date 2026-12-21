import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

test('normal, flag and retake fixtures keep the pedal guard', async ({ page }) => {
  const port = Number(process.env.VISUREX_E2E_PORT || 8765) + 3;
  await page.goto(`http://localhost:${port}/signin`);
  await page.getByText('Example inspector', { exact: true }).click();
  const inspector = page.locator('details').filter({ hasText: 'Example inspector' });
  await inspector.getByLabel('PIN', { exact: true }).fill('2415');
  await inspector.getByRole('button', { name: 'Sign in' }).click();
  const dir = resolve('../build/reports/shots/T-16');
  const save = process.env.VISUREX_SAVE_T16 === '1';
  if (save) await mkdir(dir, { recursive: true });
  for (const [lot, kind] of [['LOT-TAG-NORMAL','looks_normal'],['LOT-TAG-FLAG','look_here'],['LOT-TAG-RETAKE','retake']]) {
    await page.goto(`http://localhost:${port}/bench?lot_no=${lot}`);
    await expect(page.locator('[data-manual-bench]')).toHaveAttribute('data-ready', 'true');
    await expect(page.locator('[data-plant-tag]')).toHaveAttribute('data-kind', kind);
    if (save) await page.screenshot({ path: resolve(dir, `desktop-${kind}.png`) });
    await page.keyboard.press('Space');
    if (kind === 'looks_normal') {
      await expect(page.locator('[data-progress]')).toContainText('1 of 4');
    } else {
      await expect(page.locator('[data-progress]')).toContainText('0 of 4');
      await expect(page.locator('[data-error]')).toBeVisible();
    }
    if (kind === 'look_here') {
      await page.getByRole('button', { name: 'Defect', exact: true }).click();
      await page.locator('[data-plant-flag]').getByRole('button', { name: 'Defect' }).click();
      await page.getByRole('button', { name: 'Other', exact: true }).click();
      await expect(page.locator('[data-progress]')).toContainText('1 of 4');
    }
    if (kind === 'retake' && save) {
      await page.setViewportSize({ width: 390, height: 844 });
      await page.evaluate(() => { document.documentElement.style.filter = 'grayscale(1)'; });
      await page.screenshot({ path: resolve(dir, 'mobile-retake-grayscale.png') });
    }
  }
});
