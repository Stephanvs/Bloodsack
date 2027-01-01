import test from 'node:test';
import assert from 'node:assert/strict';
import {Host,saveFile,readSaveFile} from '../../engine/web/host.mjs';

const entries=[{key:'best',text:'9007199254740993'},{key:'名',text:'{"text":"Zoë\\n<&"}'},{key:'__proto__',text:'plain text'}];
test('save files preserve opaque keys and values without parsing game data',()=>{
  const text=saveFile('game',entries);assert.deepEqual(readSaveFile(text,'game'),entries);
  assert.equal(JSON.parse(text).version,1);assert.throws(()=>readSaveFile(text,'other'),/another game/);
});

test('an import refuses malformed versions entries and repeated keys before changing anything',()=>{
  const file=JSON.parse(saveFile('game',entries));
  for(const changed of [{...file,version:2},{...file,entries:{}},{...file,entries:[{key:'a',text:4}]},{...file,entries:[entries[0],entries[0]]}])assert.throws(()=>readSaveFile(JSON.stringify(changed),'game'));
  assert.throws(()=>readSaveFile('null','game'));assert.throws(()=>readSaveFile('{','game'),/JSON/);
  assert.throws(()=>readSaveFile(' '.repeat(2*1024*1024+1),'game'),/2 MiB/);
  assert.throws(()=>saveFile('game',Array.from({length:4097},(_,i)=>({key:String(i),text:''}))),/4,096/);
});

test('import replaces this game atomically and leaves its current save intact when storage refuses',()=>{
  const h=Object.create(Host.prototype);h.name='game';h.storageKey='test';h.saved=new Map([['old','7']]);let stored;
  h.storage={setItem:(key,text)=>{assert.equal(key,'test');stored=text;}};
  h.importSaves(saveFile('game',entries));assert.deepEqual([...h.saved],entries.map(({key,text})=>[key,text]));assert.deepEqual(JSON.parse(stored),entries);
  assert.deepEqual(readSaveFile(h.exportSaves(),'game'),entries);
  h.storage.setItem=()=>{throw Error('quota');};assert.throws(()=>h.importSaves(saveFile('game',[])),/unchanged/);assert.equal(h.saved.size,3);
  h.storage=null;assert.throws(()=>h.importSaves(saveFile('game',[])),/unavailable/);assert.equal(h.saved.size,3);
});
