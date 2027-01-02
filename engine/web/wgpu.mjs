// Browser implementation of engine/wgpu/ABI.md. All borrowed wasm ranges are consumed synchronously.
const formats = ['r8unorm','rg8unorm','rgba8unorm','rgba8unorm-srgb','bgra8unorm','bgra8unorm-srgb','rgb10a2unorm','r16float','rg16float','rgba16float','r32float','rg32float','rgba32float','rg11b10ufloat','r32uint','rg32uint','bc1-rgba-unorm-srgb','bc3-rgba-unorm-srgb','bc4-r-unorm','bc5-rg-unorm','bc6h-rgb-ufloat','bc7-rgba-unorm','bc7-rgba-unorm-srgb','depth16unorm','depth32float','depth24plus-stencil8','depth32float-stencil8'];
const texelBytes = [1,2,4,4,4,4,4,2,4,8,4,8,16,4,4,8,8,16,8,16,16,16,16,2,4,4,8];
const attrs = ['float32','float32x2','float32x3','float32x4','uint32','uint32x2','uint32x4','uint8x4','unorm8x4','snorm16x2','snorm16x4','float16x2','float16x4'];
const attrBytes = [4,8,12,16,4,8,16,4,4,4,8,4,8];
const compare = [undefined,'never','less','equal','less-equal','greater','not-equal','greater-equal','always'];
const decoder = new TextDecoder(), encoder = new TextEncoder();
const bits = new DataView(new ArrayBuffer(4));
const f32 = n => { bits.setUint32(0, n, true); return bits.getFloat32(0, true); };
const aligned = (n, to = 4) => Math.ceil(n / to) * to;
const block = format => format >= 16 && format <= 22 ? 4 : 1;
const sameBinding = (a,b) => a.binding === b.binding && (a.resource === b.resource || a.resource.buffer && a.resource.buffer === b.resource.buffer && a.resource.offset === b.resource.offset && a.resource.size === b.resource.size);
const KEPT_GROUPS = 32;
const KEPT_VIEWS = 64;
const FRAME_ARENA_LIMIT = 1024 * 1024;
// Matches gpu.PIPELINE_WAIT. This goes through the error return, never the developer problem list.
export const PIPELINE_WAIT = 'its pipeline is still being prepared';
class PipelinePending extends Error { constructor() { super(PIPELINE_WAIT); } }

export function shaderBindings(code) {
  const groups = new Map();
  for (const match of code.matchAll(/((?:@\w+\([^)]*\)\s*)+)var(?:<[^>]*>)?\s+\w+\s*:/g)) {
    const group = /@group\((\d+)\)/.exec(match[1]), binding = /@binding\((\d+)\)/.exec(match[1]);
    if (group && binding) { const g = Number(group[1]), list = groups.get(g) || []; list.push(Number(binding[1])); groups.set(g, list); }
  }
  return groups;
}

