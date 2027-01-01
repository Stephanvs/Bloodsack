// Actual CDP input and lifecycle events. No game state is edited to win or to reach a menu.
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {proveStorage} from './phone-storage.mjs';
import {scoreContrast,horizonBands} from './phone-pixels.mjs';

export async function provePhone(c,{entry,base,output,inspect,screenshot}){
  const proofs=[],pictures=[],fullDevice=process.argv.includes('--full-device');
  let phase='start';const stages=[];const note=name=>{phase=name;stages.push(name);writeFileSync(join(output,entry.name+'-stages.json'),JSON.stringify(stages));};
  const protocol=await (await fetch(`http://${new URL(c.ws.url).host}/json/protocol`)).json();
  const safeCommand=protocol.domains.find(d=>d.domain==='Emulation').commands.find(x=>/setSafeAreaInsets/.test(x.name));
  proofs.push({safeAreaEmulation:safeCommand?'Edge '+safeCommand.name:'injected CSS environment values; native API unavailable'});
  const read=()=>c.evaluate(`(()=>{sack.inspect();return {tick:sack.snapshot.tick,frames:sack.frames,world:sack.snapshot.world,widgets:sack.widgets||[],front:sack.snapshot.world.resources.front?.page,ready:sack.ready,stopped:sack.stopped,basic:sack.renderer.lastSubmittedFrame?.basic,problems:sack.problems,gpu:sack.renderer.errors,quality:sack.sceneQuality,canvas:[sack.canvas.width,sack.canvas.height],paused:sack.pagePaused,saved:sack.lastSaveStatus,restored:sack.restored};})()`);
  const advance=async(n=1,ns='16666667')=>{
    await c.evaluate(`(async()=>{for(let i=0;i<${n};i++){sack.step(${ns}n);await sack.settled();}})()`);
    const state=await read();assert(!state.stopped,JSON.stringify(state));assert.deepEqual(state.problems,[]);assert.deepEqual(state.gpu,[]);assert.deepEqual(c.errors,[]);return state;
  };
  async function until(predicate,label,{zero=false,batch=1}={}){
    const deadline=Date.now()+(process.argv.includes('--software')?90000:15000);
    let state;for(let i=0;i<1800&&Date.now()<deadline;i++){
      state=await advance(batch,zero?'0':'16666667');if(predicate(state))return state;
      await new Promise(r=>setTimeout(r,20));
    }
    throw Error(label+': '+JSON.stringify(state));
  }
  const touch=async(type,points)=>{try{return await c.call('Input.dispatchTouchEvent',{type,touchPoints:points});}catch(error){throw Error(`${phase}, ${type}: ${error.message}`);}};
  async function tap(x,y){await touch('touchStart',[{x,y,id:1}]);await advance();await touch('touchEnd',[]);await advance();}
  async function button(label){
    note('button '+label);
    const state=await until(s=>s.widgets.some(w=>w.label===label&&w.enabled),'button '+label,{zero:true});
    const w=state.widgets.find(w=>w.label===label&&w.enabled);
    const p=await c.evaluate(`(()=>{const r=sack.canvas.getBoundingClientRect();return {x:r.left+${w.x}*r.width/sack.canvas.width,y:r.top+${w.y}*r.height/sack.canvas.height}})()`);
    await tap(p.x,p.y);
  }
  async function dom(id){note('page '+id);const p=await c.evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(id)});e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,height:visualViewport.height,visibility:document.visibilityState,focus:document.hasFocus()}})()`);writeFileSync(join(output,entry.name+'-page-target.json'),JSON.stringify(p));assert(p.x>0&&p.y>0&&p.y<p.height,'page control outside viewport: '+JSON.stringify(p));await tap(p.x,p.y);}
  const pos=s=>Object.values(s.world.entities[0]||{}).find(v=>v&&Array.isArray(v.pos))?.pos;
  async function scorePicture(orientation){
    const state=await read(),score=state.widgets.find(w=>w.kind==='Text'&&/^Stars .*Missed /.test(w.label));
    assert(score,'the painted score is missing');
    const frame=await screenshot(c,entry.name+'-'+orientation);
    const where=await c.evaluate('(()=>{const r=sack.canvas.getBoundingClientRect();return {origin:[r.x*sack.canvas.width/r.width,r.y*sack.canvas.height/r.height],width:sack.canvas.width,height:sack.canvas.height}})()');
    const contrast=scoreContrast(frame.decoded,{...where,score});
    const uniforms=entry.spatial?await c.evaluate('sack.renderer.proofUniforms'):null;
    const bands=uniforms?horizonBands(frame.decoded,{...where,uniforms}):null;
    const light=uniforms?{top:uniforms.slice(104,107),side:uniforms.slice(108,111),ground:uniforms.slice(112,115)}:null;
    writeFileSync(join(output,entry.name+'-'+orientation+'-pixels.json'),JSON.stringify({contrast,bands,light},null,2));
    assert(contrast.ratio>=4.5,'score contrast below 4.5:1: '+JSON.stringify(contrast));
    if(bands)assert(bands.maxChannelStep<=4,'visible horizon band: '+JSON.stringify(bands));
    proofs.push({orientation,scoreContrast:contrast,horizonBands:bands});pictures.push(frame.picture);
  }
  async function sized(width,height,insets){
    await c.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:3,mobile:true});
    if(safeCommand)await c.call('Emulation.'+safeCommand.name,{insets});
    else {
      await c.evaluate(`(()=>{if(!window.proofSafe){for(const style of document.querySelectorAll('style'))style.textContent=style.textContent.replace(/env\(safe-area-inset-(top|right|bottom|left)\)/g,'var(--proof-safe-$1,0px)');window.proofSafe=true;}for(const [side,n] of Object.entries(${JSON.stringify(insets)}))document.documentElement.style.setProperty('--proof-safe-'+side,n+'px');})()`);
    }
    await new Promise(r=>setTimeout(r,40));await advance(1,'0');
    const r=await c.evaluate(`(()=>{const r=sack.canvas.getBoundingClientRect();return {x:r.left,y:r.top,width:r.width,height:r.height,scale:visualViewport.scale}})()`);
    assert(r.x>=insets.left&&r.y>=insets.top,'canvas under safe area');
    assert(r.x+r.width<=width-insets.right+.1&&r.y+r.height<=height-insets.bottom+.1,'canvas outside safe area');
    assert.deepEqual((await read()).canvas,[Math.round(r.width*3),Math.round(r.height*3)]);assert.equal(r.scale,1);return r;
  }
  await c.call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:3,mobile:true});
  await c.call('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5});
  await c.call('Page.navigate',{url:base+'?manual&mute'+(fullDevice?'':'&test-device=baseline')});
  await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+20000;const f=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#message-text').textContent)):setTimeout(f,20);f()})`);
  let state=await until(s=>s.basic&&(!entry.field?s.front===(entry.controls?'Play':'Title'):s.widgets.some(w=>w.kind==='Field')),'first complete UI');
  const device=await c.evaluate('({request:sack.renderer.deviceRequest,features:[...sack.renderer.device.features],limits:{textures:sack.renderer.device.limits.maxStorageTexturesPerShaderStage,bytes:sack.renderer.device.limits.maxColorAttachmentBytesPerSample,buffers:sack.renderer.device.limits.maxStorageBuffersPerShaderStage}})');
  if(!fullDevice){assert.deepEqual(device.request,{requiredFeatures:[],requiredLimits:{}});assert.deepEqual(device.features.filter(f=>f!=='core-features-and-limits'),[]);assert.deepEqual(device.limits,{textures:4,bytes:32,buffers:8});}
  proofs.push({fullDevice,device});
  if(process.argv.includes('--software')){
    const adapter=await c.evaluate('(()=>{const a=sack.renderer.adapter,i=a.info;return {vendor:i?.vendor,architecture:i?.architecture,description:i?.description,fallback:i?.isFallbackAdapter??a.isFallbackAdapter}})()');
    assert(adapter.fallback||/swiftshader|software/i.test(JSON.stringify(adapter)),'software run selected a hardware adapter');proofs.push({softwareAdapter:adapter});
  }
  writeFileSync(join(output,entry.name+'-initial.json'),JSON.stringify(state,null,2));
  if(entry.controls){
    const r=await sized(390,844,{top:32,left:0,right:0,bottom:24});
    const configured=await c.evaluate('sack.windowRequest.touch');
    assert(configured.left&&configured.right,'existing undeclared stick reads were not detected');
    assert.deepEqual(configured.buttons,[{button:'PadSouth',label:'Springen'},{button:'PadEast',label:'Pakken'}]);
    const left={x:r.x+80,y:r.y+r.height-80,id:11},right={x:r.x+r.width-80,y:left.y,id:22};
    await touch('touchStart',[left,right]);await advance();
    await touch('touchMove',[{...left,x:left.x+40},{...right,x:right.x-40}]);await advance(5);
    await touch('touchCancel',[]);state=await advance(2);assert(state.world.resources.used.walk>0&&state.world.resources.used.aim<0);
    assert.equal(state.world.resources.used.custom,false,'host thumb activated the GUI beneath it');
    assert.equal(state.world.resources.used.extra_touches,0,'host control forwarded an extra touch to the game');
    async function action(input){
      note('action '+input);
      const p=await c.evaluate(`(()=>{const n=sack.thumbElements.find(n=>n.textContent===${JSON.stringify(input)});if(!n)throw Error('missing touch action '+JSON.stringify({labels:sack.thumbElements.map(n=>n.textContent),request:sack.windowRequest}));const r=n.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);await tap(p.x,p.y);
    }
    await action('Springen');state=await advance();assert.equal(state.world.resources.used.jumps,1);
    await action('Pakken');state=await advance();assert.equal(state.world.resources.used.takes,1);
    assert.equal(await c.evaluate('sack.windowRequest.touch.buttons[0].button'),'K','touch retained an obsolete gamepad binding');
    await action('Springen');state=await advance();assert.equal(state.world.resources.used.jumps,2,'rebound touch action did not reach its real key');
    pictures.push((await screenshot(c,entry.name+'-actions')).picture);
    await button('Custom controls');await advance(2);assert.deepEqual(await c.evaluate('sack.windowRequest.touch'),{left:false,right:false,buttons:[]});
    assert(await c.evaluate('sack.thumbElements.length===0'),'author opt-out retained host controls');
    proofs.push({automaticSticks:true,translatedActions:true,reboundKey:'K',authorOptOut:true,used:state.world.resources.used});
    await c.evaluate('sack.close()');return {name:entry.name,status:'PASS',proofs,pictures};
  }
  if(entry.field){
    const field=state.widgets.find(w=>w.kind==='Field'),r=await c.evaluate('(()=>{const r=sack.canvas.getBoundingClientRect();return {x:r.left,y:r.top,width:r.width,height:r.height}})()');
    await tap(r.x+field.x*r.width/state.canvas[0],r.y+field.y*r.height/state.canvas[1]);
    assert(await c.evaluate('document.activeElement===sack.textInput.element&&sack.textInput.active'),'touch did not focus the native keyboard bridge');
    await c.call('Input.insertText',{text:'Ada'});await advance(2);assert.equal((await read()).world.resources.name,'Ada');
    await sized(390,480,{top:24,left:0,right:0,bottom:0});await advance(2,'0');
    const caret=await c.evaluate('(()=>{const r=sack.textInput.element.getBoundingClientRect();return {bottom:r.bottom,top:r.top,viewport:visualViewport.height,focused:document.activeElement===sack.textInput.element}})()');
    assert(caret.focused&&caret.top>=0&&caret.bottom<=caret.viewport,'field is covered by the keyboard-sized viewport');
    pictures.push((await screenshot(c,entry.name+'-keyboard')).picture);proofs.push({keyboardBridge:caret,text:'Ada',physicalKeyboard:'unproven; emulated viewport contraction'});
    proofs.push({storage:await proveStorage(c)});
    await c.evaluate('sack.close()');return {name:entry.name,status:'PASS',proofs,pictures};
  }
  await button('Play');state=await until(s=>s.front==='Play'&&s.basic,'touch Play');
  note('multitouch');
  assert(pos(state),'starter basket transform missing');const before=pos(state);
  let r=await sized(390,844,{top:32,left:0,right:0,bottom:24});
  const left={x:r.x+80,y:r.y+r.height-80,id:11},right={x:r.x+r.width-80,y:left.y,id:22},extra={x:left.x+12,y:left.y,id:33};
  await touch('touchStart',[left,right]);await advance();await touch('touchStart',[left,right,extra]);await advance();
  assert.equal(await c.evaluate('sack.thumbs.owners.size'),1,'a third finger stole a thumb control');
  assert.deepEqual(await c.evaluate('sack.windowRequest.touch'),{left:true,right:false,buttons:[]},'starter advertised an unused input');
  assert(await c.evaluate("document.querySelector('#page-menu').hidden"),'page menu duplicated the game Pause');
  assert.equal(r.height,844-32-24,'a header still consumes playable height');
  await touch('touchMove',[{...left,x:left.x+55},{...right,x:right.x-20},extra]);state=await advance(12);
  assert(pos(state)[0]>before[0]+.1,'actual left thumb did not move the basket');
  await touch('touchCancel',[]);state=await advance(2);assert.equal(await c.evaluate('sack.thumbs.owners.size'),0,'cancel left a held thumb');
  const stopped=pos(state);state=await advance(3);assert.deepEqual(pos(state),stopped,'cancelled thumb kept the basket moving');
  assert.equal(await c.evaluate('visualViewport.scale'),1,'multitouch zoomed the page');
  assert.equal(await c.evaluate("getComputedStyle(sack.canvas).touchAction"),'none');
  assert.equal(await c.evaluate("getComputedStyle(document.body).overscrollBehavior"),'none');
  assert.equal(await c.evaluate("getSelection().toString()"),'');
  await c.evaluate('sack.lastCheckpoint=-100000');await advance(2,'0');
  assert.equal(await c.evaluate('sack.lastCheckpoint'),-100000,'checkpoint interrupted ordinary play without a save event');
  await scorePicture('portrait');proofs.push({touchMovedFrom:before,touchMovedTo:stopped,multitouchOwners:1,unusedRightArea:true,cancelReleased:true});
  await c.call('Input.dispatchMouseEvent',{type:'mouseMoved',x:200,y:200});assert(await c.evaluate('sack.lastInput!=="touch"&&sack.thumbElements.every(e=>e.hidden)'),'mouse left touch controls visible');
  await tap(r.x+r.width/2,r.y+40);assert(await c.evaluate('sack.lastInput==="touch"'),'touch did not restore prompts');
  r=await sized(844,390,{top:0,left:32,right:24,bottom:16});
  note('landscape');
  await until(s=>s.basic,'landscape complete picture',{zero:true});await scorePicture('landscape');
  if(entry.spatial){
    const view=await c.evaluate('sack.renderer.proofUniforms');assert(view[88]<view[122]&&view[89]<view[123],'automatic scene stayed at full high-density size');
    const shadow=()=>c.evaluate("sack.renderer.memoryReport().largest.find(x=>x.format==='depth32float'&&x.layers===4)?.size");
    assert.deepEqual(await shadow(),[1024,1024],'small-screen quality retained full shadow allocation');
    await c.evaluate("sack.setQuality('native')");await advance(1,'0');assert.deepEqual(await shadow(),[2048,2048],'full resolution did not restore the authored shadow size');
    await c.evaluate("sack.setQuality('auto')");await advance(1,'0');assert.deepEqual(await shadow(),[1024,1024]);
    proofs.push({canvas:(await read()).canvas,scene:view.slice(88,90),picture:view.slice(122,124),quality:(await read()).quality,shadowSide:1024,fullResolutionShadowSide:2048});
  }
  // Real engine pause/resume uses its painted button, independent of the page's own menu.
  await button('Pause');await until(s=>s.front==='Pause','touch pause');
  assert(await c.evaluate('sack.persistence'),'engine pause did not save its run');
  await button('Go on');await until(s=>s.front==='Play','touch resume');
  state=await read();assert(await c.evaluate('sack.checkpoint()'),'run checkpoint failed: '+state.saved);const saved={tick:state.tick,entities:state.world.entities,score:state.world.resources.score};
  note('freeze');
  await c.call('Page.setWebLifecycleState',{state:'frozen'});await new Promise(r=>setTimeout(r,100));await c.call('Page.setWebLifecycleState',{state:'active'});await c.call('Page.bringToFront');await c.call('Emulation.setFocusEmulationEnabled',{enabled:true});
  state=await read();assert.equal(state.tick,saved.tick,'frozen tab advanced game time');assert(state.paused,'resumed tab did not stay paused');
  const pausedFrames=state.frames;state=await advance(3);assert.equal(state.frames,pausedFrames,'page pause still ran game hooks');
  await dom('#resume');await advance(1,'0');
  // Destruction is a real WebGPU loss, followed by a redraw of the same live world.
  const raw=await c.evaluate('sack.inspect();sack.snapshotText');await c.evaluate('sack.renderer.device.destroy();true');
  note('device loss');
  await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+20000;const f=()=>sack.recoveries.length===1&&!sack.recovery?resolve(true):Date.now()>end?reject(Error(JSON.stringify({problems:sack.problems,gpu:sack.renderer.errors,stopped:sack.stopped}))):setTimeout(f,20);f()})`);assert.equal(await c.evaluate('sack.inspect();sack.snapshotText'),raw,'device loss changed the world');
  assert.equal(await c.evaluate('sack.recoveries.length'),1);assert(await c.evaluate('sack.renderer.lastSubmittedFrame?.basic'));
  // A reload destroys the old wasm instance. The exact run must be restored before a single step.
  state=await read();assert(await c.evaluate('sack.checkpoint()'));const continued={tick:state.tick,entities:state.world.entities,score:state.world.resources.score};
  await c.call('Page.reload',{ignoreCache:true});
  note('reload');
  await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+20000;const f=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error('reload timed out')):setTimeout(f,20);f()})`);
  state=await read();assert(state.restored&&state.paused,'discard/reload did not offer continuation: '+JSON.stringify(state));
  assert.equal(state.tick,continued.tick);assert.deepEqual(state.world.entities,continued.entities);assert.deepEqual(state.world.resources.score,continued.score);
  await dom('#resume');await until(s=>s.basic,'continued picture',{zero:true});
  proofs.push({freezePaused:true,recoveryUnchanged:true,reloadRestored:continued.tick,audio:await c.evaluate('({state:sack.audio?.state,muted:sack.muted,gain:sack.gain?.gain.value})'),wakeLock:await c.evaluate('sack.wakeLockState||"not offered"')});
  // Let the actual unmodified game finish by missing stars; touch opens the next run.
  if(process.argv.includes('--software')){
    // At software-renderer frame rates each real frame can span several fixed steps.
    for(let i=0;i<180&&(await read()).front!=='End';i++)await advance(1,'100000000');
    assert.equal((await read()).front,'End','software touch-only end did not arrive');
  }else await until(s=>s.front==='End','touch-only end',{batch:6});
  await advance(30);
  await button('Again');await until(s=>s.front==='Play'&&s.basic,'touch Again');
  await c.evaluate('sack.close()');return {name:entry.name,status:'PASS',proofs,pictures};
}
