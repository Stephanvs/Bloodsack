// Fresh muted Edge: execute software scene rays, verify four-storage fallback, then recover both devices.
// node tools/web/rays-prove.mjs DELIVERY OUTPUT [--break-rays]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';

const [delivery,output]=process.argv.slice(2);assert(delivery&&output,'need DELIVERY OUTPUT');
const root=resolve(delivery),out=resolve(output),broken=process.argv.includes('--break-rays');mkdirSync(out,{recursive:true});
let profile='full';
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gltf':'model/gltf+json'};
const server=createServer((req,res)=>{try{
 const name=new URL(req.url,'http://localhost').pathname;
 const path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
 let bytes=readFileSync(path);
 if(name==='/wgpu.mjs'){
  let s=bytes.toString();
  if(profile==='core'){const seam='optional.filter(f => adapter.features.has(f))';assert(s.includes(seam));s=s.replace(seam,'[]');}
  // Count submitted dispatches, not merely prepared variants or registry strings.
  const seam='state.pass.dispatchWorkgroups(...w);';assert(s.includes(seam));
  s=s.replace(seam,`this.proofDispatches ||= {};const entry=state.pipeline.vs.entry;this.proofDispatches[entry]=(this.proofDispatches[entry]||0)+1;${broken?"if(!entry.startsWith('mirror_scene'))":""}state.pass.dispatchWorkgroups(...w);`);
  bytes=Buffer.from(s);
 }
 res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const inspect=`(()=>{const h=sack,r=h.renderer;return {ready:h.ready,stopped:h.stopped,basic:r.lastSubmittedFrame?.basic,problems:h.problems,gpu:r.errors,models:h.modelReports.size,wasmBytes:h.wasmBytes,features:[...r.device.features],limits:{textures:r.device.limits.maxStorageTexturesPerShaderStage,buffers:r.device.limits.maxStorageBuffersPerShaderStage},dispatches:r.proofDispatches||{},frames:h.frames,recoveries:h.recoveries.length,message:document.querySelector('#message-text')?.textContent,pending:r.pending.size,tickets:[...(r.pipelineCache?.values()||[])].map(t=>({state:t.state,error:t.error,demanded:t.demanded})),shaders:[...r.objects.values()].filter(o=>o.kind===4).map(o=>o.entry)};})()`;
const pause=ms=>new Promise(r=>setTimeout(r,ms));
function healthy(s,c){assert(!s.stopped&&s.basic,JSON.stringify(s));assert.deepEqual(s.problems,[]);assert.deepEqual(s.gpu,[]);assert.deepEqual(c.errors,[]);}
async function picture(c,name){
 await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');await c.evaluate('sack.renderer.presented');
 const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,name+'.png'),bytes);
 const p=decodePNG(bytes);let colourful=0,light=0;
 for(let y=100;y<170;y++)for(let x=180;x<300;x++){const i=(y*p.width+x)*4,r=p.pixels[i],b=p.pixels[i+2];light+=Math.max(r,b);if(Math.max(r,b)>100&&Math.abs(r-b)>50)colourful++;}
 return {colourful,meanBright:light/(120*70),picture:name+'.png'};
}
const rows=[];
try{await withEdge(async c=>{
 c.timeoutMs=65000; // Exact manual pictures may synchronously finish a cold scene program.
 await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
 for(profile of ['full','core','baseline']){
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute${profile==='baseline'?'&test-device=baseline':''}`});
  let state,ready=false;
  for(let k=0;k<750;k++){
   state=await c.evaluate('window.sack?.renderer?'+inspect+':null');
   if(state?.ready){await c.evaluate('sack.step();sack.settled()');state=await c.evaluate(inspect);}
   if(state?.stopped||state?.gpu?.length)throw Error(JSON.stringify(state));
   if(state?.basic&&state.models===3){ready=true;break;}await pause(40);
  }
  assert(ready,'fixture did not load: '+JSON.stringify(state));
  await c.evaluate("document.querySelector('#page-menu').style.visibility='hidden'");
  for(let k=0;k<64;k++)await c.evaluate('sack.step();sack.settled()');
  state=await c.evaluate(inspect);healthy(state,c);
  const image=await picture(c,profile);console.log(JSON.stringify({profile,...image,dispatches:state.dispatches}));
  if(profile==='baseline'){
   assert.equal(state.limits.textures,4);assert.deepEqual(state.features.filter(f=>f!=='core-features-and-limits'),[]);
   assert(!state.dispatches.mirror_scene_cs&&!state.dispatches.mirror_scene_history_cs,'baseline joined scene rays');
   assert(image.colourful<100,'baseline unexpectedly sees the hidden wall');
  }else{
   assert(state.limits.textures>=6);assert(state.dispatches.mirror_scene_cs>0&&state.dispatches.mirror_scene_history_cs>0,'scene variant did not execute');
   assert(image.colourful>1500,'hidden wall did not appear in the mirror');
   if(profile==='core')assert.deepEqual(state.features.filter(f=>f!=='core-features-and-limits'),[]);
  }
  const before=await c.evaluate('sack.inspect();sack.snapshotText');
  await c.evaluate('sack.renderer.device.destroy();true');
  const end=Date.now()+30000;let recovered;
  do{await pause(60);recovered=await c.evaluate(inspect);if(recovered.stopped)throw Error(JSON.stringify(recovered));if(recovered.recoveries===1&&recovered.models===3&&recovered.basic)break;}while(Date.now()<end);
  assert(recovered.recoveries===1&&recovered.basic,'recovery did not complete');
  assert.equal(await c.evaluate('sack.inspect();sack.snapshotText'),before,'device recovery advanced the game');
  for(let k=0;k<32;k++)await c.evaluate('sack.step();sack.settled()');
  recovered=await c.evaluate(inspect);healthy(recovered,c);const after=await picture(c,profile+'-recovered');
  if(profile!=='baseline')assert(after.colourful>1500,'hidden wall was lost after recovery');
  rows.push({profile,...state,...image,recovered:{...recovered,...after}});writeFileSync(join(out,'rays.json'),JSON.stringify({status:'INCOMPLETE',rows},null,2));
  await c.evaluate('sack.close()');
 }
});writeFileSync(join(out,'rays.json'),JSON.stringify({status:'PASS',method:'Fresh muted headless Edge; 480x270; full, no optional features with full limits, and default four-storage device; recovery of each. Software tree traversal in shaders, not hardware ray tracing. Not a physical phone.',rows},null,2));console.log(JSON.stringify({status:'PASS',rows:rows.map(r=>({profile:r.profile,colourful:r.colourful,dispatches:r.dispatches,recovery:true}))}));
}finally{await new Promise(r=>server.close(r));}
