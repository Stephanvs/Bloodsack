// From Bones, Copyright (c) 2026 spacemandev, MIT
// Browser event, gamepad and gesture-started audio patterns adapted behind sack's frame seam.
import { WebGPUHost } from './wgpu.mjs';

const encoder = new TextEncoder(), decoder = new TextDecoder();
const mouse = ['MouseLeft', 'MouseMiddle', 'MouseRight'];
const padButtons = ['PadSouth', 'PadEast', 'PadWest', 'PadNorth', 'PadL1', 'PadR1', 'PadL2', 'PadR2', 'PadSelect', 'PadStart', 'PadL3', 'PadR3', 'PadUp', 'PadDown', 'PadLeft', 'PadRight'];

export function keyButton(code) {
  if(code==='NumpadEnter')return 'Enter';
  if (/^Key[A-Z]$/.test(code)) return code.slice(3);
  if (/^(Digit[0-9]|F([1-9]|1[0-2]))$/.test(code)) return code;
  if (/^(Shift|Control|Alt)(Left|Right)$/.test(code)) return code.replace(/Left|Right/, '');
  return /^(Space|Enter|Escape|Tab|Backspace|ArrowUp|ArrowDown|ArrowLeft|ArrowRight)$/.test(code) ? code : null;
}

export function assetURL(path, base) {
  if (!path || path.includes('\\') || path.startsWith('/') || path.includes(':') || path.includes('?') || path.includes('#')) throw Error('asset path must be relative to assets');
  const parts = decodeURIComponent(path).split('/');
  if (parts.some(x => !x || x === '.' || x === '..')) throw Error('asset path leaves assets');
  const root = new URL('assets/', base), url = new URL(path, root);
  if (!url.href.startsWith(root.href)) throw Error('asset path leaves assets');
  return url;
}

// Bounded loaders reserve the full backing array before a fetch. No complete oversized body is read first.
export async function fileResponseBytes(response, maximum = 0) {
  if (!maximum) return new Uint8Array(await response.arrayBuffer());
  if (!Number.isSafeInteger(maximum) || maximum < 1) throw Error('invalid reserved file size');
  const declared = response.headers?.get?.('content-length');
  if (declared && /^\d+$/.test(declared) && Number(declared) > maximum) {
    await response.body?.cancel?.();
    throw Error(`file exceeds the reserved ${maximum} bytes`);
  }
  if (!response.body?.getReader) throw Error('bounded file reads need a streaming response');
  const reader = response.body.getReader(), data = new Uint8Array(maximum);
  let used = 0;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) return data.subarray(0, used);
      if (value.byteLength > maximum - used) {
        await reader.cancel();
        throw Error(`file exceeds the reserved ${maximum} bytes`);
      }
      data.set(value, used); used += value.byteLength;
    }
  } finally { reader.releaseLock(); }
}

// Save files keep the game's existing key/value strings and a small format tag.
export function saveFile(game, entries) {
  const text=JSON.stringify({format:'Bloodsack saves',version:1,game,entries},null,2);
  readSaveFile(text,game);return text;
}
// Refuses a broken or unrelated file before any browser storage changes.
export function readSaveFile(text, game) {
  if(encoder.encode(text).length>2*1024*1024)throw Error('The save file is larger than 2 MiB.');
  let file;try{file=JSON.parse(text);}catch{throw Error('This is not a JSON save file.');}
  if(!file || file.format!=='Bloodsack saves' || file.version!==1)throw Error('This is not a supported Bloodsack save file.');
  if(file.game!==game)throw Error('This save file belongs to another game.');
  if(!Array.isArray(file.entries) || file.entries.length>4096)throw Error('The save file needs at most 4,096 entries.');
  const seen=new Set(),entries=[];
  for(const entry of file.entries){
    if(!entry || typeof entry.key!=='string' || typeof entry.text!=='string')throw Error('A save entry needs a text key and value.');
    if(seen.has(entry.key))throw Error('The save file repeats a key.');
    seen.add(entry.key);entries.push({key:entry.key,text:entry.text});
  }
  return entries;
}

// Scene pixels are independent of canvas/UI density. Ordinary desktop play keeps the game's choice.
export function phoneQuality(width,height,density,mobile,choice='auto') {
  if(choice==='native')return {level:1,hold:0};
  if(choice==='balanced')return {level:2,hold:0};
  if(choice==='fast')return {level:3,hold:0};
  if(!mobile)return {level:0,hold:0};
  return {level:width*height*density*density>2200000?3:2,hold:60};
}

// One finger owns each thumb stick until release. A second finger can never release its neighbour.
export class ThumbInput {
  constructor(host){this.host=host;this.owners=new Map();}
  begin(id,side,x,y,button=null){
    if([...this.owners.values()].some(t=>t.side===side))return false;
    this.owners.set(id,{side,x,y,button});
    if(button)this.host.send({kind:'down',button,...(button.startsWith('Pad')?{pad:8}:{})});
    return true;
  }
  move(id,x,y,reach){
    const t=this.owners.get(id);if(!t||t.button)return;
    const dx=(x-t.x)/reach,dy=(t.y-y)/reach,n=Math.max(1,Math.hypot(dx,dy));
    this.host.send({kind:t.side,x:dx/n,y:dy/n,pad:8});
  }
  end(id){
    const t=this.owners.get(id);if(!t)return;
    this.owners.delete(id);
    if(t.button)this.host.send({kind:'up',button:t.button,...(t.button.startsWith('Pad')?{pad:8}:{})});
    else this.host.send({kind:t.side,x:0,y:0,pad:8});
  }
  clear(){for(const id of this.owners.keys())this.end(id);}
}

// The same geometry draws and accepts controls, so invisible areas cannot steal fingers.
export function touchLayout(width,height,touch={}){
  const out=[];
  if(touch.left)out.push({side:'left',x:80,y:height-80,radius:60,label:'↔',button:null});
  if(touch.right)out.push({side:'right',x:width-80,y:height-80,radius:60,label:'◎',button:null});
  const positions=touch.right?[[width-54,height-210],[width-119,height-272],[width-54,height-334],[width-184,height-210]]:[[width-54,height-70],[width-119,height-132],[width-54,height-194],[width-184,height-70]];
  for(const [i,b] of (touch.buttons||[]).slice(0,4).entries()){
    const [x,y]=width>=640&&height<500?[width/2+(i-(Math.min(touch.buttons.length,4)-1)/2)*66,height-70]:positions[i];
    out.push({side:'button:'+b.button,x,y,radius:30,label:b.label,button:b.button});
  }
  return out;
}

function fitTouchLabel(node,label,diameter,measure){
  const room=Math.max(1,diameter-12),width=(text,size)=>{measure.font=`${size}px system-ui`;return measure.measureText(text).width;};
  let text=label.trim().normalize('NFC'),size=14;
  while(size>10&&width(text,size)>room)size--;
  if(width(text,size)>room){
    text=text.split(/[\s\p{Dash_Punctuation}]+/u).filter(Boolean).map(word=>Array.from(word)[0]).join('').toLocaleUpperCase();size=14;
    while(size>10&&width(text,size)>room)size--;
    let letters=Array.from(text);while(letters.length>1&&width(letters.join(''),size)>room)letters.pop();text=letters.join('');
  }
  node.textContent=text;node.style.fontSize=`${size}px`;node.title=label;
}

