// Explicit full-sky bindings, handover history and noon/dusk/night pictures in muted Edge.
// node tools/web/outdoors-prove.mjs DELIVERY OUTPUT [--small] [--native NATIVE_PNG_FOLDER]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
const [delivery,destination]=process.argv.slice(2),small=process.argv.includes('--small'),baseline=process.argv.includes('--baseline');
const nativeAt=process.argv.indexOf('--native'),native=nativeAt<0?null:resolve(process.argv[nativeAt+1]);
assert(delivery&&destination,'need delivery and output');
const root=resolve(delivery),out=resolve(destination);mkdirSync(out,{recursive:true});
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'};
const server=createServer((req,res)=>{try{
 const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
 let bytes=readFileSync(path);
 // Observe the actual fog uniform delivered to the driver, including temporal history on arrival.
 if(name==='/wgpu.mjs'){
  let text=bytes.toString(),seam='state.pass.dispatchWorkgroups(...w);';assert(text.includes(seam));
  text=text.replace(seam,`if(['fog_light_cs','fog_listed_cs','fog_smoke_cs','fog_smoke_listed_cs'].includes(state.pipeline.vs.entry)){const u=state.stages[2].uniforms.get(0),v=new DataView(data.buffer,data.byteOffset+u.offset,u.size);this.skyHistory||=[];if(this.skyHistory.length<256)this.skyHistory.push({entry:state.pipeline.vs.entry,oldEyeW:v.getFloat32(4*59,true),frame:window.sack.frames});}state.pass.dispatchWorkgroups(...w);`);
  if(small){
   // Core WebGPU clamps a lower buffer request to eight. Enforce four at the ABI and reject any pipeline exceeding it.
   text=text.replace('l.maxStorageBuffersPerShaderStage,','Math.min(4,l.maxStorageBuffersPerShaderStage),');
   const pipeline='preparedPipeline(kind, state, shaders, descriptor, words) {';assert(text.includes(pipeline));
   text=text.replace(pipeline,pipeline+`for(const shader of shaders){if(shader.words[3]+shader.words[5]>4||shader.words[4]>4)throw Error('four-storage budget exceeded by '+shader.entry);}this.smallStorageProof={textures:4,buffers:4};`);
  }
  bytes=Buffer.from(text);
 }
 res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(small){
 window.skyTrace={compiles:[],frames:[]};
 if(small){const request=GPUAdapter.prototype.requestDevice;GPUAdapter.prototype.requestDevice=function(){return Reflect.apply(request,this,[{requiredFeatures:[],requiredLimits:{maxStorageTexturesPerShaderStage:4,maxStorageBuffersPerShaderStage:4,maxColorAttachmentBytesPerSample:32}}]);};}
 for(const name of ['createComputePipelineAsync','createRenderPipelineAsync']){const original=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){const row={entry:(d.compute||d.fragment||d.vertex).entryPoint,start:performance.now()};skyTrace.compiles.push(row);const p=Reflect.apply(original,this,[d]);p.then(()=>row.finished=performance.now(),e=>row.error=String(e));return p;};}
 let host;Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const imports=h.imports;h.imports=function(...args){const result=Reflect.apply(imports,this,args),r=this.renderer;
  if(!r.skyObserved){r.skyObserved=true;const original=r.notePresentation;r.notePresentation=function(finished,frame){Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
   if(frame.basic){const full=[...frame.pipelines].some(p=>p.fs?.entry==='compose_fs');skyTrace.frames.push({full,at:performance.now()});skyTrace.firstGame??=this.firstGamePictureMs;if(full){skyTrace.firstFull??=performance.now();host.pagePaused=true;}}
  });};}
  return result;
 };}});
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(c,expression){const end=Date.now()+90000;while(!await c.evaluate(expression)){
 const s=await c.evaluate('({stopped:window.sack?.stopped,problems:window.sack?.problems||[],gpu:window.sack?.renderer?.errors||[]})');
 assert(!s.stopped&&!s.gpu.length,JSON.stringify(s));assert(small||!s.problems.length,JSON.stringify(s));assert(Date.now()<end,'Outdoors readiness timeout');await wait(30);
}}
async function picture(c,name){await c.evaluate('sack.renderer.presented');const png=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,name+'.png'),png);const p=decodePNG(png);assert.equal(p.width,480);assert.equal(p.height,270);return p;}
try{await withEdge(async c=>{
 c.timeoutMs=90000;await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
 await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})(${small})`});
 const pictures=[],runs=[];
 for(const [name,key] of [['noon','Digit1'],['dusk','Digit2'],['night','Digit3']]){
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1${baseline?'&test-device=baseline':''}`});
  await until(c,'Boolean(window.sack?.ready)');
  await c.call('Input.dispatchKeyEvent',{type:'keyDown',code:key,key:key.slice(-1),windowsVirtualKeyCode:Number(key.slice(-1))+48});
  const end=Date.now()+90000;
  while(!await c.evaluate(small?'Boolean(skyTrace.firstGame)':'Boolean(skyTrace.firstFull)')){
   await c.evaluate('(async()=>{sack.pagePaused=false;sack.step();await sack.settled();await sack.renderer.presented;})()');
   const state=await c.evaluate('({stopped:sack.stopped,gpu:sack.renderer.errors,problems:sack.problems,wasmBytes:sack.wasmBytes,request:sack.renderer.deviceRequest,features:[...sack.renderer.device.features],limits:{textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage,colorBytes:sack.renderer.device.limits.maxColorAttachmentBytesPerSample}})');if(state.stopped||state.gpu.length||!small&&state.problems.length)writeFileSync(join(out,'failure.json'),JSON.stringify(state,null,2));assert(!state.stopped&&!state.gpu.length,JSON.stringify(state));assert(small||!state.problems.length,JSON.stringify(state));assert(Date.now()<end,'Outdoors readiness timeout');await wait(16);
  }
  await c.call('Input.dispatchKeyEvent',{type:'keyUp',code:key,key:key.slice(-1),windowsVirtualKeyCode:Number(key.slice(-1))+48});
  await c.evaluate("sack.pagePaused=true;document.querySelector('#page-menu').style.visibility='hidden'");
  const p=await picture(c,name),mean=[0,0,0];for(let i=0;i<p.pixels.length;i+=4)for(let k=0;k<3;k++)mean[k]+=p.pixels[i+k]/(p.width*p.height);
  const comparison={};
  if(native&&!small){const expected=decodePNG(readFileSync(join(native,name+'-direct3d12.png')));let max=0,over6=0;assert.equal(expected.pixels.length,p.pixels.length);for(let i=0;i<p.pixels.length;i+=4){let delta=0;for(let k=0;k<3;k++)delta=Math.max(delta,Math.abs(expected.pixels[i+k]-p.pixels[i+k]));max=Math.max(max,delta);over6+=delta>6;}Object.assign(comparison,{max,over6});assert.equal(over6,0,name+' differs from native');}
  pictures.push({name,mean,...comparison});
  if(!small){for(let i=0;i<3;i++)await c.evaluate('sack.pagePaused=false;sack.step();sack.settled().finally(()=>sack.pagePaused=true)');}
  runs.push(await c.evaluate('({trace:skyTrace,history:sack.renderer.skyHistory||[],problems:sack.problems,gpu:sack.renderer.errors,recoveries:sack.recoveries,wasmBytes:sack.wasmBytes,request:sack.renderer.deviceRequest,features:[...sack.renderer.device.features],shadeFormats:[...sack.renderer.objects.values()].filter(o=>o.kind===2&&o.words[0]===512&&o.words[1]===512&&o.words[3]===0).map(o=>o.words[2]),constrained:sack.renderer.smallStorageProof,limits:{textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage,colorBytes:sack.renderer.device.limits.maxColorAttachmentBytesPerSample}})'));
  await c.evaluate('sack.close()');
 }
 const proof=runs[0];
 writeFileSync(join(out,'outdoors.json'),JSON.stringify({status:'INCOMPLETE',small,pictures,...proof},null,2));
 assert.deepEqual(proof.gpu,[]);assert.deepEqual(c.errors,[]);
 if(small){for(const run of runs){assert.equal(run.limits.textures,4);assert.equal(run.limits.colorBytes,32);assert.deepEqual(run.features.filter(f=>f!=='core-features-and-limits'),[]);assert.deepEqual(run.constrained,{textures:4,buffers:4});assert.equal(run.problems.length,1);assert(run.problems[0].includes('air.Outdoors plain-sky fallback'));assert(!run.trace.firstFull);assert(!run.trace.compiles.some(p=>p.entry==='fog_light_cs'));}}
 else {for(const run of runs){assert.deepEqual(run.problems,[]);assert.deepEqual(run.gpu,[]);assert(run.trace.frames[0].full===false,'the first playing picture must retain the plain sky');assert(run.history.length>=3);assert.equal(run.history[0].oldEyeW,0,'arrival used stale fog history');assert(run.history.some(h=>h.oldEyeW===1),'steady air never resumed history');}}
 if(baseline)for(const run of runs){assert.deepEqual(run.request,{requiredFeatures:[],requiredLimits:{}});assert.deepEqual(run.features.filter(f=>f!=='core-features-and-limits'),[]);assert.deepEqual(run.limits,{textures:4,buffers:8,colorBytes:32});assert.deepEqual(run.recoveries,[]);assert(run.shadeFormats.length&&run.shadeFormats.every(f=>f===9),'cloud shadows must be core-filterable RGBA16Float');}
 assert(pictures.every(p=>Math.max(...p.mean)>1),'a fallback or atmosphere rendered black');
 writeFileSync(join(out,'outdoors.json'),JSON.stringify({status:'PASS',method:'Fresh muted Edge, separate manual startup at each hour before air preparation completes. Ordinary fixed steps until the first full atmosphere, with actual uniform upload observed. Screenshots perturb timing; no timing claim.',small,baseline,pictures,runs,...proof},null,2));
 console.log(JSON.stringify({status:'PASS',small,pictures,history:proof.history.slice(0,3),limits:proof.limits,wasmBytes:proof.wasmBytes}));
});}finally{await new Promise(r=>server.close(r));}
