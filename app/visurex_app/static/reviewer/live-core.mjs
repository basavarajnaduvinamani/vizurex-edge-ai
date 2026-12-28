// Pure helpers of the browser live run (no DOM), shared with the node tests.
// They follow bank.json, written with the model pack (T-INDUSTRY-1):
//   preprocess {resize, crop, mean, std}, metric "cosine" | "l2", aggregation, patch_grid, threshold.

const IMAGENET = { mean: [0.485, 0.456, 0.406], std: [0.229, 0.224, 0.225] };
const pair = (v) => (Array.isArray(v) ? [Number(v[0]), Number(v[1])] : v == null ? null : [Number(v), Number(v)]);

/** Input size and source rectangle, torchvision style: Resize(short side) then CenterCrop; no crop = exact resize. */
export function preprocessSpec(meta) {
  const p = meta.preprocess || meta.preprocessing || {};
  const resize = p.resize ?? p.size ?? p.image_size ?? meta.img_size ?? meta.input_size ?? 448;
  const crop = pair(p.crop ?? p.center_crop ?? null);
  const scaleMode = Array.isArray(resize) ? 'exact' : 'short';
  const [rh, rw] = pair(resize);
  const [height, width] = crop || [rh, rw];
  const mean = p.mean || meta.mean || IMAGENET.mean;
  const std = p.std || meta.std || IMAGENET.std;
  return {
    width, height, mean, std, scale255: Math.max(...mean) <= 1,
    source(w, h) {
      if (!crop) return { sx: 0, sy: 0, sw: w, sh: h };
      // Resize so the short side is rh (or exactly rh x rw), then take the centre crop.
      const sxScale = scaleMode === 'exact' ? rw / w : rh / Math.min(w, h);
      const syScale = scaleMode === 'exact' ? rh / h : rh / Math.min(w, h);
      const sw = width / sxScale, sh = height / syScale;
      return { sx: (w - sw) / 2, sy: (h - sh) / 2, sw, sh };
    },
  };
}

/** RGBA bytes -> normalised CHW float32. */
export function toTensor(rgba, spec) {
  const n = spec.width * spec.height;
  const out = new Float32Array(3 * n);
  const div = spec.scale255 ? 255 : 1;
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < 3; c++) out[c * n + i] = (rgba[4 * i + c] / div - spec.mean[c]) / spec.std[c];
  }
  return out;
}

export function normalizeRows(x, dim) {
  const out = new Float32Array(x.length);
  for (let r = 0; r < x.length / dim; r++) {
    let s = 0;
    for (let d = 0; d < dim; d++) s += x[r * dim + d] ** 2;
    const k = s > 0 ? 1 / Math.sqrt(s) : 0;
    for (let d = 0; d < dim; d++) out[r * dim + d] = x[r * dim + d] * k;
  }
  return out;
}

/** knn_min.onnx gives min_n(|b|^2 - 2 q.b) (bn = |b|^2 per bank row); add |q|^2 for the squared distance.
 *  Cosine (unit rows): patch = max(d^2, 0) / 2 = 1 - cos, as export_live.py scores it. L2: sqrt(max(d^2, 0)). */
export function distances(mins, q, dim, cosine) {
  const out = new Float32Array(mins.length);
  for (let i = 0; i < mins.length; i++) {
    let s = 0;
    for (let d = 0; d < dim; d++) s += q[i * dim + d] ** 2;
    const d2 = Math.max(0, Math.fround(Math.fround(s) + mins[i]));
    out[i] = cosine ? d2 / 2 : Math.sqrt(d2);
  }
  return out;
}

/** bank.json aggregation -> rule. Strings like "max" or "mean_top_1pct"; objects {rule, k | frac, rounding}. */
export function aggregation(spec) {
  const a = typeof spec === 'string' ? { rule: spec } : (spec || { rule: 'mean_top_frac', frac: 0.01 });
  const rule = String(a.rule || a.method || a.type || '').toLowerCase();
  if (a.k ?? a.top_k) return { rule: 'topk', k: Number(a.k ?? a.top_k) };
  if (rule === 'max' || (rule.includes('max') && !rule.includes('top'))) return { rule: 'max' };
  const pctMatch = rule.match(/(\d+(?:\.\d+)?)\s*(?:pct|percent|%)/);
  const frac = a.frac ?? a.fraction ?? a.q ?? (a.percent != null ? a.percent / 100 : pctMatch ? Number(pctMatch[1]) / 100 : 0.01);
  return { rule: 'topfrac', frac: Number(frac), round: a.rounding === 'ceil' ? 'ceil' : 'floor' };
}

