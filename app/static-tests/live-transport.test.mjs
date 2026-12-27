import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {fetchEntry} from '../visurex_app/static/reviewer/live.mjs';

const bytes=new Uint8Array([1,2,3]);
const spec={file:'model.part0',sha256:createHash('sha256').update(bytes).digest('hex')};

test('interrupted body is retried once without double-counting retained bytes',async()=>{
 const original=globalThis.fetch;let calls=0;const progress=[];
 globalThis.fetch=async()=>{
  calls++;
  if(calls===1){let reads=0;return {ok:true,body:{getReader:()=>({
   read:async()=>{if(reads++===0)return {done:false,value:new Uint8Array([1,2])};throw Error('connection reset');},
   cancel:async()=>{},
  })}};}
  return new Response(bytes);
 };
 try{
  assert.deepEqual(await fetchEntry('/static/',spec,spec.file,n=>progress.push(n)),bytes);
  assert.equal(calls,2);assert(progress.includes(-2));assert.equal(progress.reduce((a,b)=>a+b,0),3);
 }finally{globalThis.fetch=original;}
});

test('repeated network failure stops after two attempts',async()=>{
 const original=globalThis.fetch;let calls=0;
 globalThis.fetch=async()=>{calls++;throw Error('connection reset');};
 try{await assert.rejects(fetchEntry('/static/',spec,spec.file),/connection reset/);assert.equal(calls,2);}
 finally{globalThis.fetch=original;}
});

test('checksum mismatch remains fatal and is never accepted or silently retried',async()=>{
 const original=globalThis.fetch;let calls=0;
 globalThis.fetch=async()=>{calls++;return new Response(new Uint8Array([9,9,9]));};
 try{await assert.rejects(fetchEntry('/static/',spec,spec.file),/sha256 check/);assert.equal(calls,1);}
 finally{globalThis.fetch=original;}
});
