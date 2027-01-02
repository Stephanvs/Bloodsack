// Matched frozen pictures of the title and a staged rough sea; no timing claim.
// node tools/web/sea-compile-pictures.mjs BEFORE AFTER ROUGH_BEFORE ROUGH_AFTER OUTPUT
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {createHash} from 'node:crypto';
import {withEdge,decodePNG} from './edge.mjs';
const [before,after,roughBefore,roughAfter,destination]=process.argv.slice(2);assert(destination);
const out=resolve(destination);mkdirSync(out,{recursive:true});let root;
const roughOnly=process.argv.includes('--rough-only');
const rows=roughOnly&&existsSync(join(out,'pictures.jsonl'))?readFileSync(join(out,'pictures.jsonl'),'utf8').trim().split('\n').map(s=>JSON.parse(s)).filter(r=>r.scene==='title'):[];
const hash=b=>createHash('sha256').update(b).digest('hex');
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
  let bytes=readFileSync(path);
  if(name==='/wgpu.mjs'){
    const source=bytes.toString(),seam='this.groups(state);';assert(source.includes(seam));
    bytes=Buffer.from(source.replaceAll(seam,`if(['rigid_vs','liquid_sea_vs'].includes(state.pipeline.vs?.entry)){
      const u=state.stages[0].uniforms.get(0);if(u)this.seaProofFrame=Array.from(new Float32Array(data.buffer,data.byteOffset+u.offset,u.size/4));
    }`+seam));
  }
  res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function difference(a,b){
  assert.equal(a.pixels.length,b.pixels.length);let max=0,over0=0,over6=0,sum=0;
  for(let i=0;i<a.pixels.length;i+=4){let d=0;for(let k=0;k<3;k++)d=Math.max(d,Math.abs(a.pixels[i+k]-b.pixels[i+k]));max=Math.max(max,d);over0+=d>0;over6+=d>6;sum+=d;}
  return{max,over0,over6,meanMaxChannelDelta:sum/(a.width*a.height),pixels:a.width*a.height};
}
function changedPaths(a,b,path=''){
  if(JSON.stringify(a)===JSON.stringify(b))return[];
  if(a&&b&&typeof a==='object'&&typeof b==='object')return[...new Set([...Object.keys(a),...Object.keys(b)])].flatMap(k=>changedPaths(a[k],b[k],path+'.'+k));
  return[path];
}
try{for(const [scene,deliveries]of (roughOnly?[]:[['title',[before,after]]]).concat([['rough-sea',[roughBefore,roughAfter]]])){
  const pictures=[],worlds=[],frames=[];
  for(const [index,delivery]of deliveries.entries()){
    const mode=index?'after':'before';root=resolve(delivery);
    await withEdge(async c=>{
      c.timeoutMs=180000;
      await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
      await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});
      await c.evaluate("new Promise((r,j)=>{const end=Date.now()+150000;const f=()=>window.sack?.ready?r(true):Date.now()>end?j(Error('host open timeout')):setTimeout(f,20);f()})");
      await c.evaluate("sack.setQuality('native');document.querySelector('#page-menu').style.visibility='hidden';true");
      // Exact manual pictures use the full material immediately and never run an arrival blend.
      const ready=await c.evaluate(`(async()=>{
        const end=Date.now()+150000;let last;
        do{sack.step(0n);await sack.settled();await sack.renderer.presented;sack.inspect();
          last=sack.renderer.lastSubmittedFrame;
          if(sack.problems.length||sack.renderer.errors.length)throw Error(JSON.stringify({problems:sack.problems,gpu:sack.renderer.errors}));
          if(Date.now()>end)throw Error('combined picture timeout');
          await new Promise(r=>setTimeout(r,16));
        }while(!last?.basic||sack.snapshot.world.resources.front.page!=='Title'||![...last.pipelines].some(p=>p.fs?.entry==='compose_fs'));
        return {frame:sack.renderer.seaProofFrame?.[118]};
      })()`);
      assert(ready.frame<512,JSON.stringify(ready));
      if(scene==='rough-sea')await c.evaluate("sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});sack.step(16666667n);sack.settled()");
      const facts=await c.evaluate(`(async()=>{
        while(sack.renderer.seaProofFrame?.[118]<512){sack.step(0n);await sack.settled();await sack.renderer.presented;}
        await sack.renderer.device.queue.onSubmittedWorkDone();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
        const world=structuredClone(sack.inspect());
        return{frame:sack.renderer.seaProofFrame,world,entries:[...sack.renderer.lastSubmittedFrame.pipelines].map(p=>p.fs?.entry||p.vs.entry),basic:sack.renderer.lastSubmittedFrame.basic,problems:sack.problems,gpu:sack.renderer.errors};
      })()`);
      assert.equal(facts.frame[118],512);assert(facts.basic);assert.deepEqual(facts.problems,[]);assert.deepEqual(facts.gpu,[]);assert.deepEqual(c.errors,[]);
      assert(facts.entries.includes('liquid_sea_horizon_fs')&&facts.entries.includes('liquid_sea_fs'));
      assert.equal(facts.world.world.resources.front.page,scene==='title'?'Title':'Play');
      const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');
      writeFileSync(join(out,scene+'-'+mode+'.png'),bytes);pictures.push(decodePNG(bytes));
      writeFileSync(join(out,scene+'-'+mode+'-world.json'),JSON.stringify(facts.world));
      worlds.push(facts.world);frames.push(facts.frame);
      rows.push({event:'picture',scene,mode,delivery:root,wasmSha256:hash(readFileSync(join(root,'game.wasm'))),pngSha256:hash(bytes),worldSha256:hash(JSON.stringify(facts.world)),...facts,world:undefined});
      await c.evaluate('sack.close()');
    });
  }
  assert.deepEqual(frames[0],frames[1],'the before/after camera and frame uniforms differ');
  const worldDifferences=changedPaths(...worlds);
  // `led` remembers the presentation frame of the page answer, not elapsed game time.
  assert.deepEqual(worldDifferences.filter(p=>!['.engine.time.frame','.world.resources.front.ui.state.frame','.world.resources.front.led'].includes(p)&&!/^\.world\.resources\.front\.ui\.state\.scrolls\.\d+\.seen$/.test(p)),[],'the game state or clock differs');
  const delta=difference(...pictures);rows.push({event:'comparison',scene,worldDifferences,...delta});
  writeFileSync(join(out,'pictures.jsonl'),rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
  console.log(JSON.stringify({scene,...delta}));assert(delta.over6<=Math.floor(delta.pixels/1000));
}}finally{await new Promise(r=>server.close(r));}
