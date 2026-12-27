import { expect, test } from '@playwright/test';

// T-B12. Every number links to its source, no page scrolls sideways on a phone,
// the phone stepper is labelled, and the inspector check stays blind until a decision.
const FIX = process.env.VISUREX_FIXTURE_URL || `http://127.0.0.1:${Number(process.env.VISUREX_E2E_PORT || 8765) + 4}`;
const ROUTES = ['/', '/results', '/try?step=1', '/try?step=2', '/try?step=3', '/try?step=4', '/try?step=5',
  '/try?step=5&part=bottle', '/try?step=5&sample=scratch_head_000&choice=reject', '/try?step=5&sample=good_000&reveal=1',
  '/evidence', '/sources'];
const FIX_ROUTES = ['/results', '/try?step=5', '/try?step=5&part=ksdd2', '/try?step=5&part=ksdd2&choice=accept'];

// A number is <data data-src> or <tspan data-src> (the num/snum macros). It counts as sourced when it sits
// inside a source link, or when a block around it (section, figure, footer, list item, table row, form or
// [data-src-scope]) holds a source link: a file at its commit (https) or its row on /sources.
async function unsourced(page) {
  return page.evaluate(() => {
    const SCOPE = 'section,figure,footer,header,nav,aside,form,li,tr,[data-src-scope]';
    const LINK = 'a.src[href^="https://"],a.src[href^="/sources"]';
    const bad = [];
    for (const el of document.querySelectorAll('data[data-src],tspan[data-src]')) {
      if (el.closest(LINK)) continue;
      let ok = false;
      for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
        if (a.matches(SCOPE) && a.querySelector(LINK)) { ok = true; break; }
      }
      if (!ok) bad.push(el.dataset.src);
    }
    return { bad, count: document.querySelectorAll('data[data-src],tspan[data-src]').length };
  });
}

for (const [label, base, routes] of [['this build', null, ROUTES], ['fixture site', FIX, FIX_ROUTES]]) {
  test(`${label}: every number links to its source, and no page scrolls sideways at 390 px`, async ({ browser, baseURL }) => {
    for (const [width, height] of [[1440, 900], [390, 844]]) {
      const context = await browser.newContext({ baseURL: base || baseURL, viewport: { width, height } });
      const page = await context.newPage();
      for (const route of routes) {
        const response = await page.goto(route);
        expect(response.ok(), route).toBe(true);
        const { bad, count } = await unsourced(page);
        expect(count, route).toBeGreaterThan(0);
        expect(bad, `numbers without a source link on ${route}`).toEqual([]);
        await expect(page.locator('footer')).toContainText(/Sources/);
        if (width === 390) {
          expect(await page.evaluate(() => document.scrollingElement.scrollWidth), route).toBeLessThanOrEqual(390);
        }
      }
      await context.close();
    }
  });
}

test('every /sources link lands on a row that exists', async ({ page }) => {
  const targets = new Set();
  for (const route of ['/', '/results', '/try?step=1', '/try?step=4', '/try?step=5', '/evidence']) {
    await page.goto(route);
    for (const href of await page.locator('a.src[href^="/sources#"]').evaluateAll((a) => a.map((x) => x.getAttribute('href')))) targets.add(href);
  }
  expect(targets.size).toBeGreaterThan(5);
  await page.goto('/sources');
  for (const href of targets) {
    const id = decodeURIComponent(href.split('#')[1]);
    await expect(page.locator(`[id="${id}"]`), href).toHaveCount(1);
  }
});

test('phone stepper says which step, and the inspector check is blind until a decision (with JS)', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  await page.goto('/try?step=5');
  await expect(page.locator('.dstep')).toBeVisible();
  await expect(page.locator('.dstep')).toHaveText('Task 5 of 5 · Inspector check');
  await expect(page.locator('.dots')).toBeHidden();
  await page.waitForFunction(() => window.htmx !== undefined);
  await expect(page.locator('.ph.real .meta')).toContainText('Label hidden until you decide');
  await expect(page.locator('.pick b')).toHaveText(['Piece 1', 'Piece 2', 'Piece 3', 'Piece 4', 'Piece 5', 'Piece 6']);
  // Square frame: the image fills the width of its frame, no grey bars at the sides.
  const box = await page.locator('#vimg').boundingBox();
  expect(Math.abs(box.width - box.height)).toBeLessThan(2);
  await page.locator('.pick[data-id="p2"]').click();
  await expect(page.locator('.ph.real .meta')).toContainText('Label hidden until you decide');
  await page.getByRole('button', { name: 'Accept' }).click();
  await expect(page.locator('.truth [data-vx-call]')).toHaveText('VisureX: true catch');
  await expect(page.locator('.truth [data-you-call]')).toHaveText('You: wrong call');
  await expect(page.locator('.ph.real .meta')).toContainText('Defective · thread top');
  await expect(page.locator('.pick[aria-current="true"] b')).toHaveText('Thread top');
  await context.close();
});

test('one trust ladder, same names and order, on Overview, Try it and Evidence', async ({ page }) => {
  const ladder = ['Manual', 'Collecting', 'Shadowing', 'Assisting'];
  await page.goto('/');
  await expect(page.locator('.setup .ladder i')).toHaveText(ladder.map((r) => new RegExp('^' + r)));
  await page.goto('/try?step=4');
  await expect(page.locator('.rung b')).toHaveText(ladder);
  await page.goto('/evidence');
  await expect(page.locator('.lvls4 h3')).toHaveText(ladder);
  await expect(page.locator('main .btn.pri')).toHaveCount(1);
});
