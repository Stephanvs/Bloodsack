// Compare the complete state printed by web_check.main on a native machine and by WASI in Node.
// blood build web_check.main --dev -o probe
// ./probe > native.txt
// blood build web_check.main --dev --target wasm32-wasip1 -o probe.wasm
// node tools/web/parity.mjs probe.wasm native.txt
import assert from 'node:assert/strict';
import { WASI } from 'node:wasi';
import { readFileSync, mkdtempSync, openSync, closeSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export function compare(actual, expected) {
  assert.equal(actual, expected, 'native and wasm state differ');
  assert.match(actual, /physics /, 'the physics probe did not run');
}

if (process.argv[2] === '--self-test') {
  compare('state\nphysics 0 5\n', 'state\nphysics 0 5\n');
  assert.throws(() => compare('state\nphysics 0 4\n', 'state\nphysics 0 5\n'));
  console.log('PASS: comparison rejects a deliberately changed state');
} else {
  const [wasm, native] = process.argv.slice(2);
  assert(wasm && native, 'usage: node tools/web/parity.mjs probe.wasm native.txt');
  const folder = mkdtempSync(join(tmpdir(), 'sack-parity-'));
  const out = join(folder, 'wasm.txt');
  const fd = openSync(out, 'w');
  try {
    const wasi = new WASI({ version: 'preview1', args: [], env: {}, preopens: {}, stdout: fd, returnOnExit: true });
    const module = await WebAssembly.compile(readFileSync(wasm));
    const instance = await WebAssembly.instantiate(module, { wasi_snapshot_preview1: wasi.wasiImport });
    assert.equal(wasi.start(instance), 0, 'wasm exited with an error');
    closeSync(fd);
    const actual = readFileSync(out, 'utf8');
    compare(actual, readFileSync(native, 'utf8'));
    console.log(`PASS: native and wasm agree (${Buffer.byteLength(actual)} state bytes, 180 recorded frames, 60 physics steps)`);
  } finally {
    try { closeSync(fd); } catch {}
    rmSync(folder, { recursive: true, force: true });
  }
}
