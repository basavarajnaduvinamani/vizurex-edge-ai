import { expect, test } from '@playwright/test';

async function previewAccess(context, baseURL) {
  const token = process.env.VERCEL_OIDC_TOKEN;
  if (!token || !process.env.BASE_URL) return;
  const origin = new URL(baseURL).origin;
  await context.route(origin + '/**', (route) => route.continue({
    headers: { ...route.request().headers(), 'x-vercel-trusted-oidc-idp-token': token },
  }));
}

for (const [width, height] of [[390, 844], [1440, 900]]) {
  test(`reviewer tour, cold context ${width}x${height}`, async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL, viewport: { width, height } });
    await previewAccess(context, baseURL);
    const page = await context.newPage();
    const heavy = [];
    page.on('request', (r) => { if (/\.onnx(\?|$)/.test(r.url())) heavy.push(r.url()); });

    await page.goto('/');
    await page.getByRole('link', { name: /Start the 5-minute review/ }).click();
    await expect(page).toHaveURL(/\/results$/);
    for (const value of ['0.956', '0.83', 'bf4c170']) await expect(page.locator('main')).toContainText(value);

    await page.locator('.next').getByRole('link', { name: /Next: Try it/ }).click();
    await expect(page).toHaveURL(/\/try$/);
    await expect(page.locator('[data-honesty]')).toBeVisible({ timeout: 2000 });
    await page.goto('/try?step=5');
    await expect(page.locator('.verdict')).toBeVisible({ timeout: 2000 });
    await expect(page.locator('#vimg')).toBeVisible({ timeout: 2000 });

    await page.locator('.snav').getByRole('link', { name: /Next: Evidence/ }).click();
    await expect(page).toHaveURL(/\/evidence$/);
    for (const value of ['29', '59', 'Manual']) await expect(page.locator('main')).toContainText(value);

    await page.getByRole('button', { name: 'Enter as reviewer' }).click();
    await expect(page).toHaveURL(/\/bench$/);
    await expect(page.locator('.reviewer-banner')).toContainText('Demo data, fictional factory');
    await page.getByRole('button', { name: /Open the Lot book/ }).click();
    await expect(page).toHaveURL(/\/register/);

    await page.goto('/evidence');
    await page.getByRole('link', { name: /Finish review/ }).click();
    await expect(page).toHaveURL(/\/$/);
    expect(heavy).toEqual([]);
    await context.close();
  });
}

test('reviewer tour with the keyboard only', async ({ page, baseURL }) => {
  await previewAccess(page.context(), baseURL);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/');
  const go = async (name) => {
    for (let i = 0; i < 80; i++) {
      await page.keyboard.press('Tab');
      const text = await page.evaluate(() => document.activeElement?.textContent || '');
      if (name.test(text)) { await page.keyboard.press('Enter'); return; }
    }
    throw Error('no focusable ' + name);
  };
  await go(/Start the 5-minute review/);
  await expect(page).toHaveURL(/\/results$/);
  await go(/Next: Try it/);
  await expect(page).toHaveURL(/\/try$/);
  await page.goto('/try?step=5');
  await go(/Next: Evidence/);
  await expect(page).toHaveURL(/\/evidence$/);
  await go(/Finish review/);
  await expect(page).toHaveURL(/\/$/);
});
