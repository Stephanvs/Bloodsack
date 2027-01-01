// Native versus isolated Edge: actual recorded input, persistent lamps, bounce and camera movement.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, join, extname, sep } from 'node:path';
import { withEdge, decodePNG, pictureReady } from './edge.mjs';

const [delivery, baselines] = process.argv.slice(2);
assert(delivery && baselines, 'usage: node tools/web/lamps-prove.mjs DELIVERY NATIVE_FOLDER [--omit-bounce] [--tiles] [--omit-late-sheet]');
const root=resolve(delivery), native=resolve(baselines);
const omitBounce=process.argv.includes('--omit-bounce');
const tiles=process.argv.includes('--tiles'),omitSheet=process.argv.includes('--omit-late-sheet');
let releaseSheet,sheetRequested=false;
const sheetReady=new Promise(r=>releaseSheet=r);
let downloadBytes=0,startupBytes=0;
const checks=JSON.parse(readFileSync(join(native,'checks.json'),'utf8'));
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'};
const server=createServer(async(req,res)=>{
  try {
    const url=new URL(req.url,'http://localhost'),name=url.pathname==='/'?'index.html':decodeURIComponent(url.pathname).slice(1),path=resolve(root,name);
    if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
    let bytes=readFileSync(path);
    if(tiles && name==='images.json')bytes=Buffer.from(JSON.stringify(JSON.parse(bytes).filter(p=>p!=='tiles.png')));
    if(tiles && name==='assets/tiles.png'){sheetRequested=true;await sheetReady;}
    downloadBytes+=bytes.length;
    if(omitBounce && name==='wgpu.mjs'){
      const source=bytes.toString();assert(source.includes('state.pass.dispatchWorkgroups(...w);'));
      bytes=Buffer.from(source.replace('state.pass.dispatchWorkgroups(...w);',"if (state.pipeline.vs.entry !== 'bounce_sources_cs') state.pass.dispatchWorkgroups(...w);"));
    }
    res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
  } catch {res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const results=[];
try {
  await withEdge(async cdp=>{
    await cdp.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
    await cdp.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});
    await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+14000;const check=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#status')?.textContent)):setTimeout(check,20);check()})`);
    startupBytes=downloadBytes;
    await cdp.evaluate("sack.canvas.width=480;sack.canvas.height=270;document.querySelector('#status').style.display='none';sack.canvas.focus()");
    for(let i=0;i<20;i++){
      if(tiles && i===4){
        assert(sheetRequested,'the first scenes must request the absent atlas');
        if(!omitSheet){releaseSheet();await cdp.evaluate('sack.images.get("tiles.png")');}
      }
      if([4,8,12,16].includes(i)){
        const key=i===8?'d':'b';
        for(const type of ['keyDown','keyUp'])await cdp.call('Input.dispatchKeyEvent',{type,code:`Key${key.toUpperCase()}`,key,windowsVirtualKeyCode:key.toUpperCase().charCodeAt(0)});
      }
      await cdp.evaluate('sack.step();sack.settled()');
      const check=checks.find(c=>c.frame===i+1);if(!check)continue;
      await pictureReady(cdp);
      assert.deepEqual(await cdp.evaluate('sack.inspect()'),JSON.parse(check.state),`${check.name}: full native state differs`);
      await cdp.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');
      await cdp.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
      const bytes=Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png'})).data,'base64');
      writeFileSync(join(root,`${check.name}${omitBounce||omitSheet?'-omitted':''}-edge.png`),bytes);
      const got=decodePNG(bytes),want=decodePNG(readFileSync(join(native,`${check.name}.png`)));
      assert.equal(got.width,want.width);assert.equal(got.height,want.height);
      let mismatched=0,maxDelta=0;
      for(let pixel=0;pixel<want.width*want.height;pixel++){
        let delta=0;for(let channel=0;channel<4;channel++)delta=Math.max(delta,Math.abs(want.pixels[pixel*4+channel]-got.pixels[pixel*4+channel]));
        maxDelta=Math.max(maxDelta,delta);if(delta>6)mismatched++;
      }
      results.push({name:check.name,frame:check.frame,mismatched,maxDelta,pixels:want.width*want.height});
      if(mismatched)console.log(await cdp.evaluate('({problems:sack.problems,gpu:sack.renderer.errors,shaders:[...sack.renderer.objects.values()].filter(o=>o.kind===4).map(o=>o.entry)})'));
      assert.equal(mismatched,0,`${check.name}: ${mismatched} pixels differ by more than 6, max ${maxDelta}`);
    }
    assert.deepEqual(await cdp.evaluate('sack.problems'),[]);assert.deepEqual(await cdp.evaluate('sack.renderer.errors'),[]);assert.deepEqual(cdp.errors,[]);
    assert.equal(await cdp.evaluate("sack.withBytes(['broken.png',Uint8Array.of(1,2,3)],(...args)=>sack.exports.sack_web_picture(sack.id,...args))"),0);
    assert.match(await cdp.evaluate('sack.problems.at(-1)'),/could not decode.*broken\.png/);
    await cdp.evaluate('sack.close()');
  });
  assert.equal(results.length,tiles?8:6);
  const direct=decodePNG(readFileSync(join(root,'direct-edge.png'))),bounce=decodePNG(readFileSync(join(root,'bounce-edge.png')));
  let changed=0;for(let i=0;i<direct.pixels.length;i+=4)if([0,1,2].some(c=>Math.abs(direct.pixels[i+c]-bounce.pixels[i+c])>6))changed++;
  assert(changed>100,`bounce should visibly light the other room; only ${changed} pixels changed`);
  const controls=[];
  if(tiles){
    const final=decodePNG(readFileSync(join(root,'bounce-again-edge.png')));
    for(const name of ['no-animation','no-flip','no-shadow']){
      const other=decodePNG(readFileSync(join(native,`${name}.png`)));
      let changed=0;
      for(let i=0;i<final.pixels.length;i+=4)if([0,1,2].some(c=>Math.abs(final.pixels[i+c]-other.pixels[i+c])>6))changed++;
      assert(changed>20,`${name} control must change the picture; only ${changed} pixels changed`);
      if(name==='no-shadow')assert(changed>900,'the standing tile must change pixels beyond its 30x30 box');
      controls.push({name,changed});
    }
  }
  const proof={status:'PASS',startupBytes,downloadBytes,results,controls};
  writeFileSync(join(root,'lamps.json'),JSON.stringify(proof,null,2));
  console.log(JSON.stringify(proof,null,2));
} finally {releaseSheet();await new Promise(r=>server.close(r));}
