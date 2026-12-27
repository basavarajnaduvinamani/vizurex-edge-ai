// Try it, step 5: run the exploratory screw model in this browser (T-B11 E).
// Shown only when the server found the model pack and its parity check passed. Nothing large
// loads until the visitor confirms the download. onnxruntime-web is self-hosted under
// /static/ort/ (CSP: no CDN). WebGPU first, WASM if WebGPU is missing or fails.
import { aggregate, aggregation, distances, heatOverlay, liveReport, normalizeRows, preprocessSpec, toTensor, uploadProblem } from './live-core.mjs';

const ORT = '/static/ort/ort.webgpu.min.mjs';
const KNN = '/static/reviewer/knn_min.onnx';
const CHUNK = 8192;
const LIVE_CHIP = 'Live run in your browser';
let model; // { ort, ep, encoder, knn, meta, bank, bn, n, dim } once loaded

const $ = (root, sel) => root.querySelector(sel);

async function sha256(bytes) {
  if (!crypto.subtle) return null; // not a secure context: skip, sizes are still checked
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** Fetch one file, or its .partN chunks, checking sha256 where bank.json lists one. */
async function fetchEntry(base, entry, fallback, progress) {
  const spec = typeof entry === 'string' ? { file: entry } : (entry || { file: fallback });
  const file = spec.file || spec.name || spec.path || fallback;
  let parts = (spec.parts || spec.chunks || []).map((p) => (typeof p === 'string' ? { file: p } : p));
  const grab = async (name) => {
    const response = await fetch(base + name);
    if (!response.ok) return null;
    const reader = response.body.getReader();
    const chunks = [];
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      chunks.push(value);
      progress(value.length);
    }
    const out = new Uint8Array(chunks.reduce((n, c) => n + c.length, 0));
    let at = 0;
    for (const c of chunks) { out.set(c, at); at += c.length; }
    return out;
  };
  const check = async (bytes, want, name) => {
    if (!want) return;
    const got = await sha256(bytes);
    if (got && got !== String(want).toLowerCase()) throw Error(name + ' failed its sha256 check');
  };
  let whole = null;
  if (!parts.length) {
    whole = await grab(file);
    if (!whole) {
      // Not listed as chunks but split on disk: file.part0, file.part1, ...
      for (let i = 0; ; i++) {
        const head = await fetch(base + `${file}.part${i}`, { method: 'HEAD' });
        if (!head.ok) break;
        parts.push({ file: `${file}.part${i}` });
      }
      if (!parts.length) throw Error(file + ' is missing');
    }
  }
  if (!whole) {
    const pieces = [];
    for (const p of parts) {
      const bytes = await grab(p.file || p.name || p.path);
      if (!bytes) throw Error((p.file || p.name) + ' is missing');
      await check(bytes, p.sha256, p.file || p.name);
      pieces.push(bytes);
    }
    whole = new Uint8Array(pieces.reduce((n, c) => n + c.length, 0));
    let at = 0;
    for (const c of pieces) { whole.set(c, at); at += c.length; }
  }
  await check(whole, spec.sha256, file);
  return whole;
}

async function webgpuReady() {
  try { return Boolean(navigator.gpu && (await navigator.gpu.requestAdapter())); } catch { return false; }
}

async function load(panel, say, bar) {
  const base = panel.dataset.model;
  const metaResponse = await fetch(base + 'bank.json');
  if (!metaResponse.ok) throw Error('bank.json is missing');
  const meta = await metaResponse.json();
  const total = Number(panel.dataset.bytes) || 0;
  let got = 0;
  const progress = (n) => {
    got += n;
    if (total) bar.value = Math.min(1, got / total);
    say(`Downloading… ${(got / 1e6).toFixed(0)} of ${(total / 1e6).toFixed(0)} MB`);
  };
  bar.hidden = false;
  if (!total) bar.removeAttribute('value');
  say('Loading the runtime…');
  const ort = await import(ORT);
  ort.env.wasm.wasmPaths = new URL('/static/ort/', location.origin).href;
  ort.env.wasm.numThreads = 1;
  const encoderBytes = await fetchEntry(base, meta.encoder || (meta.files || {}).encoder, 'encoder.onnx', progress);
  const bankBytes = await fetchEntry(base, meta.bank || (meta.files || {}).bank, 'bank.bin', progress);
  const knnResponse = await fetch(KNN);
  if (!knnResponse.ok) throw Error('the search graph is missing');
  const knnBytes = new Uint8Array(await knnResponse.arrayBuffer());
  say('Starting the model…');
  const shape = meta.shape || meta.bank_shape || (meta.bank && meta.bank.shape);
  const dim = Number(shape ? shape[shape.length - 1] : meta.dim);
  let bank = new Float32Array(bankBytes.buffer, bankBytes.byteOffset, bankBytes.byteLength / 4);
  if (!dim || bank.length % dim) throw Error('bank.bin does not match its shape');
  const n = bank.length / dim;
  const cosine = String(meta.metric || 'cosine').toLowerCase().startsWith('cos');
  bank = cosine ? normalizeRows(bank, dim) : bank.slice();
  const bn = new Float32Array(n);
  if (!cosine) for (let i = 0; i < n; i++) { let s = 0; for (let d = 0; d < dim; d++) s += bank[i * dim + d] ** 2; bn[i] = s; }
  const tryEp = async (ep) => ({
    ep,
    encoder: await ort.InferenceSession.create(encoderBytes, { executionProviders: [ep], graphOptimizationLevel: 'all' }),
    knn: await ort.InferenceSession.create(knnBytes, { executionProviders: [ep] }),
  });
  let sessions;
  if (await webgpuReady()) {
    try { sessions = await tryEp('webgpu'); } catch { sessions = undefined; }
  }
  if (!sessions) sessions = await tryEp('wasm');
  bar.hidden = true;
  return { ort, ...sessions, meta, bank, bn, n, dim, cosine };
}

