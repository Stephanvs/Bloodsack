// Functional IndexedDB proof, used only in an isolated proof page. No renderer or sound device.
import {OverlayStore,OverlayClient,encodeJob,decodeJob,checksum,rootBytes,readRoot} from '/engine/web/overlays.mjs';
const binding=71n,empty=new Uint8Array();
const need=(value,why)=>{if(!value)throw Error(why);};
const head=b=>({token:new DataView(b.buffer,b.byteOffset,b.length).getBigUint64(0,true),root:new DataView(b.buffer,b.byteOffset,b.length).getBigUint64(8,true)});
export const name=new URL(location.href).searchParams.get('proof')||'ground-overlay-proof';
const path='/ground-overlay-proof';
let live,other,client;
export function group(n,expected=0n,slot='one',size=256){
  const blobs=[0,1].map(k=>{const bytes=new Uint8Array(size).fill(n+k*20);return{id:checksum(bytes),bytes};});
  const manifest=rootBytes(binding,BigInt(n),blobs.map((b,key)=>({key:BigInt(key),blob:b.id,sum:BigInt(n),low:0,high:100,error:0})));
  return{op:2,path:`.ground-overlay/${slot}/${n}`,slot,binding,expected,limit:0,manifest,blobs};
}
function command(op,extra={}){return{op,path:'.ground-overlay/one/command',slot:'one',binding,...extra};}
const send=(s,j)=>s.dispatch(encodeJob(j));
const get=(db,key)=>new Promise((resolve,reject)=>{const q=db.transaction('pages').objectStore('pages').get(key);q.onsuccess=()=>resolve(q.result);q.onerror=()=>reject(q.error);});
async function refuses(p,pattern){try{await p;}catch(e){need(pattern.test(e.message),'wrong refusal: '+e.message);return e.message;}throw Error('operation unexpectedly succeeded');}

