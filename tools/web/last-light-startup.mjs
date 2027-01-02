// Diagnostic timeline; run through card.py after collecting uninstrumented startup numbers.
// node tools/web/last-light-startup.mjs DELIVERY REGISTRY.blood REPORT.json
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';
const [delivery,registry,destination]=process.argv.slice(2);assert(delivery&&registry&&destination);
const root=resolve(delivery),samples=[],families={};mkdirSync(dirname(resolve(destination)),{recursive:true});
for(const m of readFileSync(registry,'utf8').matchAll(/^\s*"([^"]+)"\s*=>\s*\(("(?:[^"\\]|\\.)*")/gm)){
  const code=JSON.parse(m[2]),family=m[1].split('.')[0];
  for(const entry of code.matchAll(/@(?:compute|fragment|vertex)[\s\S]*?\bfn\s+(\w+)/g)){
    families[entry[1]]??=[];if(!families[entry[1]].includes(family))families[entry[1]].push(family);
  }
}
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
  res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'public,max-age=3600'}).end(readFileSync(path));
}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));

function observe(families){
  const trace=window.startupTimeline={spans:[],pipelines:[],modules:[],dom:[],pictures:[],longTasks:[],widgets:[]},now=()=>performance.now();let host;
  const span=(kind,details={})=>{const row={kind,start:now(),...details};trace.spans.push(row);return row;};
  const finish=(row,value)=>{row.returned=now();if(value?.then)value.then(()=>row.finished=now(),e=>{row.finished=now();row.error=String(e);});else row.finished=row.returned;return value;};
  for(const [owner,name] of [[GPU.prototype,'requestAdapter'],[GPUAdapter.prototype,'requestDevice']]){
    const fn=owner[name];owner[name]=function(...args){const row=span(name);return finish(row,Reflect.apply(fn,this,args));};
  }
  const instantiate=WebAssembly.instantiate;
  WebAssembly.instantiate=async function(...args){
    const row=span('wasm instantiate',{bytes:args[0].byteLength});const result=await Reflect.apply(instantiate,this,args);finish(row,result);
    const exports={...result.instance.exports};
    for(const name of ['__wasm_call_ctors','sack_web_open'])if(exports[name]){
      const fn=exports[name];exports[name]=function(...args){const row=span(name);return finish(row,Reflect.apply(fn,this,args));};
    }
    return {...result,instance:{exports}};
  };
  const module=GPUDevice.prototype.createShaderModule;
  GPUDevice.prototype.createShaderModule=function(d){
    const row=span('shader module',{entry:d.label,chars:d.code.length,families:families[d.label]||['host']});trace.modules.push(row);
    return finish(row,Reflect.apply(module,this,[d]));
  };
  for(const name of ['createRenderPipeline','createComputePipeline','createRenderPipelineAsync','createComputePipelineAsync']){
    const fn=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){
      const entry=(d.fragment||d.compute||d.vertex).entryPoint,row=span(name,{entry,vertex:d.vertex?.entryPoint,families:families[entry]||['host'],preparing:host?.renderer.preparing});trace.pipelines.push(row);
      return finish(row,Reflect.apply(fn,this,[d]));
    };
  }
  Object.defineProperty(window,'sack',{get:()=>host,set(h){
    host=h;const load=h.load;h.load=function(...args){const row=span('host load');return finish(row,Reflect.apply(load,this,args));};
    const imports=h.imports;h.imports=function(...args){
      const result=Reflect.apply(imports,this,args),env=result.env,r=this.renderer;
      for(const name of ['sack_wgpu_create'])if(env[name]){const fn=env[name];env[name]=(...args)=>{
        if(args[1]<4||args[1]>6)return fn(...args);const row=span('GPU import create',{objectKind:args[1]});return finish(row,fn(...args));
      };}
      const message=env.sack_web_message;env.sack_web_message=(kind,p,n)=>{
        const value=message(kind,p,n);
        if(kind===15){const text=this.text(p,n);if(trace.waitingFor!==text){trace.waitingFor=text;trace.spans.push({kind:'waiting for',start:now(),text});}}
        return value;
      };
      if(!r.timelineObserved){r.timelineObserved=true;const original=r.notePresentation;let previous='';
        r.notePresentation=function(finished,frame){
          Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
            const entries=[...frame.pipelines].map(p=>p.fs?.entry||p.vs.entry),key=JSON.stringify([frame.basic,entries]);
            if(key!==previous){trace.pictures.push({at:now(),basic:frame.basic,entries});previous=key;}
            trace.firstCanvas??=now();if(!frame.basic)trace.firstLoadingCanvas??=now();
            if(frame.basic)trace.firstGame??=this.firstGamePictureMs;
            if(entries.includes('direct_fs'))trace.firstDynamic??=now();
            if(entries.includes('compose_fs'))trace.firstAir??=now();
            if(entries.includes('liquid_sea_fs'))trace.firstSea??=now();
            if(entries.includes('open_frame_cs'))trace.firstScenery??=now();
            if(frame.basic&&h.widgets?.some(w=>w.label==='Play'&&w.enabled))trace.firstTitle??=now();
          });
        };
      }
      return result;
    };
  }});
  const dom=()=>{
    const status=document.querySelector('#status'),message=document.querySelector('#message'),text=document.querySelector('#message-text');
    const row={status:status&&!status.hidden?status.textContent:'',message:message&&!message.hidden?text?.textContent:''},key=JSON.stringify(row);
    if(trace.dom.at(-1)?.key!==key)trace.dom.push({at:now(),key,...row});
  };
  addEventListener('DOMContentLoaded',()=>{dom();new MutationObserver(dom).observe(document.body,{subtree:true,childList:true,attributes:true,characterData:true});});
  try{new PerformanceObserver(list=>trace.longTasks.push(...list.getEntries().map(e=>({start:e.startTime,ms:e.duration})))).observe({type:'longtask',buffered:true});}catch{}
}
try{await withEdge(async(c,browser)=>{
  c.timeoutMs=150000;await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
  await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})(${JSON.stringify(families)})`});
  for(const cache of ['cold','warm']){
    const processCPU=[];let sampling=false;
    const sampleCPU=async()=>{if(sampling)return;sampling=true;try{const p=await browser.call('SystemInfo.getProcessInfo');processCPU.push({epoch:Date.now(),processes:p.processInfo});}finally{sampling=false;}};
    await sampleCPU();const timer=setInterval(()=>{void sampleCPU();},500);
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=4`});
    const end=Date.now()+120000;let inspected=false,lastInspection=0,lastProgress=0;
    while(!await c.evaluate('Boolean(window.startupTimeline?.firstAir&&startupTimeline.firstDynamic&&startupTimeline.firstSea&&startupTimeline.firstTitle)')){
      const state=await c.evaluate('({ready:window.sack?.ready,problems:window.sack?.problems||[],gpu:window.sack?.renderer?.errors||[]})');assert.deepEqual(state.problems,[]);assert.deepEqual(state.gpu,[]);
      if(state.ready&&Date.now()-lastInspection>400){await c.evaluate("sack.setQuality('native');sack.inspect();true");lastInspection=Date.now();inspected=true;}
      if(Date.now()-lastProgress>5000){
        const progress=await c.evaluate('(()=>{const t=window.startupTimeline;return t?{firstGame:t.firstGame,firstTitle:t.firstTitle,firstAir:t.firstAir,firstDynamic:t.firstDynamic,firstSea:t.firstSea,firstScenery:t.firstScenery,requests:t.pipelines.length,pending:[...(window.sack?.renderer?.pipelineCache?.values()||[])].filter(p=>p.state==="pending").length,entries:t.pictures.at(-1)?.entries}:{};})()');
        console.log(JSON.stringify({cache,progress}));lastProgress=Date.now();
      }
      if(Date.now()>=end){writeFileSync(destination.replace(/\.json$/,'')+'-failed.json',JSON.stringify(await c.evaluate('({...startupTimeline,problems:sack.problems,gpu:sack.renderer.errors})')));assert.fail('startup timeline timeout');}
      await new Promise(r=>setTimeout(r,50));
    }
    let catalogue;
    if(!process.argv.includes('--no-catalogue')){
      const end=Date.now()+170000;let stable=Date.now(),programs=-1;
      do{
        catalogue=await c.evaluate('({at:performance.now(),programs:startupTimeline.pipelines.length,pending:[...sack.renderer.pipelineCache.values()].filter(p=>p.state==="pending").length})');
        if(catalogue.pending||catalogue.programs!==programs){stable=Date.now();programs=catalogue.programs;}
        if(Date.now()>end){catalogue.censored=true;break;}
        await new Promise(r=>setTimeout(r,100));
      }while(Date.now()-stable<4000);
    }
    // A paused title may declare an idle effect bank without advancing or drawing its particles.
    // Bounded demand requests continue over successive frames, so only quiescence proves the whole bank finished.
    await c.evaluate('(()=>{const t=startupTimeline,rows=t.pipelines.filter(p=>p.families.includes("vfx"));if(rows.length&&rows.every(p=>p.finished&&!p.error))t.firstSceneryPrepared=Math.max(...rows.map(p=>p.finished));true;})()');
    await sampleCPU();clearInterval(timer);
    const row=await c.evaluate('({...startupTimeline,timeOrigin:performance.timeOrigin,paint:performance.getEntriesByType("paint").map(p=>({name:p.name,at:p.startTime})),resources:performance.getEntriesByType("resource").map(r=>({name:new URL(r.name).pathname,start:r.startTime,end:r.responseEnd,transfer:r.transferSize,body:r.encodedBodySize})),problems:sack.problems,gpu:sack.renderer.errors,wasmBytes:sack.wasmBytes})');
    samples.push({cache,inspected,catalogue,processCPU:processCPU.map(p=>({...p,at:p.epoch-row.timeOrigin})),...row});writeFileSync(destination,JSON.stringify({status:'INCOMPLETE',samples},null,2));
    const stem=destination.replace(/\.json$/,'')+'-'+cache;writeFileSync(stem+'.png',Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64'));
    console.log(JSON.stringify({cache,firstCanvas:row.firstCanvas,firstLoadingCanvas:row.firstLoadingCanvas,firstTitle:row.firstTitle,firstGame:row.firstGame,firstDynamic:row.firstDynamic,firstAir:row.firstAir,firstSea:row.firstSea,firstScenery:row.firstScenery,firstSceneryPrepared:row.firstSceneryPrepared,catalogue}));
    assert.deepEqual(c.errors,[]);await c.evaluate('sack.close()');
  }
});writeFileSync(destination,JSON.stringify({status:'PASS',method:'Diagnostic live 720p cold/warm timeline. Native scene quality, isolated muted Edge, retained system/driver caches. GPU completion marks canvas pictures. WASM exports are wrapped without changing arguments; module/pipeline calls retain original descriptors and results. Explicit inspection every 400ms identifies painted title buttons and adds diagnostic work; use the separate uninstrumented pairs for headline startup numbers. Screenshots are taken only after all requested families and the title appear.',samples},null,2));
}finally{await new Promise(r=>server.close(r));}



