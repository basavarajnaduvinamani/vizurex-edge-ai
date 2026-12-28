import { expect, test } from '@playwright/test';
import { createRequire } from 'node:module';

// T-B15 finish polish: meta and social tags, icons, layout-shift budget, focus after htmx swaps, keyboard radio
// picker, phone verdict scroll, print stylesheet, and axe (0 serious or critical) on every reviewer page.
const PORT = Number(process.env.VISUREX_E2E_PORT || 8765);
const HOSTED = process.env.VISUREX_HOSTED_URL || `http://127.0.0.1:${PORT + 5}`;
const FIX = process.env.VISUREX_FIXTURE_URL || `http://127.0.0.1:${PORT + 4}`;
const AXE = createRequire(import.meta.url).resolve('axe-core/axe.min.js');
const PAGES = ['/', '/results', '/evidence', '/sources', '/try?step=1', '/try?step=2', '/try?step=3', '/try?step=4',
  '/try?step=5', '/try?step=5&piece=p3&d=rrartr', '/try?step=5&piece=p2&reveal=1'];

test('meta, social tags and icons on every reviewer page; OG image is 1200x630', async ({ request, baseURL }) => {
  for (const path of [...PAGES, '/no-such-page']) {
    const html = await (await request.get(path, { headers: { accept: 'text/html' } })).text();
    for (const tag of ['name="description"', 'property="og:title"', 'property="og:description"', 'property="og:url"',
      'property="og:type"', 'property="og:image"', 'name="twitter:card" content="summary_large_image"',
      'rel="apple-touch-icon"', 'rel="manifest"', 'name="theme-color"']) expect(html, `${path} ${tag}`).toContain(tag);
  }
  const og = await request.get('/static/og.png');
  expect(og.status()).toBe(200);
  const png = await og.body();
  expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([1200, 630]);
  for (const icon of ['/static/icons/apple-touch-icon.png', '/static/icons/favicon-32.png', '/apple-touch-icon.png',
    '/static/manifest.webmanifest', '/static/favicon.svg', '/favicon.ico']) {
    expect((await request.get(icon)).status(), icon).toBe(200);
  }
  const html = await (await request.get('/')).text();
  const css = html.match(/href="(\/static\/reviewer\.css\?v=\w+)"/)[1];
  const response = await request.get(css, { headers: { 'accept-encoding': 'gzip' } });
  expect(response.headers()['cache-control']).toBe('public, max-age=31536000, immutable');
  expect(response.headers()['content-encoding']).toBe('gzip');
  expect(baseURL).toBeTruthy();
});

for (const [width, height] of [[1440, 900], [390, 844]]) {
  test(`layout shift on Try it step 5 stays under 0.05 at ${width}x${height}`, async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL, viewport: { width, height } });
    const page = await context.newPage();
    await page.addInitScript(() => {
      window.__cls = 0;
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) if (!entry.hadRecentInput) window.__cls += entry.value;
      }).observe({ type: 'layout-shift', buffered: true });
    });
    for (const path of ['/try?step=5', '/']) {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(800);
      const cls = await page.evaluate(() => window.__cls);
      expect(cls, `CLS ${path} ${width}`).toBeLessThan(0.05);
    }
    await context.close();
  });
}

test('focus and title after htmx swaps; picker is a radio group with arrow keys', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/try?step=2');
  await expect(page).toHaveTitle('Good pieces · Try it | VisureX');
  await page.locator('.snav').getByRole('link', { name: /Next: Defect examples/ }).click();
  await expect(page.locator('#flow')).toHaveAttribute('data-step', '3');
  await expect(page).toHaveTitle('Defect examples · Try it | VisureX');
  await expect.poll(() => page.evaluate(() => document.activeElement?.id)).toBe('step-h');

  await page.goto('/try?step=5');
  await expect(page.locator('.snav a[href="/evidence"]')).not.toHaveClass(/pri/);
  const group = page.getByRole('radiogroup', { name: 'Pieces' });
  await expect(group.getByRole('radio')).toHaveCount(6);
  await expect(group.locator('[tabindex="0"]')).toHaveCount(1);
  await group.getByRole('radio', { checked: true }).focus();
  await page.keyboard.press('ArrowRight');
  await expect(group.getByRole('radio', { checked: true })).toHaveAttribute('data-id', 'p2');
  await expect.poll(() => page.evaluate(() => document.activeElement?.dataset.id)).toBe('p2');

  await page.getByRole('button', { name: 'Reject' }).click();
  await expect(page.locator('[data-truth]:not([data-truth=hidden])')).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.activeElement?.hasAttribute('data-truth'))).toBe(true);

  await page.goto('/try?step=5&piece=p1&d=rrartr');
  await expect(page.locator('.snav a[href="/evidence"]')).toHaveClass(/pri/);
});

test('phone: picking a piece brings the verdict into view; Tap wording on touch', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  const page = await context.newPage();
  await page.goto('/try?step=5');
  await expect(page.locator('.cap .tc')).toBeVisible();
  await expect(page.locator('.cap .hv')).toBeHidden();
  await page.locator('.picks [data-id="p4"]').click();
  await expect(page.locator('.picks [data-id="p4"]')).toHaveAttribute('aria-checked', 'true');
  await expect.poll(async () => page.locator('.res .verdict').evaluate((el) => {
    const r = el.getBoundingClientRect();
    return r.top >= 0 && r.top < window.innerHeight;
  })).toBe(true);
  await context.close();
});

test('print: navigation, actions and replay controls are hidden; source URLs printed', async ({ page }) => {
  await page.goto('/results');
  await page.emulateMedia({ media: 'print' });
  await expect(page.locator('header.top nav')).toBeHidden();
  await expect(page.locator('.next')).toBeHidden();
  const after = await page.locator('a[data-ext]').first().evaluate((a) => getComputedStyle(a, '::after').content);
  expect(after).toContain('http');
  await page.goto('/try?step=5');
  await page.emulateMedia({ media: 'print' });
  for (const sel of ['.dots', '.snav', '.acts', '.chip.replay']) await expect(page.locator(sel).first()).toBeHidden();
});

async function axe(page) {
  await page.addScriptTag({ path: AXE });
  return page.evaluate(async () => {
    const result = await window.axe.run(document, { resultTypes: ['violations'] });
    return result.violations.filter((v) => ['serious', 'critical'].includes(v.impact))
      .map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`);
  });
}

for (const [width, height] of [[1440, 900], [390, 844]]) {
  test(`axe: no serious or critical issue on any reviewer page at ${width}x${height}`, async ({ browser, baseURL }) => {
    test.setTimeout(180000);
    const context = await browser.newContext({ baseURL, viewport: { width, height }, bypassCSP: true, reducedMotion: 'reduce' });
    const page = await context.newPage();
    const found = [];
    const urls = [...PAGES.map((p) => [p, p]), ['404', HOSTED + '/no-such-page'], ['fixture results', FIX + '/results'],
      ['fixture test set', FIX + '/try?step=5&set=test&t=t006&td=006r']];
    for (const [name, url] of urls) {
      await page.goto(url);
      await page.waitForLoadState('networkidle');
      for (const issue of await axe(page)) found.push(`${name}: ${issue}`);
    }
    expect(found).toEqual([]);
    await context.close();
  });
}
