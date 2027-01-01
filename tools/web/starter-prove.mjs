// Replays a fresh 3D starter with its original native main, including kept lighting and menus.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, join, extname, sep } from 'node:path';
import { gzipSync, brotliCompressSync, constants } from 'node:zlib';
import { withEdge, decodePNG } from './edge.mjs';

const [delivery, baseline]=process.argv.slice(2);
assert(delivery && baseline, 'usage: node tools/web/starter-prove.mjs DELIVERY NATIVE_FOLDER');
const root=resolve(delivery), native=resolve(baseline);
const budget32=process.argv.includes('--budget-32');
const checks=JSON.parse(readFileSync(join(native,'checks.json'),'utf8'));
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'};
let downloaded=0,files=new Map();
const server=createServer((req,res)=>{
 try {
  const name=new URL(req.url,'http://localhost').pathname;
  const path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));
  if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
  let bytes=readFileSync(path);
  if(budget32 && path.endsWith('wgpu.mjs')){
    const source=bytes.toString();const budget='maxColorAttachmentBytesPerSample: Math.min(128, adapter.limits.maxColorAttachmentBytesPerSample)';
    assert(source.includes(budget));bytes=Buffer.from(source.replace(budget,'maxColorAttachmentBytesPerSample: 32'));
  }
  downloaded+=bytes.length;files.set(path,bytes);
  res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
 }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const url=`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`;
const results=[];
try {
 await withEdge(async cdp=>{
  await cdp.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
  await cdp.call('Page.navigate',{url});
  await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+20000;const check=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#status')?.textContent)):setTimeout(check,20);check()})`);
  await cdp.evaluate("sack.canvas.width=480;sack.canvas.height=270;document.querySelector('#status').style.display='none';sack.canvas.focus();sack.pollPads=()=>{};sack.rawTexts=[];const text=sack.text.bind(sack);sack.text=(p,n)=>{const value=text(p,n);sack.rawTexts.push(value);return value}");
  for(let frame=0;frame<20;frame++){
   if(frame===3||frame===11||frame===17){
    const key=frame===3?'Enter':'d',code=frame===3?'Enter':'KeyD',windowsVirtualKeyCode=frame===3?13:68;
    for(const type of frame===3?['keyDown','keyUp']:[frame===11?'keyDown':'keyUp'])await cdp.call('Input.dispatchKeyEvent',{type,code,key,windowsVirtualKeyCode});
   }
   await cdp.evaluate('sack.step()');
   await cdp.evaluate('sack.pendingGPU = true; sack.renderer.device.queue.onSubmittedWorkDone().then(()=>sack.pendingGPU=false,e=>{sack.pendingGPU=false;sack.problems.push(String(e))}); true');
   const deadline=Date.now()+65000;
   while(await cdp.evaluate('sack.pendingGPU')){
    if(Date.now()>deadline)throw Error('GPU completion timeout: '+JSON.stringify(await cdp.evaluate('({problems:sack.problems,gpu:sack.renderer.errors,lost:sack.renderer.lost})')));
    await new Promise(r=>setTimeout(r,200));
   }
   const errors=await cdp.evaluate('({problems:sack.problems,gpu:sack.renderer.errors,failed:sack.failed})');
   if(budget32){
    assert(errors.problems.every(p=>p.includes('separate surface and light passes')),JSON.stringify(errors));
    assert.deepEqual(errors.gpu,[]);assert.equal(errors.failed,false);
    if(frame===19){
     const complete=await cdp.evaluate('({basic:sack.renderer.lastSubmittedFrame?.basic,picture:sack.renderer.firstGamePictureMs,problems:sack.problems})');
     assert(complete.basic&&complete.picture&&complete.problems.some(p=>p.includes('separate surface and light passes')),JSON.stringify(complete));
     console.log('PASS 32-byte device draws the complete 3D picture with split solid passes');
    }
    continue;
   }
   if(errors.problems.length||errors.gpu.length||errors.failed)throw Error(JSON.stringify({frame:frame+1,...errors},null,2));
   const check=checks.find(x=>x.frame===frame+1);if(!check)continue;
   const state=await cdp.evaluate('sack.inspect();sack.rawTexts.at(-1)');
   if(state!==check.state){let at=0;while(state[at]===check.state[at])at++;throw Error(JSON.stringify({frame:frame+1,at,actual:state.slice(Math.max(0,at-60),at+180),expected:check.state.slice(Math.max(0,at-60),at+180)}));}
   await cdp.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
   const bytes=Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png'})).data,'base64');
   writeFileSync(join(root,`${check.name}-edge.png`),bytes);
   const got=decodePNG(bytes),want=decodePNG(readFileSync(join(native,`${check.name}.png`)));
   assert.equal(got.width,want.width);assert.equal(got.height,want.height);
   let mismatched=0,maxDelta=0;
   for(let p=0;p<want.width*want.height;p++){
    let d=0;for(let c=0;c<4;c++)d=Math.max(d,Math.abs(want.pixels[p*4+c]-got.pixels[p*4+c]));
    maxDelta=Math.max(maxDelta,d);if(d>6)mismatched++;
   }
   results.push({frame:frame+1,mismatched,maxDelta,pixels:want.width*want.height});
   console.log(JSON.stringify(results.at(-1)));
   assert(mismatched*1000<=want.width*want.height,`frame ${frame+1} exceeds picture tolerance`);
  }
  assert.deepEqual(cdp.errors,[]);
  const first=await cdp.evaluate('({wasmBytes:sack.wasmBytes,firstPictureMs:sack.renderer.firstPictureMs})');
  const report={status:'PASS',results,downloaded,...first,gzip:[...files.values()].reduce((s,b)=>s+gzipSync(b,{level:6}).length,0),brotli:[...files.values()].reduce((s,b)=>s+brotliCompressSync(b,{params:{[constants.BROTLI_PARAM_QUALITY]:6}}).length,0)};
  writeFileSync(join(root,'starter-proof.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
  await cdp.evaluate('sack.close()');
 });
}finally{await new Promise(r=>server.close(r));}
