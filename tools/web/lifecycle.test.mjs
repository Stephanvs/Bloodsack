import test from 'node:test';
import assert from 'node:assert/strict';
import {runFile,readRun,Host,GameStore} from '../../engine/web/host.mjs';

test('game identity separates names and paths and validates each allowance before writing',()=>{
  const a=new GameStore('/same','one',null),b=new GameStore('/same','two',null),c=new GameStore('/else','one',null);
  assert.notEqual(a.name,b.name);assert.notEqual(a.name,c.name);
  assert.throws(()=>a.write([{key:'data',text:'x'.repeat(1048576)}]),/2 MiB allowance/);
  assert.throws(()=>a.write(undefined,{bytes:new Uint8Array(2097153)}),/2 MiB allowance/);
});

test('a discarded tab checkpoint keeps opaque bytes and refuses a changed program or oversized run',()=>{
  const bytes=Uint8Array.from({length:70000},(_,i)=>i&255);
  assert.deepEqual(readRun(runFile('build-a',bytes),'build-a'),bytes);
  assert.throws(()=>readRun(runFile('build-a',bytes),'build-b'),/updated/);
  assert.throws(()=>runFile('a',new Uint8Array(2*1024*1024+1)),/limit/);
  assert.throws(()=>readRun('{"version":1,"build":"a","bytes":"!"}','a'));
});
test('a storage refusal preserves the last checkpoint and remains a player save status',()=>{
  const statuses=[],host={build:'a',gameStore:{write(){throw Error('quota');}},saveStatus:s=>statuses.push(s)};
  Host.prototype.storeRun.call(host,new Uint8Array([1,2,3]));
  assert.equal(host.runSaved,undefined);assert.match(statuses[0],/could not be saved: quota/);
});
test('wake lock refusal is quiet and a late grant after pause is immediately released',async()=>{
  const saved=Object.getOwnPropertyDescriptor(globalThis,'navigator');
  try{
    let requests=0;Object.defineProperty(globalThis,'navigator',{configurable:true,value:{wakeLock:{request:async()=>{requests++;throw Error('not allowed');}}}});
    const host={keepAwake:true,windowRequest:{playing:true}};
    await Host.prototype.syncWakeLock.call(host);await Host.prototype.syncWakeLock.call(host);
    assert.equal(requests,1);assert.equal(host.wakeLockState,'unavailable');
    let resolve,releases=0;host.wakeRefused=false;navigator.wakeLock.request=()=>new Promise(r=>resolve=r);
    const pending=Host.prototype.syncWakeLock.call(host);host.pagePaused=true;await Host.prototype.syncWakeLock.call(host);
    resolve({release:async()=>{releases++;}});await pending;
    assert.equal(releases,1);assert.equal(host.wakeLock,null);
  }finally{if(saved)Object.defineProperty(globalThis,'navigator',saved);else delete globalThis.navigator;}
});
test('suspending a tab saves once releases input silences audio and resets the elapsed clock',()=>{
  const calls=[],host={checkpoint:()=>calls.push('save'),stopRumbles(){},keys:new Set(),touches:new Map(),send:e=>calls.push(e.kind),pauseForPage:Host.prototype.pauseForPage};
  Host.prototype.suspendPage.call(host);Host.prototype.suspendPage.call(host);assert.deepEqual(calls,['save','blur']);assert.equal(host.resetTime,true);
  const sound={stop:()=>calls.push('stop')};Host.prototype.silence.call({audioSources:new Set([sound]),audio:{suspend:async()=>calls.push('silent')}});
  assert.deepEqual(calls.slice(-2),['stop','silent']);
});
