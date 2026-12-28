// Try it, step 5: run the exploratory screw model in this browser (T-B11 E).
// Shown only when the server found the model pack and its parity check passed. Nothing large
// loads until the visitor confirms the download. onnxruntime-web is self-hosted under
// /static/ort/ (CSP: no CDN). WebGPU first, WASM if WebGPU is missing or fails.
import { PARITY_LIMIT, aggregate, aggregation, distances, heatOverlay, liveReport, normalizeRows, prepare, uploadProblem } from './live-core.mjs';

const ORT = '/static/ort/ort.webgpu.min.mjs';
const KNN = '/static/reviewer/knn_min.onnx';
const CHUNK = 8192;
const LIVE_CHIP = 'Live run in your browser';
let model; // { ort, ep, encoder, knn, meta, bank, bn, n, dim } once loaded

const $ = (root, sel) => root.querySelector(sel);
// The model folder and download size sit in <head> (meta vx-live-model / vx-live-bytes), outside the
// blind-check markup, so no file path appears inside #flow.
const meta = (name) => (document.querySelector(`meta[name="${name}"]`) || {}).content || '';

async function sha256(bytes) {
  if (!crypto.subtle) return null; // not a secure context: skip, sizes are still checked
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** Fetch one file, or its .partN chunks, checking sha256 where bank.json lists one. */
export async function fetchEntry(base, entry, fallback, progress = () => {}) {
  const spec = typeof entry === 'string' ? { file: entry } : (entry || { file: fallback });
  const file = spec.file || spec.name || spec.path || fallback;
  let parts = (spec.parts || spec.chunks || []).map((p) => (typeof p === 'string' ? { file: p } : p));
  const grab = async (name) => {
    for (let attempt = 0; attempt < 2; attempt++) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 30000);
      let received = 0, reader;
      try {
        const response = await fetch(base + name, { signal: controller.signal });
        if (!response.ok) return null;
        reader = response.body.getReader();
        const chunks = [];
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          chunks.push(value);received += value.length;
          progress(value.length);
        }
        const out = new Uint8Array(received);
        let at = 0;
        for (const c of chunks) { out.set(c, at); at += c.length; }
        return out;
      } catch (error) {
        if (received) progress(-received); // A failed partial body is not retained.
        if (reader) await reader.cancel().catch(() => {});
        if (attempt === 1) throw error;
        await new Promise(resolve => setTimeout(resolve, 250));
      } finally {
        clearTimeout(timer);
      }
    }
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

/** Load the runtime, encoder, bank and search graph. base: the model folder (bank.json beside it).
 *  hooks: {say(text), bar (a <progress>, optional), total (bytes, optional), ep ('webgpu' | 'wasm', optional)}. */
export async function loadModel(base, hooks = {}) {
  const say = hooks.say || (() => {});
  const bar = hooks.bar || { hidden: true, value: 0, removeAttribute() {} };
  const metaResponse = await fetch(base + 'bank.json');
  if (!metaResponse.ok) throw Error('bank.json is missing');
  const meta = await metaResponse.json();
  const total = Number(hooks.total) || 0;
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
  // Same ORT binary, fetched as small, checksum-verified same-origin pieces.
  // wasmBinary is supported by the pinned onnxruntime-web 1.21.0 API.
  const wasmManifest = await fetch('/static/ort/wasm.json');
  if (wasmManifest.ok) {
    const wasm = await wasmManifest.json();
    ort.env.wasm.wasmBinary = await fetchEntry('/static/ort/', wasm, wasm.file, progress);
  } else if (wasmManifest.status !== 404) {
    throw Error('the self-hosted runtime manifest did not load');
  }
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
  // bank.json "normalized_bank": the rows are already unit length (as the recorded run scored them).
  bank = cosine && !meta.normalized_bank ? normalizeRows(bank, dim) : bank.slice();
  const bn = new Float32Array(n);
  // Squared row norms; for a unit-length cosine bank they are 1, as in the recorded |q|^2 + |b|^2 - 2 q.b.
  for (let i = 0; i < n; i++) { let s = 0; for (let d = 0; d < dim; d++) s += bank[i * dim + d] ** 2; bn[i] = s; }
  const tryEp = async (ep) => ({
    ep,
    encoder: await ort.InferenceSession.create(encoderBytes, { executionProviders: [ep], graphOptimizationLevel: 'all' }),
    knn: await ort.InferenceSession.create(knnBytes, { executionProviders: [ep] }),
  });
  let sessions;
  if (hooks.ep !== 'wasm' && await webgpuReady()) {
    try { sessions = await tryEp('webgpu'); } catch { sessions = undefined; }
  }
  if (!sessions) {
    if (hooks.ep === 'webgpu') throw Error('WebGPU is not available');
    sessions = await tryEp('wasm');
  }
  bar.hidden = true;
  return { ort, ...sessions, meta, bank, bn, n, dim, cosine };
}

export async function imageFrom(src) {
  // A chosen file is decoded directly (CSP connect-src does not allow fetching blob: URLs).
  // No colour conversion: the recorded run read the file's own pixel values (PIL).
  const opts = { colorSpaceConversion: 'none', premultiplyAlpha: 'none' };
  if (src instanceof Blob) return createImageBitmap(src, opts);
  const response = await fetch(src);
  if (!response.ok) throw Error('the image did not load');
  return createImageBitmap(await response.blob(), opts);
}

