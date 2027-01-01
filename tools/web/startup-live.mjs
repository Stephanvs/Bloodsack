// Observe the ordinary player loop: loading, basic 3D, full Dynamic and compositor cadence.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, extname, sep } from 'node:path';
import { withEdge } from './edge.mjs';

const [delivery, destination, pairs = '3', closing = '1000'] = process.argv.slice(2), count = Number(pairs);
assert(closing === 'mixed' || Number(closing) >= 0, 'close delay is milliseconds or mixed');
assert(delivery && destination && count > 0 && count <= 6, 'usage: node tools/web/startup-live.mjs DELIVERY REPORT.json [PAIRS<=6] [CLOSE_DELAY_MS|mixed]');
const root = resolve(delivery), mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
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
const url = `http://127.0.0.1:${server.address().port}/?mute&seed=1`;

function instrument() {
  const trace = window.liveTrace = { spans: [], modules: [], submissions: [], longTasks: [] }, now = () => performance.now();
  const codes = new Map(), pipelines = new WeakMap(), encoders = new WeakMap(), passes = new WeakMap(), buffers = new WeakMap(), canvasCopies = new WeakMap();
  const wrap = (owner, key, details, returned) => {
    if (!owner?.[key]) return;
    const original = owner[key];
    owner[key] = function (...args) {
      const span = { method: key, start: now(), ...details?.(...args) }; trace.spans.push(span);
      const value = Reflect.apply(original, this, args); span.returned = now();
      if (value?.then) value.then(result => { span.finished = now(); returned?.call(this, result, span, args); }, e => { span.finished = now(); span.error = String(e); });
      else { span.finished = span.returned; returned?.call(this, value, span, args); }
      return value;
    };
  };
  wrap(GPU.prototype, 'requestAdapter'); wrap(GPUAdapter.prototype, 'requestDevice');
  wrap(WebAssembly, 'instantiate', bytes => ({ bytes: bytes.byteLength || 0 }));
  wrap(GPUDevice.prototype, 'createShaderModule', ({ code, label }) => {
    if (!codes.has(code)) codes.set(code, codes.size + 1);
    const module = { label, chars: code.length, identity: codes.get(code) }; trace.modules.push(module); return module;
  });
  for (const method of ['createRenderPipeline', 'createRenderPipelineAsync', 'createComputePipeline', 'createComputePipelineAsync']) {
    wrap(GPUDevice.prototype, method, descriptor => ({ entry: (descriptor.fragment || descriptor.compute || descriptor.vertex).entryPoint }), (result, span) => pipelines.set(result, span.entry));
  }
  const begin = GPUCommandEncoder.prototype.beginRenderPass;
  GPUCommandEncoder.prototype.beginRenderPass = function (...args) {
    const pass = Reflect.apply(begin, this, args); let entries = encoders.get(this);
    if (!entries) { entries = []; encoders.set(this, entries); }
    passes.set(pass, { entries, entry: '' }); return pass;
  };
  const bind = GPURenderPassEncoder.prototype.setPipeline;
  GPURenderPassEncoder.prototype.setPipeline = function (pipeline) { passes.get(this).entry = pipelines.get(pipeline) || ''; return Reflect.apply(bind, this, [pipeline]); };
  for (const method of ['draw','drawIndexed','drawIndirect','drawIndexedIndirect']) {
    const original = GPURenderPassEncoder.prototype[method];
    GPURenderPassEncoder.prototype[method] = function (...args) {
      const pass = passes.get(this);
      if (pass && (method.includes('Indirect') || args[0] > 0 && args[1] !== 0)) pass.entries.push(pass.entry);
      return Reflect.apply(original, this, args);
    };
  }
  const finish = GPUCommandEncoder.prototype.finish;
  GPUCommandEncoder.prototype.finish = function (...args) { const result = Reflect.apply(finish, this, args); buffers.set(result, encoders.get(this) || []); if (canvasCopies.has(this)) canvasCopies.set(result, canvasCopies.get(this)); return result; };
  const submit = GPUQueue.prototype.submit;
  GPUQueue.prototype.submit = function (commands) {
    trace.submissions.push({ start: now(), entries: commands.flatMap(c => buffers.get(c) || []), game: commands.some(c => canvasCopies.get(c)?.game), canvasCopy: commands.some(c => canvasCopies.has(c)) });
    return Reflect.apply(submit, this, [commands]);
  };
  const completed = GPUQueue.prototype.onSubmittedWorkDone;
  GPUQueue.prototype.onSubmittedWorkDone = function (...args) {
    const frame = trace.submissions.at(-1), promise = Reflect.apply(completed, this, args);
    promise.then(() => {
      if (!frame || frame.finished) return; frame.finished = now();
      if (frame.offscreen) return;
      if (!frame.game && frame.entries.includes('flat_fs')) trace.loadingMs ??= frame.finished;
      if (frame.game) {
        trace.firstGameMs ??= frame.finished;
        const full = frame.entries.some(e => /^direct(?:_rays)?(?:_panes)?_fs$/.test(e));
        const solid = frame.entries.some(e => ['solid_fs','cut_fs','given_fs'].includes(e));
        if (solid && !full) trace.basicMs ??= frame.finished;
        if (full) trace.fullMs ??= frame.finished;
      }
    }, e => { if (frame) frame.error = String(e); });
    return promise;
  };
  let host;
  Object.defineProperty(window, 'sack', { configurable: true, get: () => host, set(value) {
    host = value;
    const imports = host.imports;
    host.imports = function (...args) {
      const result = Reflect.apply(imports, this, args), message = result.env.sack_web_message;
      const renderer = this.renderer;
      if (renderer.copyToCanvas && !renderer.profiledCanvasCopy) {
        renderer.profiledCanvasCopy = true;
        const copy = renderer.copyToCanvas;
        renderer.copyToCanvas = function (encoder, target) {
          // Guarded presentation copies a completed offscreen frame in a separate command list.
          // Carry its actual draw entries into the canvas submit; keep ordinary same-list copies intact.
          if (!encoders.has(encoder)) encoders.set(encoder, [...(trace.submissions.at(-1)?.entries || [])]);
          canvasCopies.set(encoder, { game: !!this.lastSubmittedFrame?.basic });
          return Reflect.apply(copy, this, [encoder, target]);
        };
      }
      result.env.sack_web_message = (kind, p, n) => {
        if (kind === 7 && n === 1) { const frame = trace.submissions.at(-1); if (frame) { frame.game = this.bytes(p, n)[0] === 1; frame.offscreen = !!this.renderer.lastSubmittedFrame?.guarded; } }
        return message(kind, p, n);
      };
      return result;
    };
  } });
  try { new PerformanceObserver(list => trace.longTasks.push(...list.getEntries().map(e => ({ start: e.startTime, duration: e.duration })))).observe({ type: 'longtask', buffered: true }); } catch {}
}

