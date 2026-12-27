import { expect, test } from '@playwright/test';

// T-B14. Hosted build: no exit to the old look (crawl), branded 404; live heatmap; drop zone; phone tables;
// "Pick any test image" on the fixture site (port + 4).
const PORT = Number(process.env.VISUREX_E2E_PORT || 8765);
const HOSTED = process.env.VISUREX_HOSTED_URL || `http://127.0.0.1:${PORT + 5}`;
const FIX = process.env.VISUREX_FIXTURE_URL || `http://127.0.0.1:${PORT + 4}`;
const REPLAY = 'Replay of a recorded run — no live model';
const LIVE = 'Live run in your browser';

/** Same-origin targets of links and buttons (a[href], form actions of forms holding a button) in one HTML page. */
function targets(html, base) {
  const out = new Set();
  const add = (raw) => {
    const value = raw.replace(/&amp;/g, '&');
    if (/^(mailto:|javascript:|data:|blob:|#)/.test(value)) return;
    const url = new URL(value, base);
    if (url.origin !== new URL(base).origin || url.pathname.startsWith('/static/')) return;
    url.hash = '';
    out.add(url.pathname + url.search);
  };
  for (const m of html.matchAll(/<a\b[^>]*\shref="([^"]+)"/g)) add(m[1]);
  for (const m of html.matchAll(/<form\b([^>]*)>([\s\S]*?)<\/form>/g)) {
    if (!/<button\b|type="submit"/.test(m[2])) continue;
    const action = (m[1].match(/\saction="([^"]*)"/) || [, ''])[1];
    add(action || '/');
  }
  return out;
}

test('hosted build: crawl from / to depth 4, every page is a reviewer page, no JSON, no 4xx', async ({ request }) => {
  test.setTimeout(240000);
  const seen = new Map([['/', 0]]);
  const queue = ['/'];
  const bad = [];
  while (queue.length) {
    const path = queue.shift();
    const depth = seen.get(path);
    const response = await request.get(HOSTED + path, { headers: { accept: 'text/html' } });
    const type = response.headers()['content-type'] || '';
    const body = await response.text();
    if (response.status() >= 400) bad.push(`${response.status()} ${path}`);
    if (type.includes('json')) bad.push(`JSON ${path}`);
    if (!/<link rel="stylesheet" href="\/static\/reviewer.css(\?v=\w+)?">/.test(body)) bad.push(`not reviewer.css ${path} (${response.url()})`);
    if (/\/classic|Single-photo demo|Enter as reviewer|action="\/reviewer\/enter"/.test(body)) bad.push(`old exit on ${path}`);
    if (depth >= 4) continue;
    for (const next of targets(body, response.url())) {
      if (!seen.has(next)) { seen.set(next, depth + 1); queue.push(next); }
    }
  }
  test.info().annotations.push({ type: 'crawled', description: String(seen.size) });
  console.log(`crawled ${seen.size} pages`);
  expect(bad).toEqual([]);
  expect(seen.size).toBeGreaterThan(40);
  for (const page of ['/results', '/try?step=1', '/try?step=5', '/evidence', '/sources']) expect(seen.has(page), page).toBe(true);
});

test('hosted build: old routes land on Try it or the overview; 404 is a branded page', async ({ page }) => {
  for (const [from, to] of [['/bench', '/try?step=1'], ['/register', '/try?step=1'], ['/part/W-12', '/try?step=1'],
    ['/classic', '/'], ['/sample-check/classic', '/'], ['/today', '/'], ['/welcome', '/'], ['/lot/L-110', '/'], ['/about', '/']]) {
    const response = await page.goto(HOSTED + from);
    expect(response.status(), from).toBe(200);
    expect(new URL(page.url()).pathname + new URL(page.url()).search, from).toBe(to);
    await expect(page.locator('link[rel=stylesheet][href^="/static/reviewer.css"]')).toHaveCount(1);
  }
  const missing = await page.goto(HOSTED + '/no-such-page');
  expect(missing.status()).toBe(404);
  await expect(page.locator('h1')).toHaveText('Page not found');
  await expect(page.locator('nav.main')).toBeVisible();
  await page.getByRole('link', { name: /Try it.*Register a part/ }).click();
  await expect(page).toHaveURL(/\/try\?step=1$/);
  // The intentional 404 is the only 4xx: Evidence has no exit to the old demo.
  await page.goto(HOSTED + '/evidence');
  await expect(page.getByRole('button', { name: 'Enter as reviewer' })).toHaveCount(0);
});

test.describe('fixture site', () => {
  test.use({ baseURL: FIX });

  test('pick any test image: blind grid, paging, decision, reveal, running tally', async ({ page }) => {
    await page.goto('/try?step=5');
    await page.waitForFunction(() => window.htmx !== undefined);
    await page.getByRole('link', { name: 'Pick any test image' }).click();
    const cells = page.locator('.tgrid .tcell');
    await expect(cells).toHaveCount(24);
    await expect(page.locator('[data-truth]')).toHaveAttribute('data-truth', 'hidden');
    await expect(page.locator('.ph.real .meta')).toContainText('Label hidden until you decide');
    const first = await cells.nth(3).getAttribute('data-tid');
    await cells.nth(3).click();
    await expect(page.locator('.work')).toHaveAttribute('data-sel', first);
    await page.locator('.insp').getByRole('button', { name: 'Reject' }).click();
    await expect(page.locator('[data-truth]')).toHaveAttribute('data-truth', '');
    await expect(page.locator('[data-ts-tally]')).toContainText('1 of 30');
    await expect(page.locator(`.tcell[data-tid="${first}"]`)).toHaveClass(/done/);
    // Next undecided image, then decide it too: the tally runs on.
    await page.getByRole('link', { name: /Next undecided image/ }).click();
    await expect(page.locator('[data-truth]')).toHaveAttribute('data-truth', 'hidden');
    await page.locator('.insp').getByRole('button', { name: 'Accept' }).click();
    await expect(page.locator('[data-ts-tally]')).toContainText('2 of 30');
    // Page 2 keeps the decisions.
    await page.locator('.pager').getByRole('link', { name: /Next/ }).click();
    await expect(cells).toHaveCount(6);
    await expect(page.locator('[data-ts-tally]')).toContainText('2 of 30');
    await page.getByRole('link', { name: 'Start again' }).click();
    await expect(page.locator('[data-ts-tally]')).toHaveCount(0);
    // KolektorSDD2 has its own test set.
    await page.goto('/try?step=5&part=ksdd2&set=test');
    await expect(cells).toHaveCount(10);
  });

  test('upload drop zone: keyboard focus ring, drag and drop starts the live run', async ({ page }) => {
    await page.goto('/try?step=5&piece=p2');
    const drop = page.locator('[data-live-drop]');
    await expect(drop).toBeVisible();
    await expect(drop).toContainText('JPG, PNG or WebP');
    await expect(page.locator('input[type=file]')).toHaveCSS('opacity', '0');
    await page.locator('[data-live-file]').focus();
    expect(await drop.evaluate((el) => getComputedStyle(el).outlineStyle)).toBe('solid');
    // Drop a file: the download warning comes first, as with the button.
    await drop.evaluate(async (el) => {
      const blob = await (await fetch('/static/demo/mvtec_screw/good_000.jpg')).blob();
      const dt = new DataTransfer();
      dt.items.add(new File([blob], 'my-part.jpg', { type: 'image/jpeg' }));
      el.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
    });
    await expect(page.locator('[data-live-warn]')).toBeVisible();
    await expect(page.locator('[data-live-name]')).toHaveText('my-part.jpg');
    // A wrong type is refused with a sentence, nothing runs.
    await page.locator('[data-live-warn]').getByRole('button', { name: 'Cancel' }).click();
    await drop.evaluate((el) => {
      const dt = new DataTransfer();
      dt.items.add(new File(['%PDF'], 'spec.pdf', { type: 'application/pdf' }));
      el.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
    });
    await expect(page.locator('[data-live-status]')).toHaveText('Choose a JPG, PNG or WebP image.');
  });

  test('live heatmap is a smooth colour map over the photo, not a solid block', async ({ page }) => {
    test.setTimeout(120000);
    await page.goto('/try?step=5&piece=p2');
    const panel = page.locator('[data-live]');
    await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
    await panel.getByRole('button', { name: 'Download and run' }).click();
    const warn = panel.locator('[data-live-out] .warn');
    await expect(warn).toBeVisible({ timeout: 90000 });
    await expect(page.locator('[data-honesty]')).toHaveText(REPLAY);
    const live = Number((await warn.textContent()).match(/Live score (\d\.\d{4})/)[1]);
    // Hold it to a matching score (the fixture model differs from the recorded run) so the live map shows.
    await panel.evaluate((el, v) => { el.dataset.recorded = String(v); }, live);
    await panel.getByRole('button', { name: 'Run the model in your browser' }).click();
    await expect(page.locator('[data-honesty]')).toHaveText(LIVE, { timeout: 30000 });
    await expect(page.locator('#vimg')).toHaveAttribute('src', /^blob:/);
    const colours = await page.locator('#vimg').evaluate(async (img) => {
      await img.decode();
      const c = document.createElement('canvas');
      c.width = img.naturalWidth; c.height = img.naturalHeight;
      const ctx = c.getContext('2d');
      ctx.drawImage(img, 0, 0);
      const d = ctx.getImageData(0, 0, c.width, c.height).data;
      const warm = new Set();
      for (let i = 0; i < d.length; i += 4) if (d[i] > d[i + 2] + 40) warm.add(`${d[i] >> 2},${d[i + 1] >> 2},${d[i + 2] >> 2}`);
      return warm.size;
    });
    expect(colours).toBeGreaterThan(30);
  });
});

test('phone: secondary tables fold behind Show table; step-5 pieces in three columns; test-set grid fits', async ({ browser }) => {
  const context = await browser.newContext({ baseURL: FIX, viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  await page.goto('/results');
  const table = page.locator('[data-breakdown]');
  await expect(table).toBeHidden();
  await page.locator('label[for="mc-breakdown"]').click();
  await expect(table).toBeVisible();
  await page.goto('/try?step=5');
  const cols = await page.locator('.picks').evaluate((el) => getComputedStyle(el).gridTemplateColumns.split(' ').length);
  expect(cols).toBe(3);
  for (const route of ['/try?step=5&set=test', '/try?step=5&set=test&t=t006&td=006r', '/results', '/evidence']) {
    await page.goto(route);
    expect(await page.evaluate(() => document.scrollingElement.scrollWidth), route).toBeLessThanOrEqual(390);
  }
  await context.close();
  const wide = await browser.newContext({ baseURL: FIX, viewport: { width: 1440, height: 900 } });
  const desk = await wide.newPage();
  await desk.goto('/results');
  await expect(desk.locator('[data-breakdown]')).toBeVisible();
  await expect(desk.locator('label[for="mc-breakdown"]')).toBeHidden();
  await wide.close();
});
