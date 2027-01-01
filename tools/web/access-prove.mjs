// Actual Edge input and accessible live-region text against the native caption/Reader recording.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
const [delivery,baselines]=process.argv.slice(2);assert(delivery&&baselines,'usage: node tools/web/access-prove.mjs DELIVERY NATIVE_FOLDER [--omit-captions] [--omit-reading]');
const root=resolve(delivery),native=resolve(baselines),frames=JSON.parse(readFileSync(join(native,'frames.json'))),checks=JSON.parse(readFileSync(join(native,'checks.json')));
const omitCaptions=process.argv.includes('--omit-captions'),omitReading=process.argv.includes('--omit-reading');
const server=createServer((q,s)=>{try{const name=new URL(q.url,'http://localhost').pathname.slice(1)||'index.html',p=resolve(root,name);if(!p.startsWith(root+sep)){s.writeHead(403).end();return;}let b=readFileSync(p);if(omitCaptions&&name==='wgpu.mjs'){const source=b.toString();assert(source.includes('state.pass.draw(...w);'));b=Buffer.from(source.replace('state.pass.draw(...w);',"if(!(globalThis.omitCaptionBand && state.pipeline.vs.entry.includes('screen')))state.pass.draw(...w);"));}if(omitReading&&name==='index.html'){const source=b.toString();assert(source.includes('onRead:readGame'));b=Buffer.from(source.replace('onRead:readGame','onRead:()=>{}'));}s.writeHead(200,{'Content-Type':{'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'}[extname(p)]||'application/octet-stream','Cache-Control':'no-store'}).end(b);}catch{s.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const results=[];
async function pictureReady(c) {
 await c.evaluate(`(async()=>{
  await sack.settled();const end=Date.now()+30000;
  while(!sack.renderer.lastSubmittedFrame?.basic){
   sack.exports.sack_web_redraw(sack.id);await sack.renderer.flush();
   if(sack.renderer.errors.length || sack.problems.length)throw Error(JSON.stringify({gpu:sack.renderer.errors,problems:sack.problems}));
   if(Date.now()>end)throw Error('complete game picture timeout');
   if(!sack.renderer.lastSubmittedFrame?.basic)await new Promise(requestAnimationFrame);
  }
 })()`);
}
try{await withEdge(async c=>{
 await c.call('Emulation.setDeviceMetricsOverride',{width:640,height:360,deviceScaleFactor:1,mobile:false});await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});
 await c.evaluate('new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>window.sack?.ready?r():Date.now()>end?j(Error(document.querySelector("#message-text")?.textContent)):setTimeout(f,20);f()})');
 await c.evaluate('window.lines=[];const read=sack.onRead;sack.onRead=line=>{lines.push(line);read(line)};sack.canvas.focus()');
 let pointer={x:0,y:0};
 for(let i=0;i<frames.length;i++){
  if(i===4)await c.evaluate('window.omitCaptionBand=true');
  for(const e of frames[i].events){
   if(e.kind==='pointer'){pointer={x:e.x,y:e.y};await c.call('Input.dispatchMouseEvent',{type:'mouseMoved',...pointer});}
   else if(e.button==='MouseLeft')await c.call('Input.dispatchMouseEvent',{type:e.kind==='down'?'mousePressed':'mouseReleased',...pointer,button:'left',clickCount:1});
   else{const code=e.button==='Space'?'Space':`Key${e.button}`,key=e.button==='Space'?' ':e.button.toLowerCase();await c.call('Input.dispatchKeyEvent',{type:e.kind==='down'?'keyDown':'keyUp',code,key,windowsVirtualKeyCode:e.button==='Space'?32:e.button.charCodeAt(0)});}
  }
  await c.evaluate('sack.step();sack.settled()');await pictureReady(c);
  const check=checks.find(x=>x.frame===i+1);if(!check)continue;
  assert.deepEqual(await c.evaluate('sack.inspect()'),JSON.parse(check.state),`${check.name}: full native state differs`);
  if(check.reading)assert.equal(await c.evaluate('document.querySelector("#reading").textContent'),check.reading,`${check.name}: accessible reading differs from native Reader`);
  await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
  const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(root,`${check.name}-edge.png`),bytes);
  const got=decodePNG(bytes),want=decodePNG(readFileSync(join(native,`${check.name}.png`)));assert.deepEqual([got.width,got.height],[want.width,want.height]);let changed=0,maxDelta=0;for(let p=0;p<got.width*got.height;p++){let d=0;for(let n=0;n<4;n++)d=Math.max(d,Math.abs(got.pixels[p*4+n]-want.pixels[p*4+n]));maxDelta=Math.max(maxDelta,d);if(d>6)changed++;}assert.equal(changed,0,`${check.name}: ${changed} pixels differ over6,max${maxDelta}`);results.push({name:check.name,pixels:got.width*got.height,changed,maxDelta,reading:check.reading,lines:check.lines});
  if(check.name==='greek'){
   await c.evaluate('sack.renderer.device.destroy()');await c.evaluate('new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>sack.recoveries.length===1&&!sack.recovery?r():Date.now()>end?j(Error("caption recovery")):setTimeout(f,20);f()})');
   await pictureReady(c);
   assert.deepEqual(await c.evaluate('sack.inspect()'),JSON.parse(check.state),'caption recovery changed the world or clock');
   await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
   const recovered=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(root,'greek-recovered-edge.png'),recovered);const pixels=decodePNG(recovered).pixels;let changed=0,allChanged=0,maxDelta=0;for(let p=0;p<pixels.length;p+=4){let d=0;for(let n=0;n<4;n++)d=Math.max(d,Math.abs(pixels[p+n]-want.pixels[p+n]));maxDelta=Math.max(maxDelta,d);if(d)allChanged++;if(d>6)changed++;}assert.equal(changed,0,`recovery lost the translated caption band: ${changed} pixels over6,max${maxDelta}`);results.push({name:'greek-recovered',pixels:got.width*got.height,changed,allChanged,maxDelta});
  }
 }
 const ax=(await c.call('Accessibility.getFullAXTree')).nodes;const log=ax.find(n=>n.role?.value==='log'&&n.name?.value==='Game reading');assert(log,'the reading region is absent from the accessibility tree');assert(log.properties.some(p=>p.name==='live'&&p.value.value==='polite'));
 assert.equal(await c.evaluate('document.querySelector("#reading").lang'),'el');assert((await c.evaluate('lines')).some(x=>x.text.includes('One bell')),'game speech did not reach the live region');
 assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(await c.evaluate('sack.renderer.errors'),[]);assert.deepEqual(c.errors,[]);await c.evaluate('sack.close()');
});const result={status:'PASS',results,accessibleLiveRegion:true};writeFileSync(join(root,'access.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));}finally{await new Promise(r=>server.close(r));}
