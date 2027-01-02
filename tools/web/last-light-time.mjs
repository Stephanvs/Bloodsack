// Run through swarm/card.py. The optional timestamp feature is requested only by this diagnostic.
// node tools/web/last-light-time.mjs DELIVERY REFERENCES REPORT.json --startup|--frames [--case NAME]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {withEdge} from './edge.mjs';
import {installFrameCost} from './frame-cost-page.mjs';

const args=process.argv.slice(2),caseAt=args.indexOf('--case'),selected=caseAt<0?null:args[caseAt+1];
if(caseAt>=0)args.splice(caseAt,2);
const frames=args.includes('--frames'),startup=args.includes('--startup');
const [delivery,references,destination]=args.filter(a=>!a.startsWith('--'));
assert(delivery&&references&&destination&&frames!==startup,'need delivery, references, report and exactly one mode');
const root=resolve(delivery),native=resolve(references),samples=[];
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,reference=name.startsWith('/reference/'),base=reference?native:root;
  const path=resolve(base,name==='/'?'index.html':decodeURIComponent(reference?name.slice(11):name.slice(1)));
  assert(path.startsWith(base+sep));let bytes=readFileSync(path);
  if(startup&&name==='/wgpu.mjs'){
    const seam='state.pass.dispatchWorkgroups(...w);';assert(bytes.toString().includes(seam));
    bytes=Buffer.from(bytes.toString().replace(seam,"if(state.pipeline.vs.entry==='open_frame_cs')this.effectsReadyFrame=true;"+seam));
  }
  res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'public,max-age=3600'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));