export async function prove(){
  const statuses=[];live=new OverlayStore(path,name,{onStatus:s=>statuses.push(s)});other=new OverlayStore(path,name);
  const initial=head(await send(live,command(0)));need(initial.root===0n,'new slot is not empty');
  const native=JSON.parse(await(await fetch('/tools/web/overlay-wire.json')).text()),wire=decodeJob(Uint8Array.from(native.packet));
  need(checksum(wire.manifest).toString()===native.root_id&&wire.binding===9007199254740997n,'native wire mismatch');
  let transactions=0;const db=await live.open(),transaction=db.transaction.bind(db);db.transaction=(...args)=>{transactions++;return transaction(...args);};
  const first=group(1),a=head(await send(live,first));need(transactions===1,'group used more than one IndexedDB transaction');
  const second=group(2,a.token),secondID=checksum(second.manifest);
  live.hooks.beforeHead=()=>{throw new DOMException('injected quota','QuotaExceededError');};
  const quota=await refuses(send(live,second),/quota is full/);live.hooks={};
  need(head(await send(live,command(0))).root===a.root,'quota advanced the head');
  need(await get(db,'one/r'+secondID)===undefined&&await get(db,'one/o'+second.blobs[0].id)===undefined,'quota left part of a group');
  live.hooks.beforeComplete=()=>{throw Error('cut after head before transaction completion');};
  await refuses(send(live,second),/cut after head/);live.hooks={};
  need(head(await send(live,command(0))).root===a.root,'abort after head put advanced the head');
  const b=head(await send(live,second));need(b.root===secondID,'complete group was not published');
  const bodies=await send(live,command(1,{root:b.root,blobs:second.blobs.map(x=>({id:x.id,bytes:empty}))}));
  need(bodies[0]===2,'wrong object reply count');let at=1;
  for(const blob of second.blobs){const id=new DataView(bodies.buffer,bodies.byteOffset+at,8).getBigUint64(0,true);at+=8;let n=0,shift=0,x;do{x=bodies[at++];n+=(x&127)*2**shift;shift+=7;}while(x&128);need(id===blob.id&&n===blob.bytes.length&&bodies.subarray(at,at+n).every((x,i)=>x===blob.bytes[i]),'object reply mixed groups');at+=n;}
  need(at===bodies.length,'extra object reply bytes');
  await refuses(send(live,command(1,{root:a.root,blobs:[{id:second.blobs[0].id,bytes:empty}]})),/another root/);
  const old=await send(live,command(6,{root:a.root}));need(readRoot(old.subarray(16),binding,a.root).through===1n,'old root changed');
  const again=head(await send(live,second));need(again.token===b.token,'identical retry published twice');
  const stale=await refuses(send(other,group(3,0n)),/another tab|stale/);need(head(await send(other,command(0))).root===b.root,'second connection mixed heads');
  const copied=head(await send(live,command(4,{target:'copy',root:b.root,expected:b.token})));
  need(copied.root===b.root,'copy changed root');const copy=head(await send(live,command(0,{slot:'copy'})));
  await send(live,command(3,{slot:'copy',expected:copy.token}));need(head(await send(live,command(0))).root===b.root,'deleting copy changed source');
  const history=[];let token=0n;
  for(let n=1;n<=8;n++){const j=group(n,token,'history',100000);j.limit=2*1024*1024;const h=head(await send(live,j));token=h.token;history.push(h.root);if(n===1)token=head(await send(live,command(5,{slot:'history',root:h.root,expected:token}))).token;}
  await send(live,command(6,{slot:'history',root:history[0]}));await refuses(send(live,command(6,{slot:'history',root:history[1]})),/expired/);
  const metadata=await get(db,'history/head');need(metadata.current===history[7].toString()&&metadata.previous===history[6].toString()&&metadata.held===history[0].toString(),'protected history was pruned');
  let workerStatus=[];client=new OverlayClient(path,name+'-worker',s=>workerStatus.push(s));
  const workerFirst=head(await client.request(encodeJob(group(1)),1000000));need(workerFirst.root===checksum(first.manifest),'production worker changed bytes');client.close();client=null;
  const denied=new OverlayStore(path,name+'-denied',{factory:{open(){throw new DOMException('blocked','SecurityError');}}});
  const blocked=await refuses(send(denied,command(0)),/blocked or unavailable/);
  await new Promise((resolve,reject)=>{const q=indexedDB.deleteDatabase(live.name);q.onsuccess=resolve;q.onerror=()=>reject(q.error);});
  const deleted=await refuses(send(live,command(0)),/deleted or changed/);need(statuses.some(s=>s.includes('deleted')),'database deletion was not reported');
  return{nativeWire:true,singleTransaction:true,quotaRollback:quota,abortAfterHead:true,objectReads:true,oldRoot:true,idempotentRetry:true,otherConnection:stale,copyDelete:true,boundedHistory:true,productionWorker:true,blocked,deleted};
}
export async function setup(){live=new OverlayStore(path,name);const h=head(await send(live,command(0)));if(h.root===0n)return serial(head(await send(live,group(1,h.token))));return serial(h);}
const serial=h=>({token:h.token.toString(),root:h.root.toString()});
export async function read(){live ||=new OverlayStore(path,name);return serial(head(await send(live,command(0))));}
export async function write(n,expected){live ||=new OverlayStore(path,name);return serial(head(await send(live,group(n,BigInt(expected)))));}
export async function stale(n,expected){live ||=new OverlayStore(path,name);return refuses(send(live,group(n,BigInt(expected))),/another tab|stale/);}
export async function audit(n,rejected=9){
  live ||=new OverlayStore(path,name);const bytes=await send(live,command(0)),h=head(bytes),r=readRoot(bytes.subarray(16),binding,h.root),db=await live.open();
  need(r.through===BigInt(n),'wrong completed group after tab close');
  for(const blob of group(n).blobs){const stored=await get(db,'one/o'+blob.id);need(stored?.length===blob.bytes.length&&stored.every((x,i)=>x===blob.bytes[i]),'completed group has mixed page bytes');}
  const cut=group(rejected);need(await get(db,'one/r'+checksum(cut.manifest))===undefined,'aborted root remains');
  for(const blob of cut.blobs)need(await get(db,'one/o'+blob.id)===undefined,'aborted object remains');
  return{...serial(h),through:r.through.toString(),wholeGroup:true,abortedGroupAbsent:true};
}
export async function privateWorker(){
  const statuses=[];client=new OverlayClient(path,name+'-worker',s=>statuses.push(s));
  const h=head(await client.request(encodeJob(group(1)),1000000));
  return{...serial(h),statuses,persisted:await navigator.storage.persisted()};
}
export async function cut(stage='beforeHead'){
  const current=await setup();const worker=new Worker('/tools/web/overlay-cut-worker.mjs',{type:'module'});window.cutWorker=worker;
  return new Promise((resolve,reject)=>{worker.onmessage=({data})=>{if(data.stage)resolve({...current,stage:data.stage});else if(data.error)reject(Error(data.error));};worker.onerror=reject;worker.postMessage({name,path,stage,packet:encodeJob(group(9,BigInt(current.token)))});});
}
export async function cleanup(){client?.close();await Promise.all([live?.close(),other?.close()]);for(const suffix of ['', '-worker'])await new Promise((resolve,reject)=>{const q=indexedDB.deleteDatabase('bloodsack:ground:'+JSON.stringify([path,name+suffix]));q.onsuccess=resolve;q.onerror=()=>reject(q.error);});}