// Checkpoints are opaque engine snapshots, scoped to the exact delivered program.
export function runFile(build,bytes){
  if(bytes.length>2*1024*1024)throw Error('The current run exceeds the 2 MiB checkpoint limit.');
  let binary='';for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,i+32768));
  return JSON.stringify({version:1,build,bytes:btoa(binary)});
}
export function readRun(text,build){
  if(text.length>3*1024*1024)throw Error('The saved run is too large.');
  const file=JSON.parse(text);
  if(file?.version!==1||file.build!==build||typeof file.bytes!=='string')throw Error('This game was updated; its old run cannot continue. Saved scores are still kept.');
  const binary=atob(file.bytes);if(binary.length>2*1024*1024)throw Error('The saved run is too large.');
  return Uint8Array.from(binary,c=>c.charCodeAt(0));
}

// Each game has its own database and a four-MiB data allowance. Runs are raw bytes, never base64.
// IndexedDB uses the browser's larger origin pool rather than consuming another game's localStorage space.
export class GameStore {
  constructor(path,name,factory=globalThis.indexedDB){this.name='bloodsack:'+JSON.stringify([path,name]);this.factory=factory;}
  async open(){
    if(this.db)return this.db;
    this.opening ||= new Promise((resolve,reject)=>{
      if(!this.factory){reject(Error('Browser game storage is unavailable.'));return;}
      const request=this.factory.open(this.name,1);
      request.onupgradeneeded=()=>request.result.createObjectStore('game');
      request.onerror=()=>reject(request.error||Error('Browser game storage could not open.'));
      request.onblocked=()=>reject(Error('Another tab is upgrading this game’s storage. Close that tab and retry.'));
      request.onsuccess=()=>{this.db=request.result;this.db.onversionchange=()=>{this.db.close();this.db=null;};resolve(this.db);};
    });
    return this.opening;
  }
  async read(){
    const db=await this.open();
    return new Promise((resolve,reject)=>{
      const tx=db.transaction('game','readonly'),store=tx.objectStore('game'),saves=store.get('saves'),run=store.get('run');
      tx.oncomplete=()=>resolve({entries:saves.result,run:run.result});
      tx.onabort=()=>reject(tx.error||Error('Browser game storage could not be read.'));
    });
  }
  write(entries,run){
    // Validate before a transaction: a refusal leaves both prior records intact.
    if(entries!==undefined&&JSON.stringify(entries).length*2>2*1024*1024)throw Error('This game’s saved entries exceed its 2 MiB allowance.');
    if(run&&(!(run.bytes instanceof Uint8Array)||run.bytes.length>2*1024*1024))throw Error('The current run exceeds its 2 MiB allowance.');
    if(!this.db)throw Error('Browser game storage is unavailable.');
    return new Promise((resolve,reject)=>{
      const tx=this.db.transaction('game','readwrite'),store=tx.objectStore('game');
      if(entries!==undefined)store.put(entries,'saves');
      if(run!==undefined){if(run===null)store.delete('run');else store.put(run,'run');}
      tx.oncomplete=()=>resolve(true);tx.onabort=()=>reject(tx.error||Error('The browser refused this game’s save.'));
    });
  }
  close(){this.db?.close();}
}