async function imageFrom(src) {
  // A chosen file is decoded directly (CSP connect-src does not allow fetching blob: URLs).
  if (src instanceof Blob) return createImageBitmap(src);
  const response = await fetch(src);
  if (!response.ok) throw Error('the image did not load');
  return createImageBitmap(await response.blob());
}

/** Score one image. Returns {score, patch, grid}. */
async function score(bitmap) {
  const { ort, encoder, knn, meta, bank, bn, n, dim, cosine } = model;
  const spec = preprocessSpec(meta, encoder);
  const canvas = new OffscreenCanvas(spec.width, spec.height);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  const { sx, sy, sw, sh } = spec.source(bitmap.width, bitmap.height);
  ctx.drawImage(bitmap, sx, sy, sw, sh, 0, 0, spec.width, spec.height);
  const rgba = ctx.getImageData(0, 0, spec.width, spec.height).data;
  const input = toTensor(rgba, spec);
  const feeds = { [encoder.inputNames[0]]: new ort.Tensor('float32', input, [1, 3, spec.height, spec.width]) };
  const outName = encoder.outputNames.includes(meta.output) ? meta.output : encoder.outputNames[0];
  const out = (await encoder.run(feeds))[outName];
  const tokens = out.data.length / dim;
  const grid = meta.patch_grid || meta.grid || [Math.round(Math.sqrt(tokens)), Math.round(Math.sqrt(tokens))];
  const p = grid[0] * grid[1];
  // Leading CLS / register tokens are dropped: only the patch grid is scored.
  let q = new Float32Array(out.data.buffer, out.data.byteOffset + (tokens - p) * dim * 4, p * dim).slice();
  if (cosine) q = normalizeRows(q, dim);
  const mins = new Float32Array(p).fill(Infinity);
  for (let start = 0; start < n; start += CHUNK) {
    const m = Math.min(CHUNK, n - start);
    const result = await knn.run({
      q: new ort.Tensor('float32', q, [p, dim]),
      b: new ort.Tensor('float32', bank.subarray(start * dim, (start + m) * dim), [m, dim]),
      bn: new ort.Tensor('float32', model.bn.subarray(start, start + m), [m]),
    });
    const part = result.min.data;
    for (let i = 0; i < p; i++) if (part[i] < mins[i]) mins[i] = part[i];
  }
  const patch = distances(mins, q, dim, cosine);
  return { score: aggregate(patch, aggregation(meta.aggregation)), patch, grid };
}

/** The photo with the live patch map over the scored region: bilinear upsample, inferno colours, 45% alpha
 *  above the threshold (as the recorded overlays). Returns a blob URL for #vimg. */
async function heatmap(bitmap, patch, grid, threshold) {
  const size = Math.min(1024, Math.max(bitmap.width, bitmap.height));
  const scale = size / Math.max(bitmap.width, bitmap.height);
  const w = Math.round(bitmap.width * scale), h = Math.round(bitmap.height * scale);
  const canvas = new OffscreenCanvas(w, h);
  const ctx = canvas.getContext('2d');
  ctx.drawImage(bitmap, 0, 0, w, h);
  // The scored region (centre crop, or the whole image), in canvas pixels.
  const src = preprocessSpec(model.meta).source(bitmap.width, bitmap.height);
  const rx = src.sx * scale, ry = src.sy * scale, rw = src.sw * scale, rh = src.sh * scale;
  const ow = Math.max(1, Math.min(512, Math.round(rw))), oh = Math.max(1, Math.min(512, Math.round(rh)));
  const layer = new OffscreenCanvas(ow, oh);
  layer.getContext('2d').putImageData(new ImageData(heatOverlay(patch, grid, ow, oh, threshold), ow, oh), 0, 0);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(layer, rx, ry, rw, rh);
  return URL.createObjectURL(await canvas.convertToBlob({ type: 'image/png' }));
}

