// Paired live startup, without screenshots/readbacks. Run through the shared graphics timing lock.
// node tools/web/scenery-startup.mjs CONTROL_DELIVERY EFFECTS_DELIVERY REPORT.json ROUND [--baseline]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';
const baseline=process.argv.includes('--baseline'),[control,effects,destination,roundText]=process.argv.slice(2).filter(a=>!a.startsWith('--')),round=Number(roundText);
assert(control&&effects&&destination&&Number.isInteger(round),'need control, effects, report and round');
let root;const samples=[];
const server=createServer((req,res)=>{try{const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));let bytes=readFileSync(path);if(name==='/wgpu.mjs'){const source=bytes.toString(),seam='state.pass.dispatchWorkgroups(...w);';assert(source.includes(seam));bytes=Buffer.from(source.replace(seam,"if(state.pipeline.vs.entry==='open_frame_cs')this.effectsReadyFrame=true;"+seam));}res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'public,max-age=3600'}).end(bytes);}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(wantEffects){
 const trace=window.sceneryTiming={cpu:[],synchronous:[]};let host;
 for(const name of ['createComputePipeline','createRenderPipeline']){const fn=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){if(trace.firstGame)trace.synchronous.push({entry:(d.compute||d.fragment||d.vertex).entryPoint,at:performance.now()});return Reflect.apply(fn,this,[d]);};}
 Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const step=h.step;h.step=function(...args){const start=performance.now();try{return Reflect.apply(step,this,args);}finally{if(trace.firstGame)trace.cpu.push({start,ms:performance.now()-start});}};const imports=h.imports;h.imports=function(...args){const result=Reflect.apply(imports,this,args),r=this.renderer;if(!r.startupObserved){r.startupObserved=true;const original=r.notePresentation;r.notePresentation=function(finished,frame){Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{if(!frame.basic)return;trace.firstGame??=this.firstGamePictureMs;const at=performance.now();if([...frame.pipelines].some(p=>p.fs?.entry==='compose_fs')){trace.firstFull??=at;if(!wantEffects||this.effectsReadyFrame)trace.ready??=at;}});};}return result;};}});
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
try{for(const [mode,delivery]of(round%2?[['effects',effects],['control',control]]:[['control',control],['effects',effects]])){
 root=resolve(delivery);await withEdge(async c=>{
  c.timeoutMs=120000;await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})(${mode==='effects'})`});
  for(const cache of ['cold','warm']){
   await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1${baseline?'&test-device=baseline':''}`});const end=Date.now()+90000;
   while(!await c.evaluate('Boolean(window.sceneryTiming?.ready)')){const state=await c.evaluate('({stopped:window.sack?.stopped,gpu:window.sack?.renderer?.errors||[],problems:window.sack?.problems||[]})');assert(!state.stopped&&!state.gpu.length&&!state.problems.length,JSON.stringify(state));assert(Date.now()<end,'effects live readiness timeout');await wait(30);}
   const ready=await c.evaluate('sceneryTiming.ready');
   if(mode==='effects'){await c.call('Input.dispatchKeyEvent',{type:'keyDown',code:'Digit1',key:'1',windowsVirtualKeyCode:49});await c.call('Input.dispatchKeyEvent',{type:'keyUp',code:'Digit1',key:'1',windowsVirtualKeyCode:49});}
   await wait(1000);
   const row=await c.evaluate(`({...sceneryTiming,wasmBytes:sack.wasmBytes,request:sack.renderer.deviceRequest,features:[...sack.renderer.device.features],limits:{buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage,textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,color:sack.renderer.device.limits.maxColorAttachmentBytesPerSample},gpu:sack.renderer.errors,problems:sack.problems})`);
   assert.deepEqual(row.gpu,[]);assert.deepEqual(row.problems,[]);assert.deepEqual(c.errors,[]);
   if(baseline){assert.deepEqual(row.request,{requiredFeatures:[],requiredLimits:{}});assert.deepEqual(row.limits,{buffers:8,textures:4,color:32});assert.deepEqual(row.features.filter(f=>f!=='core-features-and-limits'),[]);}
   assert(!row.synchronous.some(p=>p.at>=ready),'first effect created a synchronous pipeline');
   samples.push({round,mode,cache,...row});writeFileSync(destination,JSON.stringify({baseline,method:'480x270 live player loop under the shared graphics lock. Fresh muted Edge per mode, then same-profile warm HTTP-cache visit. No system/driver cache clearing and no screenshots or GPU readbacks. First picture uses canvas-submit GPU completion. Ready means the full atmosphere is presented and the declared learned bank has executed its first Vfx look. The served host observes open_frame_cs dispatch only. Fire is triggered after readiness; synchronous pipeline calls are recorded separately before/after that point.',samples},null,2));
   console.log(JSON.stringify({round,mode,cache,firstGame:row.firstGame,firstFull:row.firstFull,ready:row.ready,wasmBytes:row.wasmBytes,synchronousBeforeReady:row.synchronous.length}));await c.evaluate('sack.close()');
  }
 });
}}finally{await new Promise(r=>server.close(r));}
