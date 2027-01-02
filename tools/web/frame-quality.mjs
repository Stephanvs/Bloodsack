// Count Full resolution and Save power on one normal sea game and device.
// node tools/web/frame-quality.mjs DELIVERY OUTPUT WIDTH HEIGHT
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,extname,sep} from 'node:path';
import {cpus} from 'node:os';
import {createHash} from 'node:crypto';
import {withEdge} from './edge.mjs';
import {installFrameCost} from './frame-cost-page.mjs';
import {installFrameCounts} from './frame-counts.mjs';
const [delivery,destination,wide,tall]=process.argv.slice(2),root=resolve(delivery),output=resolve(destination),width=Number(wide),height=Number(tall);
assert(width&&height);
const candidate=readFileSync(new URL('../../engine/web/wgpu.mjs',import.meta.url));
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gltf':'model/gltf+json','.png':'image/png'};
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname;
  if(name==='/wgpu.mjs')return res.writeHead(200,{'Content-Type':'text/javascript'}).end(candidate);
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
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});
  const ready=await c.evaluate(`(async()=>{
    const until=performance.now()+150000;let stable=0,n=-1;
    for(;;){
      const h=window.sack,r=h?.renderer,cache=r?.pipelineCache;
      if(h?.stopped||h?.failed||r?.errors.length||performance.now()>until)throw Error('fixture did not prepare');
      if(h?.ready&&r.lastSubmittedFrame?.basic&&!r.lastSubmittedFrame.guarded&&cache?.size===n&&![...cache.values()].some(t=>t.state==='pending')){if(!stable)stable=performance.now();if(performance.now()-stable>3000)break;}else{n=cache?.size;stable=0;}
      await new Promise(r=>setTimeout(r,50));
    }
    sack.setQuality('native');document.querySelector('#page-menu').style.visibility='hidden';await frameCost.stop();frameCost.prepare(sack);
    return{features:[...sack.renderer.device.features],limits:{textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,colourBytes:sack.renderer.device.limits.maxColorAttachmentBytesPerSample}};
  })()`);
  const metrics=async()=>Object.fromEntries((await c.call('Performance.getMetrics')).metrics.map(x=>[x.name,x.value]));
  const rows=[];
  for(let pair=0;pair<3;pair++)for(const quality of pair%2?['fast','native']:['native','fast']){
    await c.evaluate(`sack.setQuality('${quality}');frameCost.run(60,false)`);
    await c.evaluate('frameCounts.reset(sack)');const cpuBefore=load(),a=await metrics();
    await c.evaluate('frameCost.run(60,false)');const b=await metrics(),cpuAfter=load();
    const data=await c.evaluate(`(async()=>{const frames=await frameCost.finish();sack.inspect();return{...frames,counts:frameCounts.result(),frameCounts:frameCounts.frames(),canvas:[sack.canvas.width,sack.canvas.height],origin:performance.timeOrigin,world:sack.snapshot.world,tick:sack.snapshot.tick,quality:sack.sceneQuality,pipelines:[...new Set([...sack.renderer.lastSubmittedFrame.pipelines].flatMap(p=>[p.vs?.entry,p.fs?.entry].filter(Boolean)))]};})()`);
    assert.deepEqual(data.canvas,[width,height]);assert.equal(data.frameCounts.length,60);
    assert(!data.failed&&!data.stopped);assert.deepEqual(data.errors,[]);assert.deepEqual(data.problems,[]);assert.equal(data.samples.length,60);assert(data.samples.every(s=>s.basic&&!s.guarded));
    // This fixture must retain the selected quality through its loan callback.
    const size=quality==='fast'?[Math.round(width*.5),Math.round(height*.5)]:[width,height];
    assert.equal(data.counts['solidPixels:'+size.join('x')],60,'the game replaced the requested quality');
    rows.push({pair,choice:quality,width,height,...data,pageMs:(b.TaskDuration-a.TaskDuration)*1000/60,scriptMs:(b.ScriptDuration-a.ScriptDuration)*1000/60,cpuLoad:100*(1-(cpuAfter.idle-cpuBefore.idle)/(cpuAfter.total-cpuBefore.total))});
  }
  assert.deepEqual(c.errors,[]);
  const result={status:'PASS',ready,hashes:{candidate:hash(candidate),wasm:hash(readFileSync(resolve(root,'game.wasm')))},rows};
  mkdirSync(dirname(output),{recursive:true});writeFileSync(output,JSON.stringify(result)+'\n');
  console.log(JSON.stringify({status:'PASS',rows:rows.map(r=>({pair:r.pair,quality:r.choice,pageMs:r.pageMs,cpuLoad:r.cpuLoad,counts:r.counts}))}));
  await c.evaluate('frameCost.close();sack.close()');
});}finally{await new Promise(r=>server.close(r));}