function observe(){
  const trace=window.lastLightTiming={pipelines:[],cpu:[]};let host;
  for(const name of ['createComputePipeline','createRenderPipeline','createComputePipelineAsync','createRenderPipelineAsync']){
    const original=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){
      const row={method:name,entry:(d.compute||d.fragment||d.vertex).entryPoint,start:performance.now()};trace.pipelines.push(row);
      const result=Reflect.apply(original,this,[d]);row.returned=performance.now();
      if(result?.then)result.then(()=>{row.finished=performance.now();},e=>{row.error=String(e);});else row.finished=row.returned;
      return result;
    };
  }
  Object.defineProperty(window,'sack',{get:()=>host,set(h){
    host=h;const step=h.step;h.step=function(...args){const start=performance.now();try{return Reflect.apply(step,this,args);}finally{if(trace.cpuActive)trace.cpu.push(performance.now()-start);}};
    const imports=h.imports;h.imports=function(...args){
      const result=Reflect.apply(imports,this,args),r=this.renderer;
      if(!r.timeObserved){r.timeObserved=true;const original=r.notePresentation;r.notePresentation=function(finished,frame){
        Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
          if(!frame.basic)return;trace.firstGame??=this.firstGamePictureMs;
          const entries=[...frame.pipelines].map(p=>p.fs?.entry||p.vs.entry);
          if(entries.includes('direct_fs'))trace.firstLight??=performance.now();
          if(entries.includes('compose_fs'))trace.firstFull??=performance.now();
          if(entries.includes('compose_fs')&&entries.includes('direct_fs')&&entries.includes('liquid_sea_fs')&&this.effectsReadyFrame)trace.ready??=performance.now();
        });
      };}
      return result;
    };
  }});
}
const facts=`({wasmBytes:sack.wasmBytes,quality:sack.sceneQuality,adapter:{vendor:sack.renderer.adapter.info.vendor,architecture:sack.renderer.adapter.info.architecture,device:sack.renderer.adapter.info.device,description:sack.renderer.adapter.info.description},features:[...sack.renderer.device.features],gpuErrors:sack.renderer.errors,problems:sack.problems,picture:[sack.canvas.width,sack.canvas.height]})`;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const source=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
const hashes=Object.fromEntries(['game.wasm','host.mjs','wgpu.mjs'].map(file=>[file,createHash('sha256').update(readFileSync(resolve(root,file))).digest('hex')]));
const write=()=>writeFileSync(destination,JSON.stringify({status:'INCOMPLETE',mode:startup?'startup':'frames',source,hashes,samples},null,2));
try{
  await withEdge(async c=>{
    c.timeoutMs=150000;
    await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
    await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`${frames?'('+installFrameCost.toString()+')();':''}(${observe.toString()})();`});
    for(const label of startup?['cold','warm']:(selected?[selected]:['day','rain','dusk','night'])){
      await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=4${frames?'&manual':''}`});
      await c.evaluate('new Promise((resolve,reject)=>{const end=performance.now()+90000;const f=()=>window.sack?.ready?resolve(true):performance.now()>end?reject(Error("open timeout")):setTimeout(f,20);f();})');
      await c.evaluate("sack.setQuality('native')");
      let row;
      if(startup){
        const end=Date.now()+120000;
        while(!await c.evaluate('Boolean(lastLightTiming.ready)')){
          const state=await c.evaluate(facts);assert.deepEqual(state.gpuErrors,[]);assert.deepEqual(state.problems,[]);
          assert(Date.now()<end,'live readiness timeout');await wait(30);
        }
        row=await c.evaluate(`({...lastLightTiming,...${facts}})`);
      }else{
        const restored=await c.evaluate(`(async()=>{const bytes=new Uint8Array(await(await fetch('/reference/${label}.sack')).arrayBuffer());return sack.withBytes([bytes],(p,n)=>sack.exports.sack_web_continue(sack.id,p,n));})()`);assert.equal(restored,1);
        row=await c.evaluate(`(async()=>{
          sack.pagePaused=false;const trace=lastLightTiming,end=performance.now()+120000;
          do{sack.step(0n);await sack.settled();await sack.renderer.presented;if(performance.now()>end)throw Error('readiness timeout');await new Promise(r=>setTimeout(r,16));}
          while(!sack.renderer.lastSubmittedFrame?.basic||![...sack.renderer.lastSubmittedFrame.pipelines].some(p=>p.fs?.entry==='compose_fs'));
          for(let i=0;i<209;i++){sack.step(i<179?0n:16666667n);await sack.settled();await sack.renderer.presented;}
          if(!sack.renderer.lastSubmittedFrame.direct)throw Error('steady direct presentation required');
          if(!sack.renderer.device.features.has('timestamp-query'))throw Error('hardware timestamp-query is required');
          frameCost.prepare(sack);
          const before=trace.pipelines.length;trace.cpuActive=true;
          for(let i=0;i<120;i++){sack.step(16666667n);await sack.settled();await sack.renderer.presented;if(!sack.renderer.lastSubmittedFrame?.direct||!sack.renderer.lastSubmittedFrame.basic)throw Error('CPU sample was not a complete direct picture');}
          trace.cpuActive=false;
          frameCost.count=Number.MAX_SAFE_INTEGER;frameCost.gpuOn=true;frameCost.running=true;
          for(let i=0;i<60;i++){sack.step(16666667n);await sack.settled();await sack.renderer.presented;if(!sack.renderer.lastSubmittedFrame?.direct||!sack.renderer.lastSubmittedFrame.basic)throw Error('GPU sample was not a complete direct picture');}
          frameCost.running=false;const gpu=await frameCost.finish();
          if(gpu.gpuSkipped||gpu.gpu.length!==60||gpu.submissions.some(n=>n<1)||gpu.gpu.some(n=>!Number.isFinite(n)||n<=0))throw Error('missing hardware timestamp sample');
          const backgroundPrograms=trace.pipelines.slice(before);
          if(backgroundPrograms.some(p=>!p.method.endsWith('Async')))throw Error('running frame created a synchronous pipeline: '+JSON.stringify(backgroundPrograms));
          frameCost.close();
          return {cpu_ms:trace.cpu,backgroundPrograms,gpu_ms:gpu.gpu,gpu_submissions:gpu.submissions,pipelines:trace.pipelines,...${facts}};
        })()`);
      }
      const state=await c.evaluate(facts);assert.deepEqual(state.gpuErrors,[]);assert.deepEqual(state.problems,[]);assert.deepEqual(c.errors,[]);
      assert.deepEqual(state.picture,[1280,720]);
      samples.push({case:label,...row});write();console.log(JSON.stringify({case:label,firstGame:row.firstGame,ready:row.ready,cpuSamples:row.cpu_ms?.length,gpuSamples:row.gpu_ms?.length}));
      await c.evaluate('sack.close()');
    }
  });
  writeFileSync(destination,JSON.stringify({status:'PASS',mode:startup?'startup':'frames',source,hashes,method:startup?'1280x720 ordinary live loop. Fresh muted Edge profile then same-profile warm HTTP-cache visit; system and driver caches retained. GPU completion marks first game picture and combined Dynamic, atmosphere, sea and learned-bank readiness. Pipeline promise spans include scheduling. No GPU readbacks or screenshots.':'1280x720 native scene quality, ordinary staged snapshot restore. Warm 180 full zero-time frames and 30 fixed steps, then take 120 CPU samples with no timestamp writes, then 60 GPU samples with timestamp-query explicitly enabled. CPU is synchronous game/update/render/submit time; queue idle is outside it. The existing frame-cost-page timestamp ring brackets complete submitted command lists, including their transfers, with empty compute-pass timestamps. Queue waits and query readback are outside the GPU interval; canvas presentation and scan-out are not measured. No GPU-wall-wait substitution. All sampled pictures must be complete and use direct presentation, with no synchronous pipeline creation. Optional asynchronous catalogue requests continue normally and are recorded, including their CPU polling in the running-frame costs. Diagnostic query instrumentation is absent from ordinary delivery.',samples},null,2));
}finally{await new Promise(r=>server.close(r));}


