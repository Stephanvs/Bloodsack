// Replays actual CDP input against the native sack-new fixture, including every captured menu frame.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, join, extname, sep } from 'node:path';
import { withEdge, decodePNG, pictureReady } from './edge.mjs';
import {recordPictureInput,replayPictureInput} from './picture-input.mjs';

const [delivery, baselines] = process.argv.slice(2);
assert(delivery && baselines, 'usage: node tools/web/menu-prove.mjs DELIVERY NATIVE_MENU_PROOF [--omit-menu] [--omit-picture-progress]');
const root = resolve(delivery), native = resolve(baselines);
const runs = JSON.parse(readFileSync(join(native, 'replay.json'), 'utf8'));
const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
const omit = process.argv.includes('--omit-menu');
const liveGlyphs = process.argv.includes('--live-glyphs');
const canvasPNG = process.argv.includes('--canvas-png');
let downloadBytes = 0;
const server = createServer((req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost'), name = url.pathname === '/' ? 'index.html' : decodeURIComponent(url.pathname).slice(1), path = resolve(root, name);
    if (!path.startsWith(root + sep)) { res.writeHead(403).end(); return; }
    let bytes = readFileSync(path);
    downloadBytes += bytes.length;
    if (canvasPNG && name === 'host.mjs') {
      const source=bytes.toString(); assert(source.includes('&& this.exports.sack_web_picture'));
      bytes=Buffer.from(source.replace('&& this.exports.sack_web_picture', '&& false'));
    }
    if (omit && name === 'wgpu.mjs') {
      const source = bytes.toString(); assert(source.includes('state.pass.draw(...w);'));
      bytes = Buffer.from(source.replace('state.pass.draw(...w);', "if (!state.pipeline.vs.entry.includes('screen')) state.pass.draw(...w);"));
    }
    res.writeHead(200, { 'Content-Type': mime[extname(path)] || 'application/octet-stream', 'Cache-Control': 'no-store' }).end(bytes);
  } catch { res.writeHead(404).end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const results = [], deliveries = [], browserChecks = [], replays = [];
try {
  for (const run of runs) await withEdge(async cdp => {
    downloadBytes = 0;
    await cdp.call('Emulation.setDeviceMetricsOverride', { width:1280, height:720, deviceScaleFactor:1, mobile:false });
    await recordPictureInput(cdp);
    await cdp.call('Page.navigate', { url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1` });
    await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+14000;const check=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#status')?.textContent)):setTimeout(check,20);check()})`);
    assert(downloadBytes <= 4550000, `starter startup exceeds the 4.55 MB size guard: ${downloadBytes}`);
    const startupBytes = downloadBytes;
    if(liveGlyphs)assert.equal(await cdp.evaluate('sack.exports.sack_web_live_picture(sack.id,1)'),1);
    await cdp.evaluate("document.querySelector('#status').style.display='none'; window.arriving=[]; const fetchFile=sack.fetchFile.bind(sack); sack.fetchFile=want=>{const p=fetchFile(want);arriving.push(p);return p}");
    for (let frame=0; frame<run.frames.length; frame++) {
      for (const e of run.frames[frame].events) {
        if (e.kind === 'pointer') await cdp.call('Input.dispatchMouseEvent', { type:'mouseMoved', x:e.x, y:e.y });
        else if (e.button === 'MouseLeft') await cdp.call('Input.dispatchMouseEvent', { type:e.kind==='down'?'mousePressed':'mouseReleased', x:lastPointer(run.frames,frame).x, y:lastPointer(run.frames,frame).y, button:'left', clickCount:1 });
        else {
          const button=e.button, code=button.length===1?`Key${button}`:button, key=button.length===1?button.toLowerCase():button;
          const virtual={Enter:13,Escape:27,Tab:9,ArrowDown:40,ArrowUp:38}[button] || key.toUpperCase().charCodeAt(0);
          await cdp.call('Input.dispatchKeyEvent', { type:e.kind==='down'?'keyDown':'keyUp', code, key, windowsVirtualKeyCode:virtual });
        }
      }
      await cdp.evaluate('(async()=>{sack.step();await Promise.all(arriving.splice(0));await sack.settled()})()');
      await pictureReady(cdp);
      const check=run.checks.find(c=>c.frame===frame+1);
      if (!check) continue;
      if(liveGlyphs){
        const before=await cdp.evaluate('(sack.inspect(),sack.snapshotText)');
        await cdp.evaluate('(async()=>{for(let i=0;i<64;i++){if(!sack.exports.sack_web_redraw(sack.id))throw Error("menu redraw failed");await sack.settled();}})()');
        assert.equal(await cdp.evaluate('(sack.inspect(),sack.snapshotText)'),before,'glyph preparation redraw advanced game state');
      }
      await cdp.evaluate('sack.inspect()');const state=await cdp.evaluate('sack.snapshotText');
      assert.equal(JSON.parse(state).world.resources.front.page,JSON.parse(check.state).world.resources.front.page,`${check.name}: the recorded menu action must still reach its intended page`);
      await cdp.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');
      await cdp.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
      const bytes=Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png'})).data,'base64');
      writeFileSync(join(root,`${check.name}-edge.png`),bytes);
      browserChecks.push({name:check.name,frame:check.frame,state,bytes});
    }
    assert.deepEqual(await cdp.evaluate('sack.problems'),[]); assert.deepEqual(await cdp.evaluate('sack.renderer.errors'),[]);assert.deepEqual(cdp.errors,[]);
    deliveries.push({ run:run.name, startupBytes, ...await cdp.evaluate('({wasmBytes:sack.wasmBytes,firstPictureMs:sack.renderer.firstPictureMs,firstGamePictureMs:sack.renderer.firstGamePictureMs})') });
    const progress=await cdp.evaluate('sack.pictureProgress');
    assert.equal(progress.length,run.frames.length,'run prepare-picture-input.py: every game frame needs its actual incoming picture progress');
    replays.push({...run,frames:run.frames.map((frame,i)=>({...frame,picture:progress[i]}))});
    await cdp.evaluate('sack.close()');
  });
  writeFileSync(join(root,'menus-browser.json'),JSON.stringify(browserChecks.map(({bytes,...row})=>row)));
  const expected=replayPictureInput(native,replays,process.argv.includes('--omit-picture-progress')).flatMap(run=>run.checks);
  for(const check of browserChecks){
    const wanted=expected.find(row=>row.name===check.name);assert(wanted,check.name);
    assert.equal(check.state===wanted.state,true,`${check.name}: raw browser state differs from native with the same picture input`);
    const got=decodePNG(check.bytes),want=decodePNG(readFileSync(join(native,`${check.name}.png`)));
    assert.equal(got.width,want.width);assert.equal(got.height,want.height);
    let mismatched=0,maxDelta=0;
    for(let pixel=0;pixel<want.width*want.height;pixel++){let delta=0;for(let channel=0;channel<4;channel++)delta=Math.max(delta,Math.abs(want.pixels[pixel*4+channel]-got.pixels[pixel*4+channel]));maxDelta=Math.max(maxDelta,delta);if(delta>(liveGlyphs?0:6))mismatched++;}
    results.push({name:check.name,frame:check.frame,mismatched,maxDelta,pixels:want.width*want.height});
    assert.equal(mismatched,0,`${check.name}: ${mismatched} pixels differ beyond the selected tolerance, max ${maxDelta}`);
  }
  assert.equal(results.length,6);
  writeFileSync(join(root,'menus.json'),JSON.stringify({status:'PASS',results,deliveries},null,2));
  console.log(JSON.stringify({status:'PASS',results,deliveries},null,2));
} finally { await new Promise(r=>server.close(r)); }

function lastPointer(frames,at) { for(let i=at;i>=0;i--){const pointer=frames[i].events.findLast(e=>e.kind==='pointer');if(pointer)return pointer;}throw Error('mouse press without a pointer'); }
