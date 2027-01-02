// Runs an unchanged 2D starter in isolated, muted headless Edge and records its console and HTTP answers.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve, join, extname, sep } from 'node:path';
import { withEdge, pictureReady } from './edge.mjs';

const [delivery, destination] = process.argv.slice(2);
assert(delivery, 'usage: node tools/web/delivery-prove.mjs DELIVERY [REPORT.json]');
const root = resolve(delivery), output = resolve(destination || join(root, 'delivery-proof.json'));
assert.equal(readFileSync(join(root, 'baked.json'), 'utf8'), '[]', 'use an unchanged raw-image 2D starter');
assert(!existsSync(join(root, 'files.json')), 'the full asset inventory must not be delivered');
const requests = [], consoleLines = [], networkFailures = [];
const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json', '.png': 'image/png' };
const server = createServer((req, res) => {
  const name = decodeURIComponent(new URL(req.url, 'http://localhost').pathname).replace(/^\//, '') || 'index.html';
  const path = resolve(root, name);
  let status = 200, bytes;
  try {
    if (!path.startsWith(root + sep)) { status = 403; bytes = ''; }
    else bytes = readFileSync(path);
  } catch { status = 404; bytes = ''; }
  requests.push({ path: name, status });
  res.writeHead(status, { 'Content-Type': mime[extname(path)] || 'application/octet-stream', 'Cache-Control': 'no-store' }).end(bytes);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
let result;
try {
  await withEdge(async cdp => {
    cdp.timeoutMs = 60000;
    cdp.onEvent = (method, event) => {
      if (method === 'Runtime.consoleAPICalled') consoleLines.push({ level: event.type, text: event.args.map(arg => String(arg.value ?? arg.description ?? '')).join(' ') });
      if (method === 'Log.entryAdded') consoleLines.push({ level: event.entry.level, text: event.entry.text });
      if (method === 'Network.loadingFailed') networkFailures.push(event.errorText);
    };
    await cdp.call('Log.enable');
    await cdp.call('Network.enable');
    await cdp.call('Emulation.setDeviceMetricsOverride', { width: 480, height: 270, deviceScaleFactor: 1, mobile: false });
    await cdp.call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/?manual&mute&seed=1` });
    await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+30000;const check=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#message-text').textContent||document.querySelector('#status').textContent)):setTimeout(check,20);check()})`);
    const advance = async count => cdp.evaluate(`(async()=>{for(let i=0;i<${count};i++){sack.step(16666667n);await sack.settled();await new Promise(requestAnimationFrame);}return sack.inspect();})()`);
    const until = async page => {
      for (let i = 0; i < 180; i++) {
        const state = await advance(1);
        if (state.world.resources.front.page === page) return state;
        assert.deepEqual(await cdp.evaluate('sack.problems'), []);
      }
      throw Error(`the starter did not reach ${page}`);
    };
    const key = async (type, code, key, windowsVirtualKeyCode) => cdp.call('Input.dispatchKeyEvent', { type, code, key, windowsVirtualKeyCode });
    const position = state => Object.values(state.world.entities[0] || {}).find(value => value && Array.isArray(value.pos))?.pos;
    await until('Title');
    await pictureReady(cdp);
    await cdp.evaluate("console.info('delivery proof: Title reached')");
    await key('keyDown', 'Enter', 'Enter', 13);
    await advance(1);
    await key('keyUp', 'Enter', 'Enter', 13);
    const playing = await until('Play');
    const before = position(playing);
    assert(before, 'the starter basket must have a position');
    await key('keyDown', 'KeyD', 'd', 68);
    const moved = await advance(30);
    await key('keyUp', 'KeyD', 'd', 68);
    await advance(1);
    await pictureReady(cdp);
    const after = position(moved);
    assert.equal(moved.world.resources.front.page, 'Play');
    assert(moved.tick - playing.tick >= 30, 'fixed steps must advance during play');
    assert(after && after[0] > before[0] + 1, 'real keyboard input must move the basket');
    assert.deepEqual(await cdp.evaluate('sack.problems'), []);
    assert.deepEqual(await cdp.evaluate('sack.renderer.errors'), []);
    assert.deepEqual(cdp.errors, []);
    assert.deepEqual(networkFailures, []);
    assert(requests.some(row => row.path === 'assets/star.png' && row.status === 200));
    assert(requests.every(row => row.status === 200), JSON.stringify(requests));
    assert(!requests.some(row => row.path.endsWith('.baked')));
    assert(!consoleLines.some(row => row.level === 'error'), JSON.stringify(consoleLines));
    await cdp.evaluate(`console.info('delivery proof: Play reached; 30 fixed steps; basket x '+${before[0]}+' -> '+${after[0]});console.info('delivery proof: HTTP 404 responses=0; raw star.png loaded; baked.json=[]');console.info('delivery proof: game problems=0; GPU errors=0; JavaScript exceptions=0')`);
    result = { status: 'PASS', method: 'Fresh unchanged 2D starter, isolated muted headless Edge, real WebGPU and CDP keyboard events. Manual frames reach Title and Play and move the basket for thirty fixed steps. No served source is changed.', fixedSteps: moved.tick - playing.tick, basketBefore: before, basketAfter: after, requests, consoleLines, networkFailures, ...await cdp.evaluate('({firstGamePictureMs:sack.renderer.firstGamePictureMs,wasmBytes:sack.wasmBytes})') };
    await cdp.evaluate('sack.close()');
  });
} finally { await new Promise(resolve => server.close(resolve)); }
writeFileSync(output, JSON.stringify(result, null, 2));
for (const line of consoleLines) console.log(`[browser ${line.level}] ${line.text}`);
console.log(`PASS real 2D starter: ${result.fixedSteps} fixed steps, ${requests.length} HTTP 200 responses, zero 404s`);
