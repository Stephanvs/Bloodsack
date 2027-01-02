// Paired cold/warm live startup and longest play gap. Run each round through card.py.
// node tools/web/outdoors-startup.mjs PLAIN_DELIVERY AIR_DELIVERY REPORT.json ROUND
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';
const [plain,air,destination,roundWord]=process.argv.slice(2),round=Number(roundWord);
assert(plain&&air&&destination&&Number.isInteger(round),'need plain, air, report, round');
let root;const samples=[],mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'};
const server=createServer((req,res)=>{try{const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));const bytes=readFileSync(path);res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'public,max-age=3600'}).end(bytes);}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(){
 const t=window.outdoorsTiming={cpu:[],animation:[],presented:[],compiles:[],synchronous:[]};let previous;
 requestAnimationFrame(function tick(now){if(t.firstGame&&previous>=t.firstGame)t.animation.push(now-previous);previous=now;requestAnimationFrame(tick);});
 for(const name of ['createComputePipelineAsync','createRenderPipelineAsync','createComputePipeline','createRenderPipeline']){const fn=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){const row={entry:(d.compute||d.fragment||d.vertex).entryPoint,start:performance.now()},r=Reflect.apply(fn,this,[d]);if(name.endsWith('Async')){t.compiles.push(row);r.then(()=>row.finish=performance.now(),e=>row.error=String(e));}else if(t.firstGame){row.finish=performance.now();t.synchronous.push(row);}return r;};}
 let host;Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const step=h.step;h.step=function(...args){const start=performance.now();try{return Reflect.apply(step,this,args);}finally{if(t.firstGame)t.cpu.push({start,ms:performance.now()-start});}};
 const imports=h.imports;h.imports=function(...args){const result=Reflect.apply(imports,this,args),r=this.renderer;if(!r.outdoorsObserved){r.outdoorsObserved=true;const original=r.notePresentation;r.notePresentation=function(finished,frame){Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{if(frame.basic){t.firstGame??=this.firstGamePictureMs;const at=performance.now();t.presented.push(at);if([...frame.pipelines].some(p=>p.fs?.entry==='compose_fs'))t.firstFull??=at;}});};}return result;};}});
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
try{for(const [mode,delivery]of(round%2?[['air',air],['plain',plain]]:[['plain',plain],['air',air]])){
 root=resolve(delivery);await withEdge(async c=>{
  c.timeoutMs=90000;await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})()`});
  for(const cache of ['cold','warm']){
   await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});const end=Date.now()+90000;
   while(!await c.evaluate(`Boolean(window.outdoorsTiming?.${mode==='air'?'firstFull':'firstGame'})`)){const state=await c.evaluate('({stopped:window.sack?.stopped,gpu:window.sack?.renderer?.errors||[],problems:window.sack?.problems||[]})');assert(!state.stopped&&!state.gpu.length&&!state.problems.length,JSON.stringify(state));assert(Date.now()<end,'Outdoors live startup timeout');await wait(30);}
   await wait(2000);
   const result=await c.evaluate('({...outdoorsTiming,wasmBytes:sack.wasmBytes,firstSurfaceMs:sack.renderer.firstPictureMs,problems:sack.problems,gpu:sack.renderer.errors,resources:performance.getEntriesByType("resource").map(r=>({name:new URL(r.name).pathname,transfer:r.transferSize,body:r.encodedBodySize}))})');
   assert.deepEqual(result.problems,[]);assert.deepEqual(result.gpu,[]);assert.deepEqual(c.errors,[]);
   const gaps=result.cpu.slice(1).map((f,i)=>f.start-result.cpu[i].start),presented=result.presented.slice(1).map((f,i)=>f-result.presented[i]);
   const row={round,mode,cache,firstGame:result.firstGame,firstFull:result.firstFull,maxCpu:Math.max(0,...result.cpu.map(f=>f.ms)),maxPlayGap:Math.max(0,...gaps),maxAnimationGap:Math.max(0,...result.animation),maxPresentationGap:Math.max(0,...presented),synchronousAfterPlay:result.synchronous.length,...result};samples.push(row);
   writeFileSync(destination,JSON.stringify({method:'480x270 live player loop. Each mode gets a fresh muted Edge profile then a same-profile warm HTTP-cache visit. No system or driver cache clearing. First game uses canvas-submit GPU completion, with two seconds after full sky for play gaps. No screenshots. Run under the shared graphics timing lock.',samples},null,2));
   console.log(JSON.stringify({round,mode,cache,firstGame:row.firstGame,firstFull:row.firstFull,maxCpu:row.maxCpu,maxPlayGap:row.maxPlayGap,maxAnimationGap:row.maxAnimationGap,maxPresentationGap:row.maxPresentationGap,synchronousAfterPlay:row.synchronousAfterPlay,wasmBytes:row.wasmBytes}));
   assert.equal(row.synchronousAfterPlay,0,'a pipeline was compiled synchronously during play');
   assert(row.maxCpu<100&&row.maxPlayGap<100,'CPU preparation or a game turn exceeded 100 ms');
   await c.evaluate('sack.close()');
  }
 });
}}finally{await new Promise(r=>server.close(r));}
