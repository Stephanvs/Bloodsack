// Guard the unchanged, plain 3D starter before optional rendering layers are added.
import assert from 'node:assert/strict';
import {statSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';

export const MAX_STARTER_WASM_BYTES=4_800_000;
export function checkStarterSize(bytes){
  assert(Number.isSafeInteger(bytes)&&bytes>0,'starter wasm size must be a positive byte count');
  assert(bytes<=MAX_STARTER_WASM_BYTES,`3D starter wasm exceeds the 4.8 MB size guard: ${bytes}`);
  return bytes;
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  assert(process.argv[2],'usage: node tools/web/starter-size.mjs PLAIN_STARTER_DELIVERY');
  console.log(JSON.stringify({wasmBytes:checkStarterSize(statSync(join(resolve(process.argv[2]),'game.wasm')).size),limit:MAX_STARTER_WASM_BYTES}));
}