const samples = [];
try {
  for (let pair = 1; pair <= count; pair++) await withEdge(async cdp => {
    cdp.timeoutMs = 65000;
    await cdp.call('Emulation.setDeviceMetricsOverride', { width: 480, height: 270, deviceScaleFactor: 1, mobile: false });
    await cdp.call('Page.addScriptToEvaluateOnNewDocument', { source: `(${instrument.toString()})()` });
    const closeDelayMs = closing === 'mixed' ? pair % 2 === 1 ? 0 : 1000 : Number(closing);
    for (const cache of ['cold','warm']) {
      const screenshots = [];
      cdp.onEvent = (method, params) => {
        if (method === 'Page.screencastFrame') {
          screenshots.push(params.metadata.timestamp * 1000);
          void cdp.call('Page.screencastFrameAck', { sessionId: params.sessionId }).catch(() => {});
        }
      };
      await cdp.call('Page.startScreencast', { format: 'png', maxWidth: 480, maxHeight: 270, everyNthFrame: 1 });
      await cdp.call('Page.navigate', { url });
      const deadline = Date.now() + 65000;
      while (!await cdp.evaluate(`Boolean(window.liveTrace?.fullMs && performance.now()>liveTrace.fullMs+${closeDelayMs})`)) {
        assert.deepEqual(cdp.errors, [], 'browser exception during startup');
        const problem = await cdp.evaluate('({host:window.sack?.problems||[],gpu:window.sack?.renderer?.errors||[],failed:window.sack?.failed})');
        assert(!problem.failed && problem.host.length === 0 && problem.gpu.length === 0, JSON.stringify(problem));
        assert(Date.now() < deadline, 'full Dynamic picture timeout'); await new Promise(r => setTimeout(r, 100));
      }
      await cdp.call('Page.stopScreencast'); cdp.onEvent = null;
      const report = await cdp.evaluate(`({pair:${pair},closeDelayMs:${closeDelayMs},cache:${JSON.stringify(cache)},...liveTrace,timeOrigin:performance.timeOrigin,wasmBytes:sack.wasmBytes,resources:performance.getEntriesByType('resource').map(e=>({name:new URL(e.name).pathname,start:e.startTime,duration:e.duration,responseEnd:e.responseEnd,transfer:e.transferSize,body:e.encodedBodySize}))})`);
      const presentedGames = report.submissions.filter(s => s.game && !s.offscreen && s.finished);
      assert(presentedGames.length && report.firstGameMs === Math.min(...presentedGames.map(s => s.finished)), 'first game must finish on the canvas submit');
      if (report.submissions.some(s => s.offscreen)) assert(presentedGames[0].canvasCopy, 'the first guarded game must include its canvas copy');
      report.compositor = screenshots.map(t => t-report.timeOrigin).filter(t => t>=0);
      const gaps = times => times.slice(1).map((t,i) => ({ at: t, gap: t-times[i] })).filter(x=>x.at>=report.fullMs-1000 && x.at<=report.fullMs+1000);
      report.compositorGaps = gaps(report.compositor);
      report.gpuGaps = gaps(report.submissions.filter(s=>s.game && !s.offscreen && s.finished).map(s=>s.finished));
      // Loading may sit inside the wide +/-one-second full-light window on a fast warm visit.
      // A transition gap starts at an observed basic game picture; retain all wider raw gaps separately.
      report.firstBasicCompositorMs = report.basicMs === undefined ? undefined : report.compositor.find(t => t >= report.basicMs && t < report.fullMs);
      report.transitionCompositorGaps = report.firstBasicCompositorMs === undefined ? [] : report.compositorGaps.filter(x => x.at-x.gap >= report.firstBasicCompositorMs-0.01);
      report.maxTransitionCompositorGapMs = report.firstBasicCompositorMs === undefined ? null : Math.max(0,...report.transitionCompositorGaps.map(x=>x.gap));
      samples.push(report);
      writeFileSync(destination, JSON.stringify({ method: 'Fresh muted Edge profiles, each cold then same-profile warm. Ordinary requestAnimationFrame player loop at 480x270. HTTP identity with max-age=3600 on localhost. No system or driver cache clearing. Loading and game timings are canvas-submit GPU completion, with guarded offscreen draws excluded and their actual draw entries carried into the later canvas copy; message7 excludes partial/loading pictures, actual direct-light draw identifies full Dynamic. Compositor cadence comes separately from CDP screencast frames. Transition gaps start at the first observed basic game compositor frame; wide raw gaps retain loading intervals too. Closing delay is recorded per visit; mixed alternates immediate close after detected full light and one second of full light. All timing through card.py.', samples }, null, 2));
      console.log(JSON.stringify({ pair, cache, loadingMs: report.loadingMs, firstGameMs: report.firstGameMs, basicMs: report.basicMs, fullMs: report.fullMs, maxTransitionCompositorGapMs: report.maxTransitionCompositorGapMs, maxAroundFullCompositorGapMs: Math.max(0,...report.compositorGaps.map(x=>x.gap)), maxGpuGapMs: Math.max(0,...report.gpuGaps.map(x=>x.gap)), modules: report.modules.length, unique: new Set(report.modules.map(m=>m.identity)).size, submits: report.submissions.length }));
      await cdp.evaluate('sack.close()');
    }
  });
} finally { await new Promise(r => server.close(r)); }
