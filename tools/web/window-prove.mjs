// A normal game's window requests, real browser locks and complete native replay.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {spawnSync} from 'node:child_process';
import {withEdge} from './edge.mjs';
const [delivery,executable,recordPath]=process.argv.slice(2);
assert(delivery && executable && recordPath,'usage: node tools/web/window-prove.mjs DELIVERY NATIVE_EXE RECORD_JSON [--omit-capture]');
const root=resolve(delivery),omit=process.argv.includes('--omit-capture');
const server=createServer((req,res)=>{
 try{const name=decodeURIComponent(new URL(req.url,'http://localhost').pathname).slice(1)||'index.html',path=resolve(root,name);if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
 let bytes=readFileSync(path);if(omit && name==='host.mjs'){const source=bytes.toString();assert(source.includes('this.canvas.requestPointerLock()'));bytes=Buffer.from(source.replace('this.canvas.requestPointerLock()',`Promise.reject(Error('deliberately omitted cursor capture'))`));}
 res.writeHead(200,{'Content-Type':{'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'}[extname(path)]||'application/octet-stream'}).end(bytes);
 }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const url=`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`;
let frames,states;
async function wait(c,expression){const limit=omit && expression==='document.pointerLockElement===sack.canvas'?500:10000;await c.evaluate(`new Promise((r,j)=>{const end=Date.now()+${limit};const check=()=>(${expression})?r(true):Date.now()>end?j(Error(${JSON.stringify('timed out: '+expression)})):setTimeout(check,20);check()})`);}
async function key(c,letter){for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,code:`Key${letter}`,key:letter.toLowerCase(),windowsVirtualKeyCode:letter.charCodeAt(0)});}
try{
 await withEdge(async c=>{
  await c.call('Browser.setPermission',{permission:{name:'fullscreen',allowWithoutGesture:true},setting:'granted',origin:new URL(url).origin});
  await c.call('Browser.setPermission',{permission:{name:'pointer-lock'},setting:'granted',origin:new URL(url).origin});
  await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:2,mobile:false,screenWidth:480,screenHeight:270});
  await c.call('Page.navigate',{url});await wait(c,'window.sack?.ready');
  await c.evaluate(`window.framesTaken=[];window.statesTaken=[];window.tick=()=>{const r=sack.canvas.getBoundingClientRect(),d=devicePixelRatio;framesTaken.push({events:sack.queue.map(e=>({...e})),width:Math.round(r.width*d),height:Math.round(r.height*d),points_w:r.width,points_h:r.height,density:d,ns:16666667});sack.step();statesTaken.push(sack.inspect());}`);
  await c.evaluate('tick()');
  // Headless Edge's root is valid for pointer lock only in fullscreen; a plain button establishes that limit too.
  await key(c,'F');await c.evaluate('tick()');await wait(c,'!!document.fullscreenElement');
  await key(c,'C');await c.evaluate('tick()');await wait(c,'document.pointerLockElement===sack.canvas');
  await c.call('Input.dispatchMouseEvent',{type:'mouseMoved',x:240,y:135});
  await c.call('Input.dispatchMouseEvent',{type:'mouseMoved',x:270,y:145});
  const movement=await c.evaluate('sack.queue.filter(e=>e.kind==="travel")');
  await c.evaluate('tick()');
  assert(await c.evaluate('Math.abs(statesTaken.at(-1).world.resources.seen.travel[0])+Math.abs(statesTaken.at(-1).world.resources.seen.travel[1])>0'),`captured travel must reach game: ${JSON.stringify(movement)}`);
  assert.deepEqual(await c.evaluate('statesTaken.at(-1).world.resources.seen.travel'),[60,20],'30x10 points must travel 60x20 pixels at density2');
  await key(c,'C');await c.evaluate('tick()');await wait(c,'!document.pointerLockElement');
  assert.equal(await c.evaluate('sack.canvas.style.cursor'),'default');
  await key(c,'F');await c.evaluate('tick()');await wait(c,'!document.fullscreenElement');
  await c.call('Emulation.setDeviceMetricsOverride',{width:270,height:480,deviceScaleFactor:3,mobile:false,screenWidth:270,screenHeight:480});
  await c.evaluate('tick()');
  assert.deepEqual(await c.evaluate('statesTaken.at(-1).world.resources.seen.points'),[270,480]);
  assert.deepEqual(await c.evaluate('statesTaken.at(-1).world.resources.seen.pixels'),[810,1440]);
  assert.equal(await c.evaluate('statesTaken.at(-1).world.resources.seen.density'),3);
  await key(c,'Q');await c.evaluate('tick();if(!sack.stopped)tick()');
  assert.equal(await c.evaluate('sack.stopped && !document.querySelector("#message").hidden'),true);
  assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(c.errors,[]);
  frames=await c.evaluate('framesTaken');states=await c.evaluate('statesTaken');
 });
 writeFileSync(resolve(recordPath),JSON.stringify(frames));
 const native=spawnSync(resolve(executable),[resolve(recordPath)],{encoding:'utf8',windowsHide:true});
 assert.equal(native.status,0,native.stderr||native.stdout);
 const expected=JSON.parse(native.stdout).map(JSON.parse);assert.deepEqual(states,expected,'complete window-request states differ from native replay');
 console.log(JSON.stringify({status:'PASS',frames:frames.length,states:states.length,densities:[2,3],capture:true,release:true,travel:true,fullscreen:true,resize:true,quit:true,headlessLockRequiresFullscreen:true}));
}finally{await new Promise(r=>server.close(r));}
