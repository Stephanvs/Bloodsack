// Validate the generated WGSL registry in actual Edge at the game's enabled limits.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { withEdge } from './edge.mjs';
import { WebGPUHost } from '../../engine/web/wgpu.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const nativeOnly = new Map([
  ['vfx.quad_fs', 'Full GPU VFX is native-only; this drawing path still takes derivatives inside a varying branch.'],
  ['vfx.quad_weighted_fs', 'Full GPU VFX is native-only; this drawing path still takes derivatives inside a varying branch.'],
  ['vgeo.pyramid_first_cs', 'Virtual geometry is native-only; a workgroup barrier is inside a lane-dependent loop.'],
  ['vgeo.pyramid_next_cs', 'Virtual geometry is native-only; a workgroup barrier is inside a lane-dependent loop.'],
  ['vgeo.colors_cs', 'Virtual geometry is native-only; this RGBA8 storage texture needs unsupported read-write access.'],
  ['vgeo_check.light_cs', 'This virtual-geometry test is native-only; its RGBA8 storage texture needs unsupported read-write access.'],
]);
const [destination, prefix = '', requestFile] = process.argv.slice(2);
assert(destination, 'usage: node tools/web/shaders-prove.mjs REPORT.json [KEY_PREFIX] [REQUESTS.json]');
const rows = [];
for (const name of readdirSync(resolve(root, 'engine/wgpu')).filter(n => /^web_.+\.blood$/.test(n)).sort()) {
  const packageName = name.slice(4, -6), source = readFileSync(resolve(root, 'engine/wgpu', name), 'utf8');
  const pattern = /^        "([^"]+)" => \(("(?:[^"\\]|\\.)*"), ("(?:[^"\\]|\\.)*")\)/gm;
  for (const match of source.matchAll(pattern)) {
    const key = `${packageName}.${match[1]}`;
    if (!key.startsWith(prefix)) continue;
    const code = JSON.parse(match[2]);
    rows.push({ key, entry: match[1], code, compilerError: JSON.parse(match[3]), translated: !!code });
  }
}
assert(rows.length, 'no matching registry entries');
const requests = requestFile ? JSON.parse(readFileSync(requestFile, 'utf8')) : [];
if (!prefix) requests.push(...cataloguedStates(rows));
const server = createServer((request, response) => {
  if (new URL(request.url, 'http://localhost').pathname === '/wgpu.mjs') response.writeHead(200, { 'Content-Type': 'text/javascript' }).end(readFileSync(resolve(root, 'engine/web/wgpu.mjs')));
  else response.writeHead(200, { 'Content-Type': 'text/html' }).end('<!doctype html><title>WGSL registry validation</title>');
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const checked = [], pipelines = [];
let profile;
const save = () => writeFileSync(destination, JSON.stringify({ method: 'Actual muted fresh Edge profile. Every generated registry entry is accounted for. Translated entries get real shader-module validation; compute entries also get an implicit-layout async pipeline. Supplied captured graphics requests use their complete fixed state and current registry bodies. No GPU commands are submitted. This is validation, not a timing or picture proof.', profile, rows: checked, pipelines }, null, 2));
try {
  await withEdge(async cdp => {
    cdp.timeoutMs = 65000;
    await cdp.call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/` });
    profile = await cdp.evaluate(`(async()=>{
      const { WebGPUHost } = await import('/wgpu.mjs');
      window.auditHost = await WebGPUHost.open(document.createElement('canvas'), () => null);
      window.auditModules = new Map();
      return { userAgent: navigator.userAgent, features: [...auditHost.device.features], limits: { storageTextures: auditHost.device.limits.maxStorageTexturesPerShaderStage, storageBuffers: auditHost.device.limits.maxStorageBuffersPerShaderStage, colorBytes: auditHost.device.limits.maxColorAttachmentBytesPerSample } };
    })()`);
    for (let at = 0; at < rows.length; at += 6) {
      const batch = await cdp.evaluate(`(${validate.toString()})(${JSON.stringify(rows.slice(at, at + 6))})`);
      for (const row of batch) {
        if (!row.translated) row.nativeOnly = 'The pinned Slang WGSL target refuses this entry; its complete compiler diagnostic is retained.';
        else if (row.module === 'FAIL' || row.pipeline === 'FAIL') row.nativeOnly = nativeOnly.get(row.key);
      }
      checked.push(...batch); save();
      for (const row of batch) if (row.module === 'FAIL' || row.pipeline === 'FAIL') console.log(JSON.stringify(row));
    }
    // Replace captured bodies with their current registry version, using exact source identity or an unambiguous entry.
    for (const [index, request] of requests.entries()) {
      const descriptor = structuredClone(request.descriptor);
      for (const stage of ['vertex', 'fragment', 'compute']) {
        if (!descriptor[stage]) continue;
        const source = descriptor[stage].module;
        const exact = rows.find(row => row.code === source.code);
        const candidates = rows.filter(row => row.entry === descriptor[stage].entryPoint && row.translated);
        const current = exact || (candidates.length === 1 ? candidates[0] : null);
        assert(current, `captured request ${index} has no unambiguous current ${stage} entry`);
        descriptor[stage].module = { code: current.code, label: current.key };
      }
      const result = await cdp.evaluate(`(${pipeline.toString()})(${JSON.stringify({ index, kind: request.kind, descriptor, origin: request.origin || 'captured' })})`);
      pipelines.push(result); save();
      if (result.status === 'FAIL') console.log(JSON.stringify(result));
    }
    assert.deepEqual(cdp.errors, []);
    await cdp.evaluate('auditHost.close()');
  });
  const unexpected = checked.filter(r => (r.module === 'FAIL' || r.pipeline === 'FAIL') && !r.nativeOnly);
  const summary = { registry: checked.length, translated: checked.filter(r => r.translated).length, compilerRefused: checked.filter(r => !r.translated).length, modulesPassed: checked.filter(r => r.module === 'PASS').length, modulesFailed: checked.filter(r => r.module === 'FAIL').length, computePassed: checked.filter(r => r.pipeline === 'PASS').length, computeFailed: checked.filter(r => r.pipeline === 'FAIL').length, pipelineStates: pipelines.length, pipelinesPassed: pipelines.filter(r => r.status === 'PASS').length, captured: pipelines.filter(r => r.origin === 'captured').length, catalogued: pipelines.filter(r => r.origin !== 'captured').length, declaredNativeOnly: checked.filter(r => r.nativeOnly).length, unexpectedFailures: unexpected.length };
  console.log(JSON.stringify(summary));
  if (summary.unexpectedFailures || summary.pipelinesPassed !== summary.pipelineStates) process.exitCode = 1;
} finally { await new Promise(resolve => server.close(resolve)); }

async function validate(rows) {
  const device = auditHost.device, out = [];
  for (const { code, ...row } of rows) {
    if (!code) { out.push({ ...row, module: 'NOT_TRANSLATED' }); continue; }
    device.pushErrorScope('validation');
    let module;
    try {
      module = device.createShaderModule({ code, label: row.key });
      const info = await module.getCompilationInfo();
      row.messages = info.messages.filter(m => m.type === 'error').map(m => ({ line: m.lineNum, message: m.message }));
    } catch (error) { row.messages = [{ message: error.message }]; }
    const error = await device.popErrorScope();
    row.module = row.messages.length || error ? 'FAIL' : 'PASS';
    if (error) row.moduleError = error.message;
    if (row.module === 'PASS') {
      auditModules.set(code, module);
      if (code.includes('@compute')) {
        device.pushErrorScope('validation');
        try { await device.createComputePipelineAsync({ layout: 'auto', compute: { module, entryPoint: row.entry } }); row.pipeline = 'PASS'; }
        catch (error) { row.pipeline = 'FAIL'; row.pipelineError = error.message; }
        const error = await device.popErrorScope();
        if (error) { row.pipeline = 'FAIL'; row.pipelineError = error.message; }
      }
    }
    out.push(row);
  }
  return out;
}

async function pipeline({ index, kind, descriptor, origin }) {
  const device = auditHost.device;
  const names = [];
  device.pushErrorScope('validation');
  const row = { index, kind, origin };
  try {
    for (const stage of ['vertex', 'fragment', 'compute']) {
      if (!descriptor[stage]) continue;
      const source = descriptor[stage].module;
      names.push(source.label);
      descriptor[stage].module = auditModules.get(source.code) || device.createShaderModule(source);
    }
    if (kind === 'compute') await device.createComputePipelineAsync(descriptor);
    else await device.createRenderPipelineAsync(descriptor);
    row.status = 'PASS';
  } catch (error) { row.status = 'FAIL'; row.error = error.message; }
  const error = await device.popErrorScope();
  if (error) { row.status = 'FAIL'; row.error = error.message; }
  return { ...row, entries: names };
}

function cataloguedStates(rows) {
  const out = [], host = new WebGPUHost();
  const shader = key => { const row = rows.find(row => row.key === key); assert(row?.code, key); return { module: { code: row.code, label: key }, entryPoint: row.entry }; };
  const slots = (count, instance) => [{ arrayStride: count * 16, stepMode: instance ? 'instance' : 'vertex', attributes: Array.from({ length: count }, (_, shaderLocation) => ({ shaderLocation, offset: shaderLocation * 16, format: 'float32x4' })) }];
  const add = (origin, vertex, fragment, buffers, format, blend, depth, cullMode = 'none') => out.push({ kind: 'render', origin, descriptor: { layout: 'auto', vertex: { ...shader(vertex), buffers }, ...(fragment ? { fragment: { ...shader(fragment), targets: [{ format, ...(blend ? { blend: host.blend(blend) } : {}) }] } } : {}), primitive: { topology: 'triangle-list', cullMode, frontFace: 'ccw' }, multisample: { count: 1 }, ...(depth ? { depthStencil: depth } : {}) } });
  // The shared factories in render/paint.blood and render/preparation.blood.
  for (const blend of [2, 4, 5]) {
    add('render.paint_spec', 'render.paint_vs', 'render.paint_fs', slots(7, true), 'rgba8unorm-srgb', blend);
    add('render.paint_spec mask', 'render.paint_vs', 'render.paint_mask_fs', slots(7, true), 'r8unorm', blend);
  }
  add('render.paint_spec lit', 'render.paint_vs', 'render.paint_lit_fs', slots(7, true), 'rgba8unorm-srgb', 2);
  for (const band of [false, true]) for (const [fragment, blend] of [['card_fs', 2], ['card_leaves_fs', 4], ['card_sends_fs', 2]]) {
    add('render.card_spec', band ? 'render.band_vs' : 'render.card_vs', `render.${fragment}`, slots(band ? 2 : 5, !band), 'rgba16float', blend, { format: 'depth32float', depthCompare: 'greater-equal', depthWriteEnabled: false });
  }
  // The four complete specifications in liquid.Picture.paint, look.blood.
  for (const stream of [false, true]) for (const shadow of [false, true]) {
    const vertex = `liquid.liquid_${stream ? 'stream_' : ''}${shadow ? 'shadow_' : ''}vs`;
    add('liquid.Picture.paint', vertex, shadow ? null : 'liquid.liquid_fs', [], 'rgba16float', 0, { format: 'depth32float', depthCompare: shadow ? 'less-equal' : 'greater-equal', depthWriteEnabled: shadow }, stream ? 'back' : 'none');
  }
  return out;
}