function setup(panel) {
  if (panel.dataset.bound) return;
  panel.dataset.bound = '1';
  panel.hidden = false;
  const run = $(panel, '[data-live-run]');
  const warn = $(panel, '[data-live-warn]');
  const bar = $(panel, '[data-live-bar]');
  const status = $(panel, '[data-live-status]');
  const out = $(panel, '[data-live-out]');
  const file = $(panel, '[data-live-file]');
  const flow = panel.closest('#flow');
  const img = flow.querySelector('#vimg');
  const chip = flow.querySelector('[data-honesty]');
  const foot = flow.querySelector('.ph.real .pfoot > span');
  const recordedSrc = img.getAttribute('src'), recordedAlt = img.alt, recordedFoot = foot ? foot.textContent : '';
  const REPLAY_CHIP = chip.textContent;
  const drop = $(panel, '[data-live-drop]');
  const say = (text) => { status.hidden = false; status.textContent = text; };
  let pending = null; // what to run once the model is loaded

  const show = (lines) => {
    out.replaceChildren(...lines.map(([cls, text]) => {
      const p = document.createElement('p');
      if (cls) p.className = cls;
      p.textContent = text;
      return p;
    }));
    out.hidden = false;
  };

  async function runOn(kind, src, name) {
    const threshold = Number(model.meta.threshold ?? panel.dataset.threshold);
    say('Running on ' + (model.ep === 'webgpu' ? 'WebGPU' : 'WASM') + '…');
    const started = performance.now();
    const bitmap = await imageFrom(src);
    const result = await score(bitmap);
    const ms = performance.now() - started;
    const report = liveReport({ kind, score: result.score, threshold, recorded: kind === 'sample' ? panel.dataset.recorded : null,
      ep: model.ep, ms, name });
    if (report.fallback) {
      // A recorded image that does not match its recorded score: keep the replay, say why.
      bitmap.close();
      img.src = recordedSrc;
      img.alt = recordedAlt;
      if (foot) foot.textContent = recordedFoot;
      chip.textContent = REPLAY_CHIP;
      chip.classList.remove('is-live');
      delete chip.dataset.live;
      panel.dataset.fallback = 'true';
    } else {
      img.src = await heatmap(bitmap, result.patch, result.grid, threshold);
      img.alt = (kind === 'upload' ? 'Your photo' : recordedAlt.replace(/, with heatmap$/, '')) + ', with live heatmap';
      if (foot) foot.textContent = 'Live heatmap: patches above the threshold';
      bitmap.close();
      chip.textContent = LIVE_CHIP;
      chip.classList.add('is-live');
      chip.dataset.live = kind;
      delete panel.dataset.fallback;
    }
    show(report.lines);
    status.hidden = true;
  }

  async function go(task) {
    pending = task;
    if (!model) {
      warn.hidden = false;
      $(warn, '[data-live-go]').focus();
      return;
    }
    await execute();
  }

  async function execute() {
    const task = pending;
    pending = null;
    run.disabled = true;
    file.disabled = true;
    try {
      if (!model) model = await load(panel, say, bar);
      await runOn(...task);
    } catch (error) {
      bar.hidden = true;
      say('The live run did not finish (' + (error && error.message ? error.message : 'error') + '). The recorded result above stays.');
    } finally {
      run.disabled = false;
      file.disabled = false;
    }
  }

  run.addEventListener('click', () => go(['sample', panel.dataset.src]));
  $(warn, '[data-live-go]').addEventListener('click', () => { warn.hidden = true; execute(); });
  $(warn, '[data-live-cancel]').addEventListener('click', () => { warn.hidden = true; pending = null; run.focus(); });
  const take = (chosen) => {
    const problem = uploadProblem(chosen);
    if (problem) { say(problem); return; }
    if (drop) drop.querySelector('[data-live-name]').textContent = chosen.name;
    go(['upload', chosen, chosen.name]);
  };
  file.addEventListener('change', () => { if (file.files && file.files[0]) take(file.files[0]); });
  if (drop) {
    // Drag and drop onto the zone; a click or Enter/Space on the focused input opens the file picker.
    const over = (on) => (event) => { event.preventDefault(); drop.classList.toggle('over', on); };
    drop.addEventListener('dragenter', over(true));
    drop.addEventListener('dragover', over(true));
    drop.addEventListener('dragleave', over(false));
    drop.addEventListener('drop', (event) => {
      over(false)(event);
      const chosen = event.dataTransfer && event.dataTransfer.files && event.dataTransfer.files[0];
      if (chosen && !file.disabled) take(chosen);
    });
  }
}

const scan = () => document.querySelectorAll('[data-live]').forEach(setup);
scan();
// Try it swaps #flow with htmx; bind the new panel after each swap.
document.addEventListener('htmx:afterSettle', scan);
