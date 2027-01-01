// Profile three fresh Edge profiles, each followed by a same-profile warm visit.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, join, extname, sep } from 'node:path';
import { withEdge } from './edge.mjs';

const [delivery, destination, pairCount = '3'] = process.argv.slice(2);
assert(delivery && destination, 'usage: node tools/web/startup-profile.mjs DELIVERY REPORT.json [PAIRS]');
const root = resolve(delivery), count = Number(pairCount);
assert(Number.isInteger(count) && count > 0 && count <= 3);
const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
const server = createServer((req, res) => {
  try {
    const name = new URL(req.url, 'http://localhost').pathname;
    const path = resolve(root, name === '/' ? 'index.html' : decodeURIComponent(name).slice(1));
    if (!path.startsWith(root + sep)) { res.writeHead(403).end(); return; }
    const bytes = readFileSync(path);
    res.writeHead(200, { 'Content-Type': mime[extname(path)] || 'application/octet-stream', 'Cache-Control': 'public, max-age=3600' }).end(bytes);
  } catch { res.writeHead(404).end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`;

// Hooks observe the original calls and preserve their return values and descriptors.
function instrument() {
  const trace = window.startupTrace = { spans: [], modules: [], longTasks: [], firstSubmit: null, moduleCodes: new Map() };
  const now = () => performance.now();
  const wrap = (owner, key, details = () => ({})) => {
    if (!owner?.[key]) return;
    const original = owner[key];
    owner[key] = function (...args) {
      const span = { method: key, start: now(), ...details(...args) }; trace.spans.push(span);
      try {
        const value = Reflect.apply(original, this, args); span.returned = now();
        if (value?.then) value.then(() => { span.finished = now(); }, e => { span.finished = now(); span.error = String(e); });
        else span.finished = span.returned;
        return value;
      } catch (e) { span.finished = now(); span.error = String(e); throw e; }
    };
  };
  wrap(globalThis.GPU?.prototype, 'requestAdapter');
  wrap(globalThis.GPUAdapter?.prototype, 'requestDevice');
  wrap(WebAssembly, 'instantiate', bytes => ({ bytes: bytes.byteLength || 0 }));
  wrap(WebAssembly, 'instantiateStreaming');
  wrap(globalThis.GPUDevice?.prototype, 'createShaderModule', descriptor => {
    const { code, label } = descriptor;
    if (!trace.moduleCodes.has(code)) trace.moduleCodes.set(code, trace.moduleCodes.size + 1);
    const module = { label: label || '', chars: code.length, identity: trace.moduleCodes.get(code) }; trace.modules.push(module); return module;
  });
  for (const method of ['createRenderPipeline', 'createRenderPipelineAsync', 'createComputePipeline', 'createComputePipelineAsync']) {
    wrap(globalThis.GPUDevice?.prototype, method, descriptor => ({ entry: descriptor.fragment?.entryPoint || descriptor.compute?.entryPoint || descriptor.vertex?.entryPoint || '', vertex: descriptor.vertex?.entryPoint || '' }));
  }
  wrap(globalThis.GPUShaderModule?.prototype, 'getCompilationInfo');
  wrap(globalThis.GPUQueue?.prototype, 'submit', () => { trace.firstSubmit ??= now(); return {}; });
  wrap(globalThis.GPUQueue?.prototype, 'onSubmittedWorkDone');
  try { new PerformanceObserver(list => trace.longTasks.push(...list.getEntries().map(e => ({ start: e.startTime, duration: e.duration })))).observe({ type: 'longtask', buffered: true }); } catch {}
}

const samples = [];
try {
  for (let pair = 1; pair <= count; pair++) {
    await withEdge(async cdp => {
      cdp.timeoutMs = 65000;
      await cdp.call('Emulation.setDeviceMetricsOverride', { width: 480, height: 270, deviceScaleFactor: 1, mobile: false });
      await cdp.call('Page.addScriptToEvaluateOnNewDocument', { source: `(${instrument.toString()})()` });
      for (const cache of ['cold', 'warm']) {
        await cdp.call('Page.navigate', { url });
        const deadline = Date.now() + 65000;
        while (!await cdp.evaluate('Boolean(window.sack?.ready)')) {
          assert(Date.now() < deadline, 'game load timeout'); await new Promise(r => setTimeout(r, 50));
        }
        await cdp.evaluate('startupTrace.ready=performance.now();sack.canvas.focus();sack.pollPads=()=>{};startupTrace.stepStart=performance.now();sack.step();startupTrace.stepReturned=performance.now();true');
        while (!await cdp.evaluate('Boolean(sack.renderer.firstPictureMs)')) {
          const errors = await cdp.evaluate('({host:sack.problems,gpu:sack.renderer.errors,failed:sack.failed})');
          assert(!errors.failed && errors.host.length === 0 && errors.gpu.length === 0, JSON.stringify(errors));
          assert(Date.now() < deadline, 'first picture timeout');
          await new Promise(r => setTimeout(r, 100));
        }
        const report = await cdp.evaluate(`({pair:${pair},cache:${JSON.stringify(cache)},firstPictureMs:sack.renderer.firstPictureMs,wasmBytes:sack.wasmBytes,...startupTrace,moduleCodes:undefined,resources:performance.getEntriesByType('resource').map(e=>({name:new URL(e.name).pathname,start:e.startTime,duration:e.duration,responseEnd:e.responseEnd,transfer:e.transferSize,body:e.encodedBodySize}))})`);
        samples.push(report);
        const methods = {};
        for (const span of report.spans) {
          const m = methods[span.method] ||= { calls: 0, syncMs: 0, completionMs: 0 };
          m.calls++; m.syncMs += span.returned - span.start; m.completionMs += (span.finished || span.returned) - span.start;
        }
        console.log(JSON.stringify({ pair, cache, firstPictureMs: report.firstPictureMs, ready: report.ready, stepMs: report.stepReturned-report.stepStart, modules: report.modules.length, uniqueModules: new Set(report.modules.map(m=>m.identity)).size, moduleChars: report.modules.reduce((n,m)=>n+m.chars,0), methods }));
        await cdp.evaluate('sack.close()');
      }
    });
  }
  writeFileSync(destination, JSON.stringify({ method: 'Three private Edge profiles; cold then same-profile warm navigation. HTTP identity with max-age=3600 on localhost. No system or driver cache clearing. One first completed surface submission per visit. Muted 480x270 manual first frame. GPU turn required.', samples }, null, 2));
} finally { await new Promise(r => server.close(r)); }
