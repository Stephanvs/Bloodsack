// Same game, renderer, GPU device and card turn. Only host methods change between paired CPU windows.
// node tools/web/frame-paired.mjs DELIVERY BEFORE_MODULE OUTPUT WIDTH HEIGHT [--play] [--reverse] [--baseline]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,extname,sep} from 'node:path';
import {cpus} from 'node:os';
import {createHash} from 'node:crypto';
import {withEdge} from './edge.mjs';
import {installFrameCost} from './frame-cost-page.mjs';
import {installFrameCounts} from './frame-counts.mjs';
const [delivery,beforeFile,destination,wide,tall]=process.argv.slice(2),root=resolve(delivery),output=resolve(destination),width=Number(wide),height=Number(tall);
assert(beforeFile&&destination&&width&&height);
const both=process.argv.includes('--both');assert(!both||!process.argv.includes('--play'));
const repeatedAt=process.argv.indexOf('--pairs'),pairs=repeatedAt<0?1:Number(process.argv[repeatedAt+1]);assert(Number.isInteger(pairs)&&pairs>=1&&pairs<=3);
const baseline=process.argv.includes('--baseline'),play=process.argv.includes('--play'),reverse=process.argv.includes('--reverse');
const candidate=readFileSync(new URL('../../engine/web/wgpu.mjs',import.meta.url)),before=readFileSync(beforeFile);
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gltf':'model/gltf+json','.png':'image/png'};
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname;
  if(name==='/wgpu.mjs'||name==='/before.mjs')return res.writeHead(200,{'Content-Type':'text/javascript'}).end(name==='/wgpu.mjs'?candidate:before);
  const path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
  res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(readFileSync(path));
}catch(error){res.writeHead(404).end(String(error));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const load=()=>cpus().reduce((s,c)=>{s.idle+=c.times.idle;s.total+=Object.values(c.times).reduce((a,b)=>a+b,0);return s;},{idle:0,total:0});
try{await withEdge(async c=>{
  c.timeoutMs=180000;await c.call('Performance.enable');
  await c.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
  await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${installFrameCost.toString()})();(${installFrameCounts.toString()})();`});
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1${baseline?'&test-device=baseline':''}`});
  const ready=await c.evaluate(`(async()=>{
    const until=performance.now()+150000;let stable=0,programs=-1;
    for(;;){
      const h=window.sack,r=h?.renderer,cache=r?.pipelineCache;
      if(h?.stopped||h?.failed||r?.errors.length||performance.now()>until)throw Error(JSON.stringify({message:document.querySelector('#message-text')?.textContent,problems:h?.problems,gpu:r?.errors}));
      if(h?.ready&&r.lastSubmittedFrame?.basic&&!r.lastSubmittedFrame.guarded&&cache?.size===programs&&![...cache.values()].some(t=>t.state==='pending')){if(!stable)stable=performance.now();if(performance.now()-stable>3000)break;}else{programs=cache?.size;stable=0;}
      await new Promise(r=>setTimeout(r,50));
    }
    sack.setQuality('native');document.querySelector('#page-menu').style.visibility='hidden';await frameCost.stop();frameCost.prepare(sack);
    window.frameVariants={old:(await import('/before.mjs')).WebGPUHost.prototype,new:(await import('/wgpu.mjs')).WebGPUHost.prototype};
    return{features:[...sack.renderer.device.features],limits:{textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,colourBytes:sack.renderer.device.limits.maxColorAttachmentBytesPerSample,buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage}};
  })()`);
  if(play)await c.evaluate("sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});");
  const rows=[];
  const sizes=both?(reverse?[[1920,1080],[1280,720]]:[[1280,720],[1920,1080]]):[[width,height]];
  for(const [measureWidth,measureHeight]of sizes){
    if(both||measureWidth!==width||measureHeight!==height){await c.call('Emulation.setDeviceMetricsOverride',{width:measureWidth,height:measureHeight,deviceScaleFactor:1,mobile:false});await c.evaluate('sack.resize()');}
  // Warm both implementations within the same one-second budget as the first comparison.
  for(const variant of ['old','new'])await c.evaluate(`Object.setPrototypeOf(sack.renderer,frameVariants.${variant});frameCost.run(30,false)`);
  const metrics=async()=>Object.fromEntries((await c.call('Performance.getMetrics')).metrics.map(x=>[x.name,x.value]));
  for(let pair=0;pair<pairs;pair++)for(const variant of (reverse!==!!(pair%2))?['new','old']:['old','new']){
    if(play&&pair>0&&variant===((reverse!==!!(pair%2))?'new':'old'))await c.evaluate(`(async()=>{
      for(let i=0;i<30;i++){sack.inspect();if(sack.snapshot.world.resources.front.page==='End')break;await frameCost.run(30,false);}
      sack.inspect();if(sack.snapshot.world.resources.front.page!=='End')throw Error('game did not reach its authored restart page');
      sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});await frameCost.run(30,false);sack.inspect();
      if(sack.snapshot.world.resources.front.page!=='Play')throw Error('authored Play again did not restart');
    })()`);
    await c.evaluate(`Object.setPrototypeOf(sack.renderer,frameVariants.${variant});frameCounts.reset(sack)`);
    const cpuBefore=load(),a=await metrics();
    await c.evaluate('frameCost.run(60,false)');
    const b=await metrics(),cpuAfter=load();
    const data=await c.evaluate(`(async()=>{const frames=await frameCost.finish();sack.inspect();return{...frames,counts:frameCounts.result(),frameCounts:frameCounts.frames(),canvas:[sack.canvas.width,sack.canvas.height],origin:performance.timeOrigin,world:sack.snapshot.world,tick:sack.snapshot.tick,cache:sack.renderer.cacheReport?.(),pipelines:[...new Set([...sack.renderer.lastSubmittedFrame.pipelines].flatMap(p=>[p.vs?.entry,p.fs?.entry].filter(Boolean)))]};})()`);
    assert.deepEqual(data.canvas,[measureWidth,measureHeight]);assert.equal(data.frameCounts.length,60);
    assert(!data.failed&&!data.stopped);assert.deepEqual(data.errors,[]);assert.deepEqual(data.problems,[]);assert.equal(data.samples.length,60);assert(data.samples.every(s=>s.basic&&!s.guarded));
    if(play)assert.equal(data.world.resources.front.page,'Play');
    rows.push({variant,pair,width:measureWidth,height:measureHeight,...data,pageMs:(b.TaskDuration-a.TaskDuration)*1000/60,scriptMs:(b.ScriptDuration-a.ScriptDuration)*1000/60,cpuLoad:100*(1-(cpuAfter.idle-cpuBefore.idle)/(cpuAfter.total-cpuBefore.total))});
  }
  }
  assert.deepEqual(c.errors,[]);
  const result={status:'PASS',width,height,baseline,ready,order:rows.map(r=>r.variant),hashes:{before:hash(before),candidate:hash(candidate),wasm:hash(readFileSync(resolve(root,'game.wasm')))},rows};
  mkdirSync(dirname(output),{recursive:true});writeFileSync(output,JSON.stringify(result)+'\n');
  console.log(JSON.stringify({status:'PASS',width,height,rows:rows.map(r=>({variant:r.variant,pageMs:r.pageMs,cpuLoad:r.cpuLoad,counts:r.counts,cache:r.cache}))}));
  await c.evaluate('Object.setPrototypeOf(sack.renderer,frameVariants.new);frameCost.close();sack.close()');
});}finally{await new Promise(r=>server.close(r));}
