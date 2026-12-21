import { expect, test } from '@playwright/test';

test('live health, welcome and classic page', async ({ page, request }) => {
  const health = await request.get('/healthz', { timeout: 90_000 });
  expect(health.ok()).toBe(true);
  expect(await health.json()).toMatchObject({ ok: true, mode: 'demo' });

  const welcome = await page.goto('/welcome');
  expect(welcome.ok()).toBe(true);
  await expect(page.getByRole('heading', { name: 'Try the demo' })).toBeVisible();
  await page.getByText('More people', { exact: true }).click();
  await expect(page.getByRole('button', { name: /Sign in as Asha/ })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Single-photo demo', exact: true })).toBeVisible();

  const classic = await page.goto('/classic');
  expect(classic.ok()).toBe(true);
});