export function aggregate(patch, rule) {
  const sorted = Array.from(patch).sort((a, b) => b - a);
  if (rule.rule === 'max') return sorted[0];
  const k = rule.rule === 'topk' ? rule.k
    : Math.max(1, (rule.round === 'ceil' ? Math.ceil : Math.floor)(sorted.length * rule.frac + 1e-9));
  let s = 0;
  for (let i = 0; i < Math.min(k, sorted.length); i++) s += sorted[i];
  return s / Math.min(k, sorted.length);
}

// ---- T-B16: exact preprocessing, as the recorded run (torchvision on a PIL image) ----
// export_live.py: Resize(512) -> CenterCrop(448) -> ToTensor -> Normalize, on PIL.Image.convert('RGB').
// Canvas drawImage scaling differs from Pillow's antialiased bilinear resample, so the browser decodes
// the image at full size and resamples here with Pillow's own algorithm (Resample.c, 8 bpc fixed point:
// horizontal pass, uint8 rounding, then vertical pass).

/** torchvision Resize(int) output size: the short side becomes `size`, the long side int(size * long / short). */
export function resizedSize(w, h, size) {
  if (Array.isArray(size)) return [Number(size[1]), Number(size[0])];
  const s = Number(size);
  if (w <= h) return [s, Math.trunc((s * h) / w)];
  return [Math.trunc((s * w) / h), s];
}

/** Python's round() (half to even), as torchvision's CenterCrop uses it. */
export function roundHalfEven(x) {
  const r = Math.round(x);
  return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
}

/** torchvision CenterCrop box (left, top) on a w x h image. */
export function centerCropBox(w, h, cw, ch) {
  return { left: roundHalfEven((w - cw) / 2), top: roundHalfEven((h - ch) / 2) };
}

const PRECISION_BITS = 22;

function pilCoeffs(inSize, outSize) {
  // Pillow precompute_coeffs + normalize_coeffs_8bpc, bilinear (triangle) filter, support 1.
  const scale = inSize / outSize;
  const filterscale = Math.max(1, scale);
  const support = 1 * filterscale;
  const ksize = Math.ceil(support) * 2 + 1;
  const bounds = new Int32Array(outSize * 2);
  const kk = new Int32Array(outSize * ksize);
  const tmp = new Float64Array(ksize);
  for (let xx = 0; xx < outSize; xx++) {
    const center = (xx + 0.5) * scale;
    const ss = 1 / filterscale;
    let xmin = Math.trunc(center - support + 0.5);
    if (xmin < 0) xmin = 0;
    let xmax = Math.trunc(center + support + 0.5);
    if (xmax > inSize) xmax = inSize;
    xmax -= xmin;
    let ww = 0;
    for (let x = 0; x < xmax; x++) {
      let t = Math.abs((x + xmin - center + 0.5) * ss);
      const w = t < 1 ? 1 - t : 0;
      tmp[x] = w;
      ww += w;
    }
    for (let x = 0; x < ksize; x++) {
      const k = x < xmax && ww !== 0 ? tmp[x] / ww : 0;
      kk[xx * ksize + x] = k < 0 ? Math.trunc(-0.5 + k * (1 << PRECISION_BITS)) : Math.trunc(0.5 + k * (1 << PRECISION_BITS));
    }
    bounds[xx * 2] = xmin;
    bounds[xx * 2 + 1] = xmax;
  }
  return { ksize, bounds, kk };
}

const clip8 = (ss) => {
  const v = Math.floor(ss / (1 << PRECISION_BITS));
  return v < 0 ? 0 : v > 255 ? 255 : v;
};

