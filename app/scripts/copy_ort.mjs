// Self-host onnxruntime-web under /static/ort/ (CSP: no CDN). Run: npm run build:ort
// ort.min.js + plain WASM: the classic sample-check page. ort.webgpu.min.mjs + JSEP WASM: the
// Try-it live run (WebGPU, with WASM fallback from the same build).
import { cp, mkdir } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const source = new URL('../node_modules/onnxruntime-web/dist/', import.meta.url);
const target = new URL('../visurex_app/static/ort/', import.meta.url);
export const FILES = {
  'ort.wasm.min.js': 'ort.min.js',
  'ort-wasm-simd-threaded.wasm': 'ort-wasm-simd-threaded.wasm',
  'ort-wasm-simd-threaded.mjs': 'ort-wasm-simd-threaded.mjs',
  'ort.webgpu.min.mjs': 'ort.webgpu.min.mjs',
  'ort-wasm-simd-threaded.jsep.mjs': 'ort-wasm-simd-threaded.jsep.mjs',
  'ort-wasm-simd-threaded.jsep.wasm': 'ort-wasm-simd-threaded.jsep.wasm',
};
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  await mkdir(target, { recursive: true });
  for (const [name, as] of Object.entries(FILES)) await cp(new URL(name, source), new URL(as, target));
}
