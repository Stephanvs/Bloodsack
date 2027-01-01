import test from 'node:test';
import assert from 'node:assert/strict';
import { keyButton, assetURL, Host, TextInput } from '../../engine/web/host.mjs';

test('a repeated developer problem is kept and printed only once',()=>{
  const host={problems:[]},warnings=[],warn=console.warn;console.warn=text=>warnings.push(text);
  try { for(let i=0;i<5;i++)Host.prototype.problem.call(host,'sprite ember (glaze_fs): compiler words'); }
  finally { console.warn=warn; }
  assert.deepEqual(host.problems,['sprite ember (glaze_fs): compiler words']);
  assert.deepEqual(warnings,host.problems);
});

test('an incomplete picture waits ten idle seconds after compilation before naming its wait',()=>{
  const problems=[],statuses=[],host={pictureWaitSince:100,waitingFor:'pass glazes town: glaze_fs',renderer:{pipelineCache:new Map()},problem:text=>problems.push(text),onStatus:text=>statuses.push(text)};
  Host.prototype.checkPictureWait.call(host,10099);assert.equal(problems.length,0);
  host.renderer.pipelineCache.set('busy',{state:'pending'});
  Host.prototype.checkPictureWait.call(host,11000);assert.equal(problems.length,0);
  host.renderer.pipelineCache.clear();
  Host.prototype.checkPictureWait.call(host,11001);assert.equal(problems.length,0);
  Host.prototype.checkPictureWait.call(host,20999);assert.equal(problems.length,0);
  Host.prototype.checkPictureWait.call(host,21001);
  assert.match(problems[0],/pass glazes town: glaze_fs/);assert.match(statuses[0],/glaze_fs/);
});

test('physical keyboard codes have engine button names', () => {
  assert.equal(keyButton('KeyD'), 'D'); assert.equal(keyButton('ShiftRight'), 'Shift');
  assert.equal(keyButton('Digit9'), 'Digit9'); assert.equal(keyButton('F12'), 'F12');
  assert.equal(keyButton('NumpadEnter'),'Enter');
  assert.equal(keyButton('F13'), null); assert.equal(keyButton('Semicolon'), null);
});

function textInput(){const events=[],host={send:e=>events.push(e)},input=new TextInput(host,()=>{});input.active=true;return {input,events};}

test('DOM clause ranges become scalars after input and selection-only changes still arrive',()=>{
  const {input,events}=textInput();input.composing=true;input.preview='🐑か\u3099x';
  input.element={value:'\u200b🐑か\u3099x',selectionStart:3,selectionEnd:5};
  input.input({isComposing:true,data:input.preview});
  assert.deepEqual(events,[{kind:'compositionrange',start:1,length:2}]);
  input.range();assert.equal(events.length,1);
  input.element.selectionStart=2;input.element.selectionEnd=2;input.range();
  assert.deepEqual(events.at(-1),{kind:'compositionrange',start:0,length:0},'a surrogate half is never a scalar');
  input.element.selectionStart=6;input.element.selectionEnd=6;input.range();
  assert.deepEqual(events.at(-1),{kind:'compositionrange',start:4,length:0});
});

test('the browser candidate anchor follows caret pixels through CSS scale and parent offsets',()=>{
  const {input}=textInput();input.element={style:{},setAttribute(){},parentElement:{getBoundingClientRect:()=>({left:11,top:17})}};
  input.host.canvas={width:800,height:600,getBoundingClientRect:()=>({left:31,top:47,width:400,height:300})};
  input.place({name:'Name',language:'ja',x:200,y:120,width:2,height:30});
  assert.equal(input.element.style.left,'120px');assert.equal(input.element.style.top,'90px');
  assert.equal(input.element.style.width,'1px');assert.equal(input.element.style.height,'15px');assert.equal(input.element.lang,'ja');
  assert.equal(input.element.style.fontSize,'16px','the phone keyboard anchor must not invite automatic focus zoom');
});

test('composition previews never type and the final native input commits only once',async()=>{
  const {input,events}=textInput();input.composing=true;
  input.input({isComposing:true,data:'é',inputType:'insertCompositionText'});
  assert.deepEqual(events,[{kind:'composition',text:'é'}]);
  input.end('é');input.input({isComposing:false,data:'é',inputType:'insertFromComposition'});
  assert.equal(events.filter(e=>e.kind==='text').length,1);assert.equal(events.at(-1).text,'é');
  await Promise.resolve();input.input({data:'é',inputType:'insertText'});
  assert.equal(events.filter(e=>e.kind==='text').length,2,'a later identical commit is still new text');
});

test('cancelling an input method cannot commit its later end event',()=>{
  const {input,events}=textInput();input.composing=true;input.preview='old';input.cancel();input.end('old');input.input({data:'old',inputType:'insertFromComposition'});
  assert.deepEqual(events,[{kind:'composition',text:''}]);
});

