// One fresh Edge profile. Run through card.py, alternating with native.
// node tools/web/frame-cost.mjs DELIVERY OUTPUT WIDTH HEIGHT [--baseline] [--rays] [--play] [--both]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep,dirname} from 'node:path';
import {withEdge} from './edge.mjs';
import {installFrameCost} from './frame-cost-page.mjs';
import {profileFrameCost} from './frame-profile-page.mjs';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {cpus} from 'node:os';
const [delivery,destination,widthArg,heightArg]=process.argv.slice(2);
assert(delivery&&destination&&widthArg&&heightArg,'need delivery, output, width and height');
const root=resolve(delivery),output=resolve(destination),width=Number(widthArg),height=Number(heightArg),baseline=process.argv.includes('--baseline'),rays=process.argv.includes('--rays'),play=process.argv.includes('--play');
const both=process.argv.includes('--both');assert(!both||!play,'playing starters use one short interval before the authored end page');
const profile=process.argv.includes('--profile');
const keyAt=process.argv.indexOf('--key'),key=keyAt<0?null:process.argv[keyAt+1];
assert(key===null||/^[A-Z]$/.test(key),'--key needs one uppercase author button');
const requireAt=process.argv.indexOf('--require'),required=requireAt<0?[]:process.argv[requireAt+1].split(',');
mkdirSync(dirname(output),{recursive:true});
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gltf':'model/gltf+json','.png':'image/png'};
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
  const bytes=readFileSync(path);
  res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{await withEdge(async c=>{
  c.timeoutMs=180000;
  await c.call('Performance.enable');
  await c.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
  await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${installFrameCost.toString()})()`});
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1${baseline?'&test-device=baseline':''}`});
  const ready=await c.evaluate(`(async()=>{
    const until=performance.now()+150000;let stable=0,programs=-1;
    for(;;){
      if(window.sack?.stopped||window.sack?.failed||window.sack?.renderer?.errors.length||performance.now()>until)throw Error(JSON.stringify({message:document.querySelector('#message-text')?.textContent,problems:window.sack?.problems,gpu:window.sack?.renderer?.errors}));
      const r=window.sack?.renderer,cache=r?.pipelineCache;
      const full=window.sack?.ready&&r.lastSubmittedFrame?.basic&&!r.lastSubmittedFrame.guarded&&(!${rays}||[...r.lastSubmittedFrame.pipelines].some(p=>p.vs.entry==='mirror_scene_cs'));
      if(full&&cache?.size===programs&&![...cache.values()].some(t=>t.state==='pending')){if(!stable)stable=performance.now();if(performance.now()-stable>3000)break;}else{programs=cache?.size;stable=0;}
      await new Promise(r=>setTimeout(r,50));
    }
    sack.setQuality('native');document.querySelector('#page-menu').style.visibility='hidden';
    await frameCost.stop();frameCost.prepare(sack);
    return{features:[...sack.renderer.device.features],requests:frameCost.requests,limits:{textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,colourBytes:sack.renderer.device.limits.maxColorAttachmentBytesPerSample,buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage},report:sack.renderer.deviceReport};
  })()`);
  if(key)await c.evaluate(`(async()=>{
    sack.send({kind:'down',button:${JSON.stringify(key)}});sack.send({kind:'up',button:${JSON.stringify(key)}});
    const until=performance.now()+150000;
    do{sack.step(0n);await sack.settled();if(performance.now()>until)throw Error('setup key readiness timeout');await new Promise(r=>setTimeout(r,20));}
    while(!sack.renderer.lastSubmittedFrame?.basic||[...sack.renderer.pipelineCache.values()].some(t=>t.state==='pending'));
  })()`);
  for(const [wide,tall] of both?[[1280,720],[1920,1080]]:[[width,height]]){
  if(wide!==width||tall!==height){await c.call('Emulation.setDeviceMetricsOverride',{width:wide,height:tall,deviceScaleFactor:1,mobile:false});await c.evaluate('sack.resize()');}
  if(play)await c.evaluate("sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});");
  await c.evaluate('frameCost.run(60,false)');
  if(profile){
    await c.evaluate(`window.frameAttribution=(${profileFrameCost.toString()})(sack)`);
    await c.call('Profiler.enable');await c.call('Profiler.setSamplingInterval',{interval:1000});await c.call('Profiler.start');
  }
  const metrics=async()=>Object.fromEntries((await c.call('Performance.getMetrics')).metrics.map(x=>[x.name,x.value]));
  const load=()=>cpus().reduce((s,c)=>{s.idle+=c.times.idle;s.total+=Object.values(c.times).reduce((a,b)=>a+b,0);return s;},{idle:0,total:0});
  const cpuBefore=load(),before=await metrics();
  await c.evaluate('frameCost.run(60,false)');
  const after=await metrics(),cpuAfter=load(),cpu=await c.evaluate('frameCost.finish()');
  let attribution,cpuProfile;
  if(profile){
    cpuProfile=(await c.call('Profiler.stop')).profile;
    attribution=await c.evaluate('(()=>{const result={calls:frameAttribution.result(),commands:frameAttribution.commands()};frameAttribution.close();return result;})()');
    const path=(both?output.replace(/\.json$/,`-${wide}x${tall}`):output.replace(/\.json$/,''))+'.cpuprofile';
    writeFileSync(path,JSON.stringify(cpuProfile));
  }
  await c.evaluate('frameCost.run(60,true)');
  const gpu=await c.evaluate('frameCost.finish()');
  const picture=await c.evaluate(`(()=>{sack.inspect();return{origin:performance.timeOrigin,world:sack.snapshot.world,tick:sack.snapshot.tick,quality:sack.sceneQuality,canvas:[sack.canvas.width,sack.canvas.height],pipelines:[...new Set([...sack.renderer.lastSubmittedFrame.pipelines].flatMap(p=>[p.vs?.entry,p.fs?.entry].filter(Boolean)))]}})()`);
  for(const p of [cpu,gpu]){assert(!p.failed&&!p.stopped);assert.deepEqual(p.errors,[]);assert.deepEqual(p.problems,[]);assert(p.samples.every(s=>s.basic),'measured a loading or partial picture');}
  assert.deepEqual(c.errors,[]);
  if(rays)assert(picture.pipelines.includes('mirror_scene_cs'),'rays did not change over');
  if(play)assert.equal(picture.world.resources.front.page,'Play','the starter reached an author page during measurement');
  for(const name of required)assert(picture.pipelines.some(p=>p.startsWith(name)),`missing actual ${name} work`);
  if(ready.features.includes('timestamp-query')){assert.equal(gpu.gpu.length,60);assert.equal(gpu.gpuSkipped,0,'timestamp ring lost a submission');assert(gpu.submissions.every(n=>n>0),'timestamp ring lost a frame');}
  const hashes=Object.fromEntries(['game.wasm','host.mjs','wgpu.mjs'].map(f=>[f,createHash('sha256').update(readFileSync(join(root,f))).digest('hex')]));
  assert.deepEqual(picture.canvas,[wide,tall]);
  const result={status:'PASS',source:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),hashes,width:wide,height:tall,baseline,setupKey:key,ready,cpu,gpu,picture,...(profile?{instrumented:true,attribution}:{}),cpuLoadPercent:100*(1-(cpuAfter.idle-cpuBefore.idle)/(cpuAfter.total-cpuBefore.total)),taskMsPerFrame:(after.TaskDuration-before.TaskDuration)*1000/cpu.samples.length,scriptMsPerFrame:(after.ScriptDuration-before.ScriptDuration)*1000/cpu.samples.length,layoutMsPerFrame:((after.LayoutDuration-before.LayoutDuration)+(after.RecalcStyleDuration-before.RecalcStyleDuration))*1000/cpu.samples.length};
  writeFileSync(both?output.replace(/\.json$/,`-${wide}x${tall}.json`):output,JSON.stringify(result,null,2));
  const median=xs=>xs.toSorted((a,b)=>a-b)[Math.floor(xs.length/2)];
  console.log(JSON.stringify({status:'PASS',size:`${wide}x${tall}`,baseline,pageTask:result.taskMsPerFrame,stepMedian:median(cpu.samples.map(s=>s.cpu)),gpuMedian:gpu.gpu.length?median(gpu.gpu):null,guarded:cpu.samples.filter(s=>s.guarded).length}));
  }
  await c.evaluate('frameCost.close();sack.close()');
});}finally{await new Promise(r=>server.close(r));}
