// Isolated headless Edge proof. Never attaches to an existing browser or profile.
// node tools/web/prove.mjs DELIVERY NATIVE_STATE [SAMPLES=3]
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { resolve, join, extname, sep } from 'node:path';
import { tmpdir } from 'node:os';
import { inflateSync } from 'node:zlib';

const [delivery, state, sampleArg = '3'] = process.argv.slice(2);
assert(delivery && state, 'usage: node tools/web/prove.mjs DELIVERY NATIVE_STATE [SAMPLES=3]');
const root = resolve(delivery), expected = JSON.parse(readFileSync(state, 'utf8').split('\n')[0]);
const samples = Number(sampleArg); assert(Number.isInteger(samples) && samples > 0 && samples <= 10);
const graphicsProof = process.argv.includes('--gpu');
const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
let download = 0;
const server = createServer((req, res) => {
  try {
    if (new URL(req.url, 'http://localhost').pathname === '/assets/proof.txt') { res.writeHead(200).end('fetch works\n'); return; }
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

class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.pending = new Map(); this.errors = [];
    ws.onmessage = event => {
      const m = JSON.parse(event.data), call = this.pending.get(m.id);
      if (call) { this.pending.delete(m.id); clearTimeout(call.timer); m.error ? call.reject(Error(m.error.message)) : call.resolve(m.result); }
      if (m.method === 'Runtime.exceptionThrown') this.errors.push(JSON.stringify(m.params.exceptionDetails));
    };
  }
  static async connect(url) { const ws = new WebSocket(url); await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; }); return new CDP(ws); }
  call(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++this.id, timer = setTimeout(() => { this.pending.delete(id); reject(Error(`CDP timeout: ${method}`)); }, 15000);
      this.pending.set(id, { resolve, reject, timer }); this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async evaluate(expression) {
    const r = await this.call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  }
}

// Decode Chrome's RGB/RGBA PNG, so a clear canvas cannot pass as a first picture.
function pixel(png, x, y) {
  let at = 8, w, h, channels, parts = [];
  while (at < png.length) { const n = png.readUInt32BE(at), type = png.toString('ascii', at + 4, at + 8), b = png.subarray(at + 8, at + 8 + n); if (type === 'IHDR') { w = b.readUInt32BE(0); h = b.readUInt32BE(4); assert.equal(b[8], 8); channels = b[9] === 6 ? 4 : b[9] === 2 ? 3 : 0; assert(channels); } if (type === 'IDAT') parts.push(b); at += n + 12; }
  assert(x < w && y < h); const raw = inflateSync(Buffer.concat(parts)), stride = w * channels; let prior = Buffer.alloc(stride), offset = 0;
  const paeth = (a, b, c) => { const p = a + b - c, aa = Math.abs(p - a), bb = Math.abs(p - b), cc = Math.abs(p - c); return aa <= bb && aa <= cc ? a : bb <= cc ? b : c; };
  for (let row = 0; row <= y; row++) { const filter = raw[offset++], current = Buffer.from(raw.subarray(offset, offset + stride)); offset += stride;
    for (let i = 0; i < stride; i++) { const a = i >= channels ? current[i - channels] : 0, b = prior[i], c = i >= channels ? prior[i - channels] : 0; const add = filter === 0 ? 0 : filter === 1 ? a : filter === 2 ? b : filter === 3 ? (a + b) >> 1 : paeth(a, b, c); current[i] = (current[i] + add) & 255; }
    prior = current;
  }
  return [...prior.subarray(x * channels, x * channels + 3)];
}

const results = [];
try {
  for (let sample = 0; sample < samples; sample++) {
    const profile = mkdtempSync(join(tmpdir(), 'sack-edge-')), beforeBytes = download;
    const executable = process.env.EDGE || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
    if (!existsSync(executable)) throw Error('Headless browser not found. Set EDGE to the absolute path of Microsoft Edge or Chrome.');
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
      await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+15000;const check=()=>window.sack?.id?resolve(true):Date.now()>end?reject(Error(document.querySelector('#status')?.textContent)):setTimeout(check,20);check()})`);
      const key = (type, code, key) => cdp.call('Input.dispatchKeyEvent', { type, code, key, windowsVirtualKeyCode: key.length === 1 ? key.toUpperCase().charCodeAt(0) : 27 });
      await key('keyDown', 'KeyD', 'd');
      await cdp.call('Input.dispatchMouseEvent', { type: 'mousePressed', x: 700, y: 360, button: 'left', clickCount: 1 });
      await cdp.evaluate('sack.step()');
      await cdp.evaluate('sack.renderer.firstPicture');
      await cdp.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
      const png = Buffer.from((await cdp.call('Page.captureScreenshot', { format: 'png' })).data, 'base64');
      const color = pixel(png, 640, 360); assert(color[0] > 100 && color[1] > 100, `no sprite in first picture: ${color}`);
      if (!sample) writeFileSync(join(root, 'proof.png'), png);
      const pictureDownload = download - beforeBytes;
      for (let i = 1; i < 180; i++) {
        if (i === 45) { await key('keyUp', 'KeyD', 'd'); await key('keyDown', 'KeyW', 'w'); }
        if (i === 90) { await key('keyUp', 'KeyW', 'w'); await cdp.call('Input.dispatchMouseEvent', { type: 'mouseReleased', x: 700, y: 360, button: 'left', clickCount: 1 }); }
        if (i === 100 || i === 120) { await key('keyDown', 'Escape', 'Escape'); await key('keyUp', 'Escape', 'Escape'); }
        await cdp.evaluate('sack.step()');
      }
      const snapshot = await cdp.evaluate('sack.inspect()'); assert.deepEqual(snapshot, expected, 'browser replay differs from native state');
      assert.equal(await cdp.evaluate('sack.audio.state'), 'running', 'first key did not start Web Audio');
      await cdp.call('Emulation.setTouchEmulationEnabled', { enabled: true });
      await cdp.call('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 100, y: 200, id: 7 }] });
      assert(await cdp.evaluate("sack.queue.some(x=>x.kind==='touchstart')"), 'touch did not arrive');
      await cdp.call('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      await cdp.evaluate("sack.save([{key:'web-proof',text:'7'}]); sack.fetchFile({path:'proof.txt',baked:'',look:false})");
      assert(await cdp.evaluate("sack.files.some(x=>x.path==='proof.txt' && new TextDecoder().decode(x.bytes)==='fetch works\\n')"), 'fetch result did not arrive');
      assert(await cdp.evaluate("JSON.parse(localStorage.getItem(sack.storageKey)).some(x=>x.key==='web-proof'&&x.text==='7')"), 'save did not persist');
      const measured = await cdp.evaluate('({firstPictureMs:sack.renderer.firstPictureMs,frames:sack.frames,inputCount:sack.inputCount,problems:sack.problems,gpuErrors:sack.renderer.errors,wasmBytes:sack.wasmBytes})');
      assert.deepEqual(measured.problems, []); assert.deepEqual(measured.gpuErrors, []); assert.deepEqual(cdp.errors, []);
      if (graphicsProof) measured.bridge = await cdp.evaluate("import('/__test/wgpu-proof.mjs').then(m=>m.prove())");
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
  writeFileSync(join(root, 'proof.json'), JSON.stringify({ method: 'Fresh headless Edge profile per sample; no HTTP cache; first submitted GPU picture measured from navigation; 180 recorded frames through real keyboard/mouse events', results }, null, 2));
  console.log(JSON.stringify({ status: 'PASS', results }, null, 2));
} finally { await new Promise(r => server.close(r)); }