export class WebGPUHost {
  constructor() {
    this.pending=new Set();this.pendingSet=this.pending;this.errors=[];this.validationNeeded=true;this.validatedSize='';
    this.background=new Set();this.backgroundSet=this.background;this.closedSignal=new Promise(resolve=>{this.finishClosing=resolve;});
    this.forceValidation=false;this.steadyDirect=true;this.guardedFrames=0;this.ordinaryFrames=0;
  }
  static async open(canvas, memory, {baseline=false} = {}) {
    if (!navigator.gpu) throw Error('This game needs WebGPU');
    const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
    if (!adapter) throw Error('No WebGPU adapter is available');
    const optional = ['shader-f16','float32-filterable','texture-compression-bc','depth32float-stencil8','indirect-first-instance','rg11b10ufloat-renderable'];
    const request = baseline ? {requiredFeatures:[],requiredLimits:{}} : { requiredFeatures: optional.filter(f => adapter.features.has(f)), requiredLimits: { maxStorageTexturesPerShaderStage: Math.min(8, adapter.limits.maxStorageTexturesPerShaderStage), maxColorAttachmentBytesPerSample: Math.min(128, adapter.limits.maxColorAttachmentBytesPerSample) } };
    const device = await adapter.requestDevice(request);
    const host = new WebGPUHost();
    Object.assign(host, { canvas, adapter, device, memory, baseline, deviceRequest:request, objects: new Map(), next: 0, errors: [], lost: false, opened: false, closed: false, stretchPipelines: new Map() });
    host.deviceReport={splitSolid:device.limits.maxColorAttachmentBytesPerSample<36,filmTarget:device.features.has('rg11b10ufloat-renderable')?'rg11b10ufloat':'rgba16float'};
    host.context = canvas.getContext('webgpu'); const format = 'rgba8unorm'; host.format = `${format}-srgb`;
    host.context.configure({ device, format, viewFormats: [host.format], alphaMode: 'opaque', usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_SRC | GPUTextureUsage.COPY_DST });
    device.addEventListener('uncapturederror', e => host.fail(e.error.message));
    device.lost.then(info => { if (!host.closed) { host.lost = true; host.fail(`device lost: ${info.message}`); } });
    return host;
  }
  fail(message) {
    if(this.closed)return;
    const text=String(message);if(!this.errors.includes(text))this.errors.push(text);
    this.validationNeeded=true;this.onFailure?.(text);
  }
  track(promise,{background=false}={}) {
    const tasks=background?this.background:this.pending;
    const task=Promise.resolve(promise).catch(e=>{if(!background)this.fail(e.message);});
    tasks.add(task);void task.finally(()=>tasks.delete(task));return task;
  }
  checked(label,make) {
    if(!this.device.pushErrorScope)return make();
    this.device.pushErrorScope('validation');
    try{return make();}
    finally{this.track(this.device.popErrorScope().then(error=>{if(error)this.fail(`${label}: ${error.message}`);}));}
  }
  frameInfo(stream) {
    const pipelines=new Set();let newCopy=false;
    for(let at=0;at<stream.length;){
      if(at+2>stream.length)throw Error('truncated command header');
      const op=stream[at++],n=stream[at++];if(at+n>stream.length)throw Error('truncated command');
      if(op===7 || op===19)pipelines.add(this.object(stream[at],op===7?5:6));
      if(op===23 || op===24){const target=this.object(stream[at+(op===24?1:0)],2),exact=op===24&&this.copySize(this.object(stream[at],2),target,0,0);if(!exact&&!this.stretchPipelines?.has(formats[target.words[2]]))newCopy=true;}
      at+=n;
    }
    const size=`${this.canvas?.width||0}x${this.canvas?.height||0}`;
    const guarded=this.forceValidation || this.validationNeeded || this.pending.size>0 || newCopy || size!==this.validatedSize || [...pipelines].some(p=>!p.validated);
    return {pipelines,size,guarded,direct:!guarded && this.steadyDirect,surface:null};
  }
  resolveBorrowed(t,frame=this.activeFrame) {
    if(!t.borrowed || t.texture)return;
    if(frame?.direct)t.texture=this.context.getCurrentTexture();
    else {
      const surface=t.surface,[width,height]=t.words;
      if(!surface.texture || surface.width!==width || surface.height!==height){
        surface.texture?.destroy();
        surface.texture=this.checked('prepare the browser picture',()=>this.device.createTexture({size:[width,height],format:this.format,usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.COPY_SRC|GPUTextureUsage.TEXTURE_BINDING}));
        surface.width=width;surface.height=height;
      }
      t.texture=surface.texture;
    }
    t.view=this.view(t);
  }
  copyToCanvas(encoder,target) {
    encoder.copyTextureToTexture({texture:target.texture},{texture:this.context.getCurrentTexture()},[target.words[0],target.words[1],1]);
  }
  markGamePicture(drawn) {if(this.lastSubmittedFrame?.surface)this.lastSubmittedFrame.basic=drawn;}
  notePresentation(finished,frame) {
    this.presented=finished.then(()=>{
      if(this.closed || this.lost)return;
      const now=performance.now();if(!this.firstPictureMs)this.firstPictureMs=now;
      if(frame.basic && !this.firstGamePictureMs)this.firstGamePictureMs=now;
    });
    this.firstPicture ||= this.presented;
  }
  async waitValidation() {while(this.pending.size && !this.closed)await Promise.race([Promise.all([...this.pending]),this.closedSignal]);}
  settled() {return this.flush();}
  flush() {
    if(this.flushing)return this.flushing;
    this.flushing=(async()=>{
      await this.waitValidation();
      if(this.closed)return;
      if(this.lost || this.errors.length)throw Error(this.errors.at(-1)||'the graphics device was lost');
      const frame=this.toPresent;this.toPresent=null;
      if(!frame)return;
      this.checked('present the validated browser picture',()=>{
        const encoder=this.device.createCommandEncoder();this.copyToCanvas(encoder,frame.surface);
        this.device.queue.submit([encoder.finish()]);
      });
      await this.waitValidation();
      if(this.closed)return;
      if(this.lost || this.errors.length)throw Error(this.errors.at(-1)||'the graphics device was lost');
      for(const pipeline of frame.pipelines)pipeline.validated=true;
      this.validatedSize=frame.size;this.validationNeeded=false;
      this.notePresentation(this.device.queue.onSubmittedWorkDone().then(()=>{},e=>this.fail(e.message)),frame);
    })().finally(()=>{this.flushing=null;});
    return this.flushing;
  }
  bytes(p, n) { return new Uint8Array(this.memory().buffer, Number(p) >>> 0, n >>> 0); }
  words(p, n) { return new Uint32Array(this.memory().buffer, Number(p) >>> 0, n >>> 0); }
  keep(kind, value) { const id = ++this.next; this.objects.set(id, { kind, ...value }); return id; }
  // Requested retained resource bytes, including source arenas, excluding borrowed canvas images and driver overhead.
  memoryReport(){
    let buffers=0,textures=0;const largest=[];
    for(const [id,o] of this.objects){
      let bytes=0;
      if(o.kind===1){bytes=aligned(o.size);buffers+=bytes;}
      if(o.kind===2&&!o.borrowed){
        const w=o.words,b=block(w[2]);
        for(let mip=0;mip<w[5];mip++)bytes+=Math.ceil(Math.max(1,w[0]>>mip)/b)*Math.ceil(Math.max(1,w[1]>>mip)/b)*(w[3]===2?Math.max(1,w[4]>>mip):w[4])*texelBytes[w[2]]*w[6];
        textures+=bytes;
      }
      if(bytes)largest.push({id,kind:o.kind===1?'buffer':'texture',bytes,...(o.words?{size:o.words.slice(0,2),format:formats[o.words[2]],layers:o.words[4]}:{})});
    }
    const arenaBytes=[...(this.arenaBuffers||[])].reduce((n,b)=>n+b.size,0);buffers+=arenaBytes;
    largest.sort((a,b)=>b.bytes-a.bytes);return {buffers,textures,arenaBytes,total:buffers+textures,largest:largest.slice(0,6)};
  }
  object(id, kind) { const o = this.objects.get(id); if (!o || o.kind !== kind) throw Error(`invalid WebGPU object ${id}, kind ${kind}`); return o; }
  guard(fn, fallback = 0, deferFailure = false) {
    this.pipelineWaiting = false;
    this.returnError = undefined;
    try { return fn(); } catch (e) {
      this.returnError = e.message;
      this.pipelineWaiting = e instanceof PipelinePending;
      if (!this.pipelineWaiting && !deferFailure) this.fail(e.message);
      return fallback;
    }
  }
  imports() {
    return {
      sack_wgpu_open: () => { if (this.closed || this.opened) return 0; this.opened = true; return 1; },
      sack_wgpu_info: (_, p, n) => { const l = this.device.limits, f=this.device.features;const formats=(f.has('rg11b10ufloat-renderable')?1:0)|(f.has('texture-compression-bc')?2:0)|(f.has('depth32float-stencil8')?4:0); this.words(p, Math.min(n, 11)).set([0, this.lost ? 1 : 0, l.maxSamplersPerShaderStage, l.maxStorageTexturesPerShaderStage, l.maxStorageBuffersPerShaderStage, l.maxUniformBuffersPerShaderStage, l.maxColorAttachments, l.maxColorAttachmentBytesPerSample || 32, l.minUniformBufferOffsetAlignment, this.errors.length,formats].slice(0, n)); return this.closed || this.lost ? -1 : 1; },
      sack_wgpu_error: (_, p, n) => { const b = encoder.encode(this.returnError ?? this.errors.at(-1) ?? ''); this.bytes(p, Math.min(n, b.length)).set(b.subarray(0, n)); return BigInt(b.length); },
      sack_wgpu_create: (_, kind, p, n, data, count) => this.guard(() => this.create(kind, this.words(p, n), this.bytes(data, count)), 0, this.preparationSeen && kind >= 4 && kind <= 6),
      sack_wgpu_drop: (_, kind, id) => this.guard(() => this.drop(kind, id)),
      sack_wgpu_submit: (_, p, n, data, count) => this.guard(() => this.submit(this.words(p, n), this.bytes(data, count))),
      sack_wgpu_read: (_, kind, id, p, n) => this.guard(() => this.read(kind, id, this.words(p, n))),
      sack_wgpu_poll: (_, id) => this.guard(() => this.object(id, 8).state, -1),
      sack_wgpu_take: (_, id, p, n) => this.guard(() => this.take(id, this.bytes(p, n)), -1),
      sack_wgpu_acquire: (_, id, p, n) => this.guard(() => { const value = this.acquire(id); if (!value) return 0; this.words(p, Math.min(n, 4)).set(value.slice(0, n)); return 1; }),
      sack_wgpu_address: p => BigInt(p >>> 0),
      sack_wgpu_put: (at, p, n) => { this.bytes(at, n).set(this.bytes(p, n)); },
      sack_wgpu_now: () => BigInt(Math.floor(performance.now() * 1e6)),
      sack_wgpu_yield: () => { throw Error('WebGPU cannot wait in a browser frame'); },
    };
  }
  view(t, mip = 0, layer = 0, single = false) {
    this.resolveBorrowed(t);
    const views=t.views ||= new Map(),actualLayer=t.words[3]===2?0:layer,key=`${mip}:${actualLayer}:${single}`;
    if(!views.has(key)){
      const view=t.texture.createView({ format: formats[t.words[2]], dimension: t.words[3] === 2 ? '3d' : single || t.words[3] === 0 ? '2d' : t.words[3] === 3 ? 'cube' : '2d-array', baseMipLevel: mip, mipLevelCount: single ? 1 : t.words[5] - mip, ...(t.words[3] === 2 ? {} : { baseArrayLayer: layer, arrayLayerCount: single ? 1 : t.words[4] }) });
      (this.viewOwners ||= new WeakMap()).set(view,t.texture);
      if(views.size===KEPT_VIEWS)views.delete(views.keys().next().value);
      views.set(key,view);
    }
    return views.get(key);
  }
  create(kind, words, data) {
    const w = Array.from(words), d = this.device;
    if (this.closed || this.lost) throw Error('the WebGPU device was closed or lost');
    if (this.preparing && kind >= 4 && kind <= 6 && globalThis.document?.hidden) throw new PipelinePending();
    if (kind === 1) {
      this.validationNeeded=true;
      let usage = GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST;
      if (w[1] & 1) usage |= GPUBufferUsage.VERTEX; if (w[1] & 2) usage |= GPUBufferUsage.INDEX;
      if (w[1] & 4) usage |= GPUBufferUsage.INDIRECT; if (w[1] & 56) usage |= GPUBufferUsage.STORAGE;
      return this.keep(kind, { buffer: this.checked('make the browser buffer',()=>d.createBuffer({ size: aligned(w[0]), usage })), size: w[0] });
    }
    if (kind === 2) {
      this.validationNeeded=true;
      let usage = GPUTextureUsage.COPY_SRC | GPUTextureUsage.COPY_DST;
      if (w[7] & 1 || w[7] & 8) usage |= GPUTextureUsage.TEXTURE_BINDING;
      if (w[7] & 2) usage |= GPUTextureUsage.RENDER_ATTACHMENT;
      if (w[7] & 52) usage |= GPUTextureUsage.STORAGE_BINDING;
      if (w[6] > 1) usage = GPUTextureUsage.RENDER_ATTACHMENT;
      const texture = this.checked('make the browser texture',()=>d.createTexture({ size: [w[0], w[1], w[4]], format: formats[w[2]], dimension: w[3] === 2 ? '3d' : '2d', mipLevelCount: w[5], sampleCount: w[6], usage }));
      const t = { texture, words: w }; t.view = this.view(t); return this.keep(kind, t);
    }
    if (kind === 3) {this.validationNeeded=true;return this.keep(kind, { sampler: this.checked('make the browser sampler',()=>d.createSampler({ addressModeU: w[1] ? 'repeat' : 'clamp-to-edge', addressModeV: w[1] ? 'repeat' : 'clamp-to-edge', addressModeW: w[1] ? 'repeat' : 'clamp-to-edge', magFilter: w[0] ? 'linear' : 'nearest', minFilter: w[0] ? 'linear' : 'nearest', mipmapFilter: w[0] ? 'linear' : 'nearest', maxAnisotropy: w[2], ...(w[3] ? { compare: compare[w[3]] } : {}) })) });}
    if (kind === 4) {
      if (w.length !== 8 || w[7] >= data.length || data[w[7]] !== 0) throw Error('invalid shader descriptor');
      const entry = decoder.decode(data.subarray(0, w[7])), code = decoder.decode(data.subarray(w[7] + 1));
      this.moduleCache ||= new Map();
      let shared = this.moduleCache.get(code);
      if (!shared) {
        // Parsing itself can emit an error before createPipelineAsync rejects. Keep unused prepared variants quiet.
        const prepared = this.preparationSeen;
        if (prepared) d.pushErrorScope('validation');
        let module, validation;
        try { module = prepared ? d.createShaderModule({ code, label: entry }) : this.checked(entry, () => d.createShaderModule({ code, label: entry })); }
        finally { if (prepared) validation = d.popErrorScope(); }
        shared = { module, moduleKey: this.moduleCache.size + 1, bindings: shaderBindings(code) };
        // Keep the compiler's diagnostic with this exact module, including unused prepared choices.
        // It is returned only to a failed pipeline request; optional effects can then draw plainly.
        shared.compilation = module.getCompilationInfo ? module.getCompilationInfo().then(info => info.messages.filter(m => m.type === 'error').map(m => `${m.lineNum}:${m.linePos}: ${m.message}`).join('\n'), error => error.message) : Promise.resolve('');
        this.moduleCache.set(code, shared);
        if (validation) shared.validation = validation.then(error => { if (!this.closed && !this.lost && error) shared.error = `${entry}: ${error.message}`; }, error => { if (!this.closed && !this.lost) shared.error = `${entry}: ${error.message}`; });
        // Async pipeline creation returns validation failures to the exact request. Unused prepared choices stay quiet.
        if (!this.preparationSeen) {
          const checked = module.getCompilationInfo().then(info => { if (!this.closed && !this.lost) for (const m of info.messages) if (m.type === 'error') this.fail(`${entry}:${m.lineNum}: ${m.message}`); });
          if (this.track) this.track(checked); else void checked.catch(e => { if (!this.closed && !this.lost) this.fail(e.message); });
        }
      }
      return this.keep(kind, { ...shared, entry, words: w });
    }
    if (kind === 5) {
      const vs = this.object(w[0], 4), fs = this.object(w[1], 4), buffers = [], targets = []; let at = 14, location = 0;
      for (let i = 0; i < w[2]; i++) {
        const instance = w[at++], count = w[at++], attributes = []; let offset = 0;
        for (let j = 0; j < count; j++) { const type = w[at++]; if (!attrs[type]) throw Error('invalid vertex attribute'); attributes.push({ format: attrs[type], offset, shaderLocation: location++ }); offset += attrBytes[type]; }
        buffers.push({ arrayStride: offset, stepMode: instance ? 'instance' : 'vertex', attributes });
      }
      for (let i = 0; i < w[3]; i++) { const format = formats[w[at++]], blend = w[at++]; targets.push({ format, ...(blend ? { blend: this.blend(blend) } : {}) }); }
      if (w[11]) throw Error('WebGPU does not support wireframe');
      const descriptor = { layout: 'auto', vertex: { module: vs.module, entryPoint: vs.entry, buffers }, fragment: { module: fs.module, entryPoint: fs.entry, targets }, primitive: { topology: ['triangle-list','triangle-strip','line-list','line-strip','point-list'][w[7]], cullMode: ['none','front','back'][w[8]], frontFace: w[9] ? 'cw' : 'ccw' }, multisample: { count: w[10] }, ...(w[4] ? { depthStencil: { format: formats[w[4] - 1], depthCompare: compare[w[5]], depthWriteEnabled: !!w[6], depthBias: Math.trunc(f32(w[12])), depthBiasSlopeScale: f32(w[13]) } } : {}) };
      return this.preparedPipeline(kind, w.slice(2), [vs, fs], descriptor, w);
    }
    if (kind === 6) { const vs = this.object(w[0], 4); return this.preparedPipeline(kind, [], [vs], { layout: 'auto', compute: { module: vs.module, entryPoint: vs.entry } }, w); }
    if (kind === 7) return this.keep(kind, { current: 0 });
    throw Error(`unknown create kind ${kind}`);
  }
  setPreparation(on,exact=false) { this.preparing = on;this.exactPipelines=exact;if (on) this.preparationSeen = true; }
  preparedPipeline(kind, state, shaders, descriptor, words) {
    // The opening painter is needed before the wasm session exists. Its one pipeline keeps the opening path.
    if (!this.preparationSeen) {
      const pipeline = this.checked(shaders.map(s => s.entry).join('/'), () => kind === 5 ? this.device.createRenderPipeline(descriptor) : this.device.createComputePipeline(descriptor));
      return this.keep(kind, { pipeline, vs: shaders[0], ...(kind === 5 ? { fs: shaders[1] } : {}), words: words.slice(), validated: false });
    }
    this.pipelineCache ||= new Map();
    const key = JSON.stringify([kind, state, shaders.map(s => [s.moduleKey, s.entry, s.words.slice(0, 7)])]);
    let ticket = this.pipelineCache.get(key);
    if(this.exactPipelines&&!this.preparing){
      if(ticket?.state!=='ready'){
        const pipeline=this.checked(shaders.map(s=>s.entry).join('/'),()=>kind===5?this.device.createRenderPipeline(descriptor):this.device.createComputePipeline(descriptor));
        if(!ticket){ticket={demanded:true};this.pipelineCache.set(key,ticket);}
        Object.assign(ticket,{state:'ready',pipeline,synchronous:true,finished:Promise.resolve()});
      }
      return this.keep(kind,{pipeline:ticket.pipeline,vs:shaders[0],...(kind===5?{fs:shaders[1]}:{}),words:words.slice(),validated:false});
    }
    if (!ticket) {
      ticket = { state: 'pending', demanded: !this.preparing };
      this.pipelineCache.set(key, ticket);
      // Requests arrive in the shared inventory's order. Start them now, so the browser can compile in parallel.
      // An ordinary draw starts its exact missing request immediately, with no second catalogue or queue.
      let promise;
      try { promise = kind === 5 ? this.device.createRenderPipelineAsync(descriptor) : this.device.createComputePipelineAsync(descriptor); }
      catch (error) { promise = Promise.reject(error); }
      const finished = promise.then(pipeline => {
        if (!this.closed && !this.lost && !ticket.synchronous) { ticket.state = 'ready'; ticket.pipeline = pipeline; }
      }, async error => {
        if(ticket.synchronous)return;
        const diagnostics = await Promise.all(shaders.map(async shader => {
          const words = await shader.compilation;
          return words ? `${shader.entry}:${words}` : '';
        }));
        if (!this.closed && !this.lost) { ticket.error = diagnostics.filter(Boolean).join('\n') || `${shaders.at(-1).entry}: ${error.message}`; ticket.state = 'failed'; }
      });
      // These background tickets must not hold validation or presentation of an already-ready basic frame.
      ticket.finished = finished;
    }
    if (!this.preparing) ticket.demanded = true;
    if (ticket.state === 'failed') throw Error(ticket.error);
    if (ticket.state !== 'ready') throw new PipelinePending();
    return this.keep(kind, { pipeline: ticket.pipeline, vs: shaders[0], ...(kind === 5 ? { fs: shaders[1] } : {}), words: words.slice(), validated: false });
  }
  blend(mode) {
    const color = { operation: 'add', srcFactor: 'one', dstFactor: 'one-minus-src-alpha' };
    const alpha = { operation: 'add', srcFactor: 'one', dstFactor: 'one-minus-src-alpha' };
    if (mode === 1 || mode === 3) color.srcFactor = 'src-alpha';
    if (mode === 3) { color.dstFactor = 'one'; alpha.srcFactor = 'zero'; alpha.dstFactor = 'one'; }
    if (mode === 4) { color.srcFactor = 'zero'; color.dstFactor = 'src'; alpha.srcFactor = 'zero'; alpha.dstFactor = 'one'; }
    if (mode === 5) color.dstFactor = 'one-minus-src';
    return { color, alpha };
  }
  drop(kind, id) {
    if (!kind && !id) { this.close(); return; }
    const o = this.object(id, kind);
    if(kind===5 || kind===6)this.bindingCache?.delete(o.pipeline);
    if(!o.borrowed && (kind===1 || kind===2 || kind===3))this.forgetBindings(new Set([o.buffer,o.texture,o.sampler,o.view,...(o.views?.values()||[])].filter(Boolean)));
    if (!o.borrowed) { o.buffer?.destroy(); o.texture?.destroy(); } this.objects.delete(id);
  }
  acquire(id) {
    const surface = this.object(id, 7), { width, height } = this.canvas;
    if (!width || !height) return null;
    const format = formats.indexOf(this.format);
    // Choose the real target only when the complete list tells us whether a new pipeline is used.
    surface.current = this.keep(2, { surface, words: [width,height,format,0,1,1,1,2], borrowed: true });
    return [surface.current, width, height, format];
  }
  upload(bytes, usage) {
    const buffer = this.device.createBuffer({ size: Math.max(4, aligned(bytes.length)), usage, mappedAtCreation: true });
    new Uint8Array(buffer.getMappedRange()).set(bytes); buffer.unmap(); return buffer;
  }
  frameUpload(bytes) {
    const size=Math.max(4,aligned(bytes.length)),d=this.device;
    if(size>FRAME_ARENA_LIMIT)throw Error('upload exceeds the retained frame arena limit');
    const owned=this.arenaBuffers ||= new Set();
    if(!this.arena || this.arena.size<size){
      const old=this.arena;
      const capacity=Math.max(size,Math.min(2**Math.ceil(Math.log2(size)),d.limits?.maxBufferSize||size));
      const buffer=d.createBuffer({size:capacity,usage:GPUBufferUsage.COPY_SRC|GPUBufferUsage.COPY_DST|GPUBufferUsage.UNIFORM});
      this.arena={buffer,size:capacity};owned.add(buffer);
      if(old){
        const release=()=>{if(owned.delete(old.buffer)){this.forgetBindings(new Set([old.buffer]));old.buffer.destroy();}};
        void d.queue.onSubmittedWorkDone().then(release,release);
      }
    }
    if(bytes.length){
      const data=bytes.length%4?new Uint8Array(aligned(bytes.length)):bytes;
      if(data!==bytes)data.set(bytes);
      // Only this source arena is written here. Target uploads remain encoder copies at their recorded positions.
      // Queue writes snapshot the borrowed bytes now and follow earlier submissions before this arena is read again.
      d.queue.writeBuffer(this.arena.buffer,0,data);
    }
    return this.arena.buffer;
  }
  submit(words, bytes) {
    // Blood still returns its linear command list after a refused draw. Never present its partial work.
    if (this.discardNext) { this.discardNext = false; return this.keep(8, { state: 1, bytes: new Uint8Array() }); }
    // Encoding consumes both borrowed ranges now. Only GPU resources survive this synchronous call.
    const stream = Array.isArray(words)?Uint32Array.from(words):words, data = bytes, frame=this.frameInfo(stream);this.lastSubmittedFrame=frame;
    return frame.guarded?this.checked('draw the browser picture',()=>this.encode(stream,data,frame)):this.encode(stream,data,frame);
  }
  encode(stream,data,frame) {
    const resources=[];this.activeFrame=frame;
    try {
    const encoder = this.device.createCommandEncoder();
    // Loading spikes must not become the game's permanent source arena.
    const upload = data.length>FRAME_ARENA_LIMIT?this.upload(data,GPUBufferUsage.COPY_SRC|GPUBufferUsage.UNIFORM):this.frameUpload(data);
    if(data.length>FRAME_ARENA_LIMIT)resources.push(upload);
    const state = { encoder, upload, stages: Array.from({ length: 3 }, () => ({ uniforms: new Map(), sampled: [], textures: [], buffers: [] })), writes: [], writeBuffers: [], pass: null, compute: false, pipeline: null, width: 0, height: 0 };
    for (let offset = 0; offset < stream.length;) {
      if (offset + 2 > stream.length) throw Error('truncated command header');
      const op = stream[offset++], n = stream[offset++]; if (offset + n > stream.length) throw Error('truncated command');
      const w = stream.subarray(offset, offset + n); offset += n;
      if (op === 1) { if(w[2]+w[3]>data.length)throw Error('invalid buffer upload');const b = this.object(w[0], 1); encoder.copyBufferToBuffer(upload, w[2], b.buffer, w[1], w[3]); }
      else if (op === 2) {
        const t = this.object(w[0], 2), width = Math.max(1, t.words[0] >> w[1]), format = t.words[2], rows = Math.ceil(w[4] / block(format)), row = Math.ceil(width / block(format)) * texelBytes[format], pitch = aligned(row, 256);
        if (row * rows > w[6] || w[5] + w[6] > data.length) throw Error('invalid texture upload');
        const padded = new Uint8Array(pitch * rows); for (let i = 0; i < rows; i++) padded.set(data.subarray(w[5] + i * row, w[5] + (i + 1) * row), i * pitch);
        const buffer = this.upload(padded, GPUBufferUsage.COPY_SRC); resources.push(buffer);
        encoder.copyBufferToTexture({ buffer, bytesPerRow: pitch, rowsPerImage: rows }, { texture: t.texture, mipLevel: w[1], origin: [0,w[3],w[2]] }, [width,w[4],1]);
      } else if (op === 3) encoder.copyBufferToBuffer(this.object(w[0], 1).buffer, w[1], this.object(w[2], 1).buffer, w[3], w[4]);
      else if (op === 4) { if (w[0] > 2 || w[2] % 256 || w[2] + w[3] > data.length) throw Error('invalid uniform snapshot'); state.stages[w[0]].uniforms.set(w[1], { offset: w[2], size: w[3] }); }
      else if (op === 5) {
        if (state.pass) throw Error('nested pass'); const colors = [];
        for (let i = 0; i < w[0]; i++) { const a = w.subarray(6 + i * 9, 15 + i * 9), t = this.object(a[0], 2); if(t.borrowed)frame.surface=t; state.surface = state.surface || t.borrowed; state.width = Math.max(1, t.words[0] >> a[1]); state.height = Math.max(1, t.words[1] >> a[1]); colors.push({ view: this.view(t, a[1], a[2], true), loadOp: a[3] ? 'clear' : 'load', storeOp: 'store', clearValue: { r: f32(a[4]), g: f32(a[5]), b: f32(a[6]), a: f32(a[7]) }, ...(a[8] ? { resolveTarget: this.view(this.object(a[8], 2), 0, 0, true) } : {}) }); }
        const depth = w[1] ? this.object(w[1], 2) : null;
        state.pass = encoder.beginRenderPass({ colorAttachments: colors, ...(depth ? { depthStencilAttachment: { view: this.view(depth, 0, w[5], true), depthLoadOp: w[2] ? 'clear' : 'load', depthStoreOp: w[4] ? 'store' : 'discard', depthClearValue: f32(w[3]) } } : {}) }); state.compute = false; state.pipeline = null;
      } else if (op === 6 || op === 22) { if (!state.pass) throw Error('no open pass'); state.pass.end(); state.pass = null; }
      else if (op === 7 || op === 19) { state.pipeline = this.object(w[0], op === 7 ? 5 : 6); state.pass.setPipeline(state.pipeline.pipeline); }
      else if (op === 8) state.pass.setViewport(f32(w[0]), f32(w[1]), f32(w[2]), f32(w[3]), 0, 1);
      else if (op === 9) { const x = Math.max(0, Math.min(state.width, w[0] | 0)), y = Math.max(0, Math.min(state.height, w[1] | 0)), right = Math.min(state.width, (w[0] | 0) + (w[2] | 0)), bottom = Math.min(state.height, (w[1] | 0) + (w[3] | 0)); state.pass.setScissorRect(x, y, Math.max(0, right - x), Math.max(0, bottom - y)); }
      else if (op === 10) { for (let i = 0; i < w[0]; i++) state.pass.setVertexBuffer(i, this.object(w[1 + i], 1).buffer); }
      else if (op === 11) state.pass.setIndexBuffer(this.object(w[0], 1).buffer, w[1] ? 'uint32' : 'uint16');
      else if (op === 12) { const s = state.stages[w[0]]; s.sampled = []; for (let i = 0; i < w[1]; i++) s.sampled.push([w[2 + i * 2], w[3 + i * 2]]); }
      else if (op === 13 || op === 14) state.stages[w[0]][op === 13 ? 'textures' : 'buffers'] = Array.from(w.subarray(2, 2 + w[1]));
      else if (op === 15) { this.groups(state); state.pass.draw(...w); }
      else if (op === 16) { this.groups(state); state.pass.drawIndexed(w[0], w[1], w[2], w[3] | 0, w[4]); }
      else if (op === 17) { this.groups(state); const buffer = this.object(w[0], 1).buffer; for (let i = 0; i < w[2]; i++) w[1] ? state.pass.drawIndexedIndirect(buffer, w[3] + i * 20) : state.pass.drawIndirect(buffer, w[3] + i * 16); }
      else if (op === 18) { if (state.pass) throw Error('nested compute pass'); state.writes = []; for (let i = 0; i < w[0]; i++) state.writes.push(Array.from(w.subarray(2 + i * 3, 5 + i * 3))); state.writeBuffers = Array.from(w.subarray(2 + w[0] * 3)); state.pass = encoder.beginComputePass(); state.compute = true; state.pipeline = null; }
      else if (op === 20) { if (w[0] > 0 && w[1] > 0 && w[2] > 0) { this.groups(state); state.pass.dispatchWorkgroups(...w); } }
      else if (op === 21) { this.groups(state); state.pass.dispatchWorkgroupsIndirect(this.object(w[0], 1).buffer, w[1]); }
      else if (op === 23) { const t = this.object(w[0], 2); for (let mip = 1; mip < t.words[5]; mip++) this.stretch(encoder, t, t, mip - 1, mip); }
      else if (op === 24) this.stretch(encoder, this.object(w[0], 2), this.object(w[1], 2), 0, 0);
      else if (op !== 25 && op !== 26) throw Error(`unknown WebGPU command ${op}`);
    }
    if (state.pass) throw Error('pass was not ended');
    if(frame.surface && !frame.guarded && !frame.direct)this.copyToCanvas(encoder,frame.surface);
    this.device.queue.submit([encoder.finish()]);
    const ticket = this.keep(8, { state: 0, bytes: new Uint8Array() }), held = this.object(ticket, 8);
    const finished = this.device.queue.onSubmittedWorkDone().then(() => { held.state = 1; }, e => { held.state = -1; this.fail(e.message); }).finally(() => {if(resources.length)this.forgetBindings(new Set(resources));resources.forEach(b => b.destroy());});
    if(frame.surface){
      if(frame.guarded){this.guardedFrames++;this.toPresent=frame;}
      else {this.ordinaryFrames++;this.notePresentation(finished,frame);}
    }
    return ticket;
    } finally {this.activeFrame=null;}
  }
  groups(s) {
    const p = s.pipeline; if (!p) throw Error('draw has no pipeline');
    const groups = new Map();
    const stage = (shader, number, readGroup, uniformGroup) => {
      const state = s.stages[number], resources = new Map();
      for (let i = 0; i < shader.words[1]; i++) { const pair = state.sampled[i]; if (pair) { resources.set(i * 2, this.object(pair[0], 2).view); resources.set(i * 2 + 1, this.object(pair[1], 3).sampler); } }
      for (let i = 0; i < shader.words[2]; i++) if (state.textures[i]) resources.set((shader.words[1] + i) * 2, this.object(state.textures[i], 2).view);
      for (let i = 0; i < shader.words[3]; i++) if (state.buffers[i]) resources.set((shader.words[1] + shader.words[2] + i) * 2, { buffer: this.object(state.buffers[i], 1).buffer });
      for (const group of shader.bindings.keys()) if (group === readGroup || group === uniformGroup) {
        const entries = [];
        for (const binding of shader.bindings.get(group)) {
          let resource;
          if (group === uniformGroup) { const u = state.uniforms.get(binding); if (u) resource = { buffer: s.upload, offset: u.offset, size: u.size }; }
          else resource = resources.get(binding);
          if (!resource) throw Error(`missing WebGPU group ${group} binding ${binding}`);
          entries.push({ binding, resource });
        }
        groups.set(group, entries);
      }
    };
    if (s.compute) {
      stage(p.vs, 2, 0, 2);
      const resources = new Map(), shader = p.vs;
      for (let i = 0; i < shader.words[4]; i++) { const w = s.writes[i]; if (w) resources.set(i * 2, this.view(this.object(w[0], 2), w[1], w[2], true)); }
      for (let i = 0; i < shader.words[5]; i++) if (s.writeBuffers[i]) resources.set((shader.words[4] + i) * 2, { buffer: this.object(s.writeBuffers[i], 1).buffer });
      if (shader.bindings.has(1)) groups.set(1, shader.bindings.get(1).map(binding => { const resource = resources.get(binding); if (!resource) throw Error(`missing compute output ${binding}`); return { binding, resource }; }));
    } else { stage(p.vs, 0, 0, 1); stage(p.fs, 1, 2, 3); }
    const highest = Math.max(-1, ...p.vs.bindings.keys(), ...(s.compute ? [] : p.fs.bindings.keys()));
    for (let group = 0; group <= highest; group++) s.pass.setBindGroup(group,this.boundGroup(p.pipeline,group,groups.get(group)||[],`${p.vs.entry}${s.compute?'':' / '+p.fs.entry}, group ${group}`));
  }
  boundGroup(pipeline,number,entries,label) {
    const all=this.bindingCache ||= new Map();let cache=all.get(pipeline);
    if(!cache){cache={layouts:[],groups:new Map()};all.set(pipeline,cache);}
    const kept=cache.groups.get(number)||[];
    const found=kept.find(old=>old.entries.length===entries.length && old.entries.every((entry,i)=>sameBinding(entry,entries[i])));
    if(found)return found.group;
    const layout=cache.layouts[number] ||= pipeline.getBindGroupLayout(number);
    const group=this.device.createBindGroup({label,layout,entries});
    if(kept.length===KEPT_GROUPS)kept.shift();
    kept.push({entries,group});cache.groups.set(number,kept);return group;
  }
  forgetBindings(resources) {
    for(const cache of this.bindingCache?.values()||[])for(const [number,groups] of cache.groups){
      cache.groups.set(number,groups.filter(group=>!group.entries.some(entry=>resources.has(entry.resource)||resources.has(entry.resource.buffer)||resources.has(this.viewOwners?.get(entry.resource)))));
    }
  }
  cacheReport() {
    let groups=0,layouts=0,views=0;
    for(const cache of this.bindingCache?.values()||[]){layouts+=cache.layouts.filter(Boolean).length;for(const list of cache.groups.values())groups+=list.length;}
    for(const object of this.objects.values())views+=object.views?.size||0;
    return {pipelines:this.bindingCache?.size||0,groups,layouts,views,arenaBuffers:this.arenaBuffers?.size||0,arenaBytes:[...(this.arenaBuffers||[])].reduce((n,b)=>n+b.size,0),arenaLimit:FRAME_ARENA_LIMIT,groupsPerPipelineSlot:KEPT_GROUPS,viewsPerTexture:KEPT_VIEWS};
  }
  read(kind, id, w) {
    const encoder = this.device.createCommandEncoder(); let size, row = 0, pitch = 0, height = 0, source;
    if (kind === 1) { source = this.object(id, 1); size = w[1]; }
    else if (kind === 2) { source = this.object(id, 2); const width = Math.max(1, source.words[0] >> w[0]), b = block(source.words[2]); height = Math.ceil(Math.max(1, source.words[1] >> w[0]) / b); row = Math.ceil(width / b) * texelBytes[source.words[2]]; pitch = aligned(row, 256); size = pitch * height; }
    else throw Error('unknown readback kind');
    const buffer = this.device.createBuffer({ size: Math.max(4, aligned(size)), usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
    if (kind === 1) encoder.copyBufferToBuffer(source.buffer, w[0], buffer, 0, size);
    else encoder.copyTextureToBuffer({ texture: source.texture, mipLevel: w[0], origin: [0,0,w[1]] }, { buffer, bytesPerRow: pitch, rowsPerImage: height }, [Math.max(1, source.words[0] >> w[0]), Math.max(1, source.words[1] >> w[0]), 1]);
    this.device.queue.submit([encoder.finish()]); const idOut = this.keep(8, { state: 0, bytes: null }), ticket = this.object(idOut, 8);
    buffer.mapAsync(GPUMapMode.READ).then(() => { const mapped = new Uint8Array(buffer.getMappedRange()); if (!row) ticket.bytes = mapped.slice(0, size); else { ticket.bytes = new Uint8Array(row * height); for (let i = 0; i < height; i++) ticket.bytes.set(mapped.subarray(i * pitch, i * pitch + row), i * row); } buffer.unmap(); ticket.state = 1; }, e => { ticket.state = -1; this.fail(e.message); }).finally(() => buffer.destroy());
    return idOut;
  }
  take(id, out) { const t = this.object(id, 8); if (t.state !== 1) throw Error('readback is not ready'); if (out.length < t.bytes.length) throw Error('readback output is too small'); out.set(t.bytes); this.objects.delete(id); return t.bytes.length; }
  copySize(source,target,fromMip,toMip) {
    if(source.borrowed||target.borrowed)return;
    if(source.words[3]!==0||target.words[3]!==0||source.words[2]!==target.words[2])return;
    const width=Math.max(1,source.words[0]>>fromMip),height=Math.max(1,source.words[1]>>fromMip);
    if(width===Math.max(1,target.words[0]>>toMip)&&height===Math.max(1,target.words[1]>>toMip))return [width,height,1];
  }
  stretch(encoder, source, target, fromMip, toMip) {
    if(target.borrowed && this.activeFrame)this.activeFrame.surface=target;
    if (source.words[3] > 1 || target.words[3] > 1) throw Error('browser mipmaps and blit require 2D textures or 2D arrays');
    const layers = target.words[3] === 1 ? target.words[4] : 1;
    if ((source.words[3] === 1 ? source.words[4] : 1) !== layers) throw Error('browser blit needs matching array layers');
    const size=this.copySize(source,target,fromMip,toMip);
    if(size){if(source.texture!==target.texture||fromMip!==toMip)encoder.copyTextureToTexture({texture:source.texture,mipLevel:fromMip},{texture:target.texture,mipLevel:toMip},size);return;}
    const format = formats[target.words[2]]; let pipeline = this.stretchPipelines.get(format);
    if (!pipeline) {
      const code = `@group(0) @binding(0) var t:texture_2d<f32>; @group(0) @binding(1) var s:sampler; struct O{@builtin(position) p:vec4f,@location(0) uv:vec2f} @vertex fn v(@builtin(vertex_index) i:u32)->O{let p=array<vec2f,3>(vec2f(-1.,-1.),vec2f(3.,-1.),vec2f(-1.,3.));var o:O;o.p=vec4f(p[i],0.,1.);o.uv=vec2f((p[i].x+1.)*.5,(1.-p[i].y)*.5);return o;} @fragment fn f(i:O)->@location(0) vec4f{return textureSample(t,s,i.uv);}`;
      const module = this.checked('prepare the browser copy shader',()=>this.device.createShaderModule({ code })); pipeline = this.checked('prepare the browser copy pipeline',()=>this.device.createRenderPipeline({ layout: 'auto', vertex: { module, entryPoint: 'v' }, fragment: { module, entryPoint: 'f', targets: [{ format }] } })); this.stretchPipelines.set(format, pipeline);
    }
    // Array mips are prepared once per texture. Each slice has a separate 2D attachment and sampled view.
    for (let layer = 0; layer < layers; layer++) {
      const pass = encoder.beginRenderPass({ colorAttachments: [{ view: this.view(target, toMip, layer, true), loadOp: 'clear', storeOp: 'store' }] });
      const group = this.device.createBindGroup({ layout: pipeline.getBindGroupLayout(0), entries: [{ binding: 0, resource: this.view(source, fromMip, layer, true) }, { binding: 1, resource: this.device.createSampler({ minFilter: 'linear', magFilter: 'linear' }) }] });
      pass.setPipeline(pipeline); pass.setBindGroup(0, group); pass.draw(3); pass.end();
    }
  }
  close() { if (this.closed) return; this.closed = true; this.finishClosing();this.pending.clear();this.background.clear();this.moduleCache?.clear();this.pipelineCache?.clear();this.bindingCache?.clear();for(const buffer of this.arenaBuffers||[])buffer.destroy();this.arenaBuffers?.clear();for (const o of this.objects.values()) if (!o.borrowed) { o.buffer?.destroy(); o.texture?.destroy(); } this.objects.clear(); this.context.unconfigure(); this.device.destroy(); }
}
