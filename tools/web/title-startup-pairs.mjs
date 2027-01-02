// node tools/web/title-startup-pairs.mjs BEFORE_DELIVERY AFTER_DELIVERY REPORT.json
// Three alternating before/after pairs, each fresh-profile cold then warm HTTP cache. Run through card.py.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,extname,sep} from 'node:path';
import {createHash} from 'node:crypto';
import {withEdge} from './edge.mjs';
const [before,after,destination]=process.argv.slice(2);assert(before&&after&&destination);
const settleClose=process.argv.includes('--settle-close');
let root;const samples=[],hashes=Object.fromEntries([['before',before],['after',after]].map(([name,folder])=>[name,createHash('sha256').update(readFileSync(resolve(folder,'game.wasm'))).digest('hex')]));
mkdirSync(dirname(resolve(destination)),{recursive:true});
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
  res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'public,max-age=3600'}).end(readFileSync(path));
}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(){
  const trace=window.titleStart={};let host;
  Object.defineProperty(window,'sack',{get:()=>host,set(h){
    host=h;const load=h.load;h.load=function(url,seed,options={}){return Reflect.apply(load,this,[url,seed,{...options,resume:false}]);};
    const imports=h.imports;h.imports=function(...args){
      const result=Reflect.apply(imports,this,args),r=this.renderer;
      if(!r.titleTimed){r.titleTimed=true;const original=r.notePresentation;r.notePresentation=function(finished,frame){
        Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
          trace.firstCanvas??=performance.now();
          if(!frame.basic)trace.firstLoading??=performance.now();
          const entries=()=>[...new Set([...frame.pipelines].flatMap(p=>[p.vs?.entry,p.fs?.entry].filter(Boolean)))];
          if(frame.basic&&trace.firstGame===undefined){trace.firstGame=this.firstGamePictureMs;trace.firstGameEntries=entries();}
          if(h.widgets?.some(w=>w.label==='Play'&&w.enabled)&&trace.firstTitle===undefined){
            trace.firstTitle=performance.now();trace.firstTitleEntries=entries();
            trace.pendingAtTitle=[...this.pipelineCache].filter(([,p])=>p.state==='pending').map(([key])=>JSON.parse(key)[2].map(s=>s[1]));
          }
        });
      };}
      return result;
    };
  }});
}
const method='Same authored game in matched before/after deliveries. Three alternating before/after rounds; one fresh muted Edge profile per mode/round, then same-profile warm HTTP-cache visit. System/driver caches retained. 1280x720/native scene quality and ordinary player loop. Explicit widget inspection every 100ms locates Play; GPU-completed presentation marks title readiness, then actual mouse input must enter Play. Run restore is disabled only by the diagnostic so warm visits start the same game. No screenshots/readbacks. All timing through card.py. '+(settleClose?'Before closing each visit, current pending pipeline requests finish; headline picture/title times are already recorded.':'Each visit closes immediately after the Play click is accepted.');
try{
  for(let round=1;round<=3;round++)for(const [mode,delivery]of(round%2?[['before',before],['after',after]]:[['after',after],['before',before]])){
    root=resolve(delivery);await withEdge(async c=>{
      c.timeoutMs=120000;await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
      await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})()`});
      for(const cache of ['cold','warm']){
        await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});
        const end=Date.now()+90000;let lastInspection=0;
        while(!await c.evaluate('Boolean(window.titleStart?.firstTitle)')){
          const state=await c.evaluate('({ready:window.sack?.ready,problems:window.sack?.problems||[],gpu:window.sack?.renderer?.errors||[]})');
          assert.deepEqual(state.problems,[]);assert.deepEqual(state.gpu,[]);assert.deepEqual(c.errors,[]);
          if(state.ready&&Date.now()-lastInspection>=100){await c.evaluate("sack.setQuality('native');sack.inspect();true");lastInspection=Date.now();}
          assert(Date.now()<end,'title readiness timeout');await new Promise(r=>setTimeout(r,20));
        }
        const click=await c.evaluate("(()=>{const w=sack.widgets.find(w=>w.label==='Play'&&w.enabled),r=sack.canvas.getBoundingClientRect();return {x:r.x+w.x*r.width/sack.canvas.width,y:r.y+w.y*r.height/sack.canvas.height};})()");
        await c.call('Input.dispatchMouseEvent',{type:'mousePressed',...click,button:'left',clickCount:1});
        await c.call('Input.dispatchMouseEvent',{type:'mouseReleased',...click,button:'left',clickCount:1});
        const clickEnd=Date.now()+15000;let page;
        do{page=await c.evaluate('sack.inspect().world.resources.front.page');assert(Date.now()<clickEnd,'visible Play did not accept mouse input');if(page!=='Play')await new Promise(r=>setTimeout(r,20));}while(page!=='Play');
        const row=await c.evaluate('({...titleStart,clickAccepted:performance.now(),pendingAfterClick:[...sack.renderer.pipelineCache.values()].filter(p=>p.state==="pending").length,wasmBytes:sack.wasmBytes,quality:sack.sceneQuality,picture:[sack.canvas.width,sack.canvas.height],problems:sack.problems,gpu:sack.renderer.errors,resources:performance.getEntriesByType("resource").map(r=>({name:new URL(r.name).pathname,start:r.startTime,end:r.responseEnd,transfer:r.transferSize,body:r.encodedBodySize}))})');
        if(settleClose){
          const end=Date.now()+15000,start=Date.now();
          while(await c.evaluate('[...sack.renderer.pipelineCache.values()].some(p=>p.state==="pending")')){assert(Date.now()<end,'current pipelines did not finish before close');await new Promise(r=>setTimeout(r,20));}
          row.preCloseWaitMs=Date.now()-start;
        }
        assert(row.firstGame>0);assert.deepEqual(row.problems,[]);assert.deepEqual(row.gpu,[]);assert.deepEqual(row.picture,[1280,720]);assert.deepEqual(c.errors,[]);
        samples.push({round,mode,cache,...row});writeFileSync(destination,JSON.stringify({status:'INCOMPLETE',method,hashes,samples},null,2));
        console.log(JSON.stringify({round,mode,cache,firstCanvas:row.firstCanvas,firstGame:row.firstGame,firstTitle:row.firstTitle,clickAccepted:row.clickAccepted}));await c.evaluate('sack.close()');
      }
    });
  }
  writeFileSync(destination,JSON.stringify({status:'PASS',method,hashes,samples},null,2));
}finally{await new Promise(r=>server.close(r));}
