import test from 'node:test';
import assert from 'node:assert/strict';
import { shaderBindings, WebGPUHost, PIPELINE_WAIT } from '../../engine/web/wgpu.mjs';

test('zero workgroups in any dimension skip browser binding and dispatch while later work survives', () => {
  const host = new WebGPUHost(), sent = [], groups = [];
  const pass = { dispatchWorkgroups: (...n) => sent.push(n), end() {} };
  Object.assign(host, { validationNeeded: false, validatedSize: '0x0', objects: new Map(), next: 0,
    device: { createCommandEncoder: () => ({ beginComputePass: () => pass, finish: () => ({}) }),
      queue: { submit() {}, onSubmittedWorkDone: () => Promise.resolve() } } });
  host.frameUpload = () => ({});
  host.groups = () => groups.push('bound');
  const stream = [18, 2, 0, 0];
  for (const n of [[0, 1, 1], [1, 0, 1], [1, 1, 0], [0, 0, 0], [2, 3, 4]]) stream.push(20, 3, ...n);
  stream.push(22, 0);
  host.submit(Uint32Array.from(stream), new Uint8Array());
  assert.deepEqual(sent, [[2, 3, 4]]);
  assert.deepEqual(groups, ['bound']);
});

test('equal-sized blits preserve float texels with a copy and need no lazy pipeline',()=>{
  const host=new WebGPUHost(),copies=[];
  const source={words:[128,64,9,0,1,2],texture:{}},target={words:[64,32,9,0,1,1],texture:{}};
  host.stretch({copyTextureToTexture:(...args)=>copies.push(args)},source,target,1,0);
  assert.deepEqual(copies,[[{texture:source.texture,mipLevel:1},{texture:target.texture,mipLevel:0},[64,32,1]]]);
  host.stretch({copyTextureToTexture:()=>assert.fail('an identical subresource must be a no-op')},source,source,0,0);
  assert.equal(host.copySize(source,{...target,words:[64,32,3,0,1,1]},1,0),undefined);
  assert.equal(host.copySize(source,target,0,0),undefined);
  assert.equal(host.copySize(source,{...target,borrowed:true},1,0),undefined);
  Object.assign(host,{canvas:{width:64,height:32},validationNeeded:false,validatedSize:'64x32',objects:new Map(),next:0});
  const a=host.keep(2,target),b=host.keep(2,{...target,texture:{}});
  assert.equal(host.frameInfo(Uint32Array.from([24,2,a,b])).guarded,false);
});

