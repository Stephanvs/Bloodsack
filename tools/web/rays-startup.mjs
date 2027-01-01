// One paired cold/warm startup turn. Run rounds 0,1,2 through card.py.
// node tools/web/rays-startup.mjs SCREEN_DELIVERY RAY_DELIVERY REPORT.json ROUND
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';
const [screen,rays,destination,roundWord]=process.argv.slice(2),round=Number(roundWord);
assert(screen&&rays&&destination&&Number.isInteger(round),'need screen, rays, report, round');
let root;const samples=[],mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gltf':'model/gltf+json'};
const server=createServer((req,res)=>{try{const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));const bytes=readFileSync(path);res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'public,max-age=3600'}).end(bytes);}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function instrument(){
 const t=window.rayStartup={compiles:[],loadingFrames:0,status:[]};
 for(const name of ['createComputePipelineAsync','createRenderPipelineAsync']){
  const original=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){const row={entry:(d.compute||d.fragment||d.vertex).entryPoint,start:performance.now()};t.compiles.push(row);const p=Reflect.apply(original,this,[d]);p.then(()=>row.finished=performance.now(),e=>row.error=String(e));return p;};
 }
 addEventListener('DOMContentLoaded',()=>{const status=document.querySelector('#status');const record=()=>{const row={ms:performance.now(),hidden:status.hidden,text:status.textContent};const last=t.status.at(-1);if(!last||last.hidden!==row.hidden||last.text!==row.text)t.status.push(row);};record();new MutationObserver(record).observe(status,{attributes:true,childList:true,subtree:true,characterData:true});});
 let host;Object.defineProperty(window,'sack',{configurable:true,get:()=>host,set(h){host=h;const imports=h.imports;h.imports=function(...args){const result=Reflect.apply(imports,this,args),r=this.renderer;
  if(!r.startupObserved){r.startupObserved=true;const original=r.notePresentation;r.notePresentation=function(finished,frame){Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
   const entries=[...frame.pipelines].map(p=>p.vs?.entry||p.fs?.entry),hasRays=entries.includes('mirror_scene_cs');
   if(frame.basic){t.firstGameMs??=this.firstGamePictureMs;t.firstGameHasRays??=hasRays;if(hasRays)t.firstRayGameMs??=performance.now();}
   else if([...frame.pipelines].some(p=>p.fs?.entry==='flat_fs')){t.loadingFrames++;t.firstLoadingMs??=this.firstPictureMs;t.lastLoadingMs=performance.now();}
  });};}
  return result;
 };}});
}
const order=round%2?[['scene',rays],['screen',screen]]:[['screen',screen],['scene',rays]];
try{for(const [mode,delivery]of order){root=resolve(delivery);await withEdge(async c=>{
 c.timeoutMs=65000;await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
 await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${instrument.toString()})()`});
 for(const cache of ['cold','warm']){
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});const end=Date.now()+65000;
  while(!await c.evaluate('Boolean(window.rayStartup?.firstGameMs)')){
   const s=await c.evaluate('({stopped:window.sack?.stopped,problems:window.sack?.problems||[],gpu:window.sack?.renderer?.errors||[]})');assert(!s.stopped&&!s.problems.length&&!s.gpu.length,JSON.stringify(s));assert(Date.now()<end,'first game picture timeout');await new Promise(r=>setTimeout(r,50));
  }
  const result=await c.evaluate('({...rayStartup,wasmBytes:sack.wasmBytes,firstSurfaceMs:sack.renderer.firstPictureMs,resources:performance.getEntriesByType("resource").map(r=>({name:new URL(r.name).pathname,transfer:r.transferSize,body:r.encodedBodySize}))})');
  assert.deepEqual(c.errors,[]);assert(result.loadingFrames>0&&result.firstLoadingMs<result.firstGameMs,'loading picture did not precede the game');
  samples.push({round,mode,cache,...result});writeFileSync(destination,JSON.stringify({method:'480x270 ordinary player loop; each mode uses a fresh muted Edge profile then a same-profile warm visit. HTTP max-age3600 on localhost. No system or driver cache clearing; driver caches were warmed by prior validation. First game time is the host canvas-submit GPU completion marker, not the loading surface. Loading frames carry the real flat Loading text. Timed only through card.py.',samples},null,2));
  console.log(JSON.stringify({round,mode,cache,firstLoadingMs:result.firstLoadingMs,firstGameMs:result.firstGameMs,firstGameHasRays:result.firstGameHasRays,loadingFrames:result.loadingFrames}));await c.evaluate('sack.close()');
 }
});}}finally{await new Promise(r=>server.close(r));}
