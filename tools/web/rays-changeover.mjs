// Functional screenshots and actual uniform snapshots, without timing claims.
// node tools/web/rays-changeover.mjs BACKGROUND_RAY_DELIVERY OUTPUT
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
const [delivery,destination]=process.argv.slice(2);assert(delivery&&destination,'need delivery and output');
const fault=process.argv.includes('--break-source')?'mirror_scene_cs':process.argv.includes('--break-history')?'mirror_scene_history_cs':'';
const root=resolve(delivery),out=resolve(destination);mkdirSync(out,{recursive:true});
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gltf':'model/gltf+json'};
const server=createServer((req,res)=>{try{
 const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));let bytes=readFileSync(path);
 if(name==='/wgpu.mjs'){
  let text=bytes.toString(),seam='state.pass.dispatchWorkgroups(...w);';assert(text.includes(seam));
  if(fault){
   // Mutate the real upload before WebGPU receives it, not just the observed proof row.
   const upload='const upload = this.upload(data, GPUBufferUsage.COPY_SRC | GPUBufferUsage.UNIFORM);';assert(text.includes(upload));
   text=text.replace(upload,`{const uniforms=new Map();let entry='';for(let i=0;i<stream.length;){const op=stream[i++],n=stream[i++],w=stream.subarray(i,i+n);i+=n;if(op===4&&w[0]===2)uniforms.set(w[1],w[2]);if(op===19)entry=this.object(w[0],6).vs.entry;if(op===20&&entry===${JSON.stringify(fault)}){const slot=entry==='mirror_scene_cs'?3:1,offset=uniforms.get(slot)+(slot===3?16:0);new DataView(data.buffer,data.byteOffset+offset,4).setFloat32(0,99,true);}}}${upload}`);
  }
  text=text.replace(seam,`if(state.pipeline.vs.entry.startsWith('mirror_scene')){const entry=state.pipeline.vs.entry,u=state.stages[2].uniforms.get(entry==='mirror_scene_cs'?3:1),v=new DataView(data.buffer,data.byteOffset+u.offset,u.size);this.sceneProof||=[];if(this.sceneProof.length<1024)this.sceneProof.push({entry,seen:v.getFloat32(entry==='mirror_scene_cs'?16:0,true),frame:window.sack.frames});}state.pass.dispatchWorkgroups(...w);`);
  bytes=Buffer.from(text);
 }
 res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(){
 let host;Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const imports=h.imports;h.imports=function(...args){const result=Reflect.apply(imports,this,args),r=this.renderer;
  if(!r.changeoverObserved){r.changeoverObserved=true;const original=r.notePresentation;r.notePresentation=function(finished,frame){Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
   const entries=[...frame.pipelines].map(p=>p.vs?.entry||p.fs?.entry);
   if(frame.basic){this.firstProofGame??=performance.now();if(entries.includes('mirror_scene_cs')&&!this.firstProofScene){this.firstProofScene=performance.now();host.pagePaused=true;}}
  });};}
  return result;
 };}});
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(c,expression){const end=Date.now()+65000;while(!await c.evaluate(expression)){const s=await c.evaluate('({stopped:window.sack?.stopped,problems:window.sack?.problems||[],gpu:window.sack?.renderer?.errors||[]})');assert(!s.stopped&&!s.problems.length&&!s.gpu.length,JSON.stringify(s));assert(Date.now()<end,'changeover timeout');await wait(30);}}
async function picture(c,name,save=true){
 await c.evaluate('sack.renderer.presented');
 const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');if(save)writeFileSync(join(out,name+'.png'),bytes);
 const p=decodePNG(bytes);let colourful=0,light=0;
 for(let y=100;y<170;y++)for(let x=180;x<300;x++){const i=(y*p.width+x)*4,r=p.pixels[i],b=p.pixels[i+2];light+=Math.max(r,b);if(Math.max(r,b)>100&&Math.abs(r-b)>50)colourful++;}
 return {name,colourful,meanBright:light/(120*70),...(save?{picture:name+'.png'}:{})};
}
try{await withEdge(async c=>{
 c.timeoutMs=65000;await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})()`});
 await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});
 await until(c,'Boolean(window.sack?.renderer?.firstProofGame)');await c.evaluate("document.querySelector('#page-menu').style.visibility='hidden'");
 const before=await picture(c,'screen');assert(before.colourful<100,'first game picture did not use Screen');
 await wait(4000);const middle=await picture(c,'compiling');assert(middle.colourful<100,'scene finished before the pending-picture check');
 await until(c,'Boolean(window.sack?.renderer?.firstProofScene&&sack.pagePaused)');
 const frames=[await picture(c,'scene-0')];
 for(let i=1;i<=32;i++){
  await c.evaluate('sack.pagePaused=false;sack.step();sack.settled().finally(()=>sack.pagePaused=true)');
  frames.push(await picture(c,'scene-'+i,[1,2,4,8,16,32].includes(i)));
 }
 const proof=await c.evaluate('({uniforms:sack.renderer.sceneProof,problems:sack.problems,gpu:sack.renderer.errors,firstGameMs:sack.renderer.firstProofGame,firstSceneMs:sack.renderer.firstProofScene})');
 writeFileSync(join(out,'changeover.json'),JSON.stringify({status:'INCOMPLETE',fault,before,middle,frames,...proof},null,2));
 assert.deepEqual(proof.problems,[]);assert.deepEqual(proof.gpu,[]);assert.deepEqual(c.errors,[]);
 for(const entry of ['mirror_scene_cs','mirror_scene_history_cs']){
  const rows=proof.uniforms.filter(r=>r.entry===entry);assert(rows.length>1,entry+' did not execute');
  const firstFrame=rows[0].frame;assert(rows.filter(r=>r.frame===firstFrame).every(r=>r.seen===0),entry+' accepted pre-changeover history');assert(rows.some(r=>r.seen>1),entry+' never resumes valid history');
 }
 const settled=frames.at(-1);assert(settled.colourful>1500,'hidden wall did not appear');
 assert(frames.every(f=>f.meanBright<=settled.meanBright*1.10+1),'changeover flashed above the settled reflected light');
 writeFileSync(join(out,'changeover.json'),JSON.stringify({status:'PASS',method:'Fresh muted Edge, ordinary live loop. Freeze immediately after first scene-ray picture, then draw 32 controlled live pictures. Inspect actual dispatched uniform data, not source text. Screenshots perturb timing; no timing claim.',before,middle,frames,...proof},null,2));
 console.log(JSON.stringify({status:'PASS',before,middle,first:frames[0],settled,maxMean:Math.max(...frames.map(f=>f.meanBright)),firstHistory:proof.uniforms.filter(r=>r.entry==='mirror_scene_history_cs').slice(0,2)}));await c.evaluate('sack.close()');
});}finally{await new Promise(r=>server.close(r));}