function pictureHost(validated) {
  const calls=[],checks=[],host=new WebGPUHost(),texture={createView:()=>({}),destroy(){}};
  const pass={setPipeline(){},draw(){},end(){}};
  Object.assign(host,{objects:new Map(),next:0,canvas:{width:480,height:270},format:'rgba8unorm-srgb',stretchPipelines:new Map(),validationNeeded:false,validatedSize:'480x270',context:{getCurrentTexture:()=>texture},device:{
    pushErrorScope(){calls.push('scope');},popErrorScope(){return new Promise(r=>checks.push(r));},
    createBuffer({size}){return {getMappedRange:()=>new ArrayBuffer(size),unmap(){},destroy(){}};},
    createCommandEncoder(){return {beginRenderPass:()=>pass,copyTextureToTexture(){calls.push('copy');},finish:()=>({})};},
    queue:{submit(){calls.push('submit');},writeBuffer(){},onSubmittedWorkDone:()=>Promise.resolve()}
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

function compilerHost() {
  const host = new WebGPUHost(), modules = [], compiles = [];
  const device = {
    pushErrorScope() {}, async popErrorScope() { return null; },
    createShaderModule(spec) { modules.push(spec); return { spec, getCompilationInfo: async () => ({ messages: [] }) }; },
    createRenderPipelineAsync(spec) { return pending('render', spec); },
    createComputePipelineAsync(spec) { return pending('compute', spec); },
    createRenderPipeline() { throw Error('prepared pipeline used the synchronous compiler'); },
    createComputePipeline() { throw Error('prepared pipeline used the synchronous compiler'); },
  };
  function pending(kind, spec) {
    let resolve, reject;
    const promise = new Promise((ok, no) => { resolve = ok; reject = no; });
    compiles.push({ kind, spec, resolve, reject }); return promise;
  }
  Object.assign(host, { device, objects: new Map(), next: 0, errors: [] });
  host.setPreparation(true);
  const shader = (entry, code, metadata = [0,0,0,0,0,0,0]) => host.create(4, [...metadata, entry.length], new TextEncoder().encode(`${entry}\0${code}`));
  const graphics = (v, f, cull = 0) => [v,f,0,1,0,0,0,0,cull,0,1,0,0,0,3,0];
  return { host, modules, compiles, shader, graphics };
}

test('exact draw and compute programs compile synchronously even beside pending background work', async () => {
  const {host,compiles,shader,graphics}=compilerHost(),calls=[];
  const v=shader('v','@vertex fn v() {}'),f=shader('f','@fragment fn f() {}'),cs=shader('c','@compute @workgroup_size(1) fn c() {}');
  const words=graphics(v,f);
  assert.equal(host.guard(()=>host.create(5,words,[])),0);
  host.device.createRenderPipeline=spec=>{calls.push(['draw',spec]);return {exactDraw:true};};
  host.device.createComputePipeline=spec=>{calls.push(['compute',spec]);return {exactCompute:true};};
  host.setPreparation(false,true);
  const draw=host.guard(()=>host.create(5,words,[])),compute=host.guard(()=>host.create(6,[cs],[]));
  assert(draw>0&&compute>0,'an exact picture must receive its programs now');
  assert.equal(host.object(draw,5).pipeline.exactDraw,true);
  assert.equal(host.object(compute,6).pipeline.exactCompute,true);
  assert.deepEqual(calls.map(x=>x[0]),['draw','compute']);
  assert.equal(compiles.length,1,'exact work must not start another asynchronous request');
  compiles[0].reject(Error('obsolete background result'));
  await Promise.resolve();await Promise.resolve();
  assert.equal(host.guard(()=>host.create(5,words,[]))>0,true);
  assert.equal(calls.length,2,'a completed exact request remains shared');
  assert.deepEqual(host.errors,[]);
});

test('a depth-only cutout pipeline keeps its fragment discard and bindings',()=>{
  const {host,compiles,shader,graphics}=compilerHost();
  const v=shader('shadow_vs','@vertex fn shadow_vs() {}'),f=shader('cut_shadow_fs','@fragment fn cut_shadow_fs() { discard; }');
  const words=graphics(v,f);words[3]=0;words[4]=6;words.length=14;
  host.guard(()=>host.create(5,words,[]));
  assert.equal(compiles[0].spec.fragment?.entryPoint,'cut_shadow_fs');
  assert.deepEqual(compiles[0].spec.fragment.targets,[]);
});

test('a refused pipeline retains the entry and the shader compiler own words', async () => {
  const { host, compiles, shader, graphics } = compilerHost();
  host.device.createShaderModule = () => ({ getCompilationInfo: async () => ({ messages: [{type:'error',lineNum:235,linePos:6,message:"'@location(0)' appears multiple times"}] }) });
  const v=shader('glaze_vs','vertex'),f=shader('glaze_fs','fragment');
  host.guard(()=>host.create(5,graphics(v,f),[]),0,true);
  compiles[0].reject(Error('Invalid ShaderModule is invalid due to a previous error'));
  await [...host.pipelineCache.values()][0].finished;
  host.guard(()=>host.create(5,graphics(v,f),[]),0,true);
  assert.match(host.returnError,/glaze_fs:235:6: '@location\(0\)' appears multiple times/);
  assert.deepEqual(host.errors,[]);
});

test('prepared pipelines share exact modules and full requests across released shader IDs', async () => {
  const { host, modules, compiles, shader, graphics } = compilerHost();
  const code = '@vertex fn v() {} @fragment fn f() {}';
  const v = shader('v', code), f = shader('f', code);
  const words = new Uint32Array(graphics(v, f));
  assert.equal(host.guard(() => host.create(5, words, new Uint8Array())), 0);
  assert.equal(host.pipelineWaiting, true); assert.deepEqual(host.errors, []);
  assert.equal(PIPELINE_WAIT, 'its pipeline is still being prepared');
  words.fill(255);
  host.drop(4, v); host.drop(4, f);
  assert.throws(() => host.object(v, 4), /invalid WebGPU object/);
  const v2 = shader('v', code), f2 = shader('f', code);
  host.setPreparation(false);
  assert.equal(host.guard(() => host.create(5, graphics(v2, f2), new Uint8Array())), 0);
  assert.equal(modules.length, 1); assert.equal(compiles.length, 1);
  assert.equal(compiles[0].spec.primitive.cullMode, 'none');
  assert.equal([...host.pipelineCache.values()][0].demanded, true);
  const pipeline = { compiled: true }; compiles[0].resolve(pipeline); await Promise.resolve();
  const ready = host.guard(() => host.create(5, graphics(v2, f2), new Uint8Array()));
  assert.equal(host.object(ready, 5).pipeline, pipeline); assert.equal(host.pipelineWaiting, false);
  host.guard(() => host.create(5, graphics(v2, f2, 1), new Uint8Array()));
  assert.equal(compiles.length, 2, 'different fixed state needs a different complete request');
  const changed = shader('f', code + ' // changed');
  host.guard(() => host.create(5, graphics(v2, changed), new Uint8Array()));
  assert.equal(modules.length, 2); assert.equal(compiles.length, 3);
  const layout = shader('f', code, [0,1,0,0,0,0,0]);
  host.guard(() => host.create(5, graphics(v2, layout), new Uint8Array()));
  assert.equal(compiles.length, 4, 'resource metadata is part of the full request');
  assert.deepEqual(host.errors, []);
});

test('async compute requests run together and retain failures for their demanded request', async () => {
  const { host, compiles, shader } = compilerHost();
  host.track = () => { throw Error('background preparation blocked foreground presentation'); };
  const a = shader('a', '@compute @workgroup_size(1) fn a() {}'), b = shader('b', '@compute @workgroup_size(1) fn b() {}');
  for (const id of [a,b,a]) assert.equal(host.guard(() => host.create(6, [id], [])), 0);
  assert.equal(compiles.length, 2, 'both distinct requests start before either completes');
  compiles[0].reject(Error('bad binding layout')); compiles[1].resolve({ second: true }); await Promise.resolve();
  await Promise.all([...host.pipelineCache.values()].map(ticket=>ticket.finished));
  assert.deepEqual(host.errors, [], 'background refusal waits for the drawing site');
  assert.equal(host.guard(() => host.create(6, [a], []), 0, true), 0);
  assert.match(host.returnError, /a: bad binding layout/);
  assert.deepEqual(host.errors, [], 'preparation retains the failed request for its drawing site');
  host.setPreparation(false);
  const ready = host.guard(() => host.create(6, [b], []));
  assert.equal(host.object(ready, 6).pipeline.second, true);
  assert.equal(host.guard(() => host.create(6, [a], [])), 0);
  assert.equal(host.pipelineWaiting, false); assert.match(host.errors.at(-1), /a: bad binding layout/);
  assert.equal(compiles.length, 2);
});

test('old device async results never become handles or problems', async () => {
  for (const flag of ['closed', 'lost']) {
    const { host, compiles, shader } = compilerHost();
    const id = shader('a', '@compute @workgroup_size(1) fn a() {}');
    host.guard(() => host.create(6, [id], []));
    host[flag] = true; compiles[0].resolve({ stale: true }); await Promise.resolve();
    assert.equal([...host.pipelineCache.values()][0].state, 'pending');
    assert.deepEqual(host.errors, []);
    assert.throws(() => host.create(6, [id], []), /closed or lost/);
  }
});

test('prepared module parsing keeps validation inside a nonblocking scope', async () => {
  const { host, shader } = compilerHost();
  let scopes = 0, popped = 0;
  host.track = () => { throw Error('unused prepared validation blocked the first picture'); };
  host.device.pushErrorScope = kind => { assert.equal(kind, 'validation'); scopes++; };
  host.device.popErrorScope = async () => { scopes--; popped++; return { message: 'non-uniform derivative' }; };
  host.device.createShaderModule = () => {
    assert.equal(scopes, 1, 'a parse error escaped to the global device handler');
    return {};
  };
  const id = shader('unused', '@fragment fn unused() {}');
  await Promise.resolve();
  assert.equal(popped, 1); assert.equal(scopes, 0); assert.deepEqual(host.errors, []);
  assert.match([...host.moduleCache.values()][0].error, /unused: non-uniform derivative/);
  host.drop(4, id);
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
      const device = { limits:{maxColorAttachmentBytesPerSample:Math.min(128,colour)},features:new Set(),addEventListener() {}, lost: new Promise(() => {}) };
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


test('hidden and closed pages begin no prepared modules or pipelines', () => {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'document');
  try {
    Object.defineProperty(globalThis, 'document', { configurable: true, value: { hidden: false } });
    const { host, modules, compiles, shader, graphics } = compilerHost();
    const v = shader('v', '@vertex fn v() {}'), f = shader('f', '@fragment fn f() {}');
    document.hidden = true;
    for (const create of [() => shader('c', '@compute @workgroup_size(1) fn c() {}'), () => host.create(5, graphics(v, f), []), () => host.create(6, [v], [])]) {
      assert.equal(host.guard(create), 0);
      assert.equal(host.returnError, PIPELINE_WAIT);
    }
    assert.equal(modules.length, 2); assert.equal(compiles.length, 0); assert.deepEqual(host.errors, []);
    document.hidden = false;
    const id = shader('a', '@compute @workgroup_size(1) fn a() {}');
    assert.equal(modules.length, 3);
    host.closed = true;
    assert.equal(host.guard(() => host.create(6, [id], [])), 0);
    assert.equal(compiles.length, 0);
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'document', descriptor); else delete globalThis.document;
  }
});


test('an async-arrived pipeline is guarded once and leaves two hundred ordinary frames unguarded', async () => {
  const { host, compiles, shader, graphics } = compilerHost();
  const v = shader('v', '@vertex fn v() {}'), f = shader('f', '@fragment fn f() {}');
  const words = graphics(v, f);
  host.guard(() => host.create(5, words, []));
  assert.equal(host.pendingSet.size, 0, 'pipeline compilation must stay outside foreground validation');
  compiles[0].resolve({ compiled: true }); await Promise.resolve();
  host.setPreparation(false);
  const id = host.create(5, words, []), published = host.object(id, 5);
  assert.deepEqual(published.words, words);
  words.fill(255);
  assert.notDeepEqual(published.words, words, 'published metadata must own the complete descriptor');
  host.canvas = { width: 480, height: 270 }; host.validationNeeded = false; host.validatedSize = '480x270';
  const stream = [7,1,id];
  const first = host.frameInfo(stream);
  assert.equal(first.guarded, true, 'the first actual use needs the presentation validation gate');
  for (const pipeline of first.pipelines) pipeline.validated = true;
  for (let frame=0; frame<200; frame++) assert.equal(host.frameInfo(stream).guarded, false);
});
