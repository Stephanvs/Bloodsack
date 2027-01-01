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

import {ThumbInput,phoneQuality,Host,touchLayout} from '../../engine/web/host.mjs';

test('phone scene quality leaves desktop alone and bounds high-density scene cost without changing UI pixels',()=>{
  assert.deepEqual(phoneQuality(1280,720,2,false),{level:0,hold:0});
  assert.deepEqual(phoneQuality(390,844,2,true),{level:2,hold:60});
  assert.deepEqual(phoneQuality(390,844,3,true),{level:3,hold:60});
  assert.deepEqual(phoneQuality(844,390,3,true),phoneQuality(390,844,3,true));
  assert.deepEqual(phoneQuality(390,844,3,true,'native'),{level:1,hold:0});
});

function thumb(){const events=[],t=new ThumbInput({send:e=>events.push(e)});return {events,t};}
test('two thumb owners survive a third finger, crossing the screen, and either release order',()=>{
  const {events,t}=thumb();assert(t.begin(1,'left',10,20));assert(t.begin(2,'right',100,20));
  assert(!t.begin(3,'left',30,20));t.move(1,70,20,60);t.move(2,100,-40,60);
  assert.deepEqual(events.slice(-2),[{kind:'left',x:1,y:0,pad:8},{kind:'right',x:0,y:1,pad:8}]);
  const n=events.length;t.end(3);assert.equal(events.length,n);
  t.end(1);assert.equal(t.owners.size,1);assert.equal(t.owners.get(2).side,'right');
  t.move(2,-1000,20,60);assert.equal(events.at(-1).x,-1);
  t.end(2);assert.equal(t.owners.size,0);assert.deepEqual(events.at(-1),{kind:'right',x:0,y:0,pad:8});
});
test('cancellation releases each stick without inventing a trigger binding',()=>{
  const {events,t}=thumb();t.begin(1,'left',0,0);t.begin(2,'right',0,0);t.clear();
  assert.deepEqual(events.slice(-2),[{kind:'left',x:0,y:0,pad:8},{kind:'right',x:0,y:0,pad:8}]);
  const n=events.length;t.clear();t.end(2);assert.equal(events.length,n);
});

test('only declared sticks and up to four bound action buttons have drawn and hittable areas',()=>{
  assert.deepEqual(touchLayout(390,788),[]);
  assert.deepEqual(touchLayout(390,788,{left:true}).map(t=>t.side),['left']);
  const buttons=['PadSouth','PadEast','PadWest','PadNorth','Space'].map((button,i)=>({button,label:'action '+i}));
  const layout=touchLayout(390,788,{left:true,right:true,buttons});
  assert.equal(layout.length,6);assert.deepEqual(layout.slice(2).map(t=>t.button),buttons.slice(0,4).map(t=>t.button));
  assert.equal(layout[2].label,'action 0');assert(layout.every(t=>t.x-t.radius>=0&&t.y-t.radius>=0));
  for(const height of [788,374]){
    const all=touchLayout(height===374?788:390,height,{left:true,right:true,buttons});
    for(let i=0;i<all.length;i++)for(let j=i+1;j<all.length;j++)assert(Math.hypot(all[i].x-all[j].x,all[i].y-all[j].y)>all[i].radius+all[j].radius,'touch controls overlap');
  }
});

test('visible thumb clearance reaches captions at physical density and landscape leaves a reading area',()=>{
  for(const [width,height] of [[390,844],[844,390]]){
    const touch={left:true,right:true,buttons:['PadSouth','PadEast','PadWest','PadNorth'].map(button=>({button,label:button}))};
    const layout=touchLayout(width,height,touch),r={left:0,top:0,width,height};
    const fake={lastInput:'touch',windowRequest:{playing:true,touch},thumbs:{clear(){}},thumbElements:[],thumbKey:JSON.stringify(layout),canvas:{height:height*3,getBoundingClientRect:()=>r}};
    Host.prototype.paintThumbs.call(fake);
    const want=Math.max(...layout.map(t=>height-t.y+t.radius))*3;
    assert.equal(fake.captionBottom,want);
    if(width>height)assert.equal(want,420,'landscape controls leave captions above their single row');
    const imports=Host.prototype.imports.call({...fake,renderer:{imports:()=>({})}});
    assert.equal(imports.env.sack_web_caption_bottom(),want);
    fake.lastInput='keys';Host.prototype.paintThumbs.call(fake);assert.equal(fake.captionBottom,0);
  }
});

