import test from 'node:test';
import assert from 'node:assert/strict';
import {Host} from '../../engine/web/host.mjs';

const fakeHost = paths => ({generation:0,abort:new AbortController(),bakedFiles:new Set(paths),files:[],modelFiles:[],modelFetches:new Set()});

test('a delivery with raw pictures never requests an unmade colour bake',async()=>{
  const savedFetch=globalThis.fetch,savedLocation=globalThis.location,calls=[];
  globalThis.location={href:'https://example.test/game/'};
  globalThis.fetch=async url=>{calls.push(String(url));return new Response(new Uint8Array([7,9]));};
  try{
    const host=fakeHost([]);
    await Host.prototype.fetchFile.call(host,{path:'tile.png',baked:'tile.png.color.baked'});
    assert.deepEqual(calls,['https://example.test/game/assets/tile.png']);
    assert.deepEqual([...host.files[0].bytes],[7,9]);
    assert.equal(host.files[0].why,'');
  }finally{globalThis.fetch=savedFetch;if(savedLocation===undefined)delete globalThis.location;else globalThis.location=savedLocation;}
});

test('a delivered bake is preferred and a server missing that listed file can still use the raw source',async()=>{
  const savedFetch=globalThis.fetch,savedLocation=globalThis.location;
  globalThis.location={href:'https://example.test/game/'};
  try{
    for(const missing of [false,true]){
      const calls=[],host=fakeHost(['tile.png.color.baked']);
      globalThis.fetch=async url=>{calls.push(String(url));return missing&&String(url).endsWith('.baked')?new Response('',{status:404}):new Response(new Uint8Array([4,2]));};
      await Host.prototype.fetchFile.call(host,{path:'tile.png',baked:'tile.png.color.baked'});
      assert.deepEqual(calls,missing?['https://example.test/game/assets/tile.png.color.baked','https://example.test/game/assets/tile.png']:['https://example.test/game/assets/tile.png.color.baked']);
      assert.equal(host.files[0].why,'');
    }
  }finally{globalThis.fetch=savedFetch;if(savedLocation===undefined)delete globalThis.location;else globalThis.location=savedLocation;}
});

test('the delivery file list is available to file requests made while the game opens',async()=>{
  const savedFetch=globalThis.fetch,savedLocation=globalThis.location,savedInstantiate=WebAssembly.instantiate,calls=[];
  globalThis.location={href:'https://example.test/game/'};
  let pending,audioPreparations=0;
  const host={...fakeHost([]),saved:new Map(),renderer:{format:'rgba8unorm-srgb',flush:async()=>{}},watchRenderer(){},prepareAudio:async()=>{audioPreparations++;},readStorage:async()=>{},readBakedManifest:Host.prototype.readBakedManifest,imports:()=>({}),withBytes:(values,fn)=>fn(0,0),settled:async()=>{},listen(){}};
  globalThis.fetch=async url=>{
    const path=String(url);calls.push(path);
    if(path==='./baked.json')return new Response(JSON.stringify(['tile.png.color.baked']));
    if(path==='./images.json')return new Response('[]');
    return new Response(new Uint8Array([4,2]));
  };
  WebAssembly.instantiate=async()=>({instance:{exports:{sack_web_open(){pending=Host.prototype.fetchFile.call(host,{path:'tile.png',baked:'tile.png.color.baked'});return 1;}}}});
  try{
    await Host.prototype.load.call(host,'./game.wasm',1n,{resume:false});
    await pending;
    assert.deepEqual(calls.filter(path=>path.includes('/assets/')),['https://example.test/game/assets/tile.png.color.baked']);
    assert.equal(host.ready,true);
    assert.equal(audioPreparations,1);
  }finally{globalThis.fetch=savedFetch;WebAssembly.instantiate=savedInstantiate;if(savedLocation===undefined)delete globalThis.location;else globalThis.location=savedLocation;}
});

test('missing or malformed delivery lists name the rebuild instead of starting with an unknown inventory',async()=>{
  const savedFetch=globalThis.fetch;
  try{
    for(const response of [new Response('',{status:404}),new Response('{}'),new Response('[1]')]){
      globalThis.fetch=async()=>response;
      await assert.rejects(Host.prototype.readBakedManifest.call(fakeHost([])),/baked\.json|rebuild/i);
    }
  }finally{globalThis.fetch=savedFetch;}
});