/** Pillow Image.resize((dw, dh), BILINEAR) on 4-channel 8-bit pixels (RGBA / RGBX). */
export function pilResize(src, sw, sh, dw, dh) {
  let data = src, w = sw;
  const half = 1 << (PRECISION_BITS - 1);
  if (dw !== sw) {
    const { ksize, bounds, kk } = pilCoeffs(sw, dw);
    const out = new Uint8ClampedArray(dw * sh * 4);
    for (let y = 0; y < sh; y++) {
      for (let xx = 0; xx < dw; xx++) {
        const xmin = bounds[xx * 2], xmax = bounds[xx * 2 + 1], k = xx * ksize;
        for (let c = 0; c < 4; c++) {
          let ss = half;
          for (let x = 0; x < xmax; x++) ss += data[(y * w + x + xmin) * 4 + c] * kk[k + x];
          out[(y * dw + xx) * 4 + c] = clip8(ss);
        }
      }
    }
    data = out; w = dw;
  }
  if (dh !== sh) {
    const { ksize, bounds, kk } = pilCoeffs(sh, dh);
    const out = new Uint8ClampedArray(w * dh * 4);
    for (let yy = 0; yy < dh; yy++) {
      const ymin = bounds[yy * 2], ymax = bounds[yy * 2 + 1], k = yy * ksize;
      for (let x = 0; x < w; x++) {
        for (let c = 0; c < 4; c++) {
          let ss = half;
          for (let y = 0; y < ymax; y++) ss += data[((y + ymin) * w + x) * 4 + c] * kk[k + y];
          out[(yy * w + x) * 4 + c] = clip8(ss);
        }
      }
    }
    data = out;
  }
  return data === src ? Uint8ClampedArray.from(src) : data;
}

/** Full-size RGBA pixels -> the encoder input, exactly as the recorded run made it.
 *  Returns {input (CHW float32), width, height, box: {sx, sy, sw, sh} of the scored region in source pixels}. */
export function prepare(rgba, w, h, meta) {
  const p = meta.preprocess || meta.preprocessing || {};
  const resize = p.resize ?? p.size ?? p.image_size ?? meta.img_size ?? 448;
  const crop = pair(p.crop ?? p.center_crop ?? null);
  const [rw, rh] = resizedSize(w, h, resize);
  const resized = pilResize(rgba, w, h, rw, rh);
  const [ch, cw] = crop || [rh, rw];
  const { left, top } = crop ? centerCropBox(rw, rh, cw, ch) : { left: 0, top: 0 };
  const mean = (p.mean || IMAGENET.mean).map(Math.fround);
  const std = (p.std || IMAGENET.std).map(Math.fround);
  const n = cw * ch;
  const input = new Float32Array(3 * n);
  for (let y = 0; y < ch; y++) {
    for (let x = 0; x < cw; x++) {
      const i = y * cw + x, o = ((y + top) * rw + x + left) * 4;
      for (let c = 0; c < 3; c++) {
        // ToTensor: float32 x / 255; Normalize: (x - mean) / std in float32.
        const v = Math.fround(Math.fround(resized[o + c] / 255) - mean[c]);
        input[c * n + i] = Math.fround(v / std[c]);
      }
    }
  }
  const sx = w / rw, sy = h / rh;
  return { input, width: cw, height: ch, box: { sx: left * sx, sy: top * sy, sw: cw * sx, sh: ch * sy } };
}

// ---- T-B14: the live result card and the live heatmap ----

/** Parity bar of the exported model (T-INDUSTRY-1): a live score on a recorded image must match within this. */
export const PARITY_LIMIT = 0.001;

/** Inferno, the palette of the recorded overlays (matplotlib "inferno", 10 even stops from 0 to 1). */
export const INFERNO = [
  [0, 0, 4], [27, 12, 65], [74, 12, 107], [120, 28, 109], [165, 44, 96],
  [207, 68, 70], [237, 105, 37], [251, 155, 6], [247, 209, 61], [252, 255, 164],
];

export function inferno(t) {
  const x = Math.min(1, Math.max(0, Number(t) || 0)) * (INFERNO.length - 1);
  const i = Math.min(INFERNO.length - 2, Math.floor(x));
  const f = x - i;
  return INFERNO[i].map((c, k) => Math.round(c + (INFERNO[i + 1][k] - c) * f));
}

/** Bilinear upsample of the patch grid [rows, cols] to w x h, pixel centres aligned as PIL's BILINEAR resize. */
export function bilinear(patch, grid, w, h) {
  const [gy, gx] = grid;
  const out = new Float32Array(w * h);
  const at = (r, c) => patch[Math.min(gy - 1, Math.max(0, r)) * gx + Math.min(gx - 1, Math.max(0, c))];
  for (let y = 0; y < h; y++) {
    const fy = Math.min(gy - 1, Math.max(0, ((y + 0.5) * gy) / h - 0.5));
    const y0 = Math.floor(fy), ty = fy - y0;
    for (let x = 0; x < w; x++) {
      const fx = Math.min(gx - 1, Math.max(0, ((x + 0.5) * gx) / w - 0.5));
      const x0 = Math.floor(fx), tx = fx - x0;
      const top = at(y0, x0) * (1 - tx) + at(y0, x0 + 1) * tx;
      const bottom = at(y0 + 1, x0) * (1 - tx) + at(y0 + 1, x0 + 1) * tx;
      out[y * w + x] = top * (1 - ty) + bottom * ty;
    }
  }
  return out;
}