test('round action names shrink before initials and preserve the original label without wrapping',()=>{
  const saved=globalThis.document,nodes=[],r={left:0,top:0,width:390,height:844};
  globalThis.document={createElement(type){
    if(type==='canvas')return {getContext:()=>({font:'',measureText(text){return {width:Array.from(text).length*parseFloat(this.font)*.6};}})};
    return {style:{},setAttribute(){},remove(){}};
  }};
  try{
    const buttons=[{button:'Space',label:'Recover'},{button:'K',label:'Recover abandoned vehicle'}];
    const fake={lastInput:'touch',windowRequest:{playing:true,touch:{buttons}},thumbs:{clear(){}},abort:{signal:{addEventListener(){}}},canvas:{height:2532,getBoundingClientRect:()=>r,parentElement:{getBoundingClientRect:()=>r,append(node){nodes.push(node);}}}};
    Host.prototype.paintThumbs.call(fake);
    assert.equal(nodes[0].textContent,'Recover');assert.equal(nodes[0].style.fontSize,'11px');
    assert.equal(nodes[1].textContent,'RAV');assert.equal(nodes[1].style.fontSize,'14px');
    assert.equal(nodes[0].title,'Recover');assert.equal(nodes[1].title,'Recover abandoned vehicle');
  }finally{if(saved===undefined)delete globalThis.document;else globalThis.document=saved;}
});

test('round buttons send their actual rebound key and independent fingers release once',()=>{
  const {events,t}=thumb();t.begin(1,'button:PadSouth',0,0,'PadSouth');t.begin(2,'button:K',0,0,'K');
  t.move(1,100,100,60);assert.equal(events.length,2);t.end(1);t.clear();
  assert.deepEqual(events,[{kind:'down',button:'PadSouth',pad:8},{kind:'down',button:'K'},{kind:'up',button:'PadSouth',pad:8},{kind:'up',button:'K'}]);
});
test('scene quality never resizes the full-density canvas and calls the retained Film only on a choice change',()=>{
  const calls=[],host={exports:{sack_web_quality:(...args)=>calls.push(args)},id:7,quality:'auto'};
  const old=globalThis.matchMedia;globalThis.matchMedia=()=>({matches:true});
  try{
    Host.prototype.applyQuality.call(host,390,844,3);Host.prototype.applyQuality.call(host,390,844,3);
    assert.deepEqual(calls,[[7,3,60]]);host.quality='native';Host.prototype.applyQuality.call(host,390,844,3);
    assert.deepEqual(calls.at(-1),[7,1,0]);
  }finally{if(old)globalThis.matchMedia=old;else delete globalThis.matchMedia;}
});

test('GPU inventory counts mips volume depth block compression arrays and samples while excluding borrowed surfaces',()=>{
  const host={objects:new Map([
    [1,{kind:1,size:9}],
    [2,{kind:2,words:[4,4,9,2,4,3,1]}],
    [3,{kind:2,words:[4,4,2,3,6,3,1]}],
    [4,{kind:2,words:[7,5,16,0,1,3,1]}],
    [5,{kind:2,words:[2,2,9,0,1,1,4]}],
    [6,{kind:2,borrowed:true,words:[10000,10000,9,0,1,1,1]}]
  ])};
  const report=WebGPUHost.prototype.memoryReport.call(host);
  assert.equal(report.buffers,12);assert.equal(report.textures,1264);assert.equal(report.total,1276);
  assert.deepEqual(report.largest.map(r=>r.bytes),[584,504,128,48,12]);
});
