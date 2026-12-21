import { cp, mkdir } from 'node:fs/promises';

const source = new URL('../node_modules/onnxruntime-web/dist/', import.meta.url);
const target = new URL('../visurex_app/static/ort/', import.meta.url);
await mkdir(target, { recursive: true });
for (const name of ['ort.wasm.min.js', 'ort-wasm-simd-threaded.wasm', 'ort-wasm-simd-threaded.mjs']) {
  await cp(new URL(name, source), new URL(name === 'ort.wasm.min.js' ? 'ort.min.js' : name, target));
}
