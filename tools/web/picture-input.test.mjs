import test from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {recordPictureInput} from './picture-input.mjs';

test('private picture input is consumed without touching production typing or rumble messages',async()=>{
  const window={},forwarded=[];
  await recordPictureInput({call:async(method,{source})=>{assert.equal(method,'Page.addScriptToEvaluateOnNewDocument');runInNewContext(source,{window,Reflect,JSON});}});
  const arrival={noted:true,named:8,there:3,waits:['star.png']};
  const host=()=>({text:()=>JSON.stringify(arrival),imports(){return {env:{sack_web_message:(...args)=>forwarded.push(args)}};}});
  window.sack=host();const first=window.sack,call=first.imports().env.sack_web_message;
  call(1001,10,20);call(13,30,40);call(14,50,60);
  assert.equal(first.pictureProgress.length,1);assert.equal(JSON.stringify(first.pictureProgress[0]),JSON.stringify(arrival));
  assert.deepEqual(forwarded,[[13,30,40],[14,50,60]]);
  window.sack=host();window.sack.imports().env.sack_web_message(1001,0,0);
  assert.equal(first.pictureProgress.length,1);assert.equal(window.sack.pictureProgress.length,1);assert.notEqual(first.pictureProgress,window.sack.pictureProgress);
});
