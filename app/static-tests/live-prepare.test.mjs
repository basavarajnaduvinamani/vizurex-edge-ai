// T-B16: the browser preprocessing is Pillow's own resample (bit-exact), then torchvision's centre crop.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { centerCropBox, pilResize, prepare, resizedSize, roundHalfEven } from '../visurex_app/static/reviewer/live-core.mjs';

const fx = JSON.parse(readFileSync(new URL('./fixtures/pil_resize.json', import.meta.url)));
const rgba = (rgb) => { const o = new Uint8ClampedArray((rgb.length / 3) * 4); for (let i = 0; i < rgb.length / 3; i++) { o.set(rgb.slice(3 * i, 3 * i + 3), 4 * i); o[4 * i + 3] = 255; } return o; };

test('pilResize matches Pillow Image.resize(BILINEAR) bit for bit, down and up', () => {
  const src = rgba(fx.rgb);
  for (const c of fx.cases) {
    const got = pilResize(src, fx.w, fx.h, c.w, c.h);
    const want = rgba(c.rgb);
    let bad = 0;
    for (let i = 0; i < want.length; i++) if (i % 4 !== 3 && got[i] !== want[i]) bad++;
    assert.equal(bad, 0, `${c.w}x${c.h}`);
  }
});

test('torchvision Resize(int) and CenterCrop rounding', () => {
  assert.deepEqual(resizedSize(1024, 1024, 512), [512, 512]);
  assert.deepEqual(resizedSize(1000, 733, 512), [698, 512]);
  assert.deepEqual(resizedSize(733, 1000, 512), [512, 698]);
  assert.equal(roundHalfEven(32.5), 32);
  assert.equal(roundHalfEven(33.5), 34);
  assert.deepEqual(centerCropBox(512, 512, 448, 448), { left: 32, top: 32 });
  assert.deepEqual(centerCropBox(513, 512, 448, 448), { left: 32, top: 32 });
});

test('prepare: crop box in source pixels and ImageNet normalisation in float32', () => {
  const w = 64, h = 64;
  const px = new Uint8ClampedArray(w * h * 4).fill(128);
  const meta = { preprocess: { resize: 32, crop: 28, mean: [0.485, 0.456, 0.406], std: [0.229, 0.224, 0.225] } };
  const { input, width, height, box } = prepare(px, w, h, meta);
  assert.equal(width, 28); assert.equal(height, 28);
  assert.deepEqual(box, { sx: 4, sy: 4, sw: 56, sh: 56 });
  const want = Math.fround(Math.fround(Math.fround(128 / 255) - Math.fround(0.485)) / Math.fround(0.229));
  assert.equal(input[0], want);
});
