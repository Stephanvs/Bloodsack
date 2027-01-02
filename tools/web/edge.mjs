// Shared helpers for isolated browser proofs.
import assert from 'node:assert/strict';
import { inflateSync } from 'node:zlib';
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';

const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

// Every proof gets a new process, profile and private debugging port, and leaves none of them running.
export async function withEdge(use,{software=false}={}) {
  const executable = process.env.EDGE || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
  assert(existsSync(executable), 'Set EDGE to an absolute Microsoft Edge or Chrome executable path');
  const profile = mkdtempSync(join(tmpdir(), 'sack-edge-'));
  const browser = spawn(executable, ['--headless=new', `--user-data-dir=${profile}`, '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--mute-audio', '--enable-unsafe-webgpu', ...(software?['--use-angle=swiftshader','--use-vulkan=swiftshader','--enable-features=Vulkan','--enable-unsafe-swiftshader']:process.platform === 'win32' ? ['--use-angle=d3d11'] : []), 'about:blank'], { windowsHide: true, stdio: 'ignore' });
  let cdp, browserCdp;
  try {
    const active = join(profile, 'DevToolsActivePort'), deadline = Date.now() + 15000;
    while (!existsSync(active) && Date.now() < deadline) { assert(browser.exitCode === null, 'Edge exited before its debugger was ready'); await wait(50); }
    assert(existsSync(active), 'Edge did not publish its debugging port');
    const [port, path] = readFileSync(active, 'utf8').trim().split(/\r?\n/);
    browserCdp = await CDP.connect(`ws://127.0.0.1:${port}${path}`);
    const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    cdp = await CDP.connect(targets.find(x => x.type === 'page').webSocketDebuggerUrl);
    await cdp.call('Runtime.enable'); await cdp.call('Page.enable');
    return await use(cdp, browserCdp);
  } finally {
    cdp?.ws.close();
    if (browserCdp) { try { await browserCdp.call('Browser.close'); } catch {} browserCdp.ws.close(); }
    if (browser.exitCode === null) await Promise.race([new Promise(r => browser.once('exit', r)), wait(3000)]);
    if (browser.exitCode === null) browser.kill();
    try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch {}
  }
}
export class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.pending = new Map(); this.errors = [];
    ws.onmessage = event => {
      const m = JSON.parse(event.data), call = this.pending.get(m.id);
      if (call) { this.pending.delete(m.id); clearTimeout(call.timer); m.error ? call.reject(Error(m.error.message)) : call.resolve(m.result); }
      if (m.method === 'Runtime.exceptionThrown') this.errors.push(JSON.stringify(m.params.exceptionDetails));
      if (m.method) this.onEvent?.(m.method, m.params);
    };
  }
  static async connect(url) { const ws = new WebSocket(url); await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; }); return new CDP(ws); }
  call(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++this.id, timer = setTimeout(() => { this.pending.delete(id); reject(Error(`CDP timeout: ${method}`)); }, this.timeoutMs || 15000);
      this.pending.set(id, { resolve, reject, timer }); this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async evaluate(expression) {
    let r;
    try { r = await this.call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }); }
    catch(e) { throw Error(`${e.message}: ${expression.slice(0,180)}`); }
    if (r.exceptionDetails) throw Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  }
}

// Functional proofs wait for already-started compilation and redraw the cached scene, without a game step.
export async function pictureReady(cdp) {
  const timeout=cdp.timeoutMs;cdp.timeoutMs=Math.max(timeout||15000,35000);
  try{return await cdp.evaluate(`(async()=>{
    await sack.settled();sack.inspect();const before=sack.snapshotText,frames=sack.frames,deadline=Date.now()+30000;let redraws=0;
    for(;;){
      const renderer=sack.renderer;
      if(renderer.errors.length||sack.problems.length)throw Error(JSON.stringify({gpu:renderer.errors,problems:sack.problems}));
      const started=[...(renderer.pipelineCache?.values()||[])].filter(ticket=>ticket.state==='pending').map(ticket=>ticket.finished);
      if(!started.length&&renderer.lastSubmittedFrame?.basic)break;
      if(started.length)await Promise.race([Promise.all(started),new Promise((_,reject)=>setTimeout(()=>reject(Error('started picture compilation timed out')),Math.max(1,deadline-Date.now())))]);
      if(!sack.exports.sack_web_redraw(sack.id))throw Error('the cached game picture could not be redrawn');
      redraws++;await sack.renderer.flush();
      if(sack.renderer.errors.length||sack.problems.length)throw Error(JSON.stringify({gpu:sack.renderer.errors,problems:sack.problems}));
      if(Date.now()>deadline)throw Error('complete game picture timeout');
      if(!sack.renderer.lastSubmittedFrame?.basic)await new Promise(requestAnimationFrame);
    }
    await sack.renderer.flush();await sack.renderer.device.queue.onSubmittedWorkDone();await sack.renderer.presented;
    sack.inspect();if(sack.frames!==frames||sack.snapshotText!==before)throw Error('redrawing a pending picture advanced the game');
    if(!(sack.renderer.firstGamePictureMs>0))throw Error('a loading picture is not a game picture');
    return {redraws,firstPictureMs:sack.renderer.firstPictureMs,firstGamePictureMs:sack.renderer.firstGamePictureMs};
  })()`);}finally{cdp.timeoutMs=timeout;}
}

// Decode Chrome's RGB/RGBA PNG, so a clear canvas cannot pass as a first picture.
export function decodePNG(png) {
  let at = 8, w, h, channels, parts = [];
  while (at < png.length) { const n = png.readUInt32BE(at), type = png.toString('ascii', at + 4, at + 8), b = png.subarray(at + 8, at + 8 + n); if (type === 'IHDR') { w = b.readUInt32BE(0); h = b.readUInt32BE(4); assert.equal(b[8], 8); channels = b[9] === 6 ? 4 : b[9] === 2 ? 3 : 0; assert(channels); } if (type === 'IDAT') parts.push(b); at += n + 12; }
  const raw = inflateSync(Buffer.concat(parts)), stride = w * channels, pixels = Buffer.alloc(w * h * 4); let prior = Buffer.alloc(stride), offset = 0;
  const paeth = (a, b, c) => { const p = a + b - c, aa = Math.abs(p - a), bb = Math.abs(p - b), cc = Math.abs(p - c); return aa <= bb && aa <= cc ? a : bb <= cc ? b : c; };
  for (let row = 0; row < h; row++) { const filter = raw[offset++], current = Buffer.from(raw.subarray(offset, offset + stride)); offset += stride;
    for (let i = 0; i < stride; i++) { const a = i >= channels ? current[i - channels] : 0, b = prior[i], c = i >= channels ? prior[i - channels] : 0; const add = filter === 0 ? 0 : filter === 1 ? a : filter === 2 ? b : filter === 3 ? (a + b) >> 1 : paeth(a, b, c); current[i] = (current[i] + add) & 255; }
    prior = current;
    for (let x = 0; x < w; x++) { const to = (row * w + x) * 4; pixels[to] = current[x * channels]; pixels[to + 1] = current[x * channels + 1]; pixels[to + 2] = current[x * channels + 2]; pixels[to + 3] = channels === 4 ? current[x * channels + 3] : 255; }
  }
  return { width:w, height:h, pixels };
}
