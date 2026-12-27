// Brand assets for the reviewer site (T-B15), rendered with Playwright from files in this repo:
//   static/og.png                     1200x630 social preview: wordmark, the site tagline, a real MVTec screw
//                                     test image with its heatmap (thread_top_000 overlay)
//   static/icons/apple-touch-icon.png 180x180, from favicon.svg (mark on white, with margin)
//   static/icons/favicon-32.png       32x32 PNG fallback of favicon.svg
//   static/icons/icon-192.png, icon-512.png  for manifest.webmanifest
// usage: node scripts/build_brand_assets.mjs   (VISUREX_CHROMIUM=path to chrome, optional)
import { chromium } from '@playwright/test';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const STATIC = new URL('../visurex_app/static/', import.meta.url).pathname;
const browser = await chromium.launch(process.env.VISUREX_CHROMIUM ? { executablePath: process.env.VISUREX_CHROMIUM } : {});
mkdirSync(join(STATIC, 'icons'), { recursive: true });

const svg = readFileSync(join(STATIC, 'favicon.svg'), 'utf8');
async function icon(size, name, margin) {
  const page = await browser.newPage({ viewport: { width: 600, height: 600 }, deviceScaleFactor: 1 });
  const inner = Math.round(size * (1 - 2 * margin));
  // The favicon's own 32-unit box, scaled; the white margin keeps the mark clear of iOS corner rounding.
  await page.setContent(`<html><body style="margin:0;background:#fff;display:grid;place-items:center;width:${size}px;height:${size}px">
    <div style="width:${inner}px;height:${inner}px">${svg.replace('<svg ', `<svg width="${inner}" height="${inner}" `)}</div></body></html>`);
  await page.screenshot({ path: join(STATIC, 'icons', name), clip: { x: 0, y: 0, width: size, height: size } });
  await page.close();
}
await icon(32, 'favicon-32.png', 0);
await icon(180, 'apple-touch-icon.png', 0.12);
await icon(192, 'icon-192.png', 0.12);
await icon(512, 'icon-512.png', 0.12);

const font = (f) => 'file://' + join(STATIC, 'fonts', f);
const heat = 'file://' + join(STATIC, 'demo/mvtec_screw/thread_top_000_overlay_1024.webp');
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:VX;font-weight:400;src:url(${font('barlow-400.woff2')})}
@font-face{font-family:VX;font-weight:600;src:url(${font('barlow-600.woff2')})}
@font-face{font-family:VXC;font-weight:600;src:url(${font('barlow-condensed-600.woff2')})}
*{box-sizing:border-box}html,body{margin:0}
body{width:1200px;height:630px;background:#fff;color:#14181b;font-family:VX,sans-serif;display:grid;grid-template-columns:1fr 566px;overflow:hidden}
.l{padding:64px 48px 56px 72px;display:flex;flex-direction:column}
.word{display:flex;align-items:center;gap:16px;font:600 38px/1 VX;letter-spacing:-.005em}
.word i{display:block;width:26px;height:26px;border:4px solid #14181b;position:relative}
.word i::after{content:"";position:absolute;right:-4px;top:-4px;width:11px;height:11px;background:#c2410c}
.lab{margin-top:auto;font-size:24px;color:#5a6368}
h1{margin:14px 0 0;font:600 58px/1.06 VX;letter-spacing:-.015em;max-width:15ch;text-wrap:balance}
.foot{margin-top:36px;padding-top:18px;border-top:1.5px solid #14181b;display:flex;gap:14px;align-items:center;font-size:20px;color:#5a6368}
.foot b{color:#a3360a;font-weight:600;display:inline-flex;align-items:center;gap:10px}
.foot b::before{content:"";width:12px;height:12px;background:#c2410c}
.r{position:relative;background:#f1f2f2;margin:32px 32px 32px 0}
.r img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.meta{position:absolute;left:22px;right:22px;top:20px;display:flex;justify-content:space-between;font:600 15px/1 VXC;letter-spacing:.09em;text-transform:uppercase;color:#5a6368}
.key{position:absolute;left:22px;right:22px;bottom:20px;display:flex;justify-content:flex-end;align-items:center;gap:10px;font-size:16px;color:#5a6368}
.key i{display:block;width:64px;height:8px;background:linear-gradient(90deg,#dd513a,#fca50a,#fcffa4)}
</style></head><body>
<div class="l"><div class="word"><i></i>VisureX</div>
<div class="lab">Visual inspection for small metal parts</div>
<h1>Four views of every part. One clear place to look.</h1>
<div class="foot"><b>Look here</b><span>The inspector decides.</span></div></div>
<div class="r"><img src="${heat}" alt=""><div class="meta"><span>MVTec AD · screw · real test image</span><span>Defective</span></div>
<div class="key">low <i></i> high</div></div>
</body></html>`;
const file = join(tmpdir(), 'visurex-og.html');
writeFileSync(file, html);
const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
await page.goto('file://' + file);
await page.evaluate(() => document.fonts.ready);
await page.waitForFunction(() => [...document.images].every((i) => i.complete && i.naturalWidth > 0));
await page.screenshot({ path: join(STATIC, 'og.png') });
await browser.close();
console.log('wrote og.png and icons/');
