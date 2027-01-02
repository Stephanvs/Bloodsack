// Trace ordinary recorded input through the real page loop. Use an uncontended GPU turn.
// node tools/web/hitch-prove.mjs DELIVERY RECORDING OUTPUT [--cpu] [--short] [--title-only]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync,openSync,writeSync,closeSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {createHash} from 'node:crypto';
import {withEdge} from './edge.mjs';
import {installHitches} from './hitch-page.mjs';
const [delivery,recording,destination]=process.argv.slice(2);assert(destination);const titleOnly=process.argv.includes('--title-only');
const root=resolve(delivery),out=resolve(destination);mkdirSync(out,{recursive:true});
const lines=readFileSync(recording,'utf8').split(/\r?\n/);let frame=0,enter=null;const events=[];
for(const line of lines){const p=line.split(' ');if(p[0]==='step')frame+=Number(p[1]);else if(['down','up'].includes(p[0])){if(p[1]==='Enter'&&p[0]==='down'&&enter===null)enter=frame;else if(p[1]!=='Enter')events.push({frame,event:{kind:p[0],button:p[1]}});}else if(['left','right'].includes(p[0]))events.push({frame,event:{kind:p[0],x:Number(p[1]),y:Number(p[2])}});}
assert(enter!==null);const schedule=events.map(e=>({ms:Math.max(0,(e.frame-enter-1)*1000/60),event:e.event}));
const server=createServer((req,res)=>{try{const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));const bytes=readFileSync(path);res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
let traceDone;
try{await withEdge(async c=>{
 c.timeoutMs=240000;
 await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
 await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${installHitches.toString()})()`});
 await c.call('Tracing.start',{categories:'devtools.timeline,v8,blink.user_timing,disabled-by-default-v8.gc',transferMode:'ReturnAsStream'});
 await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&seed=1`});
 await c.evaluate('new Promise((r,j)=>{const end=Date.now()+90000;let stable;const f=()=>{const ready=window.sack?.ready&&hitches.ready&&sack.renderer.lastSubmittedFrame?.basic&&sack.windowRequest?.playing===false;if(ready){stable??=Date.now();if(Date.now()-stable>500)return r(true);}else stable=undefined;Date.now()>end?j(Error("title timeout")):setTimeout(f,20);};f()})');
 await c.evaluate(`hitches.schedule=${JSON.stringify(schedule)};sack.setQuality('native');sack.canvas.focus();performance.mark('hitch-clock');hitches.clock=performance.now();if(!${titleOnly})hitches.startedAt=performance.now();true`);
 if(process.argv.includes('--cpu')){await c.call('Profiler.enable');await c.call('Profiler.setSamplingInterval',{interval:1000});await c.call('Profiler.start');}
 if(!titleOnly)await c.call('Input.dispatchKeyEvent',{type:'keyDown',code:'Enter',key:'Enter',windowsVirtualKeyCode:13});
 if(!titleOnly)await c.call('Input.dispatchKeyEvent',{type:'keyUp',code:'Enter',key:'Enter',windowsVirtualKeyCode:13});
 if(titleOnly){const until=Date.now()+8000;let move=0;while(Date.now()<until){await c.call('Input.dispatchMouseEvent',{type:'mouseMoved',x:620+(move%3)*20,y:320+(move%6)*40,buttons:0});move++;await new Promise(r=>setTimeout(r,100));}}
 const limit=titleOnly?1:process.argv.includes('--short')?15000:Math.min(230000,(frame-enter)*1000/60+15000);
 await c.evaluate(`new Promise((r,j)=>{const end=Date.now()+${limit};const f=()=>hitches.done?r(true):sack.failed?j(Error(sack.problems.join(';'))):Date.now()>end?r(false):setTimeout(f,250);f()})`).then(done=>console.log('finished',done));
 await c.evaluate('cancelAnimationFrame(sack.animation);true');await c.evaluate('sack.settled()');
 if(process.argv.includes('--cpu')){const {profile}=await c.call('Profiler.stop');writeFileSync(join(out,'run.cpuprofile'),JSON.stringify(profile));}
 const data=await c.evaluate('(()=>{const state=sack.inspect();return{...hitches,active:undefined,source:{timeOrigin:performance.timeOrigin,firstTitleMs:sack.renderer.firstGamePictureMs,titleOnly:hitches.startedAt===undefined},state,problems:sack.problems,gpu:sack.renderer.errors,audio:{state:sack.audio?.state,sources:sack.audioSources?.size},endPage:state.world.resources.front.page};})()');
 data.source.files=Object.fromEntries(['game.wasm','host.mjs','wgpu.mjs'].map(name=>[name,createHash('sha256').update(readFileSync(join(root,name))).digest('hex')]));
 data.source.profilerSha256=createHash('sha256').update(installHitches.toString()).digest('hex');
 writeFileSync(join(out,'run.json'),JSON.stringify(data));
 writeFileSync(join(out,'end.png'),Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64'));
 const previous=c.onEvent;c.onEvent=(method,params)=>{previous?.(method,params);if(method==='Tracing.tracingComplete')traceDone?.(params);};
 const completed=new Promise(r=>traceDone=r);await c.call('Tracing.end');const trace=await completed;
 const fd=openSync(join(out,'trace.json'),'w');try{let eof=false;while(!eof){const chunk=await c.call('IO.read',{handle:trace.stream});writeSync(fd,chunk.base64Encoded?Buffer.from(chunk.data,'base64'):chunk.data);eof=chunk.eof;}await c.call('IO.close',{handle:trace.stream});}finally{closeSync(fd);}
 await c.evaluate('sack.close()');assert.deepEqual(data.problems,[]);assert.deepEqual(data.gpu,[]);assert.deepEqual(c.errors,[]);
 console.log(JSON.stringify({endPage:data.endPage,frames:data.frames.length,playing:data.frames.filter(f=>f.playing).length,slow:data.frames.filter(f=>f.playing&&f.gapMs>25).length,worst:Math.max(...data.frames.filter(f=>f.playing).map(f=>f.gapMs)),audio:data.audio}));
});}finally{await new Promise(r=>server.close(r));}
