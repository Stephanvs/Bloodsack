// Explicit inspector reading with a game whose ordinary voice setting is Never.
// node tools/web/widgets-prove.mjs DELIVERY REPORT.json
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';
const [delivery,destination]=process.argv.slice(2);assert(delivery&&destination,'need delivery and report');const root=resolve(delivery);
const server=createServer((req,res)=>{try{const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream'}).end(readFileSync(path));}catch{res.writeHead(404).end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(){let host;window.proofReading=[];Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const original=h.imports;h.imports=function(...args){const imports=Reflect.apply(original,this,args),message=imports.sack_web_message;imports.sack_web_message=(kind,p,n)=>{if(kind===12)proofReading.push(JSON.parse(new TextDecoder().decode(new Uint8Array(h.exports.memory.buffer,p,n))));return message(kind,p,n);};return imports;};}});}
try{await withEdge(async c=>{
 c.timeoutMs=120000;await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})()`});await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute`});
 await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+90000;const f=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error('open timeout')):setTimeout(f,20);f()})`);
 await c.evaluate('(async()=>{const end=performance.now()+90000;do{sack.step(0n);await sack.settled();await sack.renderer.presented;if(performance.now()>end)throw Error("first picture timeout");}while(!sack.renderer.lastSubmittedFrame?.basic);})()');
 assert.deepEqual(await c.evaluate('sack.widgets||[]'),[],'the ordinary player requested inspector widgets');
 await c.evaluate('sack.inspect()');await c.evaluate('(async()=>{const end=performance.now()+90000;do{sack.step(16666667n);await sack.settled();await sack.renderer.presented;sack.inspect();if(performance.now()>end)throw Error("painted controls timeout: "+JSON.stringify(sack.widgets));await new Promise(r=>setTimeout(r,16));}while(!sack.widgets?.some(w=>w.kind==="Button"));})()');
 const frame=await c.evaluate('sack.inspect();({widgets:sack.widgets,world:sack.snapshot,problems:sack.problems,gpu:sack.renderer.errors,reading:proofReading})');
 assert(frame.widgets.some(w=>w.kind==='Button'&&Number.isFinite(w.x)&&Number.isFinite(w.y)),'no painted button centres with speech off');assert(frame.reading.every(r=>!r.text),'inspection enabled spoken text');
 await c.evaluate('(async()=>{sack.exports.sack_web_redraw(sack.id);await sack.settled();await sack.renderer.presented;})()');
 const redraw=await c.evaluate('sack.inspect();({widgets:sack.widgets,world:sack.snapshot,problems:sack.problems,gpu:sack.renderer.errors,reading:proofReading})');assert.deepEqual(redraw.world,frame.world);assert(redraw.widgets.some(w=>w.kind==='Button'));assert(redraw.reading.every(r=>!r.text));assert.deepEqual(redraw.problems,[]);assert.deepEqual(redraw.gpu,[]);assert.deepEqual(c.errors,[]);
 writeFileSync(destination,JSON.stringify({status:'PASS',method:'Ordinary speech-disabled game first has no inspector widgets. Zero-time preparation avoids advancing loading-page time. Explicit inspect requests painted widget centres in subsequent frames and redraw, without spoken text or world/time changes on redraw.',frameWidgets:frame.widgets,redrawWidgets:redraw.widgets,worldUnchanged:true,reading:redraw.reading,problems:redraw.problems,gpu:redraw.gpu},null,2));await c.evaluate('sack.close()');console.log(JSON.stringify({status:'PASS',frameWidgets:frame.widgets.length,redrawWidgets:redraw.widgets.length}));
});}finally{await new Promise(r=>server.close(r));}
