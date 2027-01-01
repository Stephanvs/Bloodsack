import test from 'node:test';
import assert from 'node:assert/strict';
import { shaderBindings, WebGPUHost } from '../../engine/web/wgpu.mjs';

function pictureHost(validated) {
  const calls=[],checks=[],host=new WebGPUHost(),texture={createView:()=>({}),destroy(){}};
  const pass={setPipeline(){},draw(){},end(){}};
  Object.assign(host,{objects:new Map(),next:0,canvas:{width:480,height:270},format:'rgba8unorm-srgb',stretchPipelines:new Map(),validationNeeded:false,validatedSize:'480x270',context:{getCurrentTexture:()=>texture},device:{
    pushErrorScope(){calls.push('scope');},popErrorScope(){return new Promise(r=>checks.push(r));},
    createBuffer({size}){return {getMappedRange:()=>new ArrayBuffer(size),unmap(){},destroy(){}};},
    createCommandEncoder(){return {beginRenderPass:()=>pass,copyTextureToTexture(){calls.push('copy');},finish:()=>({})};},
    queue:{submit(){calls.push('submit');},onSubmittedWorkDone:()=>Promise.resolve()}
  }});
  const surface={texture,width:480,height:270};
  const target=host.keep(2,{borrowed:true,surface,words:[480,270,3,0,1,1,1,2]});
  const shader={words:[0,0,0,0,0,0,0,0],bindings:new Map()};
  const pipeline=host.keep(5,{pipeline:{},vs:shader,fs:shader,validated});
  const stream=Uint32Array.from([5,15,1,0,0,0,1,0,target,0,0,1,0,0,0,0,0,7,1,pipeline,15,4,3,1,0,0,6,0]);
  return {host,calls,checks,stream,pipeline};
}

test('ordinary pictures copy and submit together without waiting for validation',async()=>{
  const saved=globalThis.GPUBufferUsage;globalThis.GPUBufferUsage={COPY_SRC:1,UNIFORM:2};
  try{
    const {host,calls,stream}=pictureHost(true);
    host.steadyDirect=false;
    host.submit(stream,new Uint8Array());
    assert.deepEqual(calls,['copy','submit']);
    await host.flush();assert.deepEqual(calls,['copy','submit']);assert.equal(host.ordinaryFrames,1);
  }finally{if(saved===undefined)delete globalThis.GPUBufferUsage;else globalThis.GPUBufferUsage=saved;}
});

test('ordinary pictures draw directly to the canvas without a copy or promise gate',async()=>{
  const saved=globalThis.GPUBufferUsage;globalThis.GPUBufferUsage={COPY_SRC:1,UNIFORM:2};
  try{
    const {host,calls,stream}=pictureHost(true);
    host.submit(stream,new Uint8Array());assert.deepEqual(calls,['submit']);
    await host.flush();assert.deepEqual(calls,['submit']);assert.equal(host.ordinaryFrames,1);
  }finally{if(saved===undefined)delete globalThis.GPUBufferUsage;else globalThis.GPUBufferUsage=saved;}
});

test('a first-use pipeline waits for validation before touching the canvas',async()=>{
  const saved=globalThis.GPUBufferUsage;globalThis.GPUBufferUsage={COPY_SRC:1,UNIFORM:2};
  try{
    const {host,calls,checks,stream,pipeline}=pictureHost(false);
    host.submit(stream,new Uint8Array());assert.deepEqual(calls,['scope','submit']);
    const done=host.flush();checks[0](null);
    for(let i=0;i<8 && checks.length<2;i++)await Promise.resolve();
    assert.equal(checks.length,2);assert.deepEqual(calls,['scope','submit','scope','copy','submit']);
    checks[1](null);await done;
    assert.equal(host.object(pipeline,5).validated,true);assert.equal(host.guardedFrames,1);
  }finally{if(saved===undefined)delete globalThis.GPUBufferUsage;else globalThis.GPUBufferUsage=saved;}
});

