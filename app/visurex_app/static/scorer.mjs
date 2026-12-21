// ONNX input and inference follow deploy/onboarding/app.mjs; pack images are already 224 pixels.
import { qualityFromGray } from './score_quality.mjs';

const base = '/static/demo-pack/';
const banks = new Map();
const mean = [0.485, 0.456, 0.406];
const std = [0.229, 0.224, 0.225];
let models;

function ortRuntime(manifest) {
  if (!models) {
    models = (async () => {
      if (!window.ort) {
        await new Promise((resolve, reject) => {
          const script = document.createElement('script');
          script.src = '/static/ort/ort.min.js';
          script.onload = resolve;
          script.onerror = () => reject(Error('The checker could not load.'));
          document.head.append(script);
        });
      }
      const ort = window.ort;
      ort.env.wasm.wasmPaths = new URL('/static/ort/', location.origin).href;
      ort.env.wasm.numThreads = 1;
      const config = { executionProviders: ['wasm'], graphOptimizationLevel: 'all' };
      const encoder = await ort.InferenceSession.create(base + manifest.encoder, config);
      const scorer = await ort.InferenceSession.create(base + manifest.scorer, config);
      return { ort, encoder, scorer };
    })().catch((error) => {
      models = undefined;
      throw error;
    });
  }
  return models;
}

async function buffer(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error('A generated sample asset is unavailable.');
  return response.arrayBuffer();
}

async function encodeSample(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error('The generated image could not load.');
  const bitmap = await createImageBitmap(await response.blob(), { colorSpaceConversion: 'none' });
  if (bitmap.width !== 224 || bitmap.height !== 224) {
    bitmap.close();
    throw Error('The sample image must be 224 pixels square.');
  }
  const canvas = new OffscreenCanvas(224, 224);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(bitmap, 0, 0);
  bitmap.close();
  const rgba = ctx.getImageData(0, 0, 224, 224).data;
  const gray = new Uint8Array(224 * 224);
  const input = new Float32Array(3 * gray.length);
  for (let i = 0; i < gray.length; i++) {
    gray[i] = Math.round(0.299 * rgba[4 * i] + 0.587 * rgba[4 * i + 1] + 0.114 * rgba[4 * i + 2]);
    for (let c = 0; c < 3; c++) input[c * gray.length + i] = (rgba[4 * i + c] / 255 - mean[c]) / std[c];
  }
  const quality = qualityFromGray(gray, 224, 224);
  return { input, quality: { ok: quality.passed, reason: quality.reasons[0] || '' } };
}

export async function scoreSample(manifest, view, sample) {
  const started = performance.now();
  const [runtime, input] = await Promise.all([ortRuntime(manifest), encodeSample(base + sample.file)]);
  const { ort, encoder, scorer } = runtime;
  if (!banks.has(view.bank)) {
    banks.set(view.bank, buffer(base + view.bank).then((bytes) => new Float32Array(bytes)).catch((error) => {
      banks.delete(view.bank);
      throw error;
    }));
  }
  const bank = await banks.get(view.bank);
  const features = await encoder.run({ image: new ort.Tensor('float32', input.input, [1, 3, 224, 224]) });
  const result = await scorer.run({
    patches: new ort.Tensor('float32', features.patches.data, [256, 384]),
    bank: new ort.Tensor('float32', bank, [bank.length / 384, 384]),
  });
  return {
    score: result.score.data[0], patch_map: Array.from(result.distances.data), quality: input.quality,
    latency_ms: performance.now() - started,
  };
}

const surface = document.querySelector('[data-sample-scoring]');
if (surface) {
  const manifest = JSON.parse(surface.dataset.manifest);
  const stub = surface.dataset.mode === 'stub';
  const select = surface.querySelector('[data-demo-sample]');
  const progress = surface.querySelector('[data-demo-progress]');
  const button = surface.querySelector('[data-demo-run]');
  const tag = surface.querySelector('[data-demo-tag]');
  const selection = () => {
    const [name, key] = select.value.split('/');
    const view = manifest.views[name];
    return { name, key, view, sample: view.samples[key] };
  };
  const updatePreview = () => {
    surface.querySelector('[data-demo-preview]').src = (stub ? '/static/' : base) + selection().sample.file;
    tag.hidden = true;
  };
  select.addEventListener('change', updatePreview);
  updatePreview();
  button.addEventListener('click', async () => {
    const { name, key, view, sample } = selection();
    button.disabled = true;
    select.disabled = true;
    tag.hidden = true;
    progress.textContent = stub ? 'Checking the test fixture.' : 'Loading the checker, 88 MB, once per browser.';
    try {
      const result = stub ? {
        score: sample.score, patch_map: Array(256).fill(sample.score),
        quality: { ok: true, reason: '' }, latency_ms: 0,
      } : await scoreSample(manifest, view, sample);
      const response = await fetch('/sample-score', {
        method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ ...result, model_sha256: manifest.model_sha256,
          recipe_version: view.version, view: name, sample: key, stub }),
      });
      if (!response.ok) throw Error('The checker result could not be recorded.');
      const advice = await response.json();
      const labels = { looks_normal: 'Looks normal', look_here: 'Look here', retake: 'Retake', manual: 'Check by hand' };
      tag.dataset.advice = { looks_normal: 'normal', look_here: 'look', retake: 'retake', manual: 'manual' }[advice.kind];
      surface.querySelector('[data-demo-kind]').textContent = labels[advice.kind];
      surface.querySelector('[data-demo-reason]').textContent = advice.reason;
      tag.hidden = false;
      progress.textContent = stub ? 'Fixed test scores' : '';
    } catch (error) {
      progress.textContent = error.message;
    } finally {
      button.disabled = false;
      select.disabled = false;
    }
  });
}
