// Muted real Edge: declared bank readiness, fire/sparks/card smoke, volume smoke and playing device loss.
// node tools/web/scenery-prove.mjs DELIVERY OUTPUT [NATIVE_PNGS] [NATIVE_BUDGETS] [--baseline]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
const baseline=process.argv.includes('--baseline'),[delivery,destination,nativeFolder,nativeBudgets]=process.argv.slice(2).filter(a=>!a.startsWith('--'));assert(delivery&&destination,'need delivery and output');
const root=resolve(delivery),out=resolve(destination);mkdirSync(out,{recursive:true});
const server=createServer((req,res)=>{try{
 const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));let bytes=readFileSync(path);
 if(name==='/wgpu.mjs'){
  let source=bytes.toString();const seam='state.pass.dispatchWorkgroups(...w);';assert(source.includes(seam));
  const observe=`if(state.pipeline.vs.entry==='begin_cs'){this.effectsState=state.writeBuffers[0];this.effectBegins=(this.effectBegins||0)+1;}if(state.pipeline.vs.entry==='dress_cs')this.effectsPool=state.stages[2].buffers[2];`;
  source=source.replace(seam,observe+seam);
  const indirect='state.pass.dispatchWorkgroupsIndirect(this.object(w[0], 1).buffer, w[1]);';assert(source.includes(indirect));source=source.replace(indirect,observe+indirect);bytes=Buffer.from(source);
 }
 res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(){
 window.effectsTrace={sync:[],cpu:[],ready:false};
 for(const name of ['createComputePipeline','createRenderPipeline']){const original=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){if(effectsTrace.ready)effectsTrace.sync.push((d.compute||d.fragment||d.vertex).entryPoint);return Reflect.apply(original,this,[d]);};}
}
async function advance(c,n=1,ns='16666667'){
 return c.evaluate(`(async()=>{const times=[];for(let i=0;i<${n};i++){const start=performance.now();sack.step(${ns}n);times.push(performance.now()-start);await sack.settled();await sack.renderer.presented;}sack.inspect();effectsTrace.cpu.push(...times);return {world:sack.snapshot.world,tick:sack.snapshot.tick,stopped:sack.stopped,basic:sack.renderer.lastSubmittedFrame?.basic,problems:sack.problems,gpu:sack.renderer.errors};})()`);
}
async function warm(c){
 const end=Date.now()+90000;let state;
 do{state=await advance(c,1,'0');assert(!state.stopped&&!state.gpu.length&&!state.problems.length,JSON.stringify(state));assert(Date.now()<end,'effects readiness timeout');await new Promise(r=>setTimeout(r,20));}while(!await c.evaluate(`Boolean(sack.renderer.lastSubmittedFrame?.basic&&[...sack.renderer.lastSubmittedFrame.pipelines].some(p=>p.fs?.entry==='compose_fs')&&[...sack.renderer.pipelineCache.values()].every(t=>t.state!=='pending'))`));
 return state;
}
async function key(c,key){for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,code:key,key:key.slice(-1),windowsVirtualKeyCode:48+Number(key.slice(-1))});}
async function capture(c,name){await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,name+'.png'),bytes);return decodePNG(bytes);}
function compare(got,name){if(!nativeFolder)return null;const want=decodePNG(readFileSync(join(resolve(nativeFolder),name+'.png')));assert.equal(got.pixels.length,want.pixels.length);let max=0,over6=0,sum=0;for(let i=0;i<got.pixels.length;i+=4){let d=0;for(let k=0;k<3;k++)d=Math.max(d,Math.abs(got.pixels[i+k]-want.pixels[i+k]));max=Math.max(max,d);over6+=d>6;sum+=d;}return {max,over6,pixels:got.width*got.height,meanMaxChannelDelta:sum/(got.width*got.height)};}
async function particles(c){return c.evaluate(`(async()=>{const r=sack.renderer,id=r.effectsState;if(!id)throw Error('no effects state buffer observed');async function read(id,size){const b=r.device.createBuffer({size:Math.max(4,size),usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ}),e=r.device.createCommandEncoder();e.copyBufferToBuffer(r.object(id,1).buffer,0,b,0,Math.max(4,size));r.device.queue.submit([e.finish()]);await b.mapAsync(GPUMapMode.READ);const result=b.getMappedRange().slice(0);b.unmap();b.destroy();return result;}const words=Array.from(new Uint32Array(await read(id,128))),extent=words[0],names=new Set(),trails=new Set();let held=0;if(extent){if(extent>50000)throw Error('particle extent is unbounded: '+extent);const raw=await read(r.effectsPool,extent*64),u=new Uint32Array(raw),f=new Float32Array(raw);for(let i=0;i<extent;i++){const o=i*16;if(u[o+9]===0xffffffff)continue;for(const k of [0,1,2,3,4,5,6,7])if(!Number.isFinite(f[o+k]))throw Error('non-finite particle');if(!(f[o+7]>0))throw Error('particle life is not positive');const key=u[o+9]+':'+u[o+8];if(names.has(key))throw Error('duplicate particle identity '+key);names.add(key);const trail=u[o+10];if(trail!==0xffffffff){if(trails.has(trail))throw Error('duplicate trail ownership '+trail);trails.add(trail);}held++;}}if(held!==words[1])throw Error('dense pool disagrees with alive count '+held+' '+words[1]);return {alive:words[1],extent,finite:true,uniqueParticles:names.size,uniqueTrails:trails.size,totals:words.slice(0,12),begins:r.effectBegins};})()`);}
const runs=[];
try{await withEdge(async c=>{
 c.timeoutMs=120000;await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})()`});
 for(const [name,button] of [['fire','Digit1'],['volume','Digit2'],['far-fire','Digit4']]){
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1${baseline?'&test-device=baseline':''}`});
  await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+90000;const f=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#message-text')?.textContent)):setTimeout(f,20);f()})`);
  const ready=await warm(c);const blank=await capture(c,name+'-empty');await c.evaluate('effectsTrace.ready=true;effectsTrace.cpu=[]');await key(c,button);
  const state=await advance(c,30);assert(!state.stopped&&state.basic&&!state.problems.length&&!state.gpu.length,JSON.stringify(state));
  const shown=await capture(c,name),before=await particles(c);assert(before.alive>0,'effect has no particles');let changed=0;for(let i=0;i<shown.pixels.length;i+=4)if(shown.pixels[i]!==blank.pixels[i]||shown.pixels[i+1]!==blank.pixels[i+1]||shown.pixels[i+2]!==blank.pixels[i+2])changed++;assert(changed>(name==='far-fire'?5:100),'effect picture did not change');
  const comparison=compare(shown,name),frozen=await c.evaluate('sack.inspect()'),firstEffect=await c.evaluate('structuredClone(effectsTrace)');assert.deepEqual(firstEffect.sync,[],'first effect started a synchronous pipeline');if(comparison)assert(comparison.over6<=Math.floor(comparison.pixels/1000),JSON.stringify({name,comparison}));
  writeFileSync(join(out,name+'-before.json'),JSON.stringify({baseline,name,changed,comparison,before,firstEffect},null,2));
  const begins=await c.evaluate('sack.renderer.effectBegins');await c.evaluate('(async()=>{for(let i=0;i<3;i++){sack.exports.sack_web_redraw(sack.id);await sack.settled();await sack.renderer.presented;}})()');assert.equal(await c.evaluate('sack.renderer.effectBegins'),begins,'redrawing consumed the same orders again');assert.deepEqual(await c.evaluate('sack.inspect()'),frozen);
  await c.evaluate('effectsTrace.ready=false;window.lostRenderer=sack.renderer;lostRenderer.device.destroy()');
  await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+90000;const f=()=>sack.recoveries.length===1&&!sack.recovery?resolve(true):Date.now()>end?reject(Error('recovery timeout')):setTimeout(f,20);f()})`);
  assert.deepEqual(await c.evaluate('sack.inspect()'),frozen,'device loss changed world or time');await warm(c);const cleared=await particles(c);await c.evaluate('effectsTrace.ready=true');const refill=await advance(c,30),recovered=await particles(c);assert(!refill.stopped&&!refill.problems.length&&!refill.gpu.length,JSON.stringify(refill));assert(recovered.alive>0,'effect streams did not refill after 30 actual steps');await capture(c,name+'-recovered');
  const trace=await c.evaluate('effectsTrace'),gpu=await c.evaluate('sack.renderer.errors'),problems=await c.evaluate('sack.problems');assert.deepEqual(gpu,[]);assert.deepEqual(problems,[]);assert.deepEqual(c.errors,[]);
  const device=await c.evaluate('({request:sack.renderer.deviceRequest,features:[...sack.renderer.device.features],limits:{buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage,textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,color:sack.renderer.device.limits.maxColorAttachmentBytesPerSample}})');
  if(baseline){assert.deepEqual(device.limits,{buffers:8,textures:4,color:32});assert.deepEqual(device.request,{requiredFeatures:[],requiredLimits:{}});assert.deepEqual(device.features.filter(f=>f!=='core-features-and-limits'),[]);}
  runs.push({name,changed,comparison,before,cleared,recovered,refillSteps:30,worldUnchangedAtLoss:true,device,trace,firstEffect,readyTick:ready.tick,playingTick:state.tick});writeFileSync(join(out,'scenery.json'),JSON.stringify({status:'INCOMPLETE',baseline,runs},null,2));await c.evaluate('sack.close()');
 }
 if(nativeBudgets){
  const expected=JSON.parse(readFileSync(nativeBudgets,'utf8')),rows=[];
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1${baseline?'&test-device=baseline':''}`});await c.evaluate(`new Promise(resolve=>{const f=()=>window.sack?.ready?resolve(true):setTimeout(f,20);f()})`);await warm(c);
  for(const reference of expected){
   await key(c,'Digit3');let state=await advance(c,1,'0');assert.equal(state.world.resources.budget,reference.budget);assert.equal(state.world.resources.effects,reference.effects);const actual=[];
   for(let i=0;i<6;i++){state=await advance(c,5);assert(!state.stopped&&!state.problems.length&&!state.gpu.length,JSON.stringify(state));const p=await particles(c);assert(p.alive<=reference.budget&&p.extent<=reference.budget,JSON.stringify({reference,p}));const gap=Math.abs(p.alive-reference.native[i]);assert(gap<=reference.allowed_count_gap,JSON.stringify({reference,step:(i+1)*5,p,gap}));actual.push(p);}
   rows.push({...reference,wgsl:actual});writeFileSync(join(out,'budgets.json'),JSON.stringify({status:'INCOMPLETE',rows},null,2));
  }
  writeFileSync(join(out,'budgets.json'),JSON.stringify({status:'PASS',method:'Actual baseline Edge GPU dense-pool readbacks every five fixed steps, matching native Direct3D12 cases. Zero and one rooms, one and nine oversubscribed effects, plus the same fire/sparks/volume bank. Each check enforces integer budget, finite values and unique particle and trail ownership.',rows},null,2));await c.evaluate('sack.close()');
 }
});writeFileSync(join(out,'scenery.json'),JSON.stringify({status:'PASS',baseline,method:'Fresh muted Edge, actual key events, 30 ordinary fixed-step frames after a declared but inactive bank is fully prepared. GPU state buffer readback proves live particles. Repeated redraw does not resubmit effect orders. Destroying the device preserves the world and resumes visible effects.',runs},null,2));console.log(JSON.stringify({status:'PASS',baseline,runs:runs.map(r=>({name:r.name,comparison:r.comparison,before:r.before.alive,recovered:r.recovered.alive,synchronous:r.trace.sync,maxCpu:Math.max(...r.trace.cpu)}))}));
}finally{await new Promise(r=>server.close(r));}
