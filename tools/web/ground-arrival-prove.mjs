// Hold real material completions; first pictures must use each layer's own mean.
// node tools/web/ground-arrival-prove.mjs DELIVERY OUTPUT [--keys LP] [--baseline] [--play]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
const [delivery,destination]=process.argv.slice(2),root=resolve(delivery),out=resolve(destination);
const baseline=process.argv.includes('--baseline'),play=process.argv.includes('--play');
const keyAt=process.argv.indexOf('--keys'),keys=keyAt<0?'':process.argv[keyAt+1];
assert(/^[A-Z]*$/.test(keys));mkdirSync(out,{recursive:true});
const detailed=['ground_layer_fs','ground_top_layer_fs','ground_pages_layer_fs','ground_pages_top_layer_fs'];
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
  let bytes=readFileSync(path);
  if(name==='/wgpu.mjs'){
    const source=bytes.toString(),seam='this.groups(state);';assert(source.includes(seam));
    bytes=Buffer.from(source.replaceAll(seam,`if(state.pipeline.fs?.entry?.startsWith('ground_')&&state.pipeline.fs.entry!=='ground_data_fs'){
      const u=state.stages[1].uniforms.get(1);
      if(u){const nums=new Float32Array(data.buffer,data.byteOffset+u.offset,u.size/4);(this.terrainPackets??=[]).push({entry:state.pipeline.fs.entry,arrival:nums[40],tints:Array.from(nums.slice(52,84))});}
    }`+seam));
  }
  res.writeHead(200,{'Content-Type':{'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.png':'image/png'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const frames=[];
function difference(a,b){assert.equal(a.pixels.length,b.pixels.length);let max=0,over6=0,sum=0,brightness=0;for(let i=0;i<a.pixels.length;i+=4){let d=0;for(let k=0;k<3;k++){d=Math.max(d,Math.abs(a.pixels[i+k]-b.pixels[i+k]));brightness+=b.pixels[i+k]-a.pixels[i+k];}max=Math.max(max,d);over6+=d>6;sum+=d;}return{max,over6,meanMaxChannelDelta:sum/(a.width*a.height),meanChannelChange:brightness/(a.width*a.height*3),pixels:a.width*a.height};}
function changedPaths(a,b,path=''){if(JSON.stringify(a)===JSON.stringify(b))return[];if(a&&b&&typeof a==='object'&&typeof b==='object')return[...new Set([...Object.keys(a),...Object.keys(b)])].flatMap(k=>changedPaths(a[k],b[k],path+'.'+k));return[path];}
try{await withEdge(async c=>{
  c.timeoutMs=180000;
  await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
  await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(()=>{
    window.terrainHeld=[];window.terrainSynchronous=[];
    const sync=GPUDevice.prototype.createRenderPipeline;
    GPUDevice.prototype.createRenderPipeline=function(spec){if(${JSON.stringify(detailed)}.includes(spec.fragment?.entryPoint))terrainSynchronous.push(spec.fragment.entryPoint);return Reflect.apply(sync,this,[spec]);};
    const make=GPUDevice.prototype.createRenderPipelineAsync;
    GPUDevice.prototype.createRenderPipelineAsync=function(spec){
      const promise=Reflect.apply(make,this,[spec]),entry=spec.fragment?.entryPoint;
      if(!${JSON.stringify(detailed)}.includes(entry))return promise;
      const record={entry,ready:false};terrainHeld.push(record);
      return promise.then(pipeline=>{record.ready=true;return new Promise(resolve=>{record.release=()=>{record.released=true;resolve(pipeline)};});});
    };
  })()`});
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1${baseline?'&test-device=baseline':''}`});
  await c.evaluate("new Promise((r,j)=>{const end=performance.now()+120000;const f=()=>window.sack?.ready?r(true):performance.now()>end?j(Error('host open timeout')):setTimeout(f,20);f()})");
  await c.evaluate("sack.exports.sack_web_live_picture(sack.id,1);sack.setQuality('native');document.querySelector('#page-menu').style.visibility='hidden';document.querySelector('#status').style.display='none'");
  for(const key of keys)await c.evaluate(`sack.send({kind:'down',button:${JSON.stringify(key)}});sack.send({kind:'up',button:${JSON.stringify(key)}});sack.step();sack.settled()`);
  async function frame(redraw=true){
    return c.evaluate(`(async()=>{
      sack.renderer.terrainPackets=[];
      ${redraw?'sack.step(0n)':'sack.step()'};
      await sack.settled();await sack.renderer.presented;
      sack.inspect();const f=sack.renderer.lastSubmittedFrame;
      const otherPending=[...sack.renderer.pipelineCache].filter(([key,p])=>p.state==='pending'&&!JSON.parse(key)[2].some(s=>${JSON.stringify(detailed)}.includes(s[1]))).length;
      return{basic:!!f?.basic,packets:sack.renderer.terrainPackets,entries:[...new Set([...(f?.pipelines||[])].flatMap(p=>[p.vs?.entry,p.fs?.entry].filter(Boolean)))],otherPending,tick:sack.snapshot.tick,pictureFrame:sack.snapshot.engine.time.frame,problems:sack.problems,errors:sack.renderer.errors,failed:sack.failed,stopped:sack.stopped,synchronous:terrainSynchronous,held:terrainHeld.map(({entry,ready,released})=>({entry,ready,released:!!released}))};
    })()`);
  }
  let pending;const until=Date.now()+150000;
  for(;;){pending=await frame(false);assert.deepEqual(pending.synchronous,[]);if(pending.basic&&pending.packets.some(p=>p.entry.endsWith('_mean_fs')))break;assert(Date.now()<until,JSON.stringify(pending));await new Promise(r=>setTimeout(r,20));}
  assert(!pending.entries.some(e=>detailed.includes(e)));
  const first=pending;
  if(play){
    while(await c.evaluate('sack.snapshot.world.resources.front.page')==='Loading'){
      const f=await frame(false);assert(f.basic);frames.push({phase:'held-title-wait',...f});
      assert(Date.now()<until,'the title waited for held material programs');await new Promise(r=>setTimeout(r,20));
    }
    assert.equal(await c.evaluate('sack.snapshot.world.resources.front.page'),'Title');
    await c.evaluate("sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});");
  }
  for(let i=0;i<8;i++){const f=await frame(false);assert(f.basic);assert(f.packets.some(p=>p.entry.endsWith('_mean_fs')),JSON.stringify(f));frames.push({phase:'held-update',frame:i,...f});}
  if(play)assert.equal(await c.evaluate('sack.snapshot.world.resources.front.page'),'Play');
  assert(frames.at(-1).tick>first.tick,'the game did not advance while full material completions were held');
  for(;;){pending=await frame();if(pending.held.length>0&&pending.held.every(r=>r.ready))break;assert(Date.now()<until,'real material compilation timeout');await new Promise(r=>setTimeout(r,20));}
  // Keep unrelated sky arrival out of the material switch comparison.
  for(;;){pending=await frame();if(!pending.otherPending&&(!play||pending.entries.includes('compose_fs')))break;assert(Date.now()<until,'unrelated program readiness timeout');await new Promise(r=>setTimeout(r,20));}
  for(let i=0;i<180;i++)pending=await frame();
  const stableWorld='(()=>{const s=structuredClone(sack.inspect());s.engine.time.frame=0;if(s.world.resources.front?.ui?.state)s.world.resources.front.ui.state.frame=0;return JSON.stringify(s)})()';
  const world=await c.evaluate(stableWorld),firstPictureFrame=pending.pictureFrame;
  async function picture(name){
    await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');
    await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,name+'.png'),bytes);return decodePNG(bytes);
  }
  const control=await picture('mean-control');await frame();
  const before=await picture('mean'),controlDifference=difference(control,before);
  await c.evaluate('terrainHeld.forEach(r=>r.release());true');
  let switched;
  for(;;){switched=await frame();if(switched.packets.some(p=>detailed.includes(p.entry)))break;assert(Date.now()<until,'material switch timeout');}
  const packets=switched.packets.filter(p=>detailed.includes(p.entry));
  assert(packets.every(p=>p.arrival===0),'the first detailed frame must meet the mean exactly');
  const start=await picture('arrival-zero'),switchDifference=difference(before,start);
  assert(switchDifference.over6<=controlDifference.over6+Math.floor(switchDifference.pixels/1000),JSON.stringify({controlDifference,switchDifference}));
  assert(switchDifference.meanMaxChannelDelta<=controlDifference.meanMaxChannelDelta+0.1);
  assert(Math.abs(switchDifference.meanChannelChange)<=Math.abs(controlDifference.meanChannelChange)+0.1);
  frames.push({phase:'arrival-zero',...switched});
  let amount=0,final=switched;
  for(let i=0;i<40;i++){
    final=await frame();assert(final.basic);const ps=final.packets.filter(p=>detailed.includes(p.entry));assert(ps.length>0);assert(ps.every(p=>p.arrival>=amount));amount=Math.min(...ps.map(p=>p.arrival));frames.push({phase:'arrival',frame:i,...final});
    if(ps.every(p=>p.arrival===1))break;
    await new Promise(r=>setTimeout(r,12));
  }
  assert(final.packets.filter(p=>detailed.includes(p.entry)).every(p=>p.arrival===1),'material arrival did not finish');
  const after=await picture('full'),finalDifference=difference(before,after);
  if(first.packets.some(p=>p.tints.some((v,i)=>i%8===5&&v>0)))assert(finalDifference.over6>100,'textured relief must visibly replace its mean');
  const afterWorld=await c.evaluate(stableWorld);
  if(afterWorld!==world)console.log(JSON.stringify({event:'world-differences',paths:changedPaths(JSON.parse(world),JSON.parse(afterWorld)).slice(0,40)}));
  assert.equal(afterWorld,world,'material arrival changed the world or its game clock');
  assert(final.pictureFrame>firstPictureFrame,'picture frames did not continue during arrival');
  for(const f of frames){assert(f.basic&&!f.failed&&!f.stopped);assert.deepEqual(f.errors,[]);assert.deepEqual(f.synchronous,[]);const expected=baseline&&play?1:0;assert.equal(f.problems.length,expected);}
  assert.deepEqual(c.errors,[]);
  const report={status:'PASS',delivery,baseline,keys,play,first,controlDifference,switchDifference,finalDifference,pictureFrames:[firstPictureFrame,final.pictureFrame],presentationCounters:['engine.time.frame','world.resources.front.ui.state.frame'],frames};
  writeFileSync(join(out,'arrival.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({status:'PASS',baseline,keys,play,switchDifference,heldUpdateTicks:[first.tick,frames.findLast(f=>f.phase==='held-update').tick],arrivalFrames:frames.filter(f=>f.phase==='arrival').length}));
  await c.evaluate('sack.close()');
});}finally{await new Promise(r=>server.close(r));}
