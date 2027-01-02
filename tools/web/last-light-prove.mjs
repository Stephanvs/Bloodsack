// Actual keyboard, navigator gamepad polling and CDP touch: title to win/lose, save reload and playing device loss.
// node tools/web/last-light-prove.mjs DELIVERY OUTPUT [keyboard|pad|touch]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';
const [delivery,destination,only]=process.argv.slice(2);assert(delivery&&destination,'need delivery and output');
const root=resolve(delivery),out=resolve(destination);mkdirSync(out,{recursive:true});
const server=createServer((req,res)=>{try{const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(readFileSync(path));}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const base=`http://127.0.0.1:${server.address().port}/?manual&mute&seed=4`;
const stateSource=`(()=>{sack.inspect();const w=sack.snapshot.world,r=w.resources,h=w.entities.find(e=>e.id===r.hero);return {tick:sack.snapshot.tick,frames:sack.frames,page:r.front.page,trip:r.trip,carrying:r.hand.held,hero:h?.Transform3.pos,widgets:sack.widgets||[],basic:sack.renderer.lastSubmittedFrame?.basic,problems:sack.problems,gpu:sack.renderer.errors,stopped:sack.stopped,saved:[...sack.saved],paused:sack.pagePaused,restored:sack.restored};})()`;
const rows=[];
try{for(const mode of only?[only]:['keyboard','pad','touch'])await withEdge(async c=>{
 c.timeoutMs=120000;let phase='open',keys=new Set(),finger=null,stick=null;
 const note=value=>{phase=value;writeFileSync(join(out,mode+'-phase.json'),JSON.stringify({phase}));};
 const read=()=>c.evaluate(stateSource);
 async function advance(n=1,ns='16666667'){
  await c.evaluate(`(async()=>{for(let i=0;i<${n};i++){sack.step(${ns}n);await sack.settled();await sack.renderer.presented;}})()`);
  const s=await read();assert(!s.stopped&&!s.problems.length&&!s.gpu.length,JSON.stringify({phase,...s}));assert.deepEqual(c.errors,[]);return s;
 }
 async function until(predicate,label,{ns='16666667',batch=1,limit=90000}={}){const end=Date.now()+limit;let s;do{s=await advance(batch,ns);if(predicate(s))return s;assert(Date.now()<end,JSON.stringify({label,phase,...s}));await new Promise(r=>setTimeout(r,20));}while(true);}
 async function key(code,down){await c.call('Input.dispatchKeyEvent',{type:down?'keyDown':'keyUp',code,key:code.startsWith('Key')?code.slice(3).toLowerCase():code,windowsVirtualKeyCode:code==='Enter'?13:code.startsWith('Key')?code.charCodeAt(3):0});}
 const touch=(type,points)=>c.call('Input.dispatchTouchEvent',{type,touchPoints:points});
 async function tap(x,y){await touch('touchStart',[{x,y,id:22}]);await advance();await touch('touchEnd',[]);return advance();}
 async function menu(label){
  if(mode==='touch'){
   const s=await until(s=>s.widgets.some(w=>w.label===label&&w.enabled),'menu '+label),w=s.widgets.find(w=>w.label===label&&w.enabled),p=await c.evaluate(`(()=>{const r=sack.canvas.getBoundingClientRect();return {x:r.x+${w.x}*r.width/sack.canvas.width,y:r.y+${w.y}*r.height/sack.canvas.height}})()`);await tap(p.x,p.y);
  }else if(mode==='pad'){const button=label==='To the title'?1:0;await c.evaluate(`testPad.buttons[${button}].pressed=true`);await advance();await c.evaluate(`testPad.buttons[${button}].pressed=false`);await advance();}
  else{const button=label==='To the title'?'Escape':'Enter';await key(button,true);await key(button,false);await advance(2);}
 }
 async function move(dx,dz){
  if(mode==='keyboard'){
   const desired=new Set();if(dx<-.12)desired.add('KeyA');if(dx>.12)desired.add('KeyD');if(dz<-.12)desired.add('KeyW');if(dz>.12)desired.add('KeyS');
   for(const k of keys)if(!desired.has(k))await key(k,false);for(const k of desired)if(!keys.has(k))await key(k,true);keys=desired;
  }else if(mode==='pad')await c.evaluate(`testPad.axes=[${dx},${dz},0,0]`);
  else{
   if(Math.hypot(dx,dz)<.01){if(finger)await touch('touchEnd',[]);finger=null;return;}
   if(!finger){stick=await c.evaluate(`(()=>{const n=sack.thumbElements.find(n=>!n.hidden&&!n.classList.contains('touch-button'));if(!n)throw Error('left touch stick missing');const r=n.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,reach:r.width/2};})()`);finger={x:stick.x,y:stick.y,id:11};await touch('touchStart',[finger]);}
   finger={x:stick.x+dx*stick.reach,y:stick.y+dz*stick.reach,id:11};await touch('touchMove',[finger]);
  }
 }
 async function lift(){
  await move(0,0);
  if(mode==='keyboard'){await key('KeyE',true);await key('KeyE',false);await advance();}
  else if(mode==='pad'){await c.evaluate('testPad.buttons[0].pressed=true');await advance();await c.evaluate('testPad.buttons[0].pressed=false');await advance();}
  else{const p=await c.evaluate(`(()=>{const b=sack.windowRequest.touch.buttons[0],n=sack.thumbElements.find(n=>n.textContent===b.label);if(!n)throw Error('lift touch button missing');const r=n.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);await tap(p.x,p.y);}
  return advance(20);
 }
 async function screenshot(name){await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');writeFileSync(join(out,mode+'-'+name+'.png'),Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64'));}
 async function loaded(resume=false){
  await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+90000;const f=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#message-text')?.textContent)):setTimeout(f,20);f()})`);
  if(resume&&await c.evaluate('sack.pagePaused')){
   // The restored-run page is browser UI. All game actions still use the selected game input.
   if(mode==='keyboard'){await key('Escape',true);await key('Escape',false);}
   else{const p=await c.evaluate(`(()=>{const r=document.querySelector('#resume').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);if(mode==='touch'){await touch('touchStart',[{...p,id:22}]);await touch('touchEnd',[]);}else{await c.call('Input.dispatchMouseEvent',{type:'mousePressed',...p,button:'left',clickCount:1});await c.call('Input.dispatchMouseEvent',{type:'mouseReleased',...p,button:'left',clickCount:1});}}
  }
  return until(s=>s.basic&&(resume||s.page==='Title'&&s.widgets.some(w=>w.label==='Play'&&w.enabled)),resume?'restored end picture':'painted title');
 }
 try{
  await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:mode==='touch'});if(mode==='touch')await c.call('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5});
  if(mode==='pad')await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`window.testPad={index:0,connected:true,mapping:'standard',axes:[0,0,0,0],buttons:Array.from({length:16},()=>({pressed:false,value:0}))};Object.defineProperty(navigator,'getGamepads',{value:()=>[testPad]});`});
  await c.call('Page.navigate',{url:base});await loaded();await screenshot('title');
  // A real page gesture unlocks browser audio for the gamepad run; every game action remains gamepad input.
  if(mode==='pad'){await c.call('Input.dispatchMouseEvent',{type:'mousePressed',x:3,y:3,button:'left',clickCount:1});await c.call('Input.dispatchMouseEvent',{type:'mouseReleased',x:3,y:3,button:'left',clickCount:1});}
  await c.evaluate(`window.proofAudio={blocks:0,samples:0,nonzero:0,peak:0,finite:true};const original=sack.samples.bind(sack);sack.samples=(values,...args)=>{if(values.length){proofAudio.blocks++;proofAudio.samples+=values.length;for(const value of values){proofAudio.finite=proofAudio.finite&&Number.isFinite(value);proofAudio.nonzero+=value!==0;proofAudio.peak=Math.max(proofAudio.peak,Math.abs(value));}}return original(values,...args);}`);
  note('title to play');await menu('Play');await until(s=>s.page==='Play'&&s.basic,'play');
  const route=[[0,6.4,1.3],[0,0,1.7],[-4,0,1.0],[-7,-5,1.7],[7.5,-4.5,1.0],[7,-8,1.7]],waypoints=[];let recovery=null;
  for(let i=0;i<route.length;i++){
   const [x,z,reach]=route[i];note('waypoint '+i);let s=await read(),attempts=0;
   while(Math.hypot(s.hero[0]-x,s.hero[2]-z)>reach){const dx=x-s.hero[0],dz=z-s.hero[2],d=Math.hypot(dx,dz);await move(dx/d,dz/d);s=await advance(1,'100000000');assert(++attempts<250,JSON.stringify({phase,s}));}
   s=await lift();waypoints.push({at:s.hero,trip:s.trip,carrying:s.carrying});
   if(i%2===0)assert(s.carrying,'pickup failed at '+i);else assert.equal(s.trip.delivered,(i+1)/2);
   if(i===1){
    note('playing device loss');const before=await c.evaluate('sack.inspect()');await c.evaluate('window.lostRenderer=sack.renderer;lostRenderer.device.destroy()');
    await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+90000;const f=()=>sack.recoveries.length===1&&!sack.recovery?resolve(true):Date.now()>end?reject(Error('device recovery timeout')):setTimeout(f,20);f()})`);
    assert.deepEqual(await c.evaluate('sack.inspect()'),before,'device loss changed world or time');await until(s=>s.basic,'recovered playing picture');recovery={tick:before.tick,trip:s.trip,unchanged:true};await screenshot('recovered');
   }
  }
  note('win');let won=await until(s=>s.page==='End'&&s.basic&&s.widgets.some(w=>w.label==='Again'&&w.enabled),'painted win');assert.equal(won.trip.lit,3);assert.equal(won.trip.delivered,3);await screenshot('win');
  await c.evaluate('sack.persistence');const save=await c.evaluate('({best:sack.saved.get("best_time"),storage:sack.lastSaveStatus,audio:{...proofAudio,state:sack.audio?.state,muted:sack.muted,gain:sack.gain?.gain.value}})');assert(Number(JSON.parse(save.best))>0);assert(save.audio.muted&&save.audio.gain===0);assert(save.audio.samples>0&&save.audio.nonzero>0&&save.audio.finite);
  note('saved reload');await c.call('Page.reload',{ignoreCache:true});const restored=await loaded(true);assert.equal(await c.evaluate('sack.saved.get("best_time")'),save.best);assert(restored.restored,'completed run was not restored');await until(s=>s.widgets.some(w=>w.label==='To the title'&&w.enabled),'end page ready');await menu('To the title');const title=await until(s=>s.page==='Title'&&s.basic&&s.widgets.some(w=>w.label==='Play'&&w.enabled),'painted saved title');assert(title.widgets.some(w=>/Best crossing/.test(w.label)),'saved record missing from title');await screenshot('saved-title');
  note('title to losing run');await menu('Play');await until(s=>s.page==='Play'&&s.basic,'second play');let lost=await read();
  for(let batch=0;batch<400&&lost.page!=='End';batch++){lost=await advance(6,'100000000');if(batch%20===0)note('losing time '+lost.trip.seconds);}
  assert.equal(lost.page,'End');assert(lost.trip.seconds>=180&&lost.trip.lit<3);lost=await until(s=>s.page==='End'&&s.basic&&s.widgets.some(w=>w.label==='Again'&&w.enabled),'painted loss');await screenshot('lose');
  const row={mode,status:'PASS',waypoints,win:won.trip,lose:lost.trip,recovery,save,saveSurvivedReload:true};rows.push(row);writeFileSync(join(out,mode+'.json'),JSON.stringify(row,null,2));await c.evaluate('sack.close()');
 }catch(error){let state;try{state=await read();await screenshot('failure');}catch{}writeFileSync(join(out,mode+'-failure.json'),JSON.stringify({phase,error:String(error),state,errors:c.errors},null,2));throw error;}
});writeFileSync(join(out,'play.json'),JSON.stringify({status:'PASS',method:'Actual CDP keys/touch and standard navigator gamepad polling. Route steering reads player position, with no game-state edits. A real muted browser gesture unlocks gamepad audio. Each included input plays title to win and title to timeout loss, persists a best-time save across reload and loses a device while a beacon is burning. Restored-run browser UI is resumed through its physical page control before game input continues.',rows},null,2));console.log(JSON.stringify({status:'PASS',inputs:rows.map(r=>r.mode)}));
}finally{await new Promise(r=>server.close(r));}
