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

/** knn_min.onnx gives min_n(|b|^2 - 2 q.b); turn it into the patch distance. */
export function distances(mins, q, dim, cosine) {
  const out = new Float32Array(mins.length);
  for (let i = 0; i < mins.length; i++) {
    if (cosine) out[i] = 1 + mins[i] / 2;
    else {
      let s = 0;
      for (let d = 0; d < dim; d++) s += q[i * dim + d] ** 2;
      out[i] = Math.sqrt(Math.max(0, s + mins[i]));
    }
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
