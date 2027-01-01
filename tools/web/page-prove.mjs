// Real page sizes and menu requests against a native unchanged sack-new game.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
const [delivery,baselines]=process.argv.slice(2);
assert(delivery && baselines,'usage: node tools/web/page-prove.mjs DELIVERY NATIVE_FOLDER [--omit-resize]');
const root=resolve(delivery),native=resolve(baselines),runs=JSON.parse(readFileSync(join(native,'replay.json'),'utf8'));
const omit=process.argv.includes('--omit-resize');
const server=createServer((req,res)=>{
 try{
  const name=decodeURIComponent(new URL(req.url,'http://localhost').pathname).slice(1)||'index.html',path=resolve(root,name);
  if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
  let bytes=readFileSync(path);
  if(omit && name==='host.mjs'){const source=bytes.toString();assert(source.includes('this.resize();'));bytes=Buffer.from(source.replace('this.resize();',''));}
  res.writeHead(200,{'Content-Type':{'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
 }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const url=`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`,results=[];
async function ready(cdp){await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+20000;const check=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#message-text')?.textContent)):setTimeout(check,20);check()})`);}
async function key(cdp,button,down){const code=button.length===1?`Key${button}`:button,key=button.length===1?button.toLowerCase():button;await cdp.call('Input.dispatchKeyEvent',{type:down?'keyDown':'keyUp',code,key,...(down && button==='Enter'?{text:'\r'}:{}),windowsVirtualKeyCode:{Enter:13,Escape:27,Tab:9}[button]||key.toUpperCase().charCodeAt(0)});}
async function picture(cdp,name){await cdp.evaluate('sack.stopped?Promise.resolve():sack.settled().then(()=>sack.renderer.device.queue.onSubmittedWorkDone())');await cdp.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');const bytes=Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(root,`${name}-edge.png`),bytes);return decodePNG(bytes);}
try{
 for(const run of runs)await withEdge(async cdp=>{
  // Headless Edge denies even a plain button's fullscreen request by default. This fresh test profile alone grants it.
  if(run.name==='desktop')await cdp.call('Browser.setPermission',{permission:{name:'fullscreen',allowWithoutGesture:true},setting:'granted',origin:new URL(url).origin});
  await cdp.call('Emulation.setDeviceMetricsOverride',{width:run.width,height:run.height,deviceScaleFactor:run.density,mobile:false,screenWidth:run.width,screenHeight:run.height});
  await cdp.call('Page.navigate',{url});await ready(cdp);
  await cdp.evaluate('window.arriving=[];const get=sack.fetchFile.bind(sack);sack.fetchFile=w=>{const p=get(w);arriving.push(p);return p}');
  for(let i=0;i<run.frames.length;i++){
   for(const e of run.frames[i].events){
    if(e.kind==='pointer'){await cdp.call('Input.dispatchMouseEvent',{type:'mouseMoved',x:e.x/run.density,y:e.y/run.density});}
    else if(e.button==='MouseLeft'){const p=run.frames[i].events.find(x=>x.kind==='pointer');await cdp.call('Input.dispatchMouseEvent',{type:e.kind==='down'?'mousePressed':'mouseReleased',button:'left',clickCount:1,x:p.x/run.density,y:p.y/run.density});}
    else await key(cdp,e.button,e.kind==='down');
   }
   await cdp.evaluate('(async()=>{sack.step();await Promise.all(arriving.splice(0));await sack.settled()})()');
   const check=run.checks.find(c=>c.frame===i+1);if(!check)continue;
   assert.deepEqual(await cdp.evaluate('sack.inspect()'),JSON.parse(check.state),`${check.name}: full native state differs`);
   if(check.ended){
    assert.equal(await cdp.evaluate('sack.stopped && !document.querySelector("#message").hidden'),true);
    assert.equal(await cdp.evaluate('document.querySelector("#again").textContent'),'Play again');
    const ax=(await cdp.call('Accessibility.getFullAXTree')).nodes;assert(ax.some(n=>n.role?.value==='button' && n.name?.value==='Play again'));
    await picture(cdp,'ended');
    await cdp.evaluate('window.previousHost=sack;document.querySelector("#again").focus()');await key(cdp,'Enter',true);await key(cdp,'Enter',false);
    await ready(cdp);assert.equal(await cdp.evaluate('sack!==previousHost && !sack.stopped'),true);await cdp.evaluate('sack.step()');
    results.push({name:check.name,ended:true,restarted:true});continue;
   }
   await cdp.evaluate(`new Promise(r=>{const end=Date.now()+2000;const check=()=>Boolean(document.fullscreenElement)===${check.fullscreen} || Date.now()>end?r(true):setTimeout(check,20);check()})`);
   assert.equal(await cdp.evaluate('Boolean(document.fullscreenElement)'),check.fullscreen,`${check.name}: fullscreen request did not reach browser: ${JSON.stringify(await cdp.evaluate('({want:sack.windowRequest,active:navigator.userActivation.isActive,focus:document.hasFocus(),waiting:sack.fullscreenWaiting,problems:sack.problems})'))}`);
   const got=await picture(cdp,check.name),want=decodePNG(readFileSync(join(native,`${check.name}.png`)));
   assert.deepEqual([got.width,got.height],[want.width,want.height]);
   let mismatched=0,maxDelta=0;for(let p=0;p<want.width*want.height;p++){let delta=0;for(let c=0;c<4;c++)delta=Math.max(delta,Math.abs(want.pixels[p*4+c]-got.pixels[p*4+c]));maxDelta=Math.max(maxDelta,delta);if(delta>6)mismatched++;}
   assert.equal(mismatched,0,`${check.name}: ${mismatched} pixels differ over6,max${maxDelta}`);
   results.push({name:check.name,width:got.width,height:got.height,pixels:got.width*got.height,mismatched,maxDelta});
  }
  if(run.name==='phone'){
   const before=await cdp.evaluate('sack.frames');
   await cdp.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27,modifiers:8});
   await cdp.call('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
   assert.equal(await cdp.evaluate('document.activeElement.id'),'page-menu');
   await key(cdp,'Enter',true);await key(cdp,'Enter',false);
   assert.equal(await cdp.evaluate('!document.querySelector("#page-controls").hidden && sack.pagePaused'),true);
   await cdp.evaluate('sack.step()');assert.equal(await cdp.evaluate('sack.frames'),before);
   for(const id of ['export-save','import-save','resume']){
    await key(cdp,'Tab',true);await key(cdp,'Tab',false);
    assert.equal(await cdp.evaluate('document.activeElement.id'),id);
   }
   await key(cdp,'Enter',true);await key(cdp,'Enter',false);
   assert.equal(await cdp.evaluate('document.activeElement===sack.canvas && !sack.pagePaused'),true);
  }
  assert.deepEqual(await cdp.evaluate('sack.problems'),[]);assert.deepEqual(await cdp.evaluate('sack.renderer.errors'),[]);assert.deepEqual(cdp.errors,[]);
  await cdp.evaluate('sack.close()');
 });
 await withEdge(async cdp=>{
  await cdp.call('Page.addScriptToEvaluateOnNewDocument',{source:'Object.defineProperty(navigator,"gpu",{value:undefined})'});
  await cdp.call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
  await cdp.call('Page.navigate',{url});
  await cdp.evaluate(`new Promise((r,j)=>{const end=Date.now()+5000;const check=()=>document.querySelector('#message')?.hidden===false?r(true):Date.now()>end?j(Error('support page did not appear')):setTimeout(check,20);check()})`);
  assert.equal(await cdp.evaluate('document.querySelector("#message-title").textContent'),'This game needs WebGPU');
  for(const name of ['Edge','Chrome','Safari','Firefox','HTTPS'])assert((await cdp.evaluate('document.querySelector("#message-text").textContent')).includes(name));
  const ax=(await cdp.call('Accessibility.getFullAXTree')).nodes;assert(ax.some(n=>n.role?.value==='heading' && n.name?.value==='This game needs WebGPU'));
  writeFileSync(join(root,'unsupported-edge.png'),Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png'})).data,'base64'));
  assert.deepEqual(cdp.errors,[]);
 });
 const proof={status:'PASS',results};writeFileSync(join(root,'page.json'),JSON.stringify(proof,null,2));console.log(JSON.stringify(proof,null,2));
}finally{await new Promise(r=>server.close(r));}
