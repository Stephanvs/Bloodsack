import test from 'node:test';
import assert from 'node:assert/strict';
import { Host } from '../../engine/web/host.mjs';

const turn=()=>new Promise(resolve=>setImmediate(resolve));
function host(){const h=Object.create(Host.prototype);h.rumbling=new Map();return h;}
function pad(index,calls){return {index,connected:true,vibrationActuator:{playEffect:(kind,how)=>{calls.push({index,kind,...how});return new Promise(()=>{});},reset:()=>{calls.push({index,reset:true});return Promise.resolve();}}};}

test('native haptic output reaches the page through its ordinary message import',()=>{
  const h=host(),text=JSON.stringify([{pad:2,low:.25,high:.75,seconds:.2}]),bytes=new TextEncoder().encode(text);let got;
  h.renderer={imports:()=>({})};h.exports={memory:{buffer:bytes.buffer}};h.rumble=commands=>{got=commands;};
  h.imports().env.sack_web_message(14,0,bytes.length);assert.deepEqual(got,JSON.parse(text));
});

test('native pad numbers and slow/fast motors reach the matching dual actuator',()=>{
  const h=host(),calls=[],pads=[pad(0,calls),pad(1,calls),{index:2}];
  h.rumble([{pad:2,low:.25,high:.75,seconds:.2}],pads);
  assert.deepEqual(calls,[{index:1,kind:'dual-rumble',startDelay:0,duration:200,strongMagnitude:.25,weakMagnitude:.75}]);
  h.rumble([{pad:0,low:3,high:-1,seconds:.1}],pads);
  assert.equal(calls.length,3);assert.equal(calls[1].index,0);assert.equal(calls[1].strongMagnitude,1);assert.equal(calls[2].index,1);
  h.rumble([{pad:2,low:0,high:0,seconds:0}],pads);assert.deepEqual(calls.at(-1),{index:1,reset:true});assert(!h.rumbling.has(2));
  h.stopRumbles();assert.equal(h.rumbling.size,0);
  h.rumble([{pad:1,low:1,seconds:10}],pads);assert.equal(calls.at(-1).duration,5000);h.stopRumbles();
});

test('page pause, disconnection and shutdown can stop only the affected actuators',()=>{
  const h=host(),calls=[],pads=[pad(0,calls),pad(1,calls)];
  h.rumble([{pad:0,low:1,high:1,seconds:10}],pads);h.stopRumbles(1);
  assert.deepEqual(calls.at(-1),{index:0,reset:true});assert(h.rumbling.has(2));
  h.keys=new Set();h.touches=new Map();h.send=()=>{};h.pauseForPage();assert.equal(h.rumbling.size,0);assert.deepEqual(calls.at(-1),{index:1,reset:true});
  h.rumble([{pad:0,low:1,high:1,seconds:10}],pads);assert.equal(h.rumbling.size,0,'a page control must not start another effect');
});

test('a replaced effect owns its own completion and optional actuator refusals are contained',async()=>{
  const h=host(),finish=[];
  const pads=[{index:0,vibrationActuator:{playEffect:()=>new Promise(resolve=>finish.push(resolve)),reset:()=>Promise.reject(Error('gone'))}}];
  h.rumble([{pad:1,low:1,seconds:1}],pads);const first=h.rumbling.get(1);
  h.rumble([{pad:1,high:1,seconds:1}],pads);const second=h.rumbling.get(1);assert.notEqual(first,second);
  finish[0]('preempted');await turn();assert.equal(h.rumbling.get(1),second);
  h.stopRumbles();await turn();assert.equal(h.rumbling.size,0);
  h.rumble([{pad:0,low:1,seconds:1}],[{index:0,vibrationActuator:{playEffect:()=>Promise.reject(Error('unsupported'))}},{index:1}]);
  await turn();assert.equal(h.rumbling.size,0);
});

test('a single legacy actuator gets the stronger motor and disconnected pads get nothing',()=>{
  const h=host(),calls=[],a={pulse:(...args)=>{calls.push(args);return new Promise(()=>{});}};
  h.rumble([{pad:0,low:.2,high:.8,seconds:.25}],[{index:0,hapticActuators:[a]},{index:1,connected:false,hapticActuators:[a]}]);
  assert.deepEqual(calls,[[.8,250]]);h.stopRumbles();assert.deepEqual(calls.at(-1),[0,0]);
});
