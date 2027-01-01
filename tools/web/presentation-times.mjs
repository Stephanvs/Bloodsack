// Reserve the card. Compare 200 displayed canvas-capture frames per mode and hardware-time the RGBA copy.
import assert from 'node:assert/strict';import {createServer} from 'node:http';import {readFileSync,writeFileSync} from 'node:fs';import {resolve,extname,sep} from 'node:path';import {withEdge,pictureReady} from './edge.mjs';
const root=resolve(process.argv[2]||'build/web/web_window_check');
const server=createServer((q,s)=>{try{const p=resolve(root,new URL(q.url,'http://localhost').pathname.slice(1)||'index.html');if(!p.startsWith(root+sep)){s.writeHead(403).end();return;}const b=readFileSync(p);s.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(p)]||'application/octet-stream','Cache-Control':'no-store'}).end(b);}catch{s.writeHead(404).end();}});await new Promise(r=>server.listen(0,'127.0.0.1',r));
const url=`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`,runs=[];
try{
 for(let sample=0;sample<3;sample++)await withEdge(async c=>{
  await c.call('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});await c.call('Page.navigate',{url});
  await c.evaluate('new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>window.sack?.ready?r():Date.now()>end?j(Error("load")):setTimeout(f,20);f()})');
  await c.evaluate('sack.step();sack.settled()');await pictureReady(c);
  const result=await c.evaluate(`(async()=>{
   if(!globalThis.MediaStreamTrackProcessor)throw Error('MediaStreamTrackProcessor is unavailable');
   for(let i=0;i<10;i++){sack.step();await sack.settled();}await sack.renderer.device.queue.onSubmittedWorkDone();
   if(!sack.renderer.lastSubmittedFrame?.basic)throw Error('presentation warmup did not draw the game');
   const stream=sack.canvas.captureStream(0),track=stream.getVideoTracks()[0],reader=new MediaStreamTrackProcessor({track}).readable.getReader();
   const take=async()=>{const result=await Promise.race([reader.read(),new Promise((_,j)=>setTimeout(()=>j(Error('canvas capture timeout')),3000))]);if(!result.value)throw Error('canvas capture ended');result.value.close();};
   track.requestFrame();sack.step();await take();await sack.settled();
   const measure=async (always,direct=false)=>{
    sack.renderer.forceValidation=always;sack.renderer.steadyDirect=direct;
    const values=[];const guarded=sack.renderer.guardedFrames,ordinary=sack.renderer.ordinaryFrames;
    for(let i=0;i<200;i++){
     await new Promise(requestAnimationFrame);track.requestFrame();const start=performance.now();sack.step();if(!sack.renderer.lastSubmittedFrame?.basic)throw Error('a measured frame drew loading instead of the game');await take();values.push(performance.now()-start);await sack.settled();
    }
    const sorted=[...values].sort((a,b)=>a-b),sum=values.reduce((a,b)=>a+b,0);
    return {mode:always?'validate-every-frame':direct?'ordinary-direct':'ordinary-same-submit-copy',frames:values.length,meanMs:sum/values.length,medianMs:sorted[100],p95Ms:sorted[189],minMs:sorted[0],maxMs:sorted[199],guarded:sack.renderer.guardedFrames-guarded,ordinary:sack.renderer.ordinaryFrames-ordinary};
   };
   const latency=[await measure(true),await measure(false),await measure(false,true)];track.stop();await reader.cancel();
   let copy={supported:false};
   if(sack.renderer.adapter.features.has('timestamp-query')){
    const timerAdapter=await navigator.gpu.requestAdapter({powerPreference:'high-performance'});
    const d=await timerAdapter.requestDevice({requiredFeatures:['timestamp-query']});
    try{
     const spec={size:[1920,1080],usage:GPUTextureUsage.COPY_SRC|GPUTextureUsage.COPY_DST};
     const a=d.createTexture({...spec,format:'rgba8unorm-srgb'}),b=d.createTexture({...spec,format:'rgba8unorm'}),pixels=new Uint8Array(1920*1080*4);
     for(let i=0;i<pixels.length;i++)pixels[i]=(i*37+(i>>>7)*13)&255;
     d.queue.writeTexture({texture:a},pixels,{bytesPerRow:1920*4},[1920,1080]);d.queue.writeTexture({texture:b},pixels,{bytesPerRow:1920*4},[1920,1080]);
     const timed=async count=>{
      d.pushErrorScope('validation');const query=d.createQuerySet({type:'timestamp',count:2}),out=d.createBuffer({size:256,usage:GPUBufferUsage.QUERY_RESOLVE|GPUBufferUsage.COPY_SRC}),read=d.createBuffer({size:256,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ}),e=d.createCommandEncoder();
      e.beginComputePass({timestampWrites:{querySet:query,beginningOfPassWriteIndex:0}}).end();
      for(let i=0;i<count;i++)e.copyTextureToTexture({texture:i%2?b:a},{texture:i%2?a:b},[1920,1080]);
      e.beginComputePass({timestampWrites:{querySet:query,beginningOfPassWriteIndex:1}}).end();e.resolveQuerySet(query,0,2,out,0);e.copyBufferToBuffer(out,0,read,0,16);d.queue.submit([e.finish()]);await read.mapAsync(GPUMapMode.READ);const t=new BigUint64Array(read.getMappedRange(),0,2),ms=Number(t[1]-t[0])/1e6;read.unmap();read.destroy();out.destroy();query.destroy();const error=await d.popErrorScope();if(error)throw Error(error.message);if(count && ms<=0)throw Error('GPU copy timestamps did not advance');return ms;
     };
     const empty=[],copies=[];for(let i=0;i<5;i++){const base=await timed(0),batch=await timed(64);empty.push(base);copies.push((batch-base)/64);}
     a.destroy();b.destroy();copy={supported:true,copiesPerBatch:64,batches:5,msPerCopy:copies,emptyPassMs:empty};
    }finally{d.destroy();}
   }
   const errors=[...sack.renderer.errors],guarded=sack.renderer.guardedFrames,ordinary=sack.renderer.ordinaryFrames;sack.close();return {latency,copy,errors,guarded,ordinary};
  })()`);
  assert.deepEqual(result.errors,[]);runs.push({sample:sample+1,...result});console.log(JSON.stringify(runs.at(-1)));
 });
 const result={method:'Three fresh profiles, 200 frames per mode in each, ordered always-validate, same-submit copy, direct; step to next requested canvas-capture VideoFrame availability. This is a browser presentation proxy, not a physical display measurement. Copy GPU timestamps bracket 64 alternating RGBA8 copies, subtract the empty-pass baseline, five batches per profile.',runs};writeFileSync(resolve('.scratch/presentation-times.json'),JSON.stringify(result,null,2));
}finally{await new Promise(r=>server.close(r));}
