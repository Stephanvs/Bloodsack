import test from 'node:test';
import assert from 'node:assert/strict';
import { fileResponseBytes } from '../../engine/web/host.mjs';

test('bounded file reads keep one reserved backing array and read exact bytes', async () => {
  const response = new Response(new Uint8Array([4, 3, 2, 1]));
  const bytes = await fileResponseBytes(response, 8);
  assert.deepEqual([...bytes], [4, 3, 2, 1]);
  assert.equal(bytes.buffer.byteLength, 8);
});

test('an oversized declared file is refused before a body reader or array is requested', async () => {
  let cancelled = 0;
  const response = { headers: new Headers({ 'content-length': '99' }), body: { cancel: async () => cancelled++, getReader() { throw Error('read the body'); } } };
  await assert.rejects(fileResponseBytes(response, 8), /reserved 8 bytes/);
  assert.equal(cancelled, 1);
});

test('a chunked file without a length is cancelled as soon as it crosses its reservation', async () => {
  let cancelled = 0, reads = 0;
  const response = { headers: new Headers(), body: { getReader() { return { read: async () => ({ value: new Uint8Array(++reads === 1 ? 4 : 5), done: false }), cancel: async () => cancelled++, releaseLock() {} }; } } };
  await assert.rejects(fileResponseBytes(response, 8), /reserved 8 bytes/);
  assert.equal(reads, 2); assert.equal(cancelled, 1);
});

test('ordinary unbounded files preserve the existing arrayBuffer route', async () => {
  assert.deepEqual([...await fileResponseBytes(new Response(new Uint8Array([7, 9])))], [7, 9]);
});