/** RGBA overlay in the recorded overlays' terms: the bilinearly upsampled map, coloured with inferno (scaled by
 *  max(threshold, highest patch)), only where it is above the threshold. Alpha rises smoothly from 0 at the
 *  threshold to `alpha` (45%, the recorded blend) over the first quarter of the way to the highest patch, so the
 *  map has soft edges instead of a hard-cut block; nothing at or under the threshold is coloured. */
export function heatOverlay(patch, grid, w, h, threshold, alpha = 0.45) {
  const map = bilinear(patch, grid, w, h);
  let top = threshold;
  for (const v of patch) if (v > top) top = v;
  const scale = top > 1e-12 ? top : 1e-12;
  const feather = Math.max((top - threshold) * 0.25, 1e-12);
  const rgba = new Uint8ClampedArray(w * h * 4);
  for (let i = 0; i < map.length; i++) {
    if (!(map[i] > threshold)) continue;
    const [r, g, b] = inferno(map[i] / scale);
    const x = Math.min(1, (map[i] - threshold) / feather);
    rgba[4 * i] = r; rgba[4 * i + 1] = g; rgba[4 * i + 2] = b;
    rgba[4 * i + 3] = Math.round(alpha * 255 * x * x * (3 - 2 * x));
  }
  return rgba;
}

/** What the live card says after a run.
 *  kind: "sample" (one of the recorded images, with its recorded score) or "upload" (no recorded comparison).
 *  fallback: true when a recorded image scored more than PARITY_LIMIT away from its recorded score; the page
 *  then keeps the recorded replay and shows the warning instead of the live verdict. */
export function liveReport({ kind, score, threshold, recorded, ep, ms, name }) {
  const lines = [];
  const known = kind === 'sample' && recorded !== undefined && recorded !== null && recorded !== '' && Number.isFinite(Number(recorded));
  const diff = known ? Math.abs(score - Number(recorded)) : null;
  const fallback = known && diff > PARITY_LIMIT + 1e-9; // 1e-9: float noise at exactly the bar
  const runtime = ep === 'webgpu' ? 'WebGPU' : 'WASM';
  if (fallback) {
    lines.push(['warn', `Live score ${score.toFixed(4)} differs from the recorded score ${Number(recorded).toFixed(4)} by ${diff.toFixed(4)}, more than the ${PARITY_LIMIT} parity bar. Showing the recorded replay instead; this browser run is not used.`]);
  } else {
    const flagged = score > threshold;
    lines.push(['verdict-live ' + (flagged ? 'look' : 'calm'), (flagged ? 'Look here' : 'Looks normal') +
      ` · live score ${score.toFixed(4)} vs threshold ${threshold.toFixed(4)}`]);
    if (known) lines.push(['', `Matches the recorded score ${Number(recorded).toFixed(4)} for this image (difference ${diff.toFixed(4)}, bar ${PARITY_LIMIT}).`]);
    else lines.push(['ood', `Out of distribution: this model only knows MVTec screws. ${name ? name + ': ' : ''}treat the result as a demonstration, not an inspection. No recorded score exists for this image.`]);
  }
  lines.push(['note', `${runtime} · ${ms.toFixed(0)} ms in this browser, including image decode.`]);
  return { fallback, diff, lines };
}

/** Upload rules for the drop zone: an image, at most UPLOAD_MAX_MB. Returns an error sentence or "". */
export const UPLOAD_MAX_MB = 10;
export function uploadProblem(file) {
  if (!file) return 'No file was chosen.';
  if (!/^image\/(jpeg|png|webp|bmp|gif)$/.test(file.type || '')) return 'Choose a JPG, PNG or WebP image.';
  if (file.size > UPLOAD_MAX_MB * 1e6) return `This image is ${(file.size / 1e6).toFixed(1)} MB; the limit is ${UPLOAD_MAX_MB} MB.`;
  return '';
}
