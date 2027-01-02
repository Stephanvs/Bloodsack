// Ordinary live delivery over HTTP, using real tile files. Run one sample through card.py.
// node tools/web/tile-delivery.mjs DELIVERY REPORT.json ROUND SPEED
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';

const [delivery,destination,roundWord,speedWord]=process.argv.slice(2),round=Number(roundWord),speed=Number(speedWord);
assert(delivery&&destination&&Number.isInteger(round)&&[12,100].includes(speed));
const root=resolve(delivery),requests=[],mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'};
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));
  assert(path.startsWith(root+sep));const bytes=readFileSync(path);requests.push({path:name,bytes:bytes.length});
  res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'public,max-age=3600'}).end(bytes);
}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));

function observe(){
  const t=window.tileTiming={steps:[],presented:[],atlas:false};let host;
  Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;
    const step=h.step;h.step=function(...args){
      const start=performance.now(),alive=Reflect.apply(step,this,args),end=performance.now();
      const snapshot=this.inspect(),inspected=performance.now(),map=snapshot?.world?.resources?.map;
      const row={start,ms:end-start,inspectMs:inspected-end,complete:!!map?.probe_complete,at:snapshot?.world?.resources?.at,loaded:map?.loaded};
      t.steps.push(row);if(this.renderer.lastSubmittedFrame)this.renderer.lastSubmittedFrame.tile=row;
      return alive;
    };
    const imports=h.imports;h.imports=function(...args){
      const result=Reflect.apply(imports,this,args),r=this.renderer;
      if(!r.tileObserved){r.tileObserved=true;const original=r.notePresentation;
        r.notePresentation=function(finished,frame){
          Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
            const at=performance.now(),complete=frame.basic&&frame.tile?.complete&&t.atlas;
            if(complete)t.firstComplete??=at;
            if(t.firstComplete)t.presented.push({at,complete,loading:frame.tile?.complete===false});
          });
        };
      }
      return result;
    };
    const image=h.loadImage;h.loadImage=function(path){const result=Reflect.apply(image,this,[path]);
      if(path==='tiles.png')result.then(()=>{t.atlas=true;});return result;};
  }});
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
try{await withEdge(async c=>{
  c.timeoutMs=70000;
  await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
  await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})()`});
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});
  const deadline=Date.now()+70000;
  while(!await c.evaluate('Boolean(window.tileTiming?.firstComplete)')){
    const state=await c.evaluate('({stopped:window.sack?.stopped,gpu:window.sack?.renderer?.errors||[],problems:window.sack?.problems||[]})');
    assert(!state.stopped&&!state.gpu.length&&!state.problems.length,JSON.stringify(state));
    assert(Date.now()<deadline,'complete tile picture timeout');await wait(50);
  }
  await c.evaluate('tileTiming.walkStart=performance.now();tileTiming.from=sack.inspect().world.resources.at');
  if(speed===100)await c.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Shift',code:'ShiftLeft',windowsVirtualKeyCode:16});
  await c.call('Input.dispatchKeyEvent',{type:'keyDown',key:'d',code:'KeyD',windowsVirtualKeyCode:68});
  await wait(15000);
  const result=await c.evaluate('({...tileTiming,to:sack.inspect().world.resources.at,frames:sack.frames,wasmBytes:sack.wasmBytes,problems:sack.problems,gpu:sack.renderer.errors})');
  assert.deepEqual(result.problems,[]);assert.deepEqual(result.gpu,[]);assert.deepEqual(c.errors,[]);
  const steps=result.steps.filter(f=>f.start>=result.walkStart),presented=result.presented.filter(f=>f.at>=result.walkStart);
  const gap=(rows,key)=>Math.max(0,...rows.slice(1).map((f,i)=>f[key]-rows[i][key]));
  const row={round,speed,firstCompleteMs:result.firstComplete,maxWorkMs:Math.max(...steps.map(f=>f.ms)),maxInspectMs:Math.max(...steps.map(f=>f.inspectMs)),
    maxStepGapMs:gap(steps,'start'),maxPresentationGapMs:gap(presented,'at'),loadingFrames:steps.filter(f=>!f.complete).length,
    presentedLoadingFrames:presented.filter(f=>f.loading).length,walkFrames:steps.length,
    requestedPages:requests.filter(r=>r.path.endsWith('.tile-page')).length,requestedPageBytes:requests.filter(r=>r.path.endsWith('.tile-page')).reduce((n,r)=>n+r.bytes,0),...result};
  assert(row.to[0]-row.from[0]>speed*13,`did not walk at ${speed} m/s: ${JSON.stringify([row.from,row.to])}`);
  writeFileSync(destination,JSON.stringify(row,null,2)+'\n');
  const {steps:_,presented:__,...short}=row;console.log(JSON.stringify(short));
  await c.evaluate('sack.close()');
});}finally{await new Promise(r=>server.close(r));}
