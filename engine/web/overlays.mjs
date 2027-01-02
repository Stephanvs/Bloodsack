// Immutable saved-ground protocol. Loaded only after a game opts into saved ground.
const MAX64=(1n<<64n)-1n, P1=11400714785074694791n, P2=14029467366897019727n,
  P3=1609587929392839161n, P4=9650029242287828579n, P5=2870177450012600261n;
export const limits=Object.freeze({objects:64,objectBytes:187008,entries:21845,rootBytes:873840,packetBytes:12846448,owned:47914,defaultHistory:16*1024*1024});
const text=new TextDecoder('utf-8',{fatal:true}),utf8=new TextEncoder();
const rot=(x,n)=>((x<<BigInt(n))|(x>>BigInt(64-n)))&MAX64;
const round=(a,b)=>rot((a+b*P2)&MAX64,31)*P1&MAX64;
const merge=(a,b)=>((a^round(0n,b))*P1+P4)&MAX64;
// XXH64 is the engine's noncryptographic content checksum, with seed zero.
export function checksum(bytes){
  const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);let p=0,h;
  if(bytes.length>=32){let a=(P1+P2)&MAX64,b=P2,c=0n,d=(-P1)&MAX64;
    do{a=round(a,v.getBigUint64(p,true));b=round(b,v.getBigUint64(p+8,true));c=round(c,v.getBigUint64(p+16,true));d=round(d,v.getBigUint64(p+24,true));p+=32;}while(p<=bytes.length-32);
    h=(rot(a,1)+rot(b,7)+rot(c,12)+rot(d,18))&MAX64;for(const x of [a,b,c,d])h=merge(h,x);
  }else h=P5;
  h=(h+BigInt(bytes.length))&MAX64;
  while(p+8<=bytes.length){h^=round(0n,v.getBigUint64(p,true));h=(rot(h,27)*P1+P4)&MAX64;p+=8;}
  if(p+4<=bytes.length){h^=BigInt(v.getUint32(p,true))*P1;h=(rot(h&MAX64,23)*P2+P3)&MAX64;p+=4;}
  while(p<bytes.length){h^=BigInt(bytes[p++])*P5;h=rot(h&MAX64,11)*P1&MAX64;}
  h^=h>>33n;h=h*P2&MAX64;h^=h>>29n;h=h*P3&MAX64;return(h^(h>>32n))&MAX64;
}
const same=(a,b)=>a instanceof Uint8Array&&b instanceof Uint8Array&&a.length===b.length&&a.every((x,i)=>x===b[i]);
const slotOK=s=>typeof s==='string'&&/^[a-z0-9_-]{1,64}$/.test(s)&&!(/^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/).test(s);
const bad=words=>{throw Error(words);};
const u64=n=>{try{if(typeof n==='number'&&!Number.isSafeInteger(n)||typeof n==='string'&&!/^(0|[1-9][0-9]*)$/.test(n))bad('invalid identity');const x=BigInt(n);if(x<0n||x>MAX64)bad('invalid identity');return x;}catch{bad('Saved ground has an invalid 64-bit identity.');}};
class Reader{
  constructor(bytes){if(!(bytes instanceof Uint8Array))bad('Invalid saved-ground packet.');this.bytes=bytes;this.at=0;this.view=new DataView(bytes.buffer,bytes.byteOffset,bytes.length);}
  fixed(n){if(this.at+n>this.bytes.length)bad('Saved-ground packet ends early.');let v=0n;for(let i=0;i<n;i++)v|=BigInt(this.bytes[this.at++])<<BigInt(i*8);return v;}
  count(max){let v=0n;for(let i=0;i<10;i++){const b=this.fixed(1);v|=(b&127n)<<BigInt(i*7);if(b<128n){if(v>BigInt(max))bad('Saved-ground packet exceeds its reserved count.');return Number(v);}}bad('Invalid saved-ground count.');}
  body(max){const n=this.count(max);if(n>this.bytes.length-this.at)bad('Saved-ground packet ends early.');const b=this.bytes.subarray(this.at,this.at+n);this.at+=n;return b;}
  string(max){return text.decode(this.body(max));}
  end(){if(this.at!==this.bytes.length)bad('Saved-ground packet has extra bytes.');}
}
class Writer{
  constructor(){this.parts=[];this.size=0;}
  put(b){this.parts.push(b);this.size+=b.length;}
  fixed(n,size=8){const b=new Uint8Array(size);let v=u64(n);for(let i=0;i<size;i++){b[i]=Number(v&255n);v>>=8n;}this.put(b);}
  count(n){let v=BigInt(n);const b=[];while(v>=128n){b.push(Number(v&127n)|128);v>>=7n;}b.push(Number(v));this.put(Uint8Array.from(b));}
  body(b){this.count(b.length);this.put(b);}
  string(s){this.body(utf8.encode(s));}
  done(){const b=new Uint8Array(this.size);let p=0;for(const part of this.parts){b.set(part,p);p+=part.length;}return b;}
}
export function decodeJob(packet){
  if(packet.length>limits.packetBytes)bad('Saved-ground request exceeds its byte reservation.');const r=new Reader(packet);
  if(r.fixed(8)!==0x31424f4a524b5353n)bad('Unsupported saved-ground request format.');
  const op=Number(r.fixed(1)),path=r.string(384),slot=r.string(64),target=r.string(64),binding=r.fixed(8),root=r.fixed(8),expected=r.fixed(8),limit=Number(r.fixed(8));
  const manifest=r.body(limits.rootBytes),count=r.count(limits.objects),blobs=[];
  for(let i=0;i<count;i++)blobs.push({id:r.fixed(8),bytes:r.body(limits.objectBytes)});r.end();
  if(op>6||!slotOK(slot)||(op===4&&!slotOK(target)))bad('Invalid saved-ground operation or slot name.');
  return{op,path,slot,target,binding,root,expected,limit,manifest,blobs};
}
export function encodeJob(j){
  const w=new Writer();w.fixed(0x31424f4a524b5353n);w.fixed(j.op,1);for(const s of [j.path,j.slot,j.target||''])w.string(s);
  for(const n of [j.binding,j.root||0n,j.expected||0n,j.limit||0])w.fixed(n);w.body(j.manifest||new Uint8Array());w.count(j.blobs?.length||0);
  for(const b of j.blobs||[]){w.fixed(b.id);w.body(b.bytes||new Uint8Array());}return w.done();
}
export function rootBytes(binding,through=0n,entries=[]){
  if(entries.length>limits.entries)bad('Saved-ground directory exceeds its reserved count.');
  const b=new Uint8Array(40+entries.length*40),v=new DataView(b.buffer);v.setBigUint64(0,0x31544f4f524b5353n,true);v.setBigUint64(8,u64(binding),true);v.setBigUint64(16,u64(through),true);v.setBigUint64(24,BigInt(entries.length),true);
  entries.forEach((e,i)=>{const p=32+i*40;v.setBigUint64(p,u64(e.key),true);v.setBigUint64(p+8,u64(e.blob),true);v.setBigUint64(p+16,u64(e.sum),true);v.setFloat32(p+24,e.low,true);v.setFloat32(p+28,e.high,true);v.setFloat32(p+32,e.error,true);});
  v.setBigUint64(b.length-8,checksum(b.subarray(0,-8)),true);return b;
}
export function readRoot(b,binding,id){
  if(!(b instanceof Uint8Array)||b.length<40||b.length>limits.rootBytes)bad('Saved ground root is missing or oversized.');const v=new DataView(b.buffer,b.byteOffset,b.length),count=v.getBigUint64(24,true);
  if(v.getBigUint64(0,true)!==0x31544f4f524b5353n||v.getBigUint64(8,true)!==u64(binding))bad('Saved ground belongs to another immutable source or format.');
  if(count>BigInt(limits.entries)||b.length!==40+Number(count)*40||checksum(b.subarray(0,-8))!==v.getBigUint64(b.length-8,true)||(id!==undefined&&checksum(b)!==u64(id)))bad('Saved ground root has damaged bytes or an invalid directory.');
  let prior=-1n;const entries=[];
  for(let i=0;i<Number(count);i++){const p=32+i*40,key=v.getBigUint64(p,true),blob=v.getBigUint64(p+8,true),sum=v.getBigUint64(p+16,true),low=v.getFloat32(p+24,true),high=v.getFloat32(p+28,true),error=v.getFloat32(p+32,true);
    if(key<=prior||!blob||![low,high,error].every(Number.isFinite)||low>high||error<0||v.getUint32(p+36,true))bad('Saved ground root has an invalid page entry.');prior=key;entries.push({key,blob:blob.toString(),sum,low,high,error});}
  return{binding:u64(binding),through:v.getBigUint64(16,true),entries};
}
const reply=(token,root,body=new Uint8Array())=>{const w=new Writer();w.fixed(token);w.fixed(root);w.put(body);return w.done();};
export function storageMessage(error){
  if(error?.name==='QuotaExceededError')return 'Browser saved-ground quota is full. Free space or keep fewer old roots; accepted edits remain in memory. Flush to retry.';
  if(['SecurityError','NotAllowedError','InvalidStateError'].includes(error?.name))return 'Browser saved-ground storage is blocked or unavailable. Private windows or site settings may disable it; accepted edits remain in memory.';
  return error?.message||'Browser saved-ground storage failed; accepted edits remain in memory.';
}
const request=q=>new Promise((resolve,reject)=>{q.onsuccess=()=>resolve(q.result);q.onerror=()=>reject(q.error||Error('Browser saved-ground request failed.'));});

