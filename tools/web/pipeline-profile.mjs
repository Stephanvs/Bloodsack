// Capture the actual first-frame pipeline requests, then time browser compilation independently.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, extname, sep } from 'node:path';
import { withEdge } from './edge.mjs';

const [mode, input, output] = process.argv.slice(2);
assert(['capture', 'isolated', 'concurrent'].includes(mode) && input && output,
  'usage: node tools/web/pipeline-profile.mjs capture DELIVERY REQUESTS.json | isolated|concurrent REQUESTS.json REPORT.json');

if (mode === 'capture') {
  const root = resolve(input), mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
  const server = createServer((req, res) => {
    try {
      const name = new URL(req.url, 'http://localhost').pathname;
      const path = resolve(root, name === '/' ? 'index.html' : decodeURIComponent(name).slice(1));
      if (!path.startsWith(root + sep)) { res.writeHead(403).end(); return; }
      const bytes = readFileSync(path);
      res.writeHead(200, { 'Content-Type': mime[extname(path)] || 'application/octet-stream' }).end(bytes);
    } catch { res.writeHead(404).end(); }
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  try {
    await withEdge(async cdp => {
      await cdp.call('Emulation.setDeviceMetricsOverride', { width: 480, height: 270, deviceScaleFactor: 1, mobile: false });
      // Capture immutable source and full descriptors, without requesting compilation or presenting.
      await cdp.call('Page.addScriptToEvaluateOnNewDocument', { source: `
        window.pipelineSpecs=[];
        GPUDevice.prototype.createShaderModule=function(descriptor){return{...descriptor,getCompilationInfo:async()=>({messages:[]})}};
        for(const [method,kind,async] of [['createRenderPipeline','render',false],['createComputePipeline','compute',false],['createRenderPipelineAsync','render',true],['createComputePipelineAsync','compute',true]]){
          GPUDevice.prototype[method]=function(descriptor){pipelineSpecs.push({kind,descriptor:structuredClone({...descriptor,vertex:descriptor.vertex&&{...descriptor.vertex,module:{code:descriptor.vertex.module.code,label:descriptor.vertex.module.label}},fragment:descriptor.fragment&&{...descriptor.fragment,module:{code:descriptor.fragment.module.code,label:descriptor.fragment.module.label}},compute:descriptor.compute&&{...descriptor.compute,module:{code:descriptor.compute.module.code,label:descriptor.compute.module.label}}})});return async?Promise.resolve({}):{}};
        }` });
      await cdp.call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/?manual&mute&seed=1` });
      await cdp.evaluate('new Promise((resolve,reject)=>{const end=Date.now()+15000;const poll=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error("load timeout")):setTimeout(poll,20);poll()})');
      await cdp.evaluate('sack.renderer.submit=()=>sack.renderer.keep(8,{state:1,bytes:new Uint8Array()});true');
      let previous=-1,stable=0;
      for(let turn=0;turn<300&&stable<8;turn++){
        const count=await cdp.evaluate('sack.step();pipelineSpecs.length');
        stable=count===previous?stable+1:0;previous=count;await new Promise(r=>setTimeout(r,0));
      }
      const requests = await cdp.evaluate('pipelineSpecs');
      assert(requests.length > 0, 'no first-frame pipeline requests were captured');
      writeFileSync(output, JSON.stringify(requests, null, 2));
      console.log(`Captured ${requests.length} complete first-frame requests without shader or pipeline compilation`);
      await cdp.evaluate('sack.close()');
    });
  } finally { await new Promise(r => server.close(r)); }
} else {
  const requests = JSON.parse(readFileSync(input, 'utf8')), results = [];
  const server = createServer((_, res) => res.writeHead(200, { 'Content-Type': 'text/html' }).end('<!doctype html><title>Pipeline proof</title>'));
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  try {
  // Every item gets its own profile in isolated mode. Concurrent mode has one fresh profile for all requests.
  for (const batch of mode === 'isolated' ? requests.map((r, index) => [{ ...r, index: r.index ?? index }]) : [requests.map((r, index) => ({ ...r, index: r.index ?? index }))]) {
    await withEdge(async cdp => {
      cdp.timeoutMs = 65000;
      await cdp.call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/` });
      const value = await cdp.evaluate(`(${compile.toString()})(${JSON.stringify(batch)})`);
      for (const row of value.rows) { results.push(row); console.log(JSON.stringify({ mode, ...row })); }
      if (mode === 'concurrent') console.log(JSON.stringify({ mode, batchMs: value.batchMs, deviceMs: value.deviceMs }));
      writeFileSync(output, JSON.stringify({ method: 'Fresh muted private Edge profile per batch. Module construction plus createXPipelineAsync completion, no draw. No clearing of system or driver caches. Timings require card.py.', mode, batchMs: value.batchMs, deviceMs: value.deviceMs, results }, null, 2));
    });
  }
  } finally { await new Promise(r => server.close(r)); }
}

async function compile(requests) {
  const now = () => performance.now(), deviceStart = now();
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) throw Error('No adapter');
  const optional = ['shader-f16','float32-filterable','texture-compression-bc','depth32float-stencil8','indirect-first-instance','rg11b10ufloat-renderable'];
  const device = await adapter.requestDevice({ requiredFeatures: optional.filter(f => adapter.features.has(f)), requiredLimits: { maxStorageTexturesPerShaderStage: Math.min(8, adapter.limits.maxStorageTexturesPerShaderStage), maxColorAttachmentBytesPerSample: Math.min(128, adapter.limits.maxColorAttachmentBytesPerSample) } });
  const deviceMs = now() - deviceStart, errors = [];
  device.addEventListener('uncapturederror', e => errors.push(e.error.message));
  const start = now();
  try {
    const rows = await Promise.all(requests.map(async ({ kind, descriptor, index }) => {
      const begin = now(), modules = [];
      for (const stage of ['vertex', 'fragment', 'compute']) {
        if (!descriptor[stage]) continue;
        const source = descriptor[stage].module;
        modules.push({ entry: descriptor[stage].entryPoint, chars: source.code.length });
        descriptor[stage].module = device.createShaderModule(source);
      }
      const modulesMade = now(), name = (descriptor.fragment || descriptor.compute || descriptor.vertex).entryPoint;
      if (kind === 'render') await device.createRenderPipelineAsync(descriptor);
      else await device.createComputePipelineAsync(descriptor);
      return { index, name, kind, modules, chars: modules.reduce((n, m) => n + m.chars, 0), moduleMs: modulesMade-begin, pipelineMs: now()-modulesMade, compileMs: now()-begin };
    }));
    if (errors.length) throw Error(errors.join('\n'));
    return { deviceMs, batchMs: now()-start, rows };
  } finally { device.destroy(); }
}
