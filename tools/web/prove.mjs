// Isolated headless Edge proof. Never attaches to an existing browser or profile.
// node tools/web/prove.mjs DELIVERY NATIVE_STATE [SAMPLES=3]
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { resolve, join, extname, sep } from 'node:path';
import { tmpdir } from 'node:os';
import { CDP, decodePNG, pictureReady } from './edge.mjs';

const [delivery, state, sampleArg = '3'] = process.argv.slice(2);
assert(delivery && state, 'usage: node tools/web/prove.mjs DELIVERY NATIVE_STATE [SAMPLES=3]');
const root = resolve(delivery), expectedText = readFileSync(state, 'utf8').split('\n')[0].trim(), expected = JSON.parse(expectedText);
const samples = Number(sampleArg); assert(Number.isInteger(samples) && samples > 0 && samples <= 10);
const graphicsProof = process.argv.includes('--gpu');
const picturesAt = process.argv.indexOf('--pictures');
const expectedPictures = picturesAt < 0 ? null : process.argv[picturesAt + 1];
const executable = process.env.EDGE || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
if (!existsSync(executable)) throw Error('Headless browser not found. Set EDGE to the absolute path of Microsoft Edge or Chrome.');
const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
let download = 0;
const server = createServer((req, res) => {
  try {
    if (new URL(req.url, 'http://localhost').pathname === '/assets/proof.txt') { res.writeHead(200).end('fetch works\n'); return; }
    if (new URL(req.url, 'http://localhost').pathname === '/assets/proof.wav') {
      const wav=Buffer.alloc(76);wav.write('RIFF');wav.writeUInt32LE(68,4);wav.write('WAVEfmt ',8);wav.writeUInt32LE(16,16);wav.writeUInt16LE(1,20);wav.writeUInt16LE(1,22);wav.writeUInt32LE(48000,24);wav.writeUInt32LE(96000,28);wav.writeUInt16LE(2,32);wav.writeUInt16LE(16,34);wav.write('data',36);wav.writeUInt32LE(32,40);
      res.writeHead(200,{'Content-Type':'audio/wav'}).end(wav);return;
    }
    if (new URL(req.url, 'http://localhost').pathname === '/__test/wgpu-proof.mjs') { res.writeHead(200, { 'Content-Type': 'text/javascript' }).end(readFileSync(new URL('./wgpu-proof.mjs', import.meta.url))); return; }
    const url = new URL(req.url, 'http://localhost'), name = decodeURIComponent(url.pathname) === '/' ? 'index.html' : decodeURIComponent(url.pathname).slice(1), path = resolve(root, name);
    if (!path.startsWith(root + sep)) { res.writeHead(403).end(); return; }
    const bytes = readFileSync(path); download += bytes.length;
    res.writeHead(200, { 'Content-Type': mime[extname(path)] || 'application/octet-stream', 'Cache-Control': 'no-store' }).end(bytes);
  } catch { res.writeHead(404).end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/`;
const wait = ms => new Promise(r => setTimeout(r, ms));

function pixel(png, x, y) { const image = decodePNG(png); assert(x < image.width && y < image.height); return [...image.pixels.subarray((y * image.width + x) * 4, (y * image.width + x) * 4 + 3)]; }

const results = [];
try {
  for (let sample = 0; sample < samples; sample++) {
    const profile = mkdtempSync(join(tmpdir(), 'sack-edge-')), beforeBytes = download;
    const browser = spawn(executable, ['--headless=new', `--user-data-dir=${profile}`, '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--mute-audio', '--enable-unsafe-webgpu', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : []), 'about:blank'], { windowsHide: true, stdio: 'ignore' });
    let cdp, browserCdp;
    try {
      const active = join(profile, 'DevToolsActivePort'), deadline = Date.now() + 15000;
      while (!existsSync(active) && Date.now() < deadline) { assert(browser.exitCode === null, 'Edge exited before its debugger was ready'); await wait(50); }
      assert(existsSync(active), 'Edge did not publish its own debugging port');
      const [port, path] = readFileSync(active, 'utf8').trim().split(/\r?\n/);
      browserCdp = await CDP.connect(`ws://127.0.0.1:${port}${path}`);
      const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      cdp = await CDP.connect(targets.find(x => x.type === 'page').webSocketDebuggerUrl);
      await cdp.call('Runtime.enable'); await cdp.call('Page.enable');
      await cdp.call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
      await cdp.call('Page.navigate', { url: `${base}?manual&mute&seed=73` });
      await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+14000;const check=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#status')?.textContent)):setTimeout(check,20);check()})`);
      if (process.argv.includes('--frame-times')) await cdp.evaluate('window.frameTimes=[]; window.frameLatency=[]; const step=sack.step.bind(sack); sack.step=(...args)=>{const start=performance.now();const result=step(...args);const index=frameTimes.length;frameTimes.push(performance.now()-start);sack.renderer.device.queue.onSubmittedWorkDone().then(()=>frameLatency[index]=performance.now()-start);return result}');
      const key = (type, code, key) => cdp.call('Input.dispatchKeyEvent', { type, code, key, windowsVirtualKeyCode: key.length === 1 ? key.toUpperCase().charCodeAt(0) : 27 });
      await key('keyDown', 'KeyD', 'd');
      await cdp.call('Input.dispatchMouseEvent', { type: 'mousePressed', x: 700, y: 360, button: 'left', clickCount: 1 });
      await cdp.evaluate('sack.step();sack.settled()');
      const first=await pictureReady(cdp);
      await cdp.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
      const png = Buffer.from((await cdp.call('Page.captureScreenshot', { format: 'png' })).data, 'base64');
      const color = pixel(png, 640, 360);
      if (!(color[0] > 100 && color[1] > 100)) {
        writeFileSync(join(root, 'failed.png'), png);
        const diagnostics = await cdp.evaluate('({problems:sack.problems,gpu:sack.renderer.errors,images:[...sack.images.keys()]})');
        assert.fail(`no sprite in first picture: ${color}; ${JSON.stringify(diagnostics)}`);
      }
      if (!sample) writeFileSync(join(root, 'proof.png'), png);
      const pictureDownload = download - beforeBytes;
      for (let i = 1; i < 180; i++) {
        if (i === 45) { await key('keyUp', 'KeyD', 'd'); await key('keyDown', 'KeyW', 'w'); }
        if (i === 90) { await key('keyUp', 'KeyW', 'w'); await cdp.call('Input.dispatchMouseEvent', { type: 'mouseReleased', x: 700, y: 360, button: 'left', clickCount: 1 }); }
        if (i === 100 || i === 120) { await key('keyDown', 'Escape', 'Escape'); await key('keyUp', 'Escape', 'Escape'); }
        await cdp.evaluate('sack.step();sack.settled()');
      }
      const snapshot = await cdp.evaluate('sack.inspect()'); assert.deepEqual(snapshot, expected, 'browser replay differs from native state');
      assert.equal(await cdp.evaluate('sack.snapshotText=== '+JSON.stringify(expectedText)),true,'raw browser replay differs from native state, including full integer identities');
      assert.equal(await cdp.evaluate('sack.audio.state'), 'running', 'first key did not start Web Audio');
      await cdp.evaluate("sack.playFile({path:'proof.wav',volume:1,pan:0,pitch:1})");
      assert(await cdp.evaluate("sack.sounds.get('proof.wav').then(b=>b.length>0)"),'file sound did not decode');
      await cdp.call('Emulation.setTouchEmulationEnabled', { enabled: true });
      await cdp.call('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 100, y: 200, id: 7 }] });
      assert(await cdp.evaluate("sack.queue.some(x=>x.kind==='touchstart')"), 'touch did not arrive');
      await cdp.call('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      await cdp.evaluate("sack.save([{key:'web-proof',text:'7'}]); sack.fetchFile({path:'proof.txt',baked:'',look:false})");
      assert(await cdp.evaluate("sack.files.some(x=>x.path==='proof.txt' && new TextDecoder().decode(x.bytes)==='fetch works\\n')"), 'fetch result did not arrive');
      assert(await cdp.evaluate("(async()=>{await sack.persistence;return (await sack.gameStore.read()).entries.some(x=>x.key==='web-proof'&&x.text==='7');})()"), 'save did not persist');
      const measured = await cdp.evaluate('({firstPictureMs:sack.renderer.firstPictureMs,firstGamePictureMs:sack.renderer.firstGamePictureMs,frames:sack.frames,inputCount:sack.inputCount,problems:sack.problems,gpuErrors:sack.renderer.errors,wasmBytes:sack.wasmBytes})');
      measured.firstFrameRedraws=first.redraws;
      assert(measured.wasmBytes <= 1700000, `Swarm wasm exceeds the 1.7 MB size guard: ${measured.wasmBytes}`);
      if (process.argv.includes('--frame-times')) measured.frameTimes = await cdp.evaluate('(()=>{const stats=a=>{const sorted=a.slice(1).filter(Number.isFinite).sort((a,b)=>a-b);return{samples:sorted.length,meanMs:sorted.reduce((a,b)=>a+b,0)/sorted.length,medianMs:sorted[Math.floor(sorted.length/2)],p95Ms:sorted[Math.floor(sorted.length*.95)]}};return{cpu:stats(frameTimes),completion:stats(frameLatency),shaders:[...sack.renderer.objects.values()].filter(o=>o.kind===4).map(o=>o.entry)}})()');
      assert.deepEqual(measured.problems, []); assert.deepEqual(measured.gpuErrors, []); assert.deepEqual(cdp.errors, []);
      if (graphicsProof) measured.bridge = await cdp.evaluate("import('/__test/wgpu-proof.mjs').then(m=>m.prove())");
      if (expectedPictures) {
        measured.pictures = [];
        await cdp.call('Emulation.setDeviceMetricsOverride', { width:480, height:270, deviceScaleFactor:1, mobile:false });
        await cdp.evaluate("sack.canvas.width=480; sack.canvas.height=270; document.querySelector('#status').style.display='none'");
        for (const [which, name] of [[0,'swarm'],[1,'flat']]) {
          assert.equal(await cdp.evaluate(`sack.exports.sack_web_fixture(sack.id,${which})`), 1);
          await cdp.evaluate('sack.renderer.flush().then(()=>sack.renderer.device.queue.onSubmittedWorkDone())');
          await cdp.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
          const bytes = Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png'})).data,'base64');
          const got = decodePNG(bytes), want = decodePNG(readFileSync(join(expectedPictures,`${name}-direct3d12.png`)));
          assert.equal(got.width,want.width); assert.equal(got.height,want.height);
          let mismatched=0,maxDelta=0;
          for(let pixel=0;pixel<want.width*want.height;pixel++){let delta=0;for(let channel=0;channel<4;channel++)delta=Math.max(delta,Math.abs(want.pixels[pixel*4+channel]-got.pixels[pixel*4+channel]));maxDelta=Math.max(maxDelta,delta);if(delta>6)mismatched++;}
          writeFileSync(join(root,`${name}-edge.png`),bytes);
          measured.pictures.push({name,mismatched,maxDelta,pixels:want.width*want.height});
          assert(mismatched*1000<=want.width*want.height,`${name}: ${mismatched} pixels differ by more than 6, max ${maxDelta}`);
        }
        assert.deepEqual(await cdp.evaluate('sack.renderer.errors'),[]);
      }
      results.push({ ...measured, downloadBytes: pictureDownload, sample: sample + 1 });
      await cdp.evaluate('sack.close()');
    } finally {
      cdp?.ws.close();
      if (browserCdp) { try { await browserCdp.call('Browser.close'); } catch {} browserCdp.ws.close(); }
      if (browser.exitCode === null) await Promise.race([new Promise(r => browser.once('exit', r)), wait(3000)]);
      if (browser.exitCode === null) browser.kill();
      try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch {}
    }
  }
  writeFileSync(join(root, 'proof.json'), JSON.stringify({ method: 'Fresh headless Edge profile per sample; no HTTP cache; loading and actual game GPU-picture completion measured separately from navigation. Manual first frame waits for started compilation and redraws its unchanged cached scene, with no game step; 180 recorded frames through real keyboard/mouse events. This is a functional manual replay, not production-loop startup or physical display latency.', results }, null, 2));
  console.log(JSON.stringify({ status: 'PASS', results }, null, 2));
} finally { await new Promise(r => server.close(r)); }
