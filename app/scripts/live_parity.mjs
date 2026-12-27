// T-B16: browser parity of the live run. Runs the real exported model in headless Chromium (WASM, and
// WebGPU when the browser has an adapter) on the recorded images and compares each live score with
// the recorded score in parity.json (bar |live - recorded| <= 0.001).
// Usage: node scripts/live_parity.mjs <base url> <out.json> [extra image urls as name=url ...]
// The server must serve the app (python -m visurex_app serve --mode demo --port N).
import { writeFileSync, readFileSync } from 'node:fs';
import { chromium } from '@playwright/test';

const [base = 'http://127.0.0.1:8790', out = '../build/reports/T-B16-parity.json', ...extra] = process.argv.slice(2);
const MODEL = '/static/demo/mvtec_screw/model/';
const parity = JSON.parse(readFileSync(new URL('../visurex_app/static/demo/mvtec_screw/model/parity.json', import.meta.url)));
const inputs = parity.rows.map((r) => {
  const sample = JSON.parse(readFileSync(new URL(`../visurex_app/static/demo/mvtec_screw/${r.sample}.json`, import.meta.url)));
  return { sample: r.sample, recorded: r.recorded_score, url: `/static/demo/mvtec_screw/${sample.original}` };
});
for (const e of extra) { const [name, url] = e.split('='); inputs.push({ sample: name, recorded: null, url }); }

const browser = await chromium.launch({
  executablePath: process.env.VISUREX_CHROMIUM || undefined,
  args: ['--enable-unsafe-webgpu', '--enable-features=Vulkan'],
});
const page = await browser.newPage();
page.on('console', (m) => console.error('[page]', m.type(), m.text().slice(0, 300)));
await page.goto(base + '/try?step=5', { waitUntil: 'load' });
const report = { created_utc: new Date().toISOString(), base, model: MODEL, bar: 0.001, browser: browser.version(), runs: [] };
for (const ep of (process.env.LIVE_EPS || 'wasm,webgpu').split(',')) {
  const result = await page.evaluate(async ({ ep, MODEL, inputs }) => {
    const live = await import('/static/reviewer/live.mjs');
    if (ep === 'webgpu') {
      // A software adapter (SwiftShader in headless Chromium) is not the visitor's WebGPU; skip it.
      const a = navigator.gpu && await navigator.gpu.requestAdapter();
      const info = a ? (a.info || {}) : {};
      const text = [info.vendor, info.architecture, info.description, info.device].join(' ');
      if (!a) return { ep, error: 'no WebGPU adapter in this browser' };
      if (info.isFallbackAdapter || /swiftshader|llvmpipe|software/i.test(text)) return { ep, error: 'software WebGPU adapter only (' + text.trim() + ')' };
    }
    let model;
    const t0 = performance.now();
    try { model = await live.loadModel(MODEL, { ep, say: (t) => { if (!t.startsWith('Downloading')) console.log('say', t, Math.round(performance.now() - t0)); } }); } catch (e) { return { ep, error: String(e && e.message || e) }; }
    const loadMs = performance.now() - t0;
    const rows = [];
    for (const item of inputs) {
      const t = performance.now();
      const bitmap = await live.imageFrom(item.url);
      const r = await live.scoreBitmap(model, bitmap);
      console.log('scored', item.sample, r.score, Math.round(performance.now() - t));
      rows.push({ ...item, live: r.score, ms: performance.now() - t, width: bitmap.width, height: bitmap.height });
      bitmap.close();
    }
    return { ep: model.ep, load_ms: loadMs, rows };
  }, { ep, MODEL, inputs });
  for (const r of result.rows || []) if (r.recorded != null) { r.abs_diff = Math.abs(r.live - r.recorded); r.passed = r.abs_diff <= 0.001; }
  const rec = (result.rows || []).filter((r) => r.recorded != null);
  result.all_pass = rec.length === 6 && rec.every((r) => r.passed);
  result.max_abs_diff = rec.length ? Math.max(...rec.map((r) => r.abs_diff)) : null;
  report.runs.push(result);
  console.log(ep, result.error || `max |diff| ${result.max_abs_diff}`, result.all_pass ? 'PASS' : 'FAIL');
}
await browser.close();
writeFileSync(out, JSON.stringify(report, null, 2) + '\n');
// The gate the generator reads (build_results_json.py live): every row of every runtime that ran, so the
// button shows only if WebGPU and WASM both match where both exist (the page tries WebGPU first).
const ran = report.runs.filter((r) => r.rows);
const gate = {
  created_utc: report.created_utc, browser: report.browser, bar: report.bar, command: 'node app/scripts/live_parity.mjs',
  ep: ran.map((r) => r.ep).join('+'),
  rows: ran.flatMap((r) => r.rows.filter((x) => x.recorded != null).map((x) => ({ ep: r.ep, sample: x.sample, input: x.url.split('/').pop(), recorded: x.recorded, live: x.live, abs_diff: x.abs_diff }))),
  not_run: report.runs.filter((r) => r.error).map((r) => ({ ep: r.ep, reason: r.error })),
};
writeFileSync(new URL('../visurex_app/static/demo/mvtec_screw/model/browser_parity.json', import.meta.url), JSON.stringify(gate, null, 2) + '\n');
