import test from 'node:test';
import assert from 'node:assert/strict';
import {WebGPUHost} from '../../engine/web/wgpu.mjs';

function cachedHost(){
  const host=new WebGPUHost(),made=[],layouts=[];
  Object.assign(host,{objects:new Map(),next:0,device:{createBindGroup(spec){const group={spec};made.push(group);return group;}}});
  const pipeline=()=>({getBindGroupLayout(number){const layout={number};layouts.push(layout);return layout;}});
  return {host,made,layouts,pipeline};
}
test('binding identity includes pipeline, binding slot and uniform range',()=>{
  const {host,made,layouts,pipeline}=cachedHost(),p=pipeline(),q=pipeline(),buffer={};
  const bind=(pipe,slot,offset,size=16)=>host.boundGroup(pipe,0,[{binding:slot,resource:{buffer,offset,size}}]);
  const a=bind(p,0,0);assert.equal(bind(p,0,0),a);
  assert.notEqual(bind(p,0,256),a);assert.notEqual(bind(p,0,0,32),a);assert.notEqual(bind(p,1,0),a);assert.notEqual(bind(q,0,0),a);
  assert.equal(made.length,5);assert.equal(layouts.length,2);
  const empty=host.boundGroup(p,1,[]);assert.equal(host.boundGroup(p,1,[]),empty);
});
test('view identity includes texture, mip, layer and whole versus single views',()=>{
  const host=new WebGPUHost(),made=[],texture=()=>({createView(spec){const view={spec};made.push(view);return view;}});
  const t={texture:texture(),words:[64,64,2,1,4,3,1,3]},u={texture:texture(),words:t.words};
  const whole=host.view(t);assert.equal(host.view(t),whole);
  assert.notEqual(host.view(t,0,0,true),whole);assert.notEqual(host.view(t,1,0,true),host.view(t,0,0,true));
  assert.notEqual(host.view(t,1,2,true),host.view(t,1,0,true));assert.notEqual(host.view(u),whole);
  assert.equal(made.length,5);assert.equal(host.view(t,1,2,true).spec.baseArrayLayer,2);
});
test('binding caches stop at their budget and release dropped resource references',()=>{
  const {host,pipeline}=cachedHost(),p=pipeline(),views=[];
  for(let i=0;i<1000;i++){const view={i};views.push(view);host.boundGroup(p,0,[{binding:0,resource:view}]);}
  assert.equal(host.cacheReport().groups,32);
  host.forgetBindings(new Set(views));assert.equal(host.cacheReport().groups,0);
  const view={},id=host.keep(2,{view,views:new Map([['whole',view]]),texture:{destroy(){}}});
  host.boundGroup(p,0,[{binding:0,resource:view}]);host.drop(2,id);assert.equal(host.cacheReport().groups,0);
  const buffer={},b=host.keep(1,{buffer:{...buffer,destroy(){}}});
  host.boundGroup(p,0,[{binding:0,resource:{buffer:host.object(b,1).buffer,offset:0,size:16}}]);
  host.drop(1,b);assert.equal(host.cacheReport().groups,0);
  const pipe=host.keep(5,{pipeline:p});host.drop(5,pipe);assert.equal(host.cacheReport().pipelines,0);
});
test('view caches stop at their budget and evicted views still release their bindings',()=>{
  const {host,pipeline}=cachedHost(),p=pipeline(),texture={createView:spec=>({spec}),destroy(){}},t={texture,words:[64,64,2,1,1000,1,1,3]};
  const first=host.view(t,0,0,true);host.boundGroup(p,0,[{binding:0,resource:first}]);
  for(let layer=1;layer<1000;layer++)host.view(t,0,layer,true);
  assert.equal(t.views.size,64);assert(![...t.views.values()].includes(first));
  const id=host.keep(2,t);host.drop(2,id);assert.equal(host.cacheReport().groups,0);
});
test('queued arena writes snapshot bytes, reuse capacity and retire only after queued work',async()=>{
  const saved=globalThis.GPUBufferUsage;globalThis.GPUBufferUsage={COPY_SRC:1,COPY_DST:2,UNIFORM:4};
  try{
    const host=new WebGPUHost(),made=[],writes=[],done=[];
    Object.assign(host,{objects:new Map(),context:{unconfigure(){}},device:{limits:{maxBufferSize:1<<20},destroy(){},
      createBuffer(spec){const buffer={spec,size:spec.size,destroyed:0,destroy(){this.destroyed++;}};made.push(buffer);return buffer;},
      queue:{writeBuffer(buffer,offset,data){writes.push({buffer,offset,bytes:Uint8Array.from(data)});},onSubmittedWorkDone(){return new Promise(resolve=>done.push(resolve));}}
    }});
    const a=Uint8Array.from([1,2,3]);const first=host.frameUpload(a);a.fill(9);
    assert.deepEqual([...writes[0].bytes],[1,2,3,0]);assert.equal(first.spec.usage,7);
    assert.equal(host.frameUpload(Uint8Array.from([4,5,6,7])),first);assert.equal(made.length,1);
    assert.notEqual(host.frameUpload(new Uint8Array(100)),first);assert.equal(first.destroyed,0);
    host.frameUpload(Uint8Array.from([9,8,7,6]));assert.deepEqual([...writes.at(-1).bytes],[9,8,7,6]);
    assert.equal(host.cacheReport().arenaBuffers,2);done.shift()();await Promise.resolve();
    assert.equal(first.destroyed,1);assert.equal(host.cacheReport().arenaBuffers,1);
    assert.equal(host.cacheReport().arenaBytes,host.arena.size);assert.equal(host.memoryReport().arenaBytes,host.arena.size);
    assert.equal(host.memoryReport().total,host.arena.size);
    assert.throws(()=>host.frameUpload(new Uint8Array(host.cacheReport().arenaLimit+4)),/arena limit/);
    host.close();assert.equal(made[1].destroyed,1);assert.equal(host.cacheReport().arenaBuffers,0);
  }finally{if(saved===undefined)delete globalThis.GPUBufferUsage;else globalThis.GPUBufferUsage=saved;}
});
test('array mip views may evict map entries without changing the persistent sampled view',()=>{
  const {host,pipeline}=cachedHost(),p=pipeline(),texture={createView:spec=>({spec}),destroy(){}},t={texture,words:[32,32,2,1,16,5,1,3]};
  t.view=host.view(t);const sampled=t.view,group=host.boundGroup(p,0,[{binding:0,resource:sampled}]);
  for(let layer=0;layer<16;layer++)for(let mip=0;mip<5;mip++)host.view(t,mip,layer,true);
  assert.equal(t.views.size,64);assert(![...t.views.values()].includes(sampled));assert.equal(t.view,sampled);
  assert.equal(host.boundGroup(p,0,[{binding:0,resource:t.view}]),group);
  const id=host.keep(2,t);host.drop(2,id);assert.equal(host.cacheReport().groups,0);
});
test('a large texture upload retires its own buffers and leaves ordinary arena bytes bounded',async()=>{
  const saved=globalThis.GPUBufferUsage;globalThis.GPUBufferUsage={COPY_SRC:1,COPY_DST:2,UNIFORM:4};
  try{
    const host=new WebGPUHost(),made=[],done=[];
    Object.assign(host,{objects:new Map(),next:0,device:{limits:{maxBufferSize:1<<25},
      createBuffer(spec){const b={size:spec.size,destroyed:false,getMappedRange:()=>new ArrayBuffer(spec.size),unmap(){},destroy(){this.destroyed=true;}};made.push(b);return b;},
      createCommandEncoder(){return {copyBufferToTexture(){},finish:()=>({})};},createBindGroup:spec=>({spec}),
      queue:{submit(){},writeBuffer(){},onSubmittedWorkDone:()=>new Promise(r=>done.push(r))}
    }});
    const texture=host.keep(2,{texture:{},words:[1024,512,2,0,1,1,1,3]}),bytes=new Uint8Array(2*1024*1024),frame={guarded:false};
    host.encode(Uint32Array.from([2,7,texture,0,0,0,512,0,bytes.length]),bytes,frame);
    assert.equal(made.length,2);assert(made.every(b=>!b.destroyed));assert.equal(host.cacheReport().arenaBytes,0);
    host.boundGroup({getBindGroupLayout:()=>({})},0,[{binding:0,resource:{buffer:made[0],offset:0,size:16}}]);
    assert.equal(host.cacheReport().groups,1);
    for(let i=0;i<100;i++)host.encode(new Uint32Array(),new Uint8Array(32768),frame);
    assert.equal(host.cacheReport().arenaBytes,32768);assert(host.cacheReport().arenaBytes<=host.cacheReport().arenaLimit);
    for(const resolve of done)resolve();await new Promise(setImmediate);
    assert(made[0].destroyed&&made[1].destroyed);assert(!made[2].destroyed);
    assert.equal(host.cacheReport().groups,0);
    assert.equal(host.memoryReport().arenaBytes,32768);assert.equal(host.memoryReport().buffers,32768);
  }finally{if(saved===undefined)delete globalThis.GPUBufferUsage;else globalThis.GPUBufferUsage=saved;}
});
