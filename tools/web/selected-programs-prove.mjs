// node tools/web/selected-programs-prove.mjs DELIVERY REPORT.json
// Functional proof: hold real asynchronous completions while an ordinary game changes its film settings.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';
const [delivery,destination]=process.argv.slice(2);assert(delivery&&destination);
const root=resolve(delivery),samples=[];mkdirSync(dirname(resolve(destination)),{recursive:true});
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));
  const bytes=readFileSync(path);res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream'}).end(bytes);
}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(){
  const t=window.selectedPrograms={programs:[],pictures:[],basic:0,loading:0,hold:false,gates:[],last:null};let host;
  for(const name of ['createRenderPipelineAsync','createComputePipelineAsync']){
    const fn=GPUDevice.prototype[name];GPUDevice.prototype[name]=function(d){
      const row={entry:d.fragment?.entryPoint||d.compute?.entryPoint,vertex:d.vertex?.entryPoint,samples:d.multisample?.count||1,start:performance.now(),held:t.hold};t.programs.push(row);
      return Reflect.apply(fn,this,[d]).then(async p=>{
        row.compiled=performance.now();if(row.held&&t.hold)await new Promise(r=>t.gates.push(r));row.published=performance.now();return p;
      });
    };
  }
  Object.defineProperty(window,'sack',{get:()=>host,set(h){
    host=h;const load=h.load;h.load=function(url,seed,options={}){return Reflect.apply(load,this,[url,seed,{...options,resume:false}]);};
    const imports=h.imports;h.imports=function(...args){
      const result=Reflect.apply(imports,this,args),r=this.renderer;
      if(!r.selectedObserved){r.selectedObserved=true;const original=r.notePresentation;
        r.notePresentation=function(finished,frame){
          Reflect.apply(original,this,[finished,frame]);this.presented.then(()=>{
            if(frame.basic){t.basic++;t.firstGame??=performance.now();}else t.loading++;
            const entries=[...frame.pipelines].map(p=>p.fs?.entry||p.vs.entry).sort();
            t.last={at:performance.now(),basic:frame.basic,entries,samples:[...new Set([...frame.pipelines].filter(p=>p.fs).map(p=>p.words[10]))]};
            const key=JSON.stringify([frame.basic,entries,t.last.samples]);if(t.pictures.at(-1)?.key!==key)t.pictures.push({...t.last,key});
            if(frame.basic&&h.widgets?.some(w=>w.label==='Play'&&w.enabled)&&!t.firstTitle){t.firstTitle=performance.now();t.atTitle=t.programs.length;}
          });
        };
      }
      return result;
    };
  }});
}
function save(status,programs=[],pictures=[]){
  const method='Ordinary web_programs_check delivery, isolated muted 720p Edge. Imported solid/cut-out/skinned/mirrored/glass files behind a real Play title. Real GPU async compilation is retained; the diagnostic holds completion publication during new choices, verifies twelve complete game presentations, then releases it. Physical N-key input changes the author game. Explicit inspection reads world state; no screenshots, GPU waits, synchronous pipeline substitution or timing claims.';
  const arrays={samples,programs,pictures};writeFileSync(destination,'{\n'+['"status":'+JSON.stringify(status),'"method":'+JSON.stringify(method),...Object.entries(arrays).map(([k,v])=>JSON.stringify(k)+':[\n'+v.map(x=>'  '+JSON.stringify(x)).join(',\n')+'\n]')].join(',\n')+'\n}\n');
}
try{await withEdge(async c=>{
  c.timeoutMs=120000;await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
  await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})()`});
  const state=()=>c.evaluate('(()=>{const t=selectedPrograms;sack.inspect();return {mode:sack.snapshot.world.resources.mode,page:sack.snapshot.world.resources.front.page,worldFrames:sack.snapshot.world.resources.frame,basic:t.basic,loading:t.loading,last:t.last,programs:t.programs.length,gates:t.gates.length,problems:sack.problems,gpu:sack.renderer.errors};})()');
  const until=async(test)=>{const end=Date.now()+90000;let s;do{
    s=await state();assert.deepEqual(s.problems,[]);assert.deepEqual(s.gpu,[]);assert.deepEqual(c.errors,[]);
    if(test(s))return s;assert(Date.now()<end,JSON.stringify(s));await new Promise(r=>setTimeout(r,25));
  }while(true);};
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});
  const readyEnd=Date.now()+90000;while(!await c.evaluate('Boolean(window.sack?.ready)')){assert(Date.now()<readyEnd,'WASM readiness');await new Promise(r=>setTimeout(r,50));}
  await c.evaluate("sack.setQuality('native');true");
  await until(s=>s.basic>0&&s.last?.basic);
  const titleEnd=Date.now()+30000;while(!await c.evaluate('Boolean(selectedPrograms.firstTitle)')){await state();assert(Date.now()<titleEnd,'Play title');await new Promise(r=>setTimeout(r,25));}
  const initial=await state();
  const dormant=await c.evaluate('selectedPrograms.programs.filter(p=>["focus_cs","soft_cs","speed_cs","streaks_cs","rays_cs","rays_low_cs","mirror_cs","glow_up_fs","smooth_steps_fs"].includes(p.entry))');
  assert.deepEqual(dormant,[],'disabled film compiled before the player selected it');
  const click=await c.evaluate("(()=>{const w=sack.widgets.find(w=>w.label==='Play'&&w.enabled),r=sack.canvas.getBoundingClientRect();return {x:r.x+w.x*r.width/sack.canvas.width,y:r.y+w.y*r.height/sack.canvas.height};})()");
  await c.call('Input.dispatchMouseEvent',{type:'mousePressed',...click,button:'left',clickCount:1});
  await c.call('Input.dispatchMouseEvent',{type:'mouseReleased',...click,button:'left',clickCount:1});
  await until(s=>s.page==='Play');
  samples.push({phase:'imported title',...initial,firstTitle:await c.evaluate('selectedPrograms.firstTitle')});save('INCOMPLETE');
  for(let mode=1;mode<=6;mode++){
    await c.evaluate('selectedPrograms.hold=true;true');
    await c.call('Input.dispatchKeyEvent',{type:'keyDown',key:'n',code:'KeyN',windowsVirtualKeyCode:78});
    await c.call('Input.dispatchKeyEvent',{type:'keyUp',key:'n',code:'KeyN',windowsVirtualKeyCode:78});
    const selected=await until(s=>s.mode===mode),before=await state();
    if([1,2,4].includes(mode)){
      const held=await until(s=>s.gates>0),after=await until(s=>s.basic>=held.basic+12);
      assert.equal(after.loading,before.loading,'setting change stopped a game picture');assert(after.worldFrames>held.worldFrames);
      samples.push({phase:'held',mode,before:held,after});
    }
    await c.evaluate('selectedPrograms.hold=false;for(const release of selectedPrograms.gates.splice(0))release();true');
    const applied=await until(s=>{
      const e=s.last?.entries||[],filter=e.includes('smooth_steps_fs'),focus=e.includes('focus_cs'),low=e.includes('rays_low_cs'),multi=s.last?.samples.includes(4);
      return s.basic>selected.basic&&s.last.basic&&(mode===5?!focus&&!filter:focus)&&(mode===1||mode===6?filter:!filter)&&(mode===2?multi:!multi)&&(mode===4?low:true);
    });
    assert.equal(applied.loading,before.loading);samples.push({phase:'applied',mode,...applied});save('INCOMPLETE');
  }
  const programs=await c.evaluate('selectedPrograms.programs'),pictures=await c.evaluate('selectedPrograms.pictures');
  save('PASS',programs,pictures);console.log(JSON.stringify({status:'PASS',requestsAtTitle:initial.programs,totalRequests:programs.length,samples:samples.length}));
  await c.evaluate('sack.close()');
});}finally{await new Promise(r=>server.close(r));}
