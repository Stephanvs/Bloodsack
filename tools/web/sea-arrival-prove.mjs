// Hold the real detailed horizon; verify complete pictures and its exact fade endpoints.
// node tools/web/sea-arrival-prove.mjs DELIVERY OUTPUT
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
const [delivery,destination]=process.argv.slice(2),root=resolve(delivery),out=resolve(destination);mkdirSync(out,{recursive:true});
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));let bytes=readFileSync(path);
  if(name==='/wgpu.mjs'){
    const source=bytes.toString(),seam='this.groups(state);';assert(source.includes(seam));
    bytes=Buffer.from(source.replaceAll(seam,`if(['liquid_sea_mean_fs','liquid_sea_horizon_fs'].includes(state.pipeline.fs?.entry)){
      const u=state.stages[1].uniforms.get(2);if(u){const nums=new Float32Array(data.buffer,data.byteOffset+u.offset,u.size/4);(this.seaPackets??=[]).push({entry:state.pipeline.fs.entry,amount:nums[3]});}
    }`+seam));
  }
  res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const rows=[];
function difference(a,b){assert.equal(a.pixels.length,b.pixels.length);let max=0,over6=0,sum=0;for(let i=0;i<a.pixels.length;i+=4){let d=0;for(let k=0;k<3;k++)d=Math.max(d,Math.abs(a.pixels[i+k]-b.pixels[i+k]));max=Math.max(max,d);over6+=d>6;sum+=d;}return{max,over6,meanMaxChannelDelta:sum/(a.width*a.height),pixels:a.width*a.height};}
try{await withEdge(async c=>{
  c.timeoutMs=180000;
  await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
  await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(()=>{
    window.seaHeld=[];window.seaSynchronous=[];let host;
    const make=GPUDevice.prototype.createRenderPipelineAsync,sync=GPUDevice.prototype.createRenderPipeline;
    GPUDevice.prototype.createRenderPipeline=function(spec){if(spec.fragment?.entryPoint==='liquid_sea_horizon_fs')seaSynchronous.push(spec.fragment.entryPoint);return Reflect.apply(sync,this,[spec]);};
    GPUDevice.prototype.createRenderPipelineAsync=function(spec){const promise=Reflect.apply(make,this,[spec]);if(spec.fragment?.entryPoint!=='liquid_sea_horizon_fs')return promise;
      const row={entry:spec.fragment.entryPoint,ready:false};seaHeld.push(row);return promise.then(p=>{row.ready=true;return new Promise(r=>row.release=()=>{row.released=true;r(p);});});};
    Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const imports=h.imports;h.imports=function(...args){const result=Reflect.apply(imports,this,args),now=result.env.sack_wgpu_now;result.env.sack_wgpu_now=()=>window.seaClock===undefined?now():BigInt(window.seaClock);return result;};}});
  })()`});
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});
  await c.evaluate("new Promise((r,j)=>{const end=Date.now()+150000;const f=()=>window.sack?.ready?r(true):Date.now()>end?j(Error('host open timeout')):setTimeout(f,20);f()})");
  await c.evaluate("sack.exports.sack_web_live_picture(sack.id,1);sack.setQuality('native');document.querySelector('#page-menu').style.visibility='hidden';true");
  async function frame(elapsed='0n'){
    const row=await c.evaluate(`(async()=>{sack.renderer.seaPackets=[];sack.step(${elapsed});await sack.settled();await sack.renderer.presented;const world=sack.inspect(),f=sack.renderer.lastSubmittedFrame;
      return{basic:!!f?.basic,page:world.world.resources.front.page,tick:world.tick,pictureFrame:world.engine.time.frame,packets:sack.renderer.seaPackets,entries:[...(f?.pipelines||[])].map(p=>p.fs?.entry||p.vs.entry),pending:[...sack.renderer.pipelineCache].filter(([key,p])=>p.state==='pending'&&!JSON.parse(key)[2].some(s=>s[1]==='liquid_sea_horizon_fs')).length,held:seaHeld.map(({entry,ready,released})=>({entry,ready,released:!!released})),synchronous:seaSynchronous,problems:sack.problems,gpu:sack.renderer.errors};})()`);
    assert.deepEqual(row.problems,[]);assert.deepEqual(row.gpu,[]);assert.deepEqual(row.synchronous,[]);rows.push({event:'frame',...row});return row;
  }
  async function picture(name){await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,name+'.png'),bytes);return decodePNG(bytes);}
  const deadline=Date.now()+150000;let row;
  do{row=await frame('16666667n');assert(Date.now()<deadline,'plain-horizon title timeout');await new Promise(r=>setTimeout(r,16));}while(!row.basic||row.page!=='Title');
  assert(row.packets.some(p=>p.entry==='liquid_sea_mean_fs'));
  await picture('title-held');
  await c.evaluate("sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});true");
  const firstTick=row.tick;
  for(let i=0;i<8;i++){row=await frame('16666667n');assert(row.basic);}
  assert.equal(row.page,'Play');assert(row.tick>firstTick);
  do{row=await frame();assert(Date.now()<deadline,'unrelated preparation timeout');await new Promise(r=>setTimeout(r,16));}while(row.pending||!row.entries.includes('compose_fs')||!row.held.length||!row.held.every(p=>p.ready));
  for(let i=0;i<180;i++)row=await frame();
  const worldExpression='(()=>{const s=structuredClone(sack.inspect());s.engine.time.frame=0;s.world.resources.front.ui.state.frame=0;return JSON.stringify(s)})()';
  const world=await c.evaluate(worldExpression);
  // Only the driver's presentation clock is controlled; real compilation and game frames are unchanged.
  await c.evaluate('seaClock=1000000000000;true');
  const control=await picture('mean-control');await frame();const mean=await picture('mean');
  const controlDelta=difference(control,mean);
  await c.evaluate('seaHeld.forEach(p=>p.release());true');
  do{row=await frame();assert(Date.now()<deadline,'horizon release timeout');}while(!row.packets.some(p=>p.entry==='liquid_sea_horizon_fs'));
  assert(row.packets.every(p=>p.amount===0));
  const zero=await picture('fade-0'),switchDelta=difference(mean,zero);
  assert(switchDelta.over6<=controlDelta.over6+Math.floor(switchDelta.pixels/1000));
  assert(switchDelta.meanMaxChannelDelta<=controlDelta.meanMaxChannelDelta+0.1);
  await c.evaluate('seaClock+=150000000;true');row=await frame();assert(row.packets.every(p=>p.amount===0.5));const middle=await picture('fade-50');
  await c.evaluate('seaClock+=150000000;true');row=await frame();assert(row.packets.every(p=>p.amount===1));const full=await picture('fade-100');
  assert.equal(await c.evaluate(worldExpression),world,'horizon arrival changed the world or its game clock');assert.deepEqual(c.errors,[]);
  rows.push({event:'result',status:'PASS',method:'Actual asynchronous horizon completion held; ordinary player frames reach title and Play. Then zero-time frames preserve the world. The driver presentation clock selects 0/150/300ms fade points. GPU completion and two compositor frames precede each picture.',heldTick:firstTick,playTick:row.tick,controlDelta,switchDelta,meanToMiddle:difference(mean,middle),meanToFull:difference(mean,full)});
  writeFileSync(join(out,'arrival.jsonl'),rows.map(r=>JSON.stringify(r)).join('\n')+'\n');console.log(JSON.stringify(rows.at(-1)));await c.evaluate('sack.close()');
});}finally{await new Promise(r=>server.close(r));}
