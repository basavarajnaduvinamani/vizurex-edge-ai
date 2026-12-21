import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

async function signin(page, name, pin) {
  await page.getByText(name, { exact: true }).click();
  const role = page.locator('details').filter({ hasText: name });
  await role.getByLabel('PIN', { exact: true }).fill(pin);
  await role.getByRole('button', { name: 'Sign in' }).click();
}

test('an inspector requests a hold and the QA lead rejects with a reason', async ({ page }) => {
  const port = Number(process.env.VISUREX_E2E_PORT || 8765) + 3;
  const base = `http://localhost:${port}`;
  await page.goto(base + '/signin');
  await signin(page, 'Example inspector', '2415');
  await page.getByRole('link', { name: 'Open bench' }).click();
  await page.getByLabel('Lot card').fill('LOT-DECISION');
  await page.getByLabel('Lot card').press('Enter');
  await page.getByRole('link', { name: 'Open lot decision' }).click();
  await expect(page.getByText('2 defects, 1 allowed. The plan says to sort this lot.')).toBeVisible();
  await page.getByRole('button', { name: 'Hold for lead' }).click();
  await expect(page.getByText('On hold', { exact: true })).toBeVisible();

  const dir = resolve('../build/reports/shots/T-07');
  if (process.env.VISUREX_SAVE_T07 === '1') {
    await mkdir(dir, { recursive: true });
    await page.screenshot({ path: resolve(dir, 'desktop-lot-decision.png') });
  }
  await page.getByLabel('Switch inspector').click();
  await page.getByRole('button', { name: 'Switch inspector' }).click();
  await signin(page, 'Example lead', '5124');
  await expect(page.getByText('1 on hold, 0 pieces waiting')).toBeVisible();
  await page.getByRole('link', { name: 'LOT-DECISION' }).click();
  await page.getByRole('link', { name: 'Lead decision' }).click();
  await page.getByLabel('Reason').fill('Two confirmed defects');
  await page.getByLabel('Lead PIN').fill('245163');
  await page.getByRole('button', { name: 'Record decision' }).click();
  await expect(page.getByText('Lot rejected by Example lead')).toBeVisible();
  if (process.env.VISUREX_SAVE_T07 === '1') {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'mobile-lot-decision.png') });
  }
  await page.goto(base + '/today');
  await expect(page.getByText('0 on hold, 0 pieces waiting')).toBeVisible();
});
