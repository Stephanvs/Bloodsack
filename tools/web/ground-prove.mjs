// Actual native/Edge terrain pictures, edits and recovery without another game update.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';

const [delivery,baseline]=process.argv.slice(2);
assert(delivery && baseline,'usage: node tools/web/ground-prove.mjs DELIVERY NATIVE_FOLDER');
const root=resolve(delivery),native=resolve(baseline),checks=JSON.parse(readFileSync(join(native,'checks.json'),'utf8'));
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.png':'image/png'};
const server=createServer((req,res)=>{try{
 const name=decodeURIComponent(new URL(req.url,'http://localhost').pathname).slice(1)||'index.html',path=resolve(root,name);
 if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
 const bytes=readFileSync(path);res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
async function wait(c,expression){await c.evaluate(`new Promise((r,j)=>{const end=Date.now()+25000;const f=()=>(${expression})?r(true):Date.now()>end?j(Error(${JSON.stringify('timeout: '+expression)})):setTimeout(f,20);f()})`);}
async function pictureReady(c){
 await c.evaluate(`(async()=>{
  await sack.settled();const state=sack.inspect(),end=Date.now()+30000;
  while(!sack.renderer.lastSubmittedFrame?.basic){
   sack.exports.sack_web_redraw(sack.id);await sack.renderer.flush();
   if(sack.renderer.errors.length || sack.problems.length)throw Error(JSON.stringify({gpu:sack.renderer.errors,problems:sack.problems}));
   if(Date.now()>end)throw Error('complete terrain picture timeout');
   if(!sack.renderer.lastSubmittedFrame?.basic)await new Promise(requestAnimationFrame);
  }
  if(JSON.stringify(sack.inspect())!==JSON.stringify(state))throw Error('waiting for terrain pipelines changed the world or clock');
 })()`);
}
async function capture(c,name){
 await pictureReady(c);
 await c.evaluate('sack.settled().then(()=>sack.renderer.device.queue.onSubmittedWorkDone())');
 await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
 const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(root,`${name}-edge.png`),bytes);return decodePNG(bytes);
}
function difference(a,b){
 assert.deepEqual([a.width,a.height],[b.width,b.height]);let mismatched=0,maxDelta=0;
 for(let p=0;p<a.pixels.length;p+=4){let d=0;for(let c=0;c<4;c++)d=Math.max(d,Math.abs(a.pixels[p+c]-b.pixels[p+c]));maxDelta=Math.max(maxDelta,d);if(d>6)mismatched++;}
 return {mismatched,maxDelta,pixels:a.width*a.height};
}
function compare(a,b,name){const result={name,...difference(a,b)};assert(result.mismatched*1000<=result.pixels,JSON.stringify(result));console.log(JSON.stringify(result));return result;}
const results=[],pictures=new Map();
try{await withEdge(async c=>{
 c.timeoutMs=45000;
 await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
 await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});await wait(c,'window.sack?.ready');
 await c.evaluate("sack.canvas.width=480;sack.canvas.height=270;document.querySelector('#status').style.display='none';sack.canvas.focus();sack.pollPads=()=>{};sack.rawTexts=[];const text=sack.text.bind(sack);sack.text=(p,n)=>{const value=text(p,n);sack.rawTexts.push(value);return value}");
 for(let frame=0;frame<16;frame++){
  if(frame===4||frame===8){const key=frame===4?'b':'p';for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,code:`Key${key.toUpperCase()}`,key,windowsVirtualKeyCode:key.toUpperCase().charCodeAt(0)});}
  await c.evaluate('sack.step();sack.settled()');
  const check=checks.find(x=>x.frame===frame+1);if(!check)continue;
  const state=await c.evaluate('sack.inspect();sack.rawTexts.at(-1)');assert.equal(state,check.state,`${check.name}: native world differs`);
  const got=await capture(c,check.name);pictures.set(check.name,got);
  results.push(compare(decodePNG(readFileSync(join(native,`${check.name}.png`))),got,check.name));
  assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(await c.evaluate('sack.renderer.errors'),[]);
 }
 assert(difference(pictures.get('kept'),pictures.get('dig-kept')).mismatched>100,'dig must change the picture');
 assert(difference(pictures.get('dig-kept'),pictures.get('paint-kept')).mismatched>100,'paint must change the picture');
 assert.equal(await c.evaluate('[...sack.renderer.objects.values()].some(p=>p.kind===5 && p.fs.entry==="ground_layer_fs")'),true,'actual material pipeline is missing');
 const state=await c.evaluate('sack.inspect()');
 assert.equal(state.world.resources.dug,true);assert.equal(state.world.resources.painted,true);
 await c.evaluate('window.lostRenderer=sack.renderer;lostRenderer.device.destroy()');
 await wait(c,'sack.recoveries.length===1 && !sack.recovery');
 assert.deepEqual(await c.evaluate('sack.inspect()'),state,'device recovery changed the world or clock');
 assert.equal(await c.evaluate('lostRenderer.closed && sack.renderer!==lostRenderer && !sack.stopped'),true);
 const recovered=await capture(c,'recovered');
 results.push(compare(decodePNG(readFileSync(join(native,'recovered.png'))),recovered,'device-recovered'));
 assert.equal(await c.evaluate('[...sack.renderer.objects.values()].some(p=>p.kind===5 && p.fs.entry==="ground_layer_fs")'),true,'material pipeline was not rebuilt');
 assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(await c.evaluate('sack.renderer.errors'),[]);assert.deepEqual(c.errors,[]);
 await c.evaluate('sack.close()');
});
 const report={status:'PASS',results};writeFileSync(join(root,'ground-proof.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
}finally{await new Promise(r=>server.close(r));}