export class Host {
  constructor(canvas, { name = 'game', renderer = null, muted = false, baseline = false, storage, onEnd, onError, onWindow, onStatus, onRead, onPause, onSave } = {}) {
    this.canvas = canvas; this.name = name; this.renderer = renderer; this.muted = muted; this.baseline = baseline; this.storage = storage;
    this.queue = []; this.files = []; this.pads = new Map(); this.keys = new Set(); this.touches = new Map();
    this.problems = []; this.frames = 0; this.inputCount = 0; this.stopped = false; this.failed = false;
    this.images = new Map();
    this.bakedFiles = new Set();
    this.modelFiles=[];this.modelFetches=new Set();this.modelReports=new Map();
    this.sounds = new Map();
    this.thumbs=new ThumbInput(this);this.lastInput='keys';this.quality='auto';
    this.keepAwake=!!globalThis.matchMedia?.('(pointer:coarse)').matches;this.audioSources=new Set();
    Object.assign(this,{onEnd,onError,onWindow,onStatus,onRead,onPause,onSave});
    this.generation=0;this.recoveries=[];this.losses=[];
    this.storageKey = `bloodsack:${location.pathname}:${name}`; this.saved = new Map(); this.abort = new AbortController();
    this.gameStore=new GameStore(location.pathname,name);
    try { this.storage = storage === undefined ? globalThis.localStorage : storage; for (const e of JSON.parse(this.storage?.getItem(this.storageKey) || '[]')) if (typeof e.key === 'string' && typeof e.text === 'string') this.saved.set(e.key, e.text); }
    catch (e) { this.problem(`could not read saves: ${e.message}`); }
    try {const choice=this.storage?.getItem(this.storageKey+':picture');if(['native','balanced','fast'].includes(choice))this.quality=choice;}catch{}
  }
  problem(text) { if (!this.problems.includes(text)) { this.problems.push(text); console.warn(text); } }
  checkPictureWait(now = performance.now()) {
    if (this.pictureWaitSince === undefined || this.stopped || this.pagePaused || this.recovery) return;
    // Let the next player turn consume completed preparation jobs before calling a long compilation an idle wait.
    if ([...(this.renderer.pipelineCache?.values() || [])].some(ticket => ticket.state === 'pending')) { this.pictureCompileAt=now;return; }
    if (now-Math.max(this.pictureWaitSince,this.pictureCompileAt ?? this.pictureWaitSince)<10000) return;
    const words = `The game picture is waiting for ${this.waitingFor || 'the next drawable game frame'}. No shader is still compiling. Check the developer console for the named problem.`;
    if(this.pictureWaitMessage===words)return;
    this.pictureWaitMessage=words;this.problem(words);this.onStatus?.(words);
  }
  bytes(p, n) { return new Uint8Array(this.exports.memory.buffer, p >>> 0, n >>> 0); }
  text(p, n) { return decoder.decode(this.bytes(p, n)); }
  imports() {
    this.gpuImports=this.renderer.imports();
    const gpu=Object.fromEntries(Object.keys(this.gpuImports).map(name=>[name,(...args)=>this.gpuImports[name](...args)]));
    return { env: {
      sack_web_message: (kind, p, n) => {
        const text = kind===18||kind===7||kind===21?'':this.text(p, n);
        if (kind === 1) this.frames++;
        else if (kind === 2) this.save(JSON.parse(text));
        else if (kind === 3) void this.fetchFile(JSON.parse(text));
        else if (kind === 4) this.problem(text);
        else if (kind === 5) void this.playFile(JSON.parse(text));
        else if (kind === 6) {this.snapshotText=text;this.snapshot = JSON.parse(text);}
        else if (kind === 7) {
          const drawn=!!this.bytes(p,n)[0];this.renderer.markGamePicture(drawn);
          if(drawn){this.pictureWaitSince=undefined;this.waitingFor='';if(this.pictureWaitMessage){this.pictureWaitMessage='';this.onStatus?.(null);}}
          else this.pictureWaitSince ??= performance.now();
        }
        else if (kind === 8) for (const path of JSON.parse(text)) void this.loadImage(path);
        else if (kind === 9) this.renderer.discardNext = true;
        else if (kind === 10) this.followWindow(JSON.parse(text));
        else if (kind === 11) {
          const bytes = this.bytes(p, n);
          if (bytes.length !== 1 || bytes[0] > 2) throw Error('invalid pipeline preparation mode');
          this.renderer.setPreparation(bytes[0] === 1, bytes[0] === 2);
        }
        else if (kind === 12) this.onRead?.(JSON.parse(text));
        else if (kind === 13) this.textInput?.place(JSON.parse(text));
        else if (kind === 14) this.rumble(JSON.parse(text));
        else if (kind === 15) this.waitingFor=text;
        else if (kind === 16) void this.fetchFile(JSON.parse(text),true);
        else if (kind === 17) {const report=JSON.parse(text);this.modelReports.set(report.path,report);}
        else if (kind === 18) this.storeRun(this.bytes(p,n));
        else if (kind === 19) this.saveStatus(`The current run could not be saved or continued: ${text}`);
        else if (kind === 20) this.widgets=JSON.parse(text);
        else if (kind === 21) void this.fetchOverlay(this.bytes(p,n));
      },
      sack_web_samples: (p, n, channels, volume, pan, pitch) => this.samples(new Float32Array(this.exports.memory.buffer, p >>> 0, n >>> 0), channels, volume, pan, pitch),
      sack_web_caption_bottom: () => this.captionBottom || 0,
      ...gpu,
    } };
  }
  withBytes(values, fn) {
    const allocated = [];
    try {
      const ranges = values.map(value => {
        const bytes = typeof value === 'string' ? encoder.encode(value) : value;
        if (!bytes.length) return [0, 0];
        const p = this.exports.blood_alloc(bytes.length, 16) >>> 0;
        if (!p) throw Error('wasm allocation failed');
        allocated.push([p, bytes.length]); this.bytes(p, bytes.length).set(bytes);
        return [p, bytes.length];
      });
      return fn(...ranges.flat());
    } catch (e) { this.failed = true; throw e; }
    finally { if (!this.failed) for (const [p, n] of allocated) this.exports.blood_free(p, n); }
  }
  async load(url = './game.wasm', seed = 1n, {resume=true} = {}) {
    this.renderer ||= await WebGPUHost.open(this.canvas, () => this.exports.memory, {baseline:this.baseline});
    this.watchRenderer(this.renderer);
    const [response] = await Promise.all([fetch(url, { signal: this.abort.signal }), this.readBakedManifest()]);
    if (!response.ok) throw Error(`could not load ${url}: HTTP ${response.status}`);
    const bytes = await response.arrayBuffer(); this.wasmBytes = bytes.byteLength;
    this.build=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
    await this.readStorage();
    const { instance } = await WebAssembly.instantiate(bytes, this.imports());
    this.exports = instance.exports; this.exports.__wasm_call_ctors?.();
    this.id = this.withBytes([JSON.stringify([...this.saved].map(([key, text]) => ({ key, text })))], (p, n) => this.exports.sack_web_open(seed, p, n, this.renderer.format === 'bgra8unorm-srgb' ? 5 : 3));
    if (!this.id) throw Error('could not start the game');
    const list = await fetch('./images.json', { signal: this.abort.signal });
    if (list.ok) await Promise.all((await list.json()).map(path => this.loadImage(path)));
    this.work=this.renderer.flush().catch(e=>this.beginRecovery(e.message));
    const sound=this.prepareAudio();
    await this.settled();
    if(resume)this.restoreRun();
    await sound;
    this.listen(); this.ready = true; return this;
  }
  async readBakedManifest() {
    const response = await fetch('./baked.json', { signal: this.abort.signal });
    if (!response.ok) throw Error(`could not read the delivery's baked.json: HTTP ${response.status}. Rebuild and serve the whole web folder.`);
    const paths = await response.json();
    if (!Array.isArray(paths) || paths.some(path => typeof path !== 'string')) throw Error('the delivery has an invalid baked.json; rebuild the web folder');
    this.bakedFiles = new Set(paths);
  }
  watchRenderer(renderer) {
    this.gpuImports=renderer.imports();
    renderer.onFailure=reason=>{if(this.renderer===renderer)void this.beginRecovery(reason);};
  }
  beginRecovery(reason) {
    if(this.recovery)return this.recovery;
    if(this.stopped || this.failed || !this.id)return Promise.resolve(false);
    this.stopRumbles();
    const task=Promise.resolve().then(()=>this.recover(reason)).catch(error=>{
      if(!this.stopped){this.problem(error.message);this.close();this.onError?.(error);}return false;
    }).finally(()=>{if(this.recovery===task)this.recovery=null;});
    this.recovery=task;return task;
  }
  async recover(reason) {
    const now=performance.now();this.losses=this.losses.filter(t=>now-t<60000);this.losses.push(now);
    if(this.losses.length>5)throw Error(`the graphics device failed more than five times in a minute: ${reason}`);
    const paths=[...this.images.keys()];this.generation++;this.modelFiles=[];this.modelFetches.clear();this.modelReports.clear();
    this.onStatus?.('Reconnecting graphics…');
    const old=this.renderer;old.onFailure=null;
    if(!this.exports.sack_web_suspend?.(this.id))throw Error('the browser could not suspend its graphics');
    old.close();
    let last;
    for(let attempt=1;attempt<=3 && !this.stopped;attempt++){
      try{
        const next=await WebGPUHost.open(this.canvas,()=>this.exports.memory,{baseline:this.baseline});
        if(this.stopped){next.close();return false;}
        this.renderer=next;this.watchRenderer(next);
        if(!this.exports.sack_web_resume(this.id,3))throw Error(next.errors.at(-1)||'the browser could not rebuild its renderer');
        this.qualityKey=null;this.resize();
        this.images.clear();await Promise.all(paths.map(path=>this.loadImage(path)));
        let drawn=this.exports.sack_web_redraw(this.id);
        const until=performance.now()+15000;
        while((!drawn||!next.lastSubmittedFrame?.basic) && !next.errors.length && performance.now()<until){
          await Promise.all([...this.modelFetches]);this.deliverModelFiles();
          await next.waitValidation();drawn=this.exports.sack_web_redraw(this.id);await next.flush();
          // Resolved validation promises alone do not let browser fetch/compiler tasks run.
          await new Promise(resolve=>setTimeout(resolve,5));
        }
        if(!drawn||!next.lastSubmittedFrame?.basic)throw Error(next.errors.at(-1)||'the browser could not redraw its complete scene');
        await next.flush();
        this.recoveries.push({reason,attempts:attempt});this.view=undefined;this.resetTime=true;this.onStatus?.(null);
        return true;
      }catch(error){
        last=error;
        if(this.stopped)return false;
        this.renderer.onFailure=null;this.exports.sack_web_suspend(this.id);this.renderer.close();
        if(attempt<3)await new Promise(r=>setTimeout(r,250));
      }
    }
    throw Error(`the graphics could not reconnect after three attempts: ${last?.message||reason}`);
  }
  async settled() {await this.work;if(this.recovery)await this.recovery;}
  loadImage(path) {
    if (this.images.has(path)) return this.images.get(path);
    const generation=this.generation;
    const loading = (async () => {
      try {
        const response = await fetch(assetURL(path, location.href), { signal: this.abort.signal });
        if (!response.ok) throw Error(`HTTP ${response.status}`);
        if (path.toLowerCase().endsWith('.png') && this.exports.sack_web_picture) {
          const bytes = new Uint8Array(await response.arrayBuffer());
          if(this.stopped || generation!==this.generation)return;
          this.withBytes([path, bytes], (p, n, data, count) => { if (!this.exports.sack_web_picture(this.id, p, n, data, count)) throw Error(`could not decode ${path}`); });
          return;
        }
        const image = await createImageBitmap(await response.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
        if(this.stopped || generation!==this.generation){image.close();return;}
        const canvas = new OffscreenCanvas(image.width, image.height), context = canvas.getContext('2d', { willReadFrequently: true });
        context.drawImage(image, 0, 0); const rgba = context.getImageData(0, 0, image.width, image.height).data;
        this.withBytes([path, rgba], (p, n, bytes, count) => { if (!this.exports.sack_web_image(this.id, p, n, image.width, image.height, bytes, count)) throw Error(`could not upload ${path}`); });
        image.close();
      } catch (e) { if (!this.stopped && generation===this.generation) this.problem(`could not load image ${path}: ${e.message}`); }
    })();
    this.images.set(path, loading); return loading;
  }
  save(entries) {
    for (const { key, text } of entries) this.saved.set(key, text);
    try { this.persistence=this.gameStore.write([...this.saved].map(([key,text])=>({key,text}))).catch(e=>{this.saveStatus(`The game’s save could not be stored: ${e.message}`);return false;}); }
    catch(e){this.saveStatus(`The game’s save could not be stored: ${e.message}`);}
    this.checkpointWanted=true;
  }
  async readStorage(){
    try{
      const data=await this.gameStore.read();
      if(data.entries)this.saved=new Map(data.entries.map(({key,text})=>[key,text]));
      this.savedRun=data.run;
      // Import this game's former localStorage records once; never remove another game's records.
      const legacy=this.storage?.getItem(this.storageKey+':run');
      if(!data.run&&legacy){try{this.savedRun={version:1,build:this.build,bytes:readRun(legacy,this.build)};}catch(error){this.saveStatus(error.message);}}
      if(legacy||!data.entries&&this.saved.size){
        await this.gameStore.write([...this.saved].map(([key,text])=>({key,text})),this.savedRun);
        this.storage?.removeItem?.(this.storageKey);this.storage?.removeItem?.(this.storageKey+':run');
      }
    }catch(error){this.saveStatus(`Browser game storage could not be read: ${error.message}`);}
  }
  saveStatus(words){this.lastSaveStatus=words;this.onSave?.(words);}
  storeRun(bytes){
    try{
      this.runBytes=bytes.length;
      const run={version:1,build:this.build,bytes:bytes.slice()};
      this.persistence=this.gameStore.write(undefined,run).then(()=>{
        this.savedRun=run;this.runSaved=true;this.saveStatus('Run saved on this browser.');return true;
      }).catch(error=>{this.saveStatus(`The current run could not be saved: ${error.message}`);return false;});
    }catch(error){this.saveStatus(`The current run could not be saved: ${error.message}`);}
  }
  checkpoint(){
    this.checkpointWanted=false;
    this.checkpointDue=undefined;
    if(this.stopped||this.failed||!this.id||!this.exports.sack_web_checkpoint)return false;
    this.runSaved=false;this.persistence=null;this.exports.sack_web_checkpoint(this.id);this.lastCheckpoint=performance.now();return this.persistence||Promise.resolve(false);
  }
  queueCheckpoint(){
    if(this.checkpointQueued||this.stopped||this.failed)return;
    this.checkpointQueued=true;
    this.checkpointDue??=performance.now()+1000;
    const save=deadline=>{
      this.checkpointQueued=false;
      if(!this.checkpointWanted||this.stopped||this.failed)return;
      if(deadline&&!deadline.didTimeout&&performance.now()<this.checkpointDue&&deadline.timeRemaining()<12){this.queueCheckpoint();return;}
      this.checkpoint();
    };
    if(globalThis.requestIdleCallback)requestIdleCallback(save,{timeout:Math.max(1,this.checkpointDue-performance.now())});else setTimeout(save,0);
  }
  restoreRun(){
    if(!this.exports.sack_web_continue)return;
    try{
      const run=this.savedRun;if(!run)return;
      if(run.version!==1||run.build!==this.build)throw Error('This game was updated; its old run cannot continue. Saved scores are still kept.');
      const bytes=run.bytes;if(!(bytes instanceof Uint8Array)||bytes.length>2*1024*1024)throw Error('The saved run is damaged or too large.');
      if(this.withBytes([bytes],(p,n)=>this.exports.sack_web_continue(this.id,p,n))){
        this.restored=true;this.pagePaused=true;this.send({kind:'blur'});this.saveStatus('Your saved run is ready. Continue when you are ready.');
      }
    }catch(error){this.saveStatus(`The saved run could not continue: ${error.message}`);}
  }
  exportSaves() {return saveFile(this.name,[...this.saved].map(([key,text])=>({key,text})));}
  async importSaves(text) {
    const entries=readSaveFile(text,this.name);
    try{await this.gameStore.write(entries,null);}
    catch{throw Error('The browser could not store this save file. The current save is unchanged.');}
    this.saved=new Map(entries.map(({key,text})=>[key,text]));
    this.savedRun=null;
  }
  async fetchFile(want, model=false) {
    const generation=this.generation;
    let finish;
    const pending=model?new Promise(r=>{finish=r;}):null;
    if(pending)this.modelFetches.add(pending);
    let bytes = new Uint8Array(), why = '';
    try {
      let response;
      const read=async path=>{const url=assetURL(path,location.href),response=await fetch(url,{signal:this.abort.signal,...(model?{redirect:'error'}:{})});if(response.url&&new URL(response.url).origin!==url.origin)throw Error('asset redirect leaves this host');return response;};
      if (want.baked && this.bakedFiles?.has(want.baked)) response = await read(want.baked);
      if (!response?.ok) response = await read(want.path);
      if (!response.ok) throw Error(`HTTP ${response.status}`);
      bytes = await fileResponseBytes(response, want.max_bytes || 0);
    } catch (e) { why = `could not fetch ${want.path}: ${e.message}`; }
    if (!this.stopped && (!model||generation===this.generation)) (model?this.modelFiles:this.files).push({ ...want, bytes, why });
    if(pending){this.modelFetches.delete(pending);finish();}
  }
  async fetchOverlay(packet) {
    let path,accepted=false;
    try {
      if(packet.length<18||packet.length>12846448+8)throw Error('Saved-ground request exceeds its byte reservation.');
      const maxReply=Number(new DataView(packet.buffer,packet.byteOffset,8).getBigUint64(0,true));
      if(maxReply<16||maxReply>12846448)throw Error('Invalid saved-ground reply reservation.');
      let at=17,length=0,shift=0,b;
      do{if(at>=packet.length||shift>14)throw Error('Invalid saved-ground request name.');b=packet[at++];length+=(b&127)*2**shift;shift+=7;}while(b&128);
      if(length>384||at+length>packet.length)throw Error('Invalid saved-ground request name.');
      path=decoder.decode(packet.subarray(at,at+length));
      if(!path.startsWith('.ground-overlay/'))throw Error('Invalid saved-ground request name.');
      this.overlayJobs ||= new Map();const room=packet.length+maxReply;
      if(this.overlayJobs.has(path))return;
      if(this.overlayJobs.size>=8||[...this.overlayJobs.values()].reduce((a,b)=>a+b,0)+room>32*1024*1024){this.files.push({path,bytes:new Uint8Array(),why:'The bounded browser ground-store queue is full. Retry after its current requests finish.'});return;}
      this.overlayJobs.set(path,room);accepted=true;
      const job=packet.slice(8);
      if(!this.overlayClient){const {OverlayClient}=await import('./overlays.mjs');if(this.stopped){this.overlayJobs.delete(path);return;}this.overlayClient ||=new OverlayClient(location.pathname,this.name,words=>this.saveStatus(words));}
      const bytes=await this.overlayClient.request(job,maxReply);
      if(!this.stopped)this.files.push({path,bytes,why:'',overlay:true});else this.overlayJobs.delete(path);
    }catch(error){
      if(!this.stopped&&path)this.files.push({path,bytes:new Uint8Array(),why:error.message||'Browser saved-ground storage failed.',overlay:accepted});
      else {if(accepted)this.overlayJobs.delete(path);if(!this.stopped)this.problem(error.message);}
    }
  }
  deliverFiles() {
    for(const f of this.files.splice(0)){
      this.withBytes([f.path,f.baked||'',f.bytes,f.why],(...args)=>this.exports.sack_web_file(this.id,...args,f.look?1:0));
      if(f.overlay)this.overlayJobs?.delete(f.path);
    }
  }
  deliverModelFiles() {
    for(const f of this.modelFiles?.splice(0)||[])this.withBytes([f.path,f.bytes,f.why],(...args)=>this.exports.sack_web_model_file(this.id,...args));
  }
  send(event) {
    if (this.queue.length >= 4096) { this.queue = [{ kind: 'blur' }]; this.problem('too much input before a frame'); return; }
    this.queue.push(event); this.inputCount++;
  }
  resize() {
    const r=this.canvas.getBoundingClientRect(),scale=globalThis.devicePixelRatio || 1;
    if (!(r.width>0 && r.height>0)) return;
    const width=Math.max(1,Math.round(r.width*scale)),height=Math.max(1,Math.round(r.height*scale));
    if(this.canvas.width!==width)this.canvas.width=width;
    if(this.canvas.height!==height)this.canvas.height=height;
    if(this.view?.width!==r.width || this.view?.height!==r.height || this.view?.scale!==scale){
      this.view={width:r.width,height:r.height,scale};
      if(this.exports.sack_web_resize && !this.exports.sack_web_resize(this.id,r.width,r.height,scale))throw Error('game refused the window size');
    }
    this.applyQuality(r.width,r.height,scale);
    this.paintThumbs?.();
  }
  applyQuality(width,height,scale){
    if(!this.exports.sack_web_quality)return;
    const mobile=!!globalThis.matchMedia?.('(pointer:coarse)').matches&&Math.min(width,height)<=1000;
    const q=phoneQuality(width,height,scale,mobile,this.quality),key=JSON.stringify(q);
    if(this.qualityKey===key)return;
    this.exports.sack_web_quality(this.id,q.level,q.hold);this.qualityKey=key;this.sceneQuality=q;
  }
  setQuality(choice){
    if(!['auto','native','balanced','fast'].includes(choice))throw Error('unknown scene quality');
    this.quality=choice;this.qualityKey=null;this.resize();
    try{this.storage?.setItem(this.storageKey+':picture',choice);}catch{}
  }
  used(kind){
    if(this.lastInput===kind)return;
    this.lastInput=kind;if(kind!=='touch')this.thumbs?.clear();
    if(this.canvas.parentElement)this.canvas.parentElement.dataset.input=kind;
    this.paintThumbs?.();
  }
  paintThumbs(){
    const shown=this.lastInput==='touch'&&this.windowRequest?.playing===true&&!this.pagePaused&&!this.windowRequest?.typing;
    this.captionBottom=0;
    if(!shown)this.thumbs?.clear();
    if(!shown&&!this.thumbElements?.length)return;
    const r=this.canvas.getBoundingClientRect(),p=this.canvas.parentElement?.getBoundingClientRect()||r;
    const layout=touchLayout(r.width,r.height,this.windowRequest?.touch);
    if(shown)this.captionBottom=Math.max(0,...layout.map(t=>r.height-t.y+t.radius))*this.canvas.height/r.height;
    const key=JSON.stringify(layout);
    if(key!==this.thumbKey){
      this.thumbs.clear();for(const node of this.thumbElements||[])node.remove();
      this.thumbElements=layout.map(control=>{
        const node=document.createElement('div');node.className=control.button?'thumb touch-button':'thumb';node.textContent=control.label;node.setAttribute('aria-hidden','true');
        if(control.button){this.touchText ||= document.createElement('canvas').getContext('2d');fitTouchLabel(node,control.label,control.radius*2,this.touchText);}
        this.canvas.parentElement?.append(node);this.abort.signal.addEventListener('abort',()=>node.remove(),{once:true});return node;
      });this.thumbKey=key;
    }
    this.thumbElements.forEach((node,i)=>{const t=layout[i];node.hidden=!shown;node.style.width=node.style.height=`${t.radius*2}px`;node.style.left=`${r.left-p.left+t.x-t.radius}px`;node.style.top=`${r.top-p.top+t.y-t.radius}px`;});
  }
  followWindow(want) {
    if(this.windowRequest?.playing&&!want.playing)this.checkpointWanted=true;
    this.windowRequest=want;
    if(want.title)document.title=want.title;
    this.canvas.style.cursor=want.cursor==='shown'?'default':'none';
    this.textInput?.typing(want.typing);
    this.paintThumbs();
    void this.syncWakeLock();
    this.applyWindow();
  }
  applyWindow() {
    const want=this.windowRequest;if(!want || this.stopped)return;
    const stage=this.canvas.parentElement || this.canvas;
    if(!want.fullscreen && document.fullscreenElement===stage)void document.exitFullscreen().catch(e=>this.problem(e.message));
    if(want.cursor!=='captured' && document.pointerLockElement===this.canvas)document.exitPointerLock();
    const active=navigator.userActivation?.isActive;
    if(active && want.fullscreen && !document.fullscreenElement && !this.fullscreenWaiting){
      this.fullscreenWaiting=true;
      void Promise.resolve().then(()=>stage.requestFullscreen()).catch(e=>this.problem(`could not enter fullscreen: ${e.message}`)).finally(()=>{this.fullscreenWaiting=false;this.onWindow?.(this);});
    }
    if(active && want.cursor==='captured' && document.pointerLockElement!==this.canvas && !this.lockWaiting){
      this.lockWaiting=true;
      try {const pending=this.canvas.requestPointerLock();pending?.catch(e=>{this.lockWaiting=false;this.problem(`could not capture the cursor: ${e.message}`);this.onWindow?.(this);});}
      catch(e){this.lockWaiting=false;this.problem(`could not capture the cursor: ${e.message}`);}
    }
    this.onWindow?.(this);
  }
  pauseForPage() {
    if(!this.stopped&&this.overlayJobs&&this.id&&this.exports?.sack_web_flush_saved){try{this.deliverFiles();this.exports.sack_web_flush_saved(this.id);}catch(error){this.saveStatus(`Saved ground could not flush before hiding: ${error.message}`);}}
    this.checkpoint?.();
    this.stopRumbles();
    this.textInput?.cancel();
    this.keys.clear();this.touches.clear();this.send({kind:'blur'});this.pagePaused=true;
    this.thumbs?.clear();this.paintThumbs?.();
    this.silence?.();void this.syncWakeLock?.();
  }
  suspendPage(){
    if(this.stopped||this.suspended)return;
    this.suspended=true;
    this.pauseForPage();this.resetTime=true;
  }
  continuePage(){
    this.suspended=false;this.pagePaused=false;this.resetTime=true;this.send({kind:'focus'});this.paintThumbs();void this.wake();
  }
  silence(){
    for(const source of this.audioSources||[])try{source.stop();}catch{}
    this.nextAudio=0;void this.audio?.suspend?.().catch(()=>{});
  }
  async syncWakeLock(){
    const wanted=!!this.keepAwake&&!this.stopped&&!this.pagePaused&&!globalThis.document?.hidden&&this.windowRequest?.playing===true;
    this.wakeWanted=wanted;
    if(!wanted){const lock=this.wakeLock;this.wakeLock=null;if(lock){this.wakeLockState='released';await lock.release().catch(()=>{});}return;}
    if(this.wakeLock||this.wakePending||this.wakeRefused)return;
    if(!navigator.wakeLock?.request){this.wakeLockState='unavailable';return;}
    this.wakePending=true;
    try{
      const lock=await navigator.wakeLock.request('screen');
      if(!this.wakeWanted||this.stopped){await lock.release();return;}
      this.wakeLock=lock;this.wakeLockState='held';
      lock.addEventListener('release',()=>{if(this.wakeLock===lock){this.wakeLock=null;this.wakeLockState='released';}},{once:true});
    }catch{this.wakeRefused=true;this.wakeLockState='unavailable';}
    finally{this.wakePending=false;}
  }
  listen() {
    const options = { signal: this.abort.signal };
    const on = (target, name, fn, extra = {}) => target.addEventListener(name, fn, { ...options, ...extra });
    this.textInput=new TextInput(this,on);this.textInput.typing(!!this.windowRequest?.typing);
    const viewport=()=>{
      const v=globalThis.visualViewport,stage=this.canvas.parentElement;
      if(v&&stage&&!document.fullscreenElement){stage.style.height=`${v.height}px`;stage.style.top=`${v.offsetTop}px`;}
      this.thumbs.clear();this.resize();
    };
    if(globalThis.visualViewport){on(visualViewport,'resize',viewport);on(visualViewport,'scroll',viewport);viewport();}
    const point = e => { const r = this.canvas.getBoundingClientRect(); return { x: (e.clientX - r.left) * this.canvas.width / r.width, y: (e.clientY - r.top) * this.canvas.height / r.height }; };
    on(this.canvas, 'contextmenu', e => e.preventDefault());
    on(this.canvas,'gesturestart',e=>e.preventDefault(),{passive:false});
    on(window, 'keydown', e => {
      const editing=this.textInput.owns(e.target);
      if(e.target!==this.canvas && !editing)return;
      this.used('keys');
      if(e.key==='Escape' && e.shiftKey){e.preventDefault();this.pauseForPage();document.querySelector('#page-menu')?.focus();return;}
      const policy=editing?this.textInput.key(e):'engine';if(policy==='ignore')return;
      if(editing && policy==='engine')e.preventDefault();
      this.applyWindow();
      void this.wake(); const button = keyButton(e.code);
      if (button && !e.repeat && !this.keys.has(e.code)) { this.keys.add(e.code); this.send({ kind: 'down', button }); if(policy!=='browser')e.preventDefault(); }
      if (!editing && [...e.key].length === 1 && !e.ctrlKey && !e.metaKey) this.send({ kind: 'typed', number: e.key.codePointAt(0) });
    });
    on(window, 'keyup', e => {
      if(e.target!==this.canvas && !this.textInput.owns(e.target))return;
      const button = keyButton(e.code); this.keys.delete(e.code);
      if (button && ![...this.keys].some(code => keyButton(code) === button)) this.send({ kind: 'up', button });
    });
    on(window, 'blur', () => {this.suspendPage();this.onPause?.();});
    on(window, 'focus', () => this.send({ kind: 'focus' }));
    on(this.canvas,'focus',()=>{if(this.pagePaused)this.continuePage();if(this.windowRequest?.typing)queueMicrotask(()=>this.textInput.typing(true));});
    on(document, 'visibilitychange', () => {
      if(document.hidden)this.suspendPage();else {this.resetTime=true;this.onPause?.();}
    });
    on(document,'freeze',()=>this.suspendPage());
    on(document,'resume',()=>{this.resetTime=true;this.onPause?.();});
    on(window,'pagehide',()=>this.suspendPage());
    on(window,'pageshow',e=>{if(e.persisted){this.resetTime=true;this.onPause?.();}});
    on(this.canvas, 'pointerdown', e => {
      this.applyWindow();
      void this.wake(); if(this.windowRequest?.typing)this.textInput.typing(true);else this.canvas.focus(); this.canvas.setPointerCapture(e.pointerId);
      if (e.pointerType === 'touch') {
        this.used('touch');const p=point(e);let control=false;
        if(this.windowRequest?.playing!==false&&!this.windowRequest?.typing){
          const r=this.canvas.getBoundingClientRect();
          for(const t of touchLayout(r.width,r.height,this.windowRequest?.touch))if(Math.hypot(e.clientX-r.left-t.x,e.clientY-r.top-t.y)<=t.radius){control=true;this.thumbs.begin(e.pointerId,t.side,p.x,p.y,t.button);break;}
        }
        this.touches.set(e.pointerId,{...p,control});
        if(!control)this.send({kind:'touchstart',number:e.pointerId,...p});
      }
      else { this.used('keys');this.send({ kind: 'pointer', ...point(e) }); if (mouse[e.button]) this.send({ kind: 'down', button: mouse[e.button] }); }
    });
    on(this.canvas, 'pointermove', e => {
      if (e.pointerType === 'touch') { const p = point(e);if(!this.touches.get(e.pointerId)?.control)this.send({ kind: 'touchmove', number: e.pointerId, ...p });this.thumbs.move(e.pointerId,p.x,p.y,60*this.canvas.width/this.canvas.getBoundingClientRect().width); }
      else if(document.pointerLockElement!==this.canvas){this.used('keys');this.send({ kind: 'pointer', ...point(e) });}
    });
    // Pointer lock supplies relative MouseEvents; pointer events remain the free pointer and touch path.
    on(this.canvas,'mousemove',e=>{
      if(document.pointerLockElement===this.canvas){const r=this.canvas.getBoundingClientRect();this.send({kind:'travel',x:e.movementX*this.canvas.width/r.width,y:e.movementY*this.canvas.height/r.height});}
    });
    const up = e => {
      if (e.pointerType === 'touch' && this.touches.has(e.pointerId)) {
        const p=e.type==='pointercancel'||e.type==='lostpointercapture'?{x:-1000000,y:-1000000}:point(e);
        if(!this.touches.get(e.pointerId).control){
          if(e.type!=='pointerup')this.send({kind:'touchmove',number:e.pointerId,...p});
          this.send({kind:'touchend',number:e.pointerId,...p});
        }
        this.thumbs.end(e.pointerId);this.touches.delete(e.pointerId);
      }
      else if (mouse[e.button]) this.send({ kind: 'up', button: mouse[e.button] });
      if(this.windowRequest?.typing)this.textInput.typing(true);
    };
    on(this.canvas, 'pointerup', up); on(this.canvas, 'pointercancel', up);on(this.canvas,'lostpointercapture',up);
    on(this.canvas, 'wheel', e => { this.send({ kind: 'scroll', y: -e.deltaY / 100 }); e.preventDefault(); }, { passive: false });
    on(document,'fullscreenchange',()=>this.onWindow?.(this));
    on(document,'pointerlockchange',()=>{this.lockWaiting=false;this.onWindow?.(this);});
    on(document,'pointerlockerror',()=>{this.lockWaiting=false;this.onWindow?.(this);});
  }
  pollPads(pads = navigator.getGamepads?.() || []) {
    const now = new Set();
    for (const pad of pads) {
      if (!pad || pad.index >= 8) continue;
      const number = pad.index + 1; now.add(number);
      const old = this.pads.get(number);
      if(old&&(pad.buttons.some((b,i)=>b.pressed&&!old.buttons[i])||pad.axes.some((a,i)=>Math.abs(a)>.2&&a!==old.axes[i])))this.used?.('pad');
      if (!old) this.send({ kind: 'padadded', pad: number });
      const buttons = padButtons.map((_, i) => !!pad.buttons[i]?.pressed);
      buttons.forEach((value, i) => { if (value !== (old?.buttons[i] || false)) this.send({ kind: value ? 'down' : 'up', button: padButtons[i], pad: number }); });
      const axes = [0, 1, 2, 3].map(i => Math.abs(pad.axes[i] || 0) > .15 ? pad.axes[i] : 0);
      for (const [kind, offset] of [['left', 0], ['right', 2]]) if (!old || axes[offset] !== old.axes[offset] || axes[offset + 1] !== old.axes[offset + 1]) this.send({ kind, x: axes[offset], y: -axes[offset + 1], pad: number });
      this.pads.set(number, { buttons, axes });
    }
    for (const number of this.pads.keys()) if (!now.has(number)) { this.stopRumbles(number);this.send({ kind: 'padremoved', pad: number }); this.pads.delete(number); }
  }
  rumble(commands, pads = navigator.getGamepads?.() || []) {
    if(this.stopped || this.pagePaused || globalThis.document?.hidden)return;
    this.rumbling ||= new Map();
    const unit=value=>Number.isFinite(value)?Math.max(0,Math.min(1,value)):0;
    for(const command of commands){
      // Browser actuators accept at most five seconds for one request.
      const low=unit(command.low),high=unit(command.high),duration=Number.isFinite(command.seconds)?Math.max(0,Math.min(5000,Math.round(command.seconds*1000))):0;
      for(const pad of pads){
        if(!pad || pad.connected===false || pad.index<0 || pad.index>=8 || command.pad && pad.index+1!==command.pad)continue;
        const number=pad.index+1,actuator=pad.vibrationActuator || pad.hapticActuators?.find(x=>typeof x.pulse==='function');
        if(!actuator)continue;
        if(!duration || !low && !high){this.stopRumbles(number);continue;}
        const playing={actuator};
        try{
          let effect;
          if(typeof actuator.playEffect==='function' && (!actuator.effects || actuator.effects.includes('dual-rumble'))){
            effect=actuator.playEffect('dual-rumble',{startDelay:0,duration,strongMagnitude:low,weakMagnitude:high});
          }else if(typeof actuator.pulse==='function')effect=actuator.pulse(Math.max(low,high),duration);
          else continue;
          this.rumbling.set(number,playing);
          void Promise.resolve(effect).catch(()=>{}).finally(()=>{if(this.rumbling.get(number)===playing)this.rumbling.delete(number);});
        }catch{}
      }
    }
  }
  stopRumbles(number) {
    if(!this.rumbling)return;
    for(const [pad,playing] of this.rumbling){
      if(number && number!==pad)continue;
      this.rumbling.delete(pad);
      try{
        const a=playing.actuator;
        const stopped=typeof a.reset==='function'?a.reset():typeof a.playEffect==='function'?a.playEffect('dual-rumble',{startDelay:0,duration:0,strongMagnitude:0,weakMagnitude:0}):a.pulse?.(0,0);
        void Promise.resolve(stopped).catch(()=>{});
      }catch{}
    }
  }
  prepareAudio(suspended=true) {
    if(!globalThis.AudioContext||this.audio)return;
    try{
      this.audio=new AudioContext({sampleRate:48000});
      this.gain=this.audio.createGain();this.gain.gain.value=this.muted?0:1;this.gain.connect(this.audio.destination);
      // Opening the sound device can block. Do it behind loading, then keep it quiet until a gesture.
      if(suspended&&this.audio.state==='running')return this.audio.suspend().catch(()=>{});
    }catch{this.audioState='unavailable';}
  }
  async wake() {
    this.wakeRefused=false;void this.syncWakeLock();
    if (!globalThis.AudioContext) return;
    try{
      this.prepareAudio(false);
      if (this.audio.state === 'suspended') await this.audio.resume();
    }catch{this.audioState='unavailable';}
  }
  async playFile(cue) {
    if (this.audio?.state !== 'running') return;
    try {
      if (!this.sounds.has(cue.path)) this.sounds.set(cue.path, (async () => {
        const response = await fetch(assetURL(cue.path, location.href), { signal: this.abort.signal });
        if (!response.ok) throw Error(`HTTP ${response.status}`);
        return this.audio.decodeAudioData(await response.arrayBuffer());
      })());
      const buffer = await this.sounds.get(cue.path);
      if (!this.stopped && this.audio.state === 'running') this.playBuffer(buffer, cue.volume, cue.pan, cue.pitch);
    } catch (e) { if (!this.stopped) this.problem(`could not play ${cue.path}: ${e.message}`); }
  }
  samples(values, channels, volume, pan, pitch) {
    if (this.audio?.state !== 'running' || !values.length) return;
    if (this.nextAudio > this.audio.currentTime + .25) return;
    const frames = Math.floor(values.length / channels), buffer = this.audio.createBuffer(channels, frames, 48000);
    for (let c = 0; c < channels; c++) { const to = buffer.getChannelData(c); for (let i = 0; i < frames; i++) to[i] = values[i * channels + c]; }
    this.playBuffer(buffer, volume, pan, pitch, channels === 2);
  }
  playBuffer(buffer, volume, pan, pitch, stream = false) {
    const source = this.audio.createBufferSource(), gain = this.audio.createGain(), balance = this.audio.createStereoPanner();
    source.buffer = buffer; source.playbackRate.value = pitch; gain.gain.value = volume; balance.pan.value = pan;
    source.connect(gain); gain.connect(balance); balance.connect(this.gain);
    const when = stream ? Math.max(this.audio.currentTime, this.nextAudio || 0) : this.audio.currentTime;
    source.start(when); if (stream) this.nextAudio = when + buffer.duration / pitch;
    this.audioSources.add(source);
    source.onended = () => {this.audioSources.delete(source); source.disconnect(); gain.disconnect(); balance.disconnect(); };
  }
  step(ns = 16666667n) {
    if (this.stopped) return false;
    if(this.recovery)return true;
    if(this.pagePaused||globalThis.document?.hidden)return true;
    try {
      this.resize();
      this.pollPads();
      this.deliverModelFiles();
      this.deliverFiles();
      if (this.queue.length) this.withBytes([JSON.stringify(this.queue.splice(0))], (p, n) => { if (!this.exports.sack_web_events(this.id, p, n)) throw Error('game refused input'); });
      this.renderer.lastSubmittedFrame=null;
      const code = this.exports.sack_web_frame(this.id, ns, this.canvas.width, this.canvas.height);
      if (!code) throw Error('game handle is invalid');
      const renderer=this.renderer;this.work=renderer.flush().catch(e=>this.beginRecovery(e.message));
      if (code === 2) {this.inspect();this.close();this.onEnd?.();}
      else if(this.checkpointWanted)this.queueCheckpoint();
      return code === 1;
    } catch (e) { this.failed = true; this.close(); throw e; }
  }
  inspect() { if(!this.stopped)this.exports.sack_web_inspect(this.id); return this.snapshot; }
  start() {
    this.exports.sack_web_live_picture?.(this.id,1);
    let before;
    const frame = async now => {
      try {if(this.resetTime){before=undefined;this.resetTime=false;}const ns = before === undefined ? 16666667n : BigInt(Math.max(0, Math.round((now - before) * 1e6))); before = now;const alive=this.step(ns);await this.settled();this.checkPictureWait();if(alive && !this.stopped)this.animation=requestAnimationFrame(frame);}
      catch (e) { this.problem(e.message); this.onError?.(e); }
    };
    this.animation = requestAnimationFrame(frame);
  }
  close() {
    if (this.stopped) return;
    this.stopRumbles();
    this.stopped = true; cancelAnimationFrame(this.animation); this.abort.abort();
    this.silence?.();void this.syncWakeLock?.();
    this.gameStore?.close();
    this.overlayClient?.close();this.overlayJobs?.clear();
    if(document.pointerLockElement===this.canvas)document.exitPointerLock();
    if(document.fullscreenElement===(this.canvas.parentElement || this.canvas))void document.exitFullscreen().catch(()=>{});
    if (!this.failed && this.id) this.exports.sack_web_close(this.id);
    void this.audio?.close(); this.renderer?.close?.();
  }
}

// The browser owns composition and its keyboard. Only committed text enters the game's Typed stream.
export class TextInput {
  constructor(host,on) {this.host=host;this.on=on;this.active=false;this.composing=false;this.preview='';this.trailing=null;this.lastRange=null;}
  owns(target) {return !!this.element && target===this.element;}
  ensure() {
    if(this.element)return;
    const input=document.createElement('textarea');this.element=input;
    input.hidden=true;input.tabIndex=-1;input.rows=1;input.autocomplete='off';input.autocapitalize='off';input.spellcheck=false;
    input.setAttribute('autocorrect','off');input.setAttribute('aria-label','Game text input');input.inputMode='text';
    input.style.cssText='position:absolute;left:50%;top:50%;width:1px;height:1px;padding:0;border:0;opacity:0;resize:none;pointer-events:none;font:16px/1 system-ui;';
    (this.host.canvas.parentElement||document.body).append(input);this.reset();
    this.host.abort.signal.addEventListener('abort',()=>input.remove(),{once:true});
    this.on(input,'compositionstart',()=>{if(!this.active)return;this.cancelled=false;this.composing=true;this.preview='';this.lastRange=null;this.host.send({kind:'composition',text:''});});
    this.on(input,'compositionupdate',e=>{if(!this.active)return;this.preview=e.data||'';this.lastRange=null;this.host.send({kind:'composition',text:this.preview});});
    this.on(input,'compositionend',e=>this.end(e.data||''));
    this.on(input,'beforeinput',e=>this.before(e));
    this.on(input,'input',e=>this.input(e));
    this.on(input,'paste',e=>this.paste(e));
    // Selection belongs to the new DOM value after input, not to compositionupdate's old value.
    this.on(document,'selectionchange',()=>this.range());
    // The engine owns its field selection, so copying this empty browser buffer would copy the sentinel.
    this.on(input,'copy',e=>e.preventDefault());this.on(input,'cut',e=>e.preventDefault());
  }
  reset() {if(!this.element)return;this.element.value='\u200b';this.element.setSelectionRange(1,1);}
  typing(on) {
    if(!on){this.cancel();this.active=false;if(this.owns(document.activeElement)&&!this.host.pagePaused&&!this.host.stopped)this.host.canvas.focus();if(this.element){this.element.readOnly=true;this.element.hidden=true;}return;}
    this.ensure();this.active=true;this.element.hidden=false;this.element.readOnly=false;
    if(!this.host.pagePaused&&!this.host.stopped && (document.activeElement===this.host.canvas || this.owns(document.activeElement))){
      this.element.focus({preventScroll:true});try{navigator.virtualKeyboard?.show();}catch{}
    }
  }
  place(where) {
    this.ensure();this.element.setAttribute('aria-label',where.name||'Game text input');
    this.element.lang=where.language||'en';
    const r=this.host.canvas.getBoundingClientRect(),p=this.element.parentElement.getBoundingClientRect();
    this.element.style.left=`${r.left-p.left+where.x*r.width/this.host.canvas.width}px`;
    this.element.style.top=`${r.top-p.top+where.y*r.height/this.host.canvas.height}px`;
    const height=Math.max(1,(where.height||1)*r.height/this.host.canvas.height);
    this.element.style.width=`${Math.max(1,(where.width||1)*r.width/this.host.canvas.width)}px`;
    this.element.style.height=`${height}px`;this.element.style.fontSize=`${Math.max(16,height)}px`;this.element.style.lineHeight=`${Math.max(16,height)}px`;
  }
  range() {
    if(!this.active||!this.composing||!this.preview||!this.element||this.host.pagePaused)return;
    const value=this.element.value,at=value.lastIndexOf(this.preview);if(at<0)return;
    const boundary=(n,end)=>{n=Math.max(0,Math.min(this.preview.length,n));if(n>0&&n<this.preview.length&&/[\uDC00-\uDFFF]/.test(this.preview[n])&&/[\uD800-\uDBFF]/.test(this.preview[n-1]))n+=end?1:-1;return n;};
    const a=boundary(this.element.selectionStart-at,false),b=boundary(this.element.selectionEnd-at,this.element.selectionEnd!==this.element.selectionStart);
    const count=text=>[...text].filter(c=>c.codePointAt(0)>=32&&c.codePointAt(0)!==127).length;
    const start=count(this.preview.slice(0,a)),length=count(this.preview.slice(a,Math.max(a,b)));
    const key=`${start}:${length}`;if(key===this.lastRange)return;this.lastRange=key;
    this.host.send({kind:'compositionrange',start,length});
  }
  key(e) {
    if(this.composing||e.isComposing||e.keyCode===229)return 'ignore';
    this.trailing=null;
    if((e.ctrlKey||e.metaKey)&&e.code==='KeyV')return 'ignore';
    if(['Enter','NumpadEnter','Escape','Tab','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.code)||(e.ctrlKey||e.metaKey)&&['KeyA','KeyC','KeyX'].includes(e.code))return 'engine';
    return 'browser';
  }
  commit(text) {text=text.replace(/\r\n?/g,'\n').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g,'');if(this.active&&!this.host.pagePaused&&text)this.host.send({kind:'text',text});}
  end(text) {
    if(this.cancelled){this.cancelled=false;this.trailing=text;queueMicrotask(()=>{this.trailing=null;});this.reset();return;}
    if(!this.active||this.host.pagePaused){this.cancel();return;}
    this.composing=false;this.preview='';this.lastRange=null;this.host.send({kind:'composition',text:''});this.commit(text);
    this.trailing=text;queueMicrotask(()=>{this.trailing=null;});this.reset();
  }
  cancel() {if(this.composing||this.preview){this.cancelled=true;this.host.send({kind:'composition',text:''});}this.composing=false;this.preview='';this.lastRange=null;this.trailing=null;this.reset();}
  paste(e) {if(!this.active)return;e.preventDefault();this.cancel();this.commit(e.clipboardData?.getData('text/plain')||'');this.reset();}
  before(e) {
    if(!this.active||this.host.pagePaused)return;
    if(e.inputType==='deleteContentBackward'&&!this.composing&&e.cancelable){e.preventDefault();this.host.send({kind:'typed',number:8});this.reset();}
    if(['insertLineBreak','insertParagraph'].includes(e.inputType)&&!this.composing){e.preventDefault();this.host.send({kind:'down',button:'Enter'});this.host.send({kind:'up',button:'Enter'});this.reset();}
  }
  input(e) {
    if(!this.active||this.host.pagePaused)return;
    if(!this.composing&&this.trailing!==null&&e.data===this.trailing){this.trailing=null;this.reset();return;}
    if(this.composing||e.isComposing){if(typeof e.data==='string'&&e.data!==this.preview){this.preview=e.data;this.lastRange=null;this.host.send({kind:'composition',text:this.preview});}this.range();return;}
    if(e.inputType?.startsWith('delete'))this.host.send({kind:'typed',number:8});
    else this.commit(e.data??this.element.value.replace(/^\u200b/,''));
    this.reset();
  }
}
