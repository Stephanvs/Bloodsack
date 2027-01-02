import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {checksum,decodeJob,encodeJob,rootBytes,readRoot,OverlayStore,storageMessage,limits} from '../../engine/web/overlays.mjs';
import {Host} from '../../engine/web/host.mjs';
const bytes=s=>new TextEncoder().encode(s);
const job=(op=0)=>({op,path:'.ground-overlay/one/1_17',slot:'one',binding:71n,root:0n,expected:0n,limit:0,blobs:[]});
const envelope=j=>{const b=encodeJob(j),out=new Uint8Array(8+b.length);new DataView(out.buffer).setBigUint64(0,1000000n,true);out.set(b,8);return out;};

test('XXH64 matches standard vectors and the native Blood packet without narrowing 64-bit fields',()=>{
  for(const [text,hash] of [['','ef46db3751d8e999'],['a','d24ec4f1a98c6e5b'],['abc','44bc2cf5ad770999']])assert.equal(checksum(bytes(text)).toString(16),hash);
  const f=JSON.parse(readFileSync(new URL('./overlay-wire.json',import.meta.url))),j=decodeJob(Uint8Array.from(f.packet));
  assert.equal(j.binding,9007199254740997n);assert.equal(j.expected,9007199254740995n);
  assert.equal(checksum(Uint8Array.from(f.blob)).toString(),f.blob_id);assert.equal(checksum(j.manifest).toString(),f.root_id);
  assert.equal(readRoot(j.manifest,j.binding,f.root_id).through,9007199254740993n);
  assert.deepEqual(encodeJob(j),Uint8Array.from(f.packet));
});

test('protocol refuses damaged roots nonportable slots oversized bodies and invalid IDs',()=>{
  const body=bytes('one'),root=rootBytes(71n,4n,[{key:0n,blob:checksum(body),sum:11n,low:-2,high:3,error:.5}]);
  assert.equal(readRoot(root,71n).entries.length,1);const damaged=root.slice();damaged[45]^=1;assert.throws(()=>readRoot(damaged,71n),/damaged/);
  assert.throws(()=>readRoot(root,72n),/another/);
  for(const slot of ['../one','A','a/b','con','lpt9'])assert.throws(()=>decodeJob(encodeJob({...job(),slot})),/slot/);
  assert.throws(()=>decodeJob(encodeJob({...job(2),blobs:[{id:1n,bytes:new Uint8Array(limits.objectBytes+1)}]})),/reserved/);
  assert.throws(()=>encodeJob({...job(),expected:9007199254740993}),/64-bit/);
});

test('unused store starts no IndexedDB request and denied quota private or deleted storage is named',async()=>{
  let opened=0;const store=new OverlayStore('/one','one',{factory:{open(){opened++;throw new DOMException('blocked','SecurityError');}}});
  assert.equal(opened,0);await assert.rejects(store.dispatch(encodeJob(job())),/blocked or unavailable.*Private/);assert.equal(opened,1);
  assert.match(storageMessage(new DOMException('full','QuotaExceededError')),/quota is full.*remain in memory/);
  const absent=new OverlayStore('/one','one',{factory:null});await assert.rejects(absent.dispatch(encodeJob(job())),/unavailable/);
  store.dead='The saved-ground database was deleted while playing.';await assert.rejects(store.dispatch(encodeJob(job())),/deleted/);
});

test('a blocked open closes its late connection instead of keeping a refused store alive',async()=>{
  const q={};let closed=0;const store=new OverlayStore('/one','blocked',{factory:{open:()=>q}}),pending=store.open();
  q.onblocked();await assert.rejects(pending,/Another tab/);q.result={close(){closed++;}};q.onsuccess();
  assert.equal(closed,1);assert.equal(store.db,undefined);
});

test('host keeps a pending store request through graphics recovery and releases its reservation on delivery',async()=>{
  let resolve,calls=0,owned;const host={name:'one',id:7,files:[],generation:1,overlayClient:{request:packet=>{calls++;owned=packet;return new Promise(r=>{resolve=r;});}},problem:assert.fail,withBytes:(values,fn)=>fn(...values),exports:{sack_web_file(){}},stopped:false};
  const packet=envelope(job()),pending=Host.prototype.fetchOverlay.call(host,packet);assert.equal(calls,1);assert.equal(host.overlayJobs.size,1);
  assert.notEqual(owned.buffer,packet.buffer);packet.fill(0);assert.equal(decodeJob(owned).binding,71n);
  await Host.prototype.fetchOverlay.call(host,envelope(job()));assert.equal(calls,1);assert.equal(host.overlayJobs.size,1);
  host.generation++;host.recovery=Promise.resolve();const answer=new Uint8Array(56);resolve(answer);await pending;
  assert.equal(host.files[0].bytes,answer);assert.equal(host.overlayJobs.size,1);Host.prototype.deliverFiles.call(host);assert.equal(host.overlayJobs.size,0);
});

test('host bounds store admission before starting more work and pagehide asks without waiting',async()=>{
  let called=0;const host={files:[],overlayJobs:new Map(Array.from({length:8},(_,i)=>['x'+i,1])),overlayClient:{request(){called++;}},stopped:false,problem:assert.fail};
  await Host.prototype.fetchOverlay.call(host,envelope(job()));assert.equal(called,0);assert.match(host.files[0].why,/queue is full/);
  const order=[];const page={overlayJobs:new Map(),id:7,exports:{sack_web_flush_saved:id=>{assert.equal(id,7);order.push('flush');}},deliverFiles:()=>order.push('deliver'),checkpoint:()=>order.push('checkpoint'),stopRumbles(){},keys:new Set(),touches:new Map(),send(){},silence(){}};
  Host.prototype.pauseForPage.call(page);assert.deepEqual(order,['deliver','flush','checkpoint']);
  page.stopped=true;order.length=0;Host.prototype.pauseForPage.call(page);assert.deepEqual(order,['checkpoint']);page.stopped=false;
  page.overlayJobs=undefined;order.length=0;Host.prototype.pauseForPage.call(page);assert.deepEqual(order,['checkpoint']);
});