export class OverlayStore{
  constructor(path,name,{factory=globalThis.indexedDB,onStatus=()=>{},hooks={}}={}){this.name='bloodsack:ground:'+JSON.stringify([path,name]);this.factory=factory;this.onStatus=onStatus;this.hooks=hooks;this.work=Promise.resolve();}
  async open(){
    if(this.dead)bad(this.dead);if(this.db)return this.db;
    this.opening ||=new Promise((resolve,reject)=>{
      if(!this.factory){reject(Error('Browser saved-ground storage is unavailable; accepted edits remain in memory.'));return;}
      let q,refused=false;try{q=this.factory.open(this.name,1);}catch(e){reject(e);return;}
      q.onupgradeneeded=()=>q.result.createObjectStore('pages');q.onerror=()=>reject(q.error||Error('Browser saved-ground storage could not open.'));
      q.onblocked=()=>{refused=true;reject(Error('Another tab is changing this game’s saved-ground database. Close that tab before retrying.'));};
      q.onsuccess=()=>{if(refused){q.result.close();return;}this.db=q.result;this.db.onversionchange=()=>{this.dead='The saved-ground database was deleted or changed while playing. Accepted edits remain in memory; reload the game before using its store again.';this.db.close();this.db=null;this.onStatus(this.dead);};resolve(this.db);};
    }).catch(e=>{this.opening=null;throw e;});
    return this.opening;
  }
  dispatch(packet,maxReply=limits.packetBytes){
    const run=async()=>{
      if(!Number.isSafeInteger(maxReply)||maxReply<16||maxReply>limits.packetBytes)bad('Saved-ground reply exceeds its reservation.');
      const j=decodeJob(packet);if(j.op===2){readRoot(j.manifest,j.binding);for(const b of j.blobs)if(!b.bytes.length||checksum(b.bytes)!==b.id)bad('Saved-ground object has the wrong checksum.');}
      const db=await this.open();return this.transaction(db,j,maxReply);
    };
    const out=this.work.then(run,run);this.work=out.catch(()=>{});return out.catch(e=>{throw Error(storageMessage(e));});
  }
  transaction(db,j,maxReply){
    return new Promise((resolve,reject)=>{
      let tx,result,failure;
      try{tx=db.transaction('pages',j.op===0||j.op===1||j.op===6?'readonly':'readwrite',{durability:'strict'});}catch(e){reject(e);return;}
      const store=tx.objectStore('pages'),api={get:key=>request(store.get(key)),put:(key,value)=>request(store.put(value,key)),remove:key=>request(store.delete(key)),store};
      tx.oncomplete=()=>resolve(result);tx.onabort=()=>reject(failure||tx.error||Error('Browser saved-ground transaction was aborted; its previous head is unchanged.'));
      this.operate(api,j).then(bytes=>{if(bytes.length>maxReply)bad('Saved-ground reply exceeds its reservation.');result=bytes;}).catch(e=>{failure=e;try{tx.abort();}catch{};});
    });
  }
  async head(a,slot,binding){
    const h=await a.get(slot+'/head')||{version:1,binding:binding.toString(),token:'0',current:'0',previous:'0',held:'0',roots:[]};
    if(h.version!==1||h.binding!==binding.toString()||!Array.isArray(h.roots)||h.roots.length>64||new Set(h.roots).size!==h.roots.length||[h.current,h.previous,h.held].some(id=>id!=='0'&&!h.roots.includes(id)))bad('Saved-ground head is damaged or belongs to another source. Choose another slot.');
    u64(h.token);for(const id of h.roots)u64(id);return h;
  }
  async inventory(a,slot){
    const i=await a.get(slot+'/inventory')||[];if(!Array.isArray(i)||i.length>limits.owned)bad('Saved-ground inventory exceeds its bounded directory.');
    const out=new Map();for(const e of i){u64(e.id);if(out.has(e.id)||!Number.isSafeInteger(e.bytes)||e.bytes<=0||e.bytes>limits.objectBytes)bad('Saved-ground inventory is damaged.');out.set(e.id,e.bytes);}return out;
  }
  async root(a,slot,binding,id){
    if(id==='0')return rootBytes(binding);
    const b=await a.get(slot+'/r'+id);if(!b)bad('This saved-ground checkpoint has expired. Raise GroundSaveOptions.history_bytes before keeping older checkpoints.');readRoot(b,binding,id);return b;
  }
  async reachable(a,slot,binding,roots,inventory){
    const ids=new Set();let bytes=0;
    for(const id of roots){const b=await this.root(a,slot,binding,id);bytes+=b.length;for(const e of readRoot(b,binding,id).entries)ids.add(e.blob);}
    if(ids.size>limits.owned)bad('Retained ground roots exceed the bounded object directory.');
    for(const id of ids){const size=inventory.get(id);if(!size)bad('A saved-ground root names a missing owned object.');bytes+=size;}return{ids,bytes};
  }
  async collect(a,slot,binding,h,inventory,oldRoots){
    const keep=await this.reachable(a,slot,binding,h.roots,inventory);
    for(const id of oldRoots)if(!h.roots.includes(id))await a.remove(slot+'/r'+id);
    for(const id of inventory.keys())if(!keep.ids.has(id))await a.remove(slot+'/o'+id);
    await a.put(slot+'/inventory',[...keep.ids].map(id=>({id,bytes:inventory.get(id)})));return keep;
  }
  async publish(a,j,h,inventory,oldRoots){
    const limit=j.limit||limits.defaultHistory;if(limit<1048576||limit>16*1024**3)bad('GroundSaveOptions.history_bytes must be 1 MiB through 16 GiB.');
    while(true){const live=await this.reachable(a,j.slot,j.binding,h.roots,inventory);if(live.bytes+1048576+4096<=limit&&h.roots.length<=64)break;
      const n=h.roots.findIndex(id=>id!==h.current&&id!==h.previous&&id!==h.held);if(n<0)bad('Current, previous and held ground roots exceed GroundSaveOptions.history_bytes. Raise it; accepted edits remain in memory.');h.roots.splice(n,1);}
    h.token=(u64(h.token)+1n).toString();u64(h.token);
    if(this.hooks.beforeHead)await this.hooks.beforeHead(a,j);
    await a.put(j.slot+'/head',h);await this.collect(a,j.slot,j.binding,h,inventory,oldRoots);
    if(this.hooks.beforeComplete)await this.hooks.beforeComplete(a,j);
    return reply(h.token,h.current);
  }
  async operate(a,j){
    const h=await this.head(a,j.slot,j.binding),token=u64(h.token),root=j.root.toString();
    if(j.op===0||j.op===6){const id=j.op===0&&root==='0'?h.current:root;if(id!=='0'&&!h.roots.includes(id))bad('This saved-ground checkpoint has expired. Raise GroundSaveOptions.history_bytes.');return reply(token,id,await this.root(a,j.slot,j.binding,id));}
    if(j.op===1){if(!h.roots.includes(root))bad('This saved-ground root has expired. Raise GroundSaveOptions.history_bytes.');const known=new Set(readRoot(await this.root(a,j.slot,j.binding,root),j.binding,root).entries.map(e=>e.blob)),w=new Writer();w.count(j.blobs.length);
      for(const b of j.blobs){const id=b.id.toString();if(!known.has(id))bad('Requested ground object belongs to another root.');const bytes=await a.get(j.slot+'/o'+id);if(!(bytes instanceof Uint8Array)||bytes.length>limits.objectBytes||checksum(bytes)!==b.id)bad('A saved-ground object is missing or damaged.');w.fixed(b.id);w.body(bytes);}return w.done();}
    const inventory=await this.inventory(a,j.slot),oldRoots=h.roots.slice();
    if(j.op===2){const id=checksum(j.manifest).toString(),r=readRoot(j.manifest,j.binding),used=new Set(r.entries.map(e=>e.blob));
      if(h.current===id)return reply(token,id);if(token!==j.expected)bad('Saved ground changed in another tab, or this write is stale. Reopen the slot before writing.');
      for(const b of j.blobs){const name=b.id.toString();if(!used.has(name))bad('Ground transaction carries an object outside its root.');const previous=await a.get(j.slot+'/o'+name);if(previous&&!same(previous,b.bytes))bad('An immutable saved-ground object has different bytes.');if(!previous)await a.put(j.slot+'/o'+name,b.bytes);inventory.set(name,b.bytes.length);}
      if(inventory.size>limits.owned)bad('Saved ground exceeds its bounded object directory.');for(const id of used)if(!inventory.has(id))bad('Ground root names an object this slot does not own.');
      await a.put(j.slot+'/r'+id,j.manifest);h.previous=h.current;h.current=id;if(!h.roots.includes(id))h.roots.push(id);return this.publish(a,j,h,inventory,oldRoots);}
    if(token!==j.expected)bad('This saved-ground operation is stale. Reopen the slot before retrying.');
    if(j.op===3){h.current=h.previous=h.held='0';h.roots=[];h.token=(token+1n).toString();u64(h.token);await a.put(j.slot+'/head',h);await this.collect(a,j.slot,j.binding,h,inventory,oldRoots);return reply(h.token,0);}
    if(j.op===5){if(root!=='0'&&!h.roots.includes(root))bad('The kept run’s ground root expired. Raise GroundSaveOptions.history_bytes.');if(h.held!==root){h.held=root;h.token=(token+1n).toString();u64(h.token);await a.put(j.slot+'/head',h);}return reply(h.token,h.current);}
    if(j.op===4){if(j.target===j.slot)bad('Copy saved ground to a different empty slot.');if(root!=='0'&&!h.roots.includes(root))bad('The ground root to copy has expired.');const target=await this.head(a,j.target,j.binding);if(target.current===root&&root!=='0')return reply(token,root);if([target.current,target.previous,target.held].some(x=>x!=='0'))bad('The destination ground slot is not empty. Choose another slot or delete it explicitly.');
      const b=await this.root(a,j.slot,j.binding,root),r=readRoot(b,j.binding),copied=new Map();for(const e of r.entries)if(!copied.has(e.blob)){const body=await a.get(j.slot+'/o'+e.blob);if(!(body instanceof Uint8Array)||checksum(body)!==u64(e.blob))bad('A source ground object is damaged.');await a.put(j.target+'/o'+e.blob,body);copied.set(e.blob,body.length);}
      if(root!=='0')await a.put(j.target+'/r'+root,b);const head={...target,current:root,roots:root==='0'?[]:[root]};await this.publish(a,{...j,slot:j.target},head,copied,target.roots);return reply(token,root);}
    bad('Unsupported saved-ground operation.');
  }
  async close(){await this.work;this.db?.close();this.db=null;this.dead='The saved-ground store is closed.';}
}

// The UI owns only bounded requests. All checksums, IndexedDB and collection run in the worker.
export class OverlayClient{
  constructor(path,name,onStatus=()=>{}){
    this.pending=new Map();this.serial=0;this.worker=new Worker(new URL('./overlay_worker.mjs',import.meta.url),{type:'module'});
    this.worker.onmessage=({data})=>{if(data.status){onStatus(data.status);return;}const p=this.pending.get(data.id);if(!p)return;this.pending.delete(data.id);data.why?p.reject(Error(data.why)):p.resolve(data.bytes);};
    this.worker.onerror=()=>{this.dead='The saved-ground worker stopped. Accepted edits remain in memory; reload before saving again.';for(const p of this.pending.values())p.reject(Error(this.dead));this.pending.clear();this.worker.terminate();};
    this.worker.postMessage({open:true,path,name});
  }
  request(packet,maxReply){if(this.dead)return Promise.reject(Error(this.dead));return new Promise((resolve,reject)=>{const id=++this.serial;this.pending.set(id,{resolve,reject});this.worker.postMessage({id,packet,maxReply},[packet.buffer]);});}
  close(){this.dead='The saved-ground store is closed.';this.worker.postMessage({close:true});}
}