test('paste uses only the event plain text and phone Backspace reaches the native typed stream',()=>{
  const {input,events}=textInput();let cancelled=0;
  input.paste({preventDefault:()=>cancelled++,clipboardData:{getData:name=>{assert.equal(name,'text/plain');return 'Zoë\b\r\n<&';}}});
  input.before({inputType:'deleteContentBackward',cancelable:true,preventDefault:()=>cancelled++});
  assert.equal(cancelled,2);assert.deepEqual(events,[{kind:'text',text:'Zoë\n<&'},{kind:'typed',number:8}]);
  input.composing=true;assert.equal(input.key({code:'KeyA',key:'a'}),'ignore');
  input.composing=false;assert.equal(input.key({code:'KeyV',key:'v',ctrlKey:true}),'ignore','paste must not also invoke the GUI internal clipboard shortcut');
});
test('fetch stays in the asset folder, including encoded traversal', () => {
  const base = 'http://localhost/game/index.html';
  assert.equal(assetURL('levels/one.txt', base).pathname, '/game/assets/levels/one.txt');
  for (const path of ['../secret', '%2e%2e/secret', 'a/%2e%2e/secret', '/secret', 'https://other/a', 'a\\b', 'a?b']) assert.throws(() => assetURL(path, base), path);
});
test('pad axes use up-positive game coordinates and held buttons have only edges', () => {
  const fake = { pads: new Map(), queue: [], inputCount: 0, send: Host.prototype.send, stopRumbles: Host.prototype.stopRumbles };
  const pad = { index: 1, axes: [.4, -.7, 0, 0], buttons: [{ pressed: true }] };
  Host.prototype.pollPads.call(fake, [pad]);
  assert.deepEqual(fake.queue.find(x => x.kind === 'left'), { kind: 'left', x: .4, y: .7, pad: 2 });
  assert.equal(fake.queue.filter(x => x.kind === 'down').length, 1);
  fake.queue = []; Host.prototype.pollPads.call(fake, [pad]); assert.equal(fake.queue.length, 0);
  Host.prototype.pollPads.call(fake, []); assert.deepEqual(fake.queue, [{ kind: 'padremoved', pad: 2 }]);
});
test('storage writes merge with earlier keys and report refusal', async () => {
  let written;
  const fake = { saved: new Map([['best', '9']]), gameStore: { write: async value => {written=value;} },saveStatus:text=>written=text };
  Host.prototype.save.call(fake, [{ key: 'name', text: 'Ada' }]);
  await fake.persistence;assert.deepEqual(written, [{ key: 'best', text: '9' }, { key: 'name', text: 'Ada' }]);
  fake.gameStore.write = async () => { throw Error('full'); };
  Host.prototype.save.call(fake, []);await fake.persistence;assert.match(written, /full/);
  assert.equal(fake.checkpointWanted,true,'game save must request a checkpoint after the frame releases its session');
});

test('resize reports points and density while the render target uses real pixels', () => {
  const saved=globalThis.devicePixelRatio,calls=[];
  globalThis.devicePixelRatio=3;
  try{
    const canvas={width:1280,height:720,getBoundingClientRect:()=>({width:390,height:844})};
    const fake={canvas,id:7,applyQuality:Host.prototype.applyQuality,exports:{sack_web_resize:(...args)=>{calls.push(args);return 1;}}};
    Host.prototype.resize.call(fake);
    assert.deepEqual([canvas.width,canvas.height],[1170,2532]);
    assert.deepEqual(calls,[[7,390,844,3]]);
    Host.prototype.resize.call(fake);assert.equal(calls.length,1);
    globalThis.devicePixelRatio=2;Host.prototype.resize.call(fake);
    assert.deepEqual([canvas.width,canvas.height],[780,1688]);assert.equal(calls.length,2);
  }finally{if(saved===undefined)delete globalThis.devicePixelRatio;else globalThis.devicePixelRatio=saved;}
});

test('leaving the canvas releases held input and pauses until it regains focus', () => {
  const fake={keys:new Set(['KeyD']),touches:new Map([[1,{}]]),queue:[],inputCount:0,send:Host.prototype.send,stopRumbles:Host.prototype.stopRumbles};
  Host.prototype.pauseForPage.call(fake);
  assert.equal(fake.keys.size,0);assert.equal(fake.touches.size,0);assert.equal(fake.pagePaused,true);
  assert.deepEqual(fake.queue,[{kind:'blur'}]);
  assert.equal(Host.prototype.step.call(fake),true);
});

test('message eleven brackets pipeline preparation without taking window message ten', () => {
  const modes = [], exact = [], windows = [];
  const memory = new WebAssembly.Memory({ initial: 1 });
  const host = Object.assign(Object.create(Host.prototype), { exports: { memory },
    renderer: { imports: () => ({}), setPreparation: (on,now) => {modes.push(on);exact.push(now);} }, followWindow: want => windows.push(want) });
  const message = host.imports().env.sack_web_message, bytes = new Uint8Array(memory.buffer);
  bytes[0] = 1; message(11, 0, 1); bytes[0] = 0; message(11, 0, 1);
  const request = new TextEncoder().encode('{"title":"Game"}'); bytes.set(request); message(10, 0, request.length);
  assert.deepEqual(modes, [true, false]); assert.deepEqual(windows, [{ title: 'Game' }]);
  bytes[0] = 2; message(11, 0, 1);
  assert.deepEqual(modes,[true,false,false]);assert.deepEqual(exact,[false,false,true]);
  bytes[0] = 3; assert.throws(() => message(11, 0, 1), /invalid pipeline preparation mode/);
  assert.throws(() => message(11, 0, 0), /invalid pipeline preparation mode/);
});
