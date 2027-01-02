// Deterministic manual replay through the normal host, plus optional paced cache/recovery stress.
// node tools/web/frame-pictures.mjs DELIVERY BEFORE_MODULE OUTPUT [--play] [--baseline] [--stress|--recover]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,extname,sep} from 'node:path';
import {createHash} from 'node:crypto';
import {withEdge,decodePNG} from './edge.mjs';
import {snapshotFrameState} from './frame-state.mjs';
const [delivery,beforeFile,destination]=process.argv.slice(2),root=resolve(delivery),output=resolve(destination);
const play=process.argv.includes('--play'),baseline=process.argv.includes('--baseline'),stress=process.argv.includes('--stress'),recover=process.argv.includes('--recover');
assert(!(stress&&recover),'Run stress and recovery separately to keep scheduler turns short');
const sources={old:readFileSync(beforeFile),new:readFileSync(new URL('../../engine/web/wgpu.mjs',import.meta.url))};
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gltf':'model/gltf+json','.png':'image/png'};
const server=createServer((req,res)=>{try{
  if(new URL(req.url,'http://localhost').pathname==='/old-code.mjs')return res.writeHead(200,{'Content-Type':'text/javascript'}).end(sources.old);
  const parts=decodeURIComponent(new URL(req.url,'http://localhost').pathname).split('/').filter(Boolean),variant=parts.shift();assert(sources[variant]);
  const name=parts.join('/')||'index.html';if(name==='wgpu.mjs')return res.writeHead(200,{'Content-Type':'text/javascript'}).end(sources[variant]);
  const path=resolve(root,name);assert(path.startsWith(root+sep));res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(readFileSync(path));
}catch(error){res.writeHead(404).end(String(error));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));mkdirSync(dirname(output),{recursive:true});
const hash=bytes=>createHash('sha256').update(bytes).digest('hex'),rows=[];let deviceReport;
try{
  await withEdge(async c=>{
    const variant='new';c.timeoutMs=240000;
    await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/new/?mute&seed=1${baseline?'&test-device=baseline':''}`});
    await c.evaluate(`(async()=>{
      const end=performance.now()+180000;let stable=0,n=-1;
      for(;;){
        const h=window.sack,r=h?.renderer,cache=r?.pipelineCache;
        if(h?.failed||h?.stopped||r?.errors.length||performance.now()>end)throw Error('fixture did not prepare');
        if(h?.ready&&r.lastSubmittedFrame?.basic&&!r.lastSubmittedFrame.guarded&&cache?.size===n&&![...cache.values()].some(t=>t.state==='pending')){if(!stable)stable=performance.now();if(performance.now()-stable>3000)break;}else{stable=0;n=cache?.size;}
        await new Promise(r=>setTimeout(r,25));
      }
      cancelAnimationFrame(sack.animation);await sack.settled();cancelAnimationFrame(sack.animation);sack.setQuality('native');
      for(const node of document.querySelectorAll('body *'))if(node!==sack.canvas&&!node.contains(sack.canvas))node.style.visibility='hidden';
    })()`);
    if(play)await c.evaluate("sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});");
    await c.evaluate(`(async()=>{for(let i=0;i<60;i++){await new Promise(requestAnimationFrame);sack.step(16666667n);await sack.settled();await sack.renderer.device.queue.onSubmittedWorkDone();}sack.inspect();if(${play}&&sack.snapshot.world.resources.front.page!=='Play')throw Error('fixture is not in Play');sack.exports.sack_web_live_picture(sack.id,0);if(!sack.exports.sack_web_redraw(sack.id))throw Error('exact warm redraw failed');await sack.settled();await sack.renderer.device.queue.onSubmittedWorkDone();})()`);
    deviceReport=await c.evaluate('({request:sack.renderer.deviceRequest,features:[...sack.renderer.device.features],buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage,textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage})');
    if(baseline){assert.equal(deviceReport.buffers,8);assert.equal(deviceReport.textures,4);assert.deepEqual(deviceReport.request.requiredFeatures,[]);}
    const row={variant,hash:hash(sources.new)};
    if(!stress&&!recover){
      const meta=await c.evaluate(`(async()=>{window.pictureVariants={old:(await import('/old-code.mjs')).WebGPUHost.prototype,new:(await import('/new/wgpu.mjs')).WebGPUHost.prototype};window.pictureState=await (${snapshotFrameState.toString()})(sack);return pictureState.meta;})()`);
      let first;
      for(const [index,which]of ['old','old','new'].entries()){
        await c.evaluate(`(async()=>{await pictureState.restore();Object.setPrototypeOf(sack.renderer,pictureVariants.${which});if(!sack.exports.sack_web_redraw(sack.id))throw Error('cached replay failed');await sack.settled();await sack.renderer.device.queue.onSubmittedWorkDone();if(sack.renderer.errors.length||sack.problems.length||!pictureState.unchanged())throw Error('cached replay changed state or failed');})()`);
        await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
        const png=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64'),decoded=decodePNG(png);
        writeFileSync(output.replace(/\.json$/,`-${which}-${index}.png`),png);
        rows.push({variant:which,control:index===1,picture:hash(png),pixels:hash(decoded.pixels),size:[decoded.width,decoded.height],snapshot:meta});
        if(first){assert.equal(decoded.pixels.compare(first),0,index===1?'old/old control differs':'old/new pictures differ');}else first=decoded.pixels;
      }
      await c.evaluate('Object.setPrototypeOf(sack.renderer,pictureVariants.new);pictureState.close()');
    }
    if(stress){
      row.trace=await c.evaluate(`(async()=>{
        const trace=[],sizes=[[320,180],[640,360],[480,270]];let changes=0;
        sack.inspect();let shown=sack.snapshot.world.resources.shown;
        for(let cycle=1;cycle<=100;cycle++){
          for(let index=0;index<3;index++){
            const [w,h]=sizes[index];sack.canvas.style.width=w+'px';sack.canvas.style.height=h+'px';
            if(index<2){sack.send({kind:'down',button:'H'});sack.send({kind:'up',button:'H'});}
            for(let frame=0;frame<12;frame++){await new Promise(requestAnimationFrame);sack.step(0n);await sack.settled();await sack.renderer.device.queue.onSubmittedWorkDone();}
            if(sack.canvas.width!==w||sack.canvas.height!==h||!sack.renderer.lastSubmittedFrame?.basic)throw Error('resized picture is incomplete');
            sack.inspect();if(index<2){if(sack.snapshot.world.resources.shown===shown)throw Error('scene toggle did not take effect');changes++;}else if(sack.snapshot.world.resources.shown!==shown)throw Error('scene changed without its toggle');shown=sack.snapshot.world.resources.shown;
          }
          if(cycle%10===0){if(sack.problems.length||sack.renderer.errors.length)throw Error(JSON.stringify({problems:sack.problems,errors:sack.renderer.errors,frames:sack.frames,paused:sack.pagePaused,stopped:sack.stopped,last:sack.renderer.lastSubmittedFrame&&{basic:sack.renderer.lastSubmittedFrame.basic,surface:!!sack.renderer.lastSubmittedFrame.surface,pipelines:[...sack.renderer.lastSubmittedFrame.pipelines].map(p=>p.vs.entry)},pending:[...(sack.renderer.pipelineCache?.values()||[])].filter(p=>p.state==='pending').length}));trace.push({cycle,...sack.renderer.cacheReport(),objects:sack.renderer.objects.size});}
        }
        if(changes!==200)throw Error('missing scene changes');return trace;
      })()`);
      const last=row.trace.slice(-5);for(const key of ['pipelines','groups','layouts','views','arenaBuffers','objects'])assert.equal(new Set(last.map(r=>r[key])).size,1,`cache grew or changed at stable checkpoints: ${key}`);
      row.stress={frames:3600,resizes:300,sceneChanges:200};
    }
    if(recover){
      row.recovery=await c.evaluate(`(async()=>{
        sack.inspect();const saved=sack.snapshotText,old=sack.renderer;old.device.destroy();
        const end=performance.now()+180000;
        while(sack.renderer===old||sack.recovery){if(sack.failed||sack.stopped||performance.now()>end)throw Error('device did not recover');await new Promise(r=>setTimeout(r,25));}
        await sack.settled();await sack.renderer.device.queue.onSubmittedWorkDone();sack.inspect();
        if(sack.snapshotText!==saved||sack.problems.length||sack.renderer.errors.length||!sack.renderer.lastSubmittedFrame?.basic)throw Error(JSON.stringify({same:sack.snapshotText===saved,problems:sack.problems,errors:sack.renderer.errors}));
        const retired=old.cacheReport();if(retired.groups||retired.pipelines||retired.views||retired.arenaBuffers||old.objects.size)throw Error('lost device retained resources');
        return{sameWorld:true,cache:sack.renderer.cacheReport(),retired,attempts:sack.recoveries};
      })()`);
      await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
      const png=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64'),decoded=decodePNG(png),colours=new Set();
      for(let i=0;i<decoded.pixels.length;i+=4)colours.add(decoded.pixels.readUInt32LE(i));
      assert(colours.size>64,'recovered canvas is blank');
      writeFileSync(output.replace(/\.json$/,'.png'),png);
      row.recovery.picture={sha256:hash(png),pixels:hash(decoded.pixels),size:[decoded.width,decoded.height],colours:colours.size};
    }
    assert.deepEqual(c.errors,[]);if(stress||recover){rows.push(row);await c.evaluate('sack.close()');}
  });
  const result={status:'PASS',baseline,device:deviceReport,hashes:{before:hash(sources.old),candidate:hash(sources.new)},wasm:hash(readFileSync(resolve(root,'game.wasm'))),rows};writeFileSync(output,JSON.stringify(result)+'\n');
  console.log(JSON.stringify(result));
}finally{await new Promise(r=>server.close(r));}
