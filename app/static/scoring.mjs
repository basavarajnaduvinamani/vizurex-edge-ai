import {freezeCalibration, verdict, qualityFromGray} from '/classic/core.mjs';

const base = '/classic/';
const means = [.485,.456,.406];
const deviations = [.229,.224,.225];

async function imageData(source) {
  const blob = source instanceof File ? source : await fetch(base + source).then(response => {
    if (!response.ok) throw Error('Missing sample asset');
    return response.blob();
  });
  if (blob.size > 20 * 1024 * 1024) throw Error('Photo too large');
  const bitmap = await createImageBitmap(blob);
  try {
    if (bitmap.width * bitmap.height > 24000000) throw Error('Photo too large');
    const scale = 256 / Math.min(bitmap.width, bitmap.height);
    const resized = new OffscreenCanvas(Math.floor(bitmap.width * scale), Math.floor(bitmap.height * scale));
    resized.getContext('2d').drawImage(bitmap,0,0,resized.width,resized.height);
    const canvas = new OffscreenCanvas(224,224);
    const ctx = canvas.getContext('2d');
    ctx.drawImage(resized,Math.round((resized.width-224)/2),Math.round((resized.height-224)/2),224,224,0,0,224,224);
    const rgba = ctx.getImageData(0,0,224,224).data;
    const gray = new Uint8Array(224 * 224);
    const tensor = new Float32Array(gray.length * 3);
    for (let i=0; i<gray.length; i++) {
      gray[i] = Math.round(.299*rgba[4*i]+.587*rgba[4*i+1]+.114*rgba[4*i+2]);
      for (let c=0;c<3;c++) tensor[c*gray.length+i]=(rgba[4*i+c]/255-means[c])/deviations[c];
    }
    return {tensor,canvas,quality:qualityFromGray(gray,224,224,bitmap.width,bitmap.height)};
  } finally {
    bitmap.close();
  }
}

export async function checkPhoto(file) {
  const input = await imageData(file);
  async function preview() {
    const blob = await input.canvas.convertToBlob({type:'image/jpeg',quality:.85});
    return new Promise((resolve,reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }
  if (!input.quality.passed) return {tag:'Retake',photo:await preview()};
  await new Promise((resolve,reject) => {
    if (window.ort) return resolve();
    const script=document.createElement('script');
    script.src=base+'ort/ort.min.js';
    script.onload=resolve;
    script.onerror=reject;
    document.head.append(script);
  });
  const ort = window.ort;
  ort.env.wasm.wasmPaths = location.origin + base + 'ort/';
  ort.env.wasm.numThreads = 1;
  const encoder = await ort.InferenceSession.create(base+'dinov2-vits14.onnx',{executionProviders:['wasm']});
  const scorer = await ort.InferenceSession.create(base+'score.onnx',{executionProviders:['wasm']});
  const manifest = await fetch(base+'samples.json').then(response => response.json());
  const bank = new Float32Array(8*256*384);
  async function embed(data) {
    const output = await encoder.run({image:new ort.Tensor('float32',data.tensor,[1,3,224,224])});
    return new ort.Tensor('float32',output.patches.data,[256,384]);
  }
  async function score(data) {
    return scorer.run({patches:await embed(data),bank:new ort.Tensor('float32',bank,[2048,384])});
  }
  for (const [i,ref] of manifest.references.entries()) bank.set((await embed(await imageData(ref.path))).data,i*256*384);
  const calibration = [];
  for (const ref of manifest.calibration) calibration.push((await score(await imageData(ref.path))).score.data[0]);
  const frozen = freezeCalibration(calibration,manifest.references.map(ref=>ref.path),manifest.calibration.map(ref=>ref.path));
  const output = await score(input);
  const result = verdict(output.score.data[0],frozen,input.quality);
  const peak = output.distances.data.reduce((best,value,index,values) => value>values[best] ? index : best,0);
  return {tag:{GOOD:'Looks normal',ANOMALY:'Look here',RETAKE:'Retake'}[result.decision],
    photo:await preview(),spot:[(peak%16+.5)*6.25,(Math.floor(peak/16)+.5)*6.25]};
}