/** The bitmap's own pixels at full size (no canvas scaling). */
function pixels(bitmap) {
  const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(bitmap, 0, 0);
  return ctx.getImageData(0, 0, bitmap.width, bitmap.height).data;
}

/** Score one image with a loaded model. Returns {score, patch, grid, box}. */
export async function scoreBitmap(m, bitmap) {
  const { ort, encoder, knn, meta, bank, bn, n, dim, cosine } = m;
  const rgba = pixels(bitmap);
  // Pillow-exact Resize + CenterCrop + ToTensor + Normalize (live-core.mjs prepare).
  const { input, width, height, box } = prepare(rgba, bitmap.width, bitmap.height, meta);
  const feeds = { [encoder.inputNames[0]]: new ort.Tensor('float32', input, [1, 3, height, width]) };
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
    const c = Math.min(CHUNK, n - start);
    const result = await knn.run({
      q: new ort.Tensor('float32', q, [p, dim]),
      b: new ort.Tensor('float32', bank.subarray(start * dim, (start + c) * dim), [c, dim]),
      bn: new ort.Tensor('float32', bn.subarray(start, start + c), [c]),
    });
    const part = result.min.data;
    for (let i = 0; i < p; i++) if (part[i] < mins[i]) mins[i] = part[i];
  }
  const patch = distances(mins, q, dim, cosine);
  return { score: aggregate(patch, aggregation(meta.aggregation)), patch, grid, box };
}

/** The photo with the live patch map over the scored region: bilinear upsample, inferno colours, 45% alpha
 *  above the threshold (as the recorded overlays). Returns a blob URL for #vimg. */
async function heatmap(bitmap, patch, grid, threshold, box) {
  const size = Math.min(1024, Math.max(bitmap.width, bitmap.height));
  const scale = size / Math.max(bitmap.width, bitmap.height);
  const w = Math.round(bitmap.width * scale), h = Math.round(bitmap.height * scale);
  const canvas = new OffscreenCanvas(w, h);
  const ctx = canvas.getContext('2d');
  ctx.drawImage(bitmap, 0, 0, w, h);
  // The scored region (centre crop, or the whole image), in canvas pixels.
  const rx = box.sx * scale, ry = box.sy * scale, rw = box.sw * scale, rh = box.sh * scale;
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
  // T-B19: the honesty chip, the parity line and the EXP model stamp say one state together:
  // replay (the recorded run) or live (this browser's run, parity passed or no recorded score).
  const parity = $(panel, '[data-parity]');
  const stamp = flow.querySelector('[data-model-stamp]');
  const recordedParity = parity ? parity.innerHTML : '', recordedStamp = stamp ? stamp.innerHTML : '';
  const setState = (live, info = {}) => {
    flow.dataset.run = live ? 'live' : 'replay';
    chip.textContent = live ? LIVE_CHIP : REPLAY_CHIP;
    chip.classList.toggle('is-live', live);
    if (live) chip.dataset.liveKind = info.kind; else delete chip.dataset.liveKind;
    if (parity) {
      parity.dataset.state = live ? 'live' : 'replay';
      if (!live) parity.innerHTML = recordedParity;
      else parity.textContent = info.diff === null || info.diff === undefined
        ? 'No recorded score exists for this photo, so parity cannot be checked. The live result is a demonstration, not an inspection.'
        : `Parity passed for this run: the live score differs from the recorded score by ${info.diff.toFixed(4)} (bar ${info.limit}), so the live result is shown.`;
    }
    if (stamp) {
      stamp.dataset.state = live ? 'live' : 'replay';
      stamp.innerHTML = recordedStamp;
      if (live) {
        const b = stamp.querySelector('b');
        if (b) b.textContent = 'Exploratory model, run live in this browser, not a claim.';
        const src = stamp.querySelector('a.src');
        if (src) {
          const run = document.createElement('span');
          run.dataset.liveRuntime = info.runtime;
          run.textContent = 'live run on ' + info.runtime;
          src.replaceWith(run);
        }
      }
    }
  };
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
    const result = await scoreBitmap(model, bitmap);
    const ms = performance.now() - started;
    const report = liveReport({ kind, score: result.score, threshold, recorded: kind === 'sample' ? panel.dataset.recorded : null,
      ep: model.ep, ms, name });
    if (report.fallback) {
      // A recorded image that does not match its recorded score: keep the replay, say why.
      bitmap.close();
      img.src = recordedSrc;
      img.alt = recordedAlt;
      if (foot) foot.textContent = recordedFoot;
      setState(false);
      panel.dataset.fallback = 'true';
    } else {
      img.src = await heatmap(bitmap, result.patch, result.grid, threshold, result.box);
      img.alt = (kind === 'upload' ? 'Your photo' : recordedAlt.replace(/, with heatmap$/, '')) + ', with live heatmap';
      if (foot) foot.textContent = 'Live heatmap: patches above the threshold';
      bitmap.close();
      setState(true, { kind, diff: report.diff, limit: PARITY_LIMIT, runtime: model.ep === 'webgpu' ? 'WebGPU' : 'WASM' });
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
      if (!model) model = await loadModel(meta('vx-live-model'), { say, bar, total: meta('vx-live-bytes') });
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

const scan = () => document.querySelectorAll('div[data-live]').forEach(setup);
if (typeof document !== 'undefined') scan();
// Try it swaps #flow with htmx; bind the new panel after each swap.
if (typeof document !== 'undefined') document.addEventListener('htmx:afterSettle', scan);
