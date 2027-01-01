// Real device destruction and late-pipeline recovery, with no game restart or extra simulation frame.
import assert from 'node:assert/strict';import {createServer} from 'node:http';import {readFileSync,writeFileSync} from 'node:fs';import {resolve,join,extname,sep} from 'node:path';import {withEdge,decodePNG} from './edge.mjs';
const delivery=process.argv[2];assert(delivery,'usage: node tools/web/recovery-prove.mjs DELIVERY [--omit-validation]');
const menu=process.argv.includes('--menu');
const root=resolve(delivery),omit=process.argv.includes('--omit-validation');
const server=createServer((req,res)=>{try{const name=decodeURIComponent(new URL(req.url,'http://localhost').pathname).slice(1)||'index.html',path=resolve(root,name);if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}let bytes=readFileSync(path);if(omit && name==='wgpu.mjs'){const source=bytes.toString();assert(/const guarded=[^;\n]+;/.test(source));bytes=Buffer.from(source.replace(/const guarded=[^;\n]+;/,'const guarded=false;'));}res.writeHead(200,{'Content-Type':{'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const url=`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`;
async function wait(c,expression){await c.evaluate(`new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>(${expression})?r(true):Date.now()>end?j(Error(${JSON.stringify('timeout: '+expression)})):setTimeout(f,20);f()})`);}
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
async function capture(c,name,settled=true){if(settled){await pictureReady(c);await c.evaluate('sack.settled().then(()=>sack.renderer.device.queue.onSubmittedWorkDone())');}await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(root,`${name}.png`),bytes);return decodePNG(bytes);}
function compare(a,b,name){assert.deepEqual([a.width,a.height],[b.width,b.height]);let changed=0,maxDelta=0;for(let i=0;i<a.pixels.length;i+=4){let d=0;for(let c=0;c<4;c++)d=Math.max(d,Math.abs(a.pixels[i+c]-b.pixels[i+c]));maxDelta=Math.max(maxDelta,d);if(d)changed++;}assert.equal(changed,0,`${name}: ${changed} pixels changed,max${maxDelta}`);return {changed,maxDelta,pixels:a.width*a.height};}
const results=[];
try{await withEdge(async c=>{
 await c.call('Emulation.setDeviceMetricsOverride',{width:menu?1280:480,height:menu?720:270,deviceScaleFactor:1,mobile:false});await c.call('Page.navigate',{url});await wait(c,'window.sack?.ready');
 await c.evaluate('window.arriving=[];const fetchFile=sack.fetchFile.bind(sack);sack.fetchFile=w=>{const p=fetchFile(w);arriving.push(p);return p}');
 for(let i=0;i<(menu?40:8);i++){if(i===4)for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,code:'KeyB',key:'b',windowsVirtualKeyCode:66});await c.evaluate('(async()=>{sack.step();await Promise.all(arriving.splice(0));await sack.settled()})()');}
 await pictureReady(c);
 if(menu)assert.equal(await c.evaluate('[...sack.renderer.objects.values()].some(p=>p.kind===5 && p.fs.entry.startsWith("screen"))'),true,'the real screen painter must be active');
 const baseline=await capture(c,'recovery-before');const state=await c.evaluate('sack.inspect()');
 assert.equal(await c.evaluate('sack.renderer.firstGamePictureMs>0'),true,'a successful game draw must be distinguished from a loading clear');
 await c.evaluate('window.lostRenderer=sack.renderer;lostRenderer.device.destroy()');
 await wait(c,'sack.recoveries.length===1 && !sack.recovery');
 assert.deepEqual(await c.evaluate('sack.inspect()'),state,'device recovery changed the live world or clock');
 assert.equal(await c.evaluate('lostRenderer.closed && sack.renderer!==lostRenderer && !sack.stopped'),true);
 results.push({name:'device-destroy',...compare(baseline,await capture(c,'recovery-after'),'device recovery')});
 // The next failure waits before device teardown, so the last complete picture can be inspected.
 await c.evaluate('window.releaseRecovery=null;const gate=new Promise(r=>releaseRecovery=r),recover=sack.recover.bind(sack);sack.recover=async reason=>{await gate;return recover(reason)};');
 // Compile a valid new pipeline for an incompatible target, then demand it in the existing pass.
 // This reaches first-use validation with either the synchronous opening path or the async inventory path.
 await c.evaluate(`(async()=>{
  const r=sack.renderer,graphics=[...r.objects].filter(([,p])=>p.kind===5),old=graphics[0][1];
  const vertex=r.keep(4,{...old.vs}),fragment=r.keep(4,{...old.fs}),spec=[...old.words];spec[0]=vertex;spec[1]=fragment;
  let at=14;for(let slot=0;slot<spec[2];slot++){at++;const attributes=spec[at++];at+=attributes;}
  spec[at]=spec[at]===9?3:9;
  let bad;try{bad=r.create(5,spec,new Uint8Array());}catch(error){if(error.message!=='its pipeline is still being prepared')throw error;}
  if(!bad){await Promise.all([...r.pipelineCache.values()].map(ticket=>ticket.finished));bad=r.create(5,spec,new Uint8Array());}
  for(const [id,p] of graphics)r.objects.set(id,{...r.object(bad,5),vs:p.vs,words:p.words,validated:false});
  sack.step(0n);
 })()`);
 await wait(c,'!!sack.recovery && sack.renderer.errors.length>0');
 const afterFault=await c.evaluate('sack.inspect()');
 results.push({name:'invalid-pipeline-kept-picture',...compare(baseline,await capture(c,'recovery-held',false),'late invalid pipeline')});
 await c.evaluate('releaseRecovery();sack.settled()');await wait(c,'sack.recoveries.length===2 && !sack.recovery');
 assert.deepEqual(await c.evaluate('sack.inspect()'),afterFault,'pipeline recovery changed the live world or clock');
 results.push({name:'invalid-pipeline-rebuilt',...compare(baseline,await capture(c,'recovery-rebuilt'),'rebuilt pipeline')});
 assert.deepEqual(await c.evaluate('sack.renderer.errors'),[]);assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(c.errors,[]);
 assert.equal(await c.evaluate('sack.recoveries.length'),2);await c.evaluate('sack.step();sack.settled()');assert.equal(await c.evaluate('sack.stopped'),false);
 await c.evaluate('sack.close()');
});const proof={status:'PASS',results};writeFileSync(join(root,'recovery.json'),JSON.stringify(proof,null,2));console.log(JSON.stringify(proof,null,2));}finally{await new Promise(r=>server.close(r));}
