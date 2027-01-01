import test from 'node:test';
import assert from 'node:assert/strict';
import {Host} from '../../engine/web/host.mjs';

test('model dependencies stay in assets and redirects are refused before following another host',async()=>{
  const savedFetch=globalThis.fetch,savedLocation=globalThis.location,calls=[];
  globalThis.location={href:'https://example.test/game/'};
  globalThis.fetch=async(url,options)=>{calls.push({url:String(url),options});return new Response(new Uint8Array([1,2,3]));};
  const host={generation:0,abort:new AbortController(),modelFiles:[],modelFetches:new Set(),files:[]};
  try{
    await Host.prototype.fetchFile.call(host,{path:'models/body.bin'},true);
    assert.equal(calls[0].url,'https://example.test/game/assets/models/body.bin');
    assert.equal(calls[0].options.redirect,'error');
    assert.deepEqual([...host.modelFiles[0].bytes],[1,2,3]);
    for(const path of ['https://elsewhere.test/secret','../outside.bin','%2e%2e/outside.bin'])await Host.prototype.fetchFile.call(host,{path},true);
    assert.equal(calls.length,1);
    assert(host.modelFiles.slice(1).every(f=>f.why.includes(f.path)));
    assert.equal(host.modelFetches.size,0);
  }finally{globalThis.fetch=savedFetch;if(savedLocation===undefined)delete globalThis.location;else globalThis.location=savedLocation;}
});

test('an old device model response cannot enter the replacement loader',async()=>{
  const savedFetch=globalThis.fetch,savedLocation=globalThis.location;let finish;
  globalThis.location={href:'https://example.test/game/'};
  globalThis.fetch=()=>new Promise(r=>{finish=r;});
  const host={generation:0,abort:new AbortController(),modelFiles:[],modelFetches:new Set(),files:[]};
  try{
    const request=Host.prototype.fetchFile.call(host,{path:'body.glb'},true);
    assert.equal(host.modelFetches.size,1);host.generation++;
    finish(new Response(new Uint8Array([1])));await request;
    assert.deepEqual(host.modelFiles,[]);assert.equal(host.modelFetches.size,0);
  }finally{globalThis.fetch=savedFetch;if(savedLocation===undefined)delete globalThis.location;else globalThis.location=savedLocation;}
});