test('late validation refuses presentation and names the failure',async()=>{
  const saved=globalThis.GPUBufferUsage;globalThis.GPUBufferUsage={COPY_SRC:1,UNIFORM:2};
  try{
    const {host,calls,checks,stream}=pictureHost(false);
    host.submit(stream,new Uint8Array());const done=host.flush();checks[0]({message:'flat_fs refused'});
    await assert.rejects(done,/flat_fs refused/);assert.equal(calls.includes('copy'),false);
  }finally{if(saved===undefined)delete globalThis.GPUBufferUsage;else globalThis.GPUBufferUsage=saved;}
});

test('a refused picture consumes the list without encoding or submitting GPU work', () => {
  const host = new WebGPUHost();
  Object.assign(host, { discardNext: true, objects: new Map(), next: 0,
    device: { createCommandEncoder() { throw Error('refused work reached the GPU'); } } });
  const ticket = host.submit(new Uint32Array(), new Uint8Array());
  assert.equal(host.object(ticket, 8).state, 1);
  assert.equal(host.discardNext, false);
  assert.throws(() => host.submit(new Uint32Array(), new Uint8Array()), /refused work reached the GPU/);
});
test('WGSL binding reflection accepts Slang and conventional attribute order', () => {
  const got = shaderBindings('@binding(2) @group(0) var t:texture_2d<f32>;\n@group(3)\n@binding(1) var<uniform> u:vec4f;');
  assert.deepEqual([...got], [[0,[2]],[3,[1]]]);
});

test('light blending scales source colour and preserves destination object keys', () => {
  const source = [.8, .6, .4, .25], destination = [.2, .3, .4, 181];
  const factor = (name, channel) => ({ zero: 0, one: 1, src: source[channel], dst: destination[channel], 'src-alpha': source[3], 'dst-alpha': destination[3], 'one-minus-src': 1-source[channel], 'one-minus-src-alpha': 1-source[3] })[name];
  for (const [mode, expected] of [[3, [.4,.45,.5,181]], [4, [.16,.18,.16,181]]]) {
    const blend = new WebGPUHost().blend(mode);
    for (let channel=0; channel<4; channel++) {
      const state = channel === 3 ? blend.alpha : blend.color;
      assert.equal(state.operation, 'add');
      const actual = source[channel]*factor(state.srcFactor,channel) + destination[channel]*factor(state.dstFactor,channel);
      assert(Math.abs(actual-expected[channel])<1e-12, `mode ${mode}, channel ${channel}: ${actual}`);
    }
  }
});

test('device creation enables supported colour and storage attachment budgets', async () => {
  const navigatorDescriptor = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  const usageDescriptor = Object.getOwnPropertyDescriptor(globalThis, 'GPUTextureUsage');
  try {
    Object.defineProperty(globalThis, 'GPUTextureUsage', { configurable: true, value: { RENDER_ATTACHMENT: 1, TEXTURE_BINDING: 2, COPY_SRC: 4 } });
    for (const [storage, colour] of [[4,32],[8,128],[16,256]]) {
      let requested;
      const device = { addEventListener() {}, lost: new Promise(() => {}) };
      const adapter = { features: new Set(), limits: { maxStorageTexturesPerShaderStage: storage, maxColorAttachmentBytesPerSample: colour }, async requestDevice(options) { requested = options; return device; } };
      Object.defineProperty(globalThis, 'navigator', { configurable: true, value: { gpu: { async requestAdapter() { return adapter; } } } });
      await WebGPUHost.open({ getContext() { return { configure() {} }; } }, () => null);
      assert.deepEqual(requested.requiredLimits, { maxStorageTexturesPerShaderStage: Math.min(8,storage), maxColorAttachmentBytesPerSample: Math.min(128,colour) });
    }
  } finally {
    if (navigatorDescriptor) Object.defineProperty(globalThis, 'navigator', navigatorDescriptor); else delete globalThis.navigator;
    if (usageDescriptor) Object.defineProperty(globalThis, 'GPUTextureUsage', usageDescriptor); else delete globalThis.GPUTextureUsage;
  }
});
