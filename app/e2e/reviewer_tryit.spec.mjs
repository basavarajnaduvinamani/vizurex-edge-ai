import { expect, test } from '@playwright/test';

const CHIP = 'Replay of a recorded run — no live model';

for (const [width, height] of [[1440, 900], [390, 844]]) {
  test(`try-it walks five steps with htmx swaps at ${width}x${height}`, async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL, viewport: { width, height } });
    const page = await context.newPage();
    const heavy = [];
    const external = [];
    page.on('request', (r) => {
      if (/\.onnx(\?|$)|ort\.min\.js|scorer\.mjs/.test(r.url())) heavy.push(r.url());
      if (!r.url().startsWith(baseURL)) external.push(r.url());
    });
    await page.goto('/try');
    await expect(page.locator('#flow')).toHaveAttribute('data-step', '1');
    await expect(page.locator('[data-honesty]')).toHaveText(CHIP);
    await expect(page.locator('input[type=text]')).toHaveValue('Countersunk screw (MVTec AD sample)');
    // Wait for htmx so the clicks below are swaps, not full loads.
    await page.waitForFunction(() => window.htmx !== undefined);
    await page.evaluate(() => { window.__noReload = true; });

    await page.getByRole('button', { name: /Register/ }).click();
    await expect(page.locator('#flow')).toHaveAttribute('data-step', '2');
    await expect(page).toHaveURL(/\/try\?step=2$/);
    await expect(page.locator('#flow')).toContainText('good pieces the model compares against');
    await expect(page.locator('[data-honesty]')).toHaveText(CHIP);

    for (const [n, name] of [[3, 'Defect examples'], [4, 'Earn trust'], [5, 'Inspector check']]) {
      await page.locator('.snav').getByRole('link', { name: new RegExp('Next: ' + name) }).click();
      await expect(page.locator('#flow')).toHaveAttribute('data-step', String(n));
      await expect(page).toHaveURL(new RegExp('step=' + n));
      await expect(page.locator('[data-honesty]')).toHaveText(CHIP);
      if (n === 4) await expect(page.locator('.status')).toHaveText(/Shadowing — collecting evidence before it assists/);
      // The header "Next: Evidence" waits for step 5; until then the step action is the only call to action.
      await expect(page.locator('header .hr .nx')).toBeVisible({ visible: n === 5 });
    }
    // Opaque pieces in a fixed shuffled order: p1 is the thread-side screw, p5 the scratched head.
    await expect(page.locator('.verdict')).toHaveText('Looks normal');
    await expect(page.locator('#flow')).not.toContainText(/thread|scratch|manipulated/i);
    await page.locator('.pick[data-id="p5"]').click();
    await expect(page.locator('.verdict')).toHaveText('Looks normal');
    // Blind until the inspector decides: no label, no outcome.
    await expect(page.locator('[data-truth="hidden"]')).toContainText('Hidden until you choose');
    await expect(page.locator('.truth .out')).toHaveCount(0);
    await page.getByRole('button', { name: 'Image' }).click();
    await expect(page.locator('#vimg')).toHaveAttribute('src', '/try/img/p5/image');
    await page.getByRole('button', { name: 'Reject' }).click();
    await expect(page.getByRole('button', { name: 'Reject' })).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('.truth [data-vx-call]')).toHaveText('VisureX: miss');
    await expect(page.locator('.truth [data-you-call]')).toHaveText('You: right call');
    await expect(page.locator('.truth')).toContainText('Defective · scratch head');
    await expect(page.locator('.truth')).toContainText('Your call matches the label.');
    await expect(page.locator('#vimg')).toHaveAttribute('src', '/try/img/p5/image');
    await expect(page.locator('.chosen')).toContainText('nothing is saved');
    // Decisions persist: decide the rest via "Next piece" and get the tally.
    for (let i = 0; i < 5; i += 1) {
      await page.locator('.truth .nextp').click();
      await expect(page.locator('[data-truth="hidden"]')).toBeVisible();
      await page.getByRole('button', { name: 'Reject' }).click();
      await expect(page.getByRole('button', { name: 'Reject' })).toHaveAttribute('aria-pressed', 'true');
    }
    await expect(page.locator('.pick.done')).toHaveCount(6);
    await expect(page.locator('.tally .tl')).toHaveText(/You: 4\/6 correct\s*·\s*VisureX: 3\/6/);
    await expect(page.locator('.tally .honest')).toContainText('the model catches');
    await expect(page).toHaveURL(/d=rrrrrr/);
    // Still the same document: every step was an htmx swap.
    expect(await page.evaluate(() => window.__noReload)).toBe(true);
    if (width === 390) {
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    }
    await page.locator('.snav').getByRole('link', { name: /Next: Evidence/ }).click();
    await expect(page).toHaveURL(/\/evidence$/);
    expect(heavy).toEqual([]);
    expect(external).toEqual([]);
    await context.close();
  });
}

test('try-it works without JavaScript', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto('/try');
  await page.getByRole('button', { name: /Register/ }).click();
  await expect(page).toHaveURL(/\/try\?step=2$/);
  await page.locator('.dots').getByRole('link', { name: /Inspector check/ }).click();
  await expect(page).toHaveURL(/\/try\?step=5$/);
  await expect(page.locator('[data-truth="hidden"]')).toBeVisible();
  await page.getByRole('button', { name: 'Accept' }).click();
  await expect(page.getByRole('button', { name: 'Accept' })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('.truth [data-vx-call]')).toHaveText('VisureX: miss');
  await expect(page.locator('.truth [data-you-call]')).toHaveText('You: wrong call');
  // The decision is kept in the address and carried to the next piece.
  await page.locator('.pick[data-id="p2"]').click();
  await expect(page).toHaveURL(/piece=p2&d=a-----$/);
  await expect(page.locator('.pick[data-id="p1"]')).toContainText('You: Accept');
  await page.getByRole('button', { name: 'Reject' }).click();
  await expect(page).toHaveURL(/d=ar----$/);
  await expect(page.locator('.truth [data-vx-call]')).toHaveText('VisureX: true catch');
  await expect(page.locator('.truth [data-you-call]')).toHaveText('You: right call');
  // An old ?sample= link lands on its opaque piece.
  await page.goto('/try?step=5&sample=scratch_head_000&reveal=1');
  await expect(page).toHaveURL(/piece=p5/);
  await expect(page.locator('.truth')).toContainText('Defective · scratch head');
  await page.goto('/sample-check');
  await expect(page).toHaveURL(/\/try$/);
  await context.close();
});
