import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';

async function login(page, name, pin) {
  await page.getByText(name, { exact: true }).click();
  const person = page.locator('details').filter({ hasText: name });
  await person.getByLabel('PIN', { exact: true }).fill(pin);
  await person.getByRole('button', { name: 'Sign in' }).click();
}

test('manual bench resumes and records pedal and defect calls', async ({ page }) => {
  const port = Number(process.env.VISUREX_E2E_PORT || 8765) + 2;
  const base = `http://localhost:${port}`;
  await page.goto(base + '/signin');
  await login(page, 'Example lead', '5124');
  await page.getByRole('link', { name: 'Import parts' }).click();
  await page.getByLabel('Parts CSV').setInputFiles({
    name: 'parts.csv',
    mimeType: 'text/csv',
    buffer: Buffer.from('part_no,name,customer,drawing_rev,critical,plan,sample_n,accept_ac\nBENCH-001,Example part,,A,no,sample,32,1\n'),
  });
  await page.getByRole('button', { name: 'Preview import' }).click();
  await page.getByRole('button', { name: 'Confirm parts' }).click();
  await page.getByRole('link', { name: 'BENCH-001' }).click();
  await page.getByLabel('Check name').fill('Surface');
  await page.getByLabel('Defect type').fill('Nick');
  await page.getByRole('button', { name: 'Add check' }).click();
  await page.getByLabel('Switch inspector').click();
  await page.getByRole('button', { name: 'Switch inspector' }).click();
  await login(page, 'Bench inspector', '4125');
  await page.getByRole('link', { name: 'Open bench' }).click();
  await page.getByLabel('Lot card').fill('LOT-0001');
  await page.getByLabel('Lot card').press('Enter');
  await page.getByLabel('Part', { exact: true }).selectOption({ label: 'BENCH-001, Example part' });
  await page.getByLabel('Quantity').fill('100');
  await page.getByRole('button', { name: 'Start lot' }).click();

  const strip = page.locator('[data-progress]');
  await expect(page.locator('[data-manual-bench]')).toHaveAttribute('data-ready', 'true');
  const timings = [];
  for (let nth = 1; nth <= 30; nth++) {
    const start = performance.now();
    await page.keyboard.press('Space');
    await expect(strip).toHaveText(`${nth} of 32, defects 0 of 1 allowed`);
    timings.push(performance.now() - start);
    if (nth === 5) {
      await page.reload();
      await expect(strip).toHaveText('5 of 32, defects 0 of 1 allowed');
      await expect(page.locator('[data-manual-bench]')).toHaveAttribute('data-ready', 'true');
    }
  }
  for (let nth = 1; nth <= 2; nth++) {
    await page.getByRole('button', { name: 'Defect', exact: true }).click();
    await page.getByRole('button', { name: 'Nick' }).click();
    await expect(strip).toHaveText(`${30 + nth} of 32, defects ${nth} of 1 allowed`);
  }
  if (process.env.VISUREX_SAVE_T06 === '1') {
    const dir = resolve('../build/reports/shots/T-06');
    await mkdir(dir, { recursive: true });
    const sorted = [...timings].sort((a, b) => a - b);
    await writeFile(resolve(dir, 'browser-timing.json'), JSON.stringify({
      measurement: 'Playwright Space dispatch to progress assertion, local sample environment',
      unit: 'ms',
      n: timings.length,
      median: (sorted[14] + sorted[15]) / 2,
      samples: timings,
    }, null, 2) + '\n');
    await page.screenshot({ path: resolve(dir, 'bench-1920.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: resolve(dir, 'bench-390.png') });
  }
});
