import test from 'node:test';
import assert from 'node:assert/strict';
import { shaderBindings, WebGPUHost } from '../../engine/web/wgpu.mjs';

test('a refused picture consumes the list without encoding or submitting GPU work', () => {
  const host = new WebGPUHost();
  Object.assign(host, { discardNext: true, objects: new Map(), next: 0,
    device: { createCommandEncoder() { throw Error('refused work reached the GPU'); } } });
  const ticket = host.submit(new Uint32Array(), new Uint8Array());
  assert.equal(host.object(ticket, 8).state, 1);
  assert.equal(host.discardNext, false);
  assert.throws(() => host.submit(new Uint32Array(), new Uint8Array()), /refused work reached the GPU/);
});
test('WGSL binding reflection accepts Slang and conventional attribute order', () => {
  const got = shaderBindings('@binding(2) @group(0) var t:texture_2d<f32>;\n@group(3)\n@binding(1) var<uniform> u:vec4f;');
  assert.deepEqual([...got], [[0,[2]],[3,[1]]]);
});

test('light blending scales source colour and preserves destination object keys', () => {
  const source = [.8, .6, .4, .25], destination = [.2, .3, .4, 181];
  const factor = (name, channel) => ({ zero: 0, one: 1, src: source[channel], dst: destination[channel], 'src-alpha': source[3], 'dst-alpha': destination[3], 'one-minus-src': 1-source[channel], 'one-minus-src-alpha': 1-source[3] })[name];
  for (const [mode, expected] of [[3, [.4,.45,.5,181]], [4, [.16,.18,.16,181]]]) {
    const blend = new WebGPUHost().blend(mode);
    for (let channel=0; channel<4; channel++) {
      const state = channel === 3 ? blend.alpha : blend.color;
      assert.equal(state.operation, 'add');
      const actual = source[channel]*factor(state.srcFactor,channel) + destination[channel]*factor(state.dstFactor,channel);
      assert(Math.abs(actual-expected[channel])<1e-12, `mode ${mode}, channel ${channel}: ${actual}`);
    }
  }
});

test('device creation enables supported colour and storage attachment budgets', async () => {
  const navigatorDescriptor = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  const usageDescriptor = Object.getOwnPropertyDescriptor(globalThis, 'GPUTextureUsage');
  try {
    Object.defineProperty(globalThis, 'GPUTextureUsage', { configurable: true, value: { RENDER_ATTACHMENT: 1, TEXTURE_BINDING: 2, COPY_SRC: 4 } });
    for (const [storage, colour] of [[4,32],[8,128],[16,256]]) {
      let requested;
      const device = { addEventListener() {}, lost: new Promise(() => {}) };
      const adapter = { features: new Set(), limits: { maxStorageTexturesPerShaderStage: storage, maxColorAttachmentBytesPerSample: colour }, async requestDevice(options) { requested = options; return device; } };
      Object.defineProperty(globalThis, 'navigator', { configurable: true, value: { gpu: { async requestAdapter() { return adapter; } } } });
      await WebGPUHost.open({ getContext() { return { configure() {} }; } }, () => null);
      assert.deepEqual(requested.requiredLimits, { maxStorageTexturesPerShaderStage: Math.min(8,storage), maxColorAttachmentBytesPerSample: Math.min(128,colour) });
    }
  } finally {
    if (navigatorDescriptor) Object.defineProperty(globalThis, 'navigator', navigatorDescriptor); else delete globalThis.navigator;
    if (usageDescriptor) Object.defineProperty(globalThis, 'GPUTextureUsage', usageDescriptor); else delete globalThis.GPUTextureUsage;
  }
});
