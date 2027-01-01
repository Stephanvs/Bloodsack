import test from 'node:test';
import assert from 'node:assert/strict';
import {WebGPUHost} from '../../engine/web/wgpu.mjs';

test('the explicit baseline device requests no optional features or enlarged limits',async()=>{
  const saved=Object.getOwnPropertyDescriptor(globalThis,'navigator'),usage=globalThis.GPUTextureUsage;
  let request;
  const device={limits:{maxColorAttachmentBytesPerSample:32},features:new Set(),addEventListener(){},lost:new Promise(()=>{})},adapter={features:new Set(['shader-f16','float32-filterable','texture-compression-bc','rg11b10ufloat-renderable']),limits:{maxStorageTexturesPerShaderStage:8,maxColorAttachmentBytesPerSample:128},requestDevice:async options=>{request=options;return device;}};
  Object.defineProperty(globalThis,'navigator',{configurable:true,value:{gpu:{requestAdapter:async()=>adapter}}});globalThis.GPUTextureUsage={RENDER_ATTACHMENT:1,TEXTURE_BINDING:2,COPY_SRC:4,COPY_DST:8};
  try{
    await WebGPUHost.open({getContext:()=>({configure(){}})},()=>null,{baseline:true});
    assert.deepEqual(request,{requiredFeatures:[],requiredLimits:{}});
  }finally{if(saved)Object.defineProperty(globalThis,'navigator',saved);else delete globalThis.navigator;if(usage===undefined)delete globalThis.GPUTextureUsage;else globalThis.GPUTextureUsage=usage;}
});

test('the format feature word reports enabled device features rather than adapter offers',()=>{
  const memory=new WebAssembly.Memory({initial:1}),host=new WebGPUHost();
  Object.assign(host,{memory:()=>memory,device:{features:new Set(),limits:{}},errors:[]});
  host.imports().sack_wgpu_info(1,0,11);
  assert.equal(new Uint32Array(memory.buffer)[10],0);
  host.device.features=new Set(['rg11b10ufloat-renderable','texture-compression-bc','depth32float-stencil8']);
  host.imports().sack_wgpu_info(1,0,11);
  assert.equal(new Uint32Array(memory.buffer)[10],7);
});
