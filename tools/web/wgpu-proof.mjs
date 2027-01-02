// Executed inside the isolated test browser, against the same flat ABI used by Blood.
import { WebGPUHost } from '/wgpu.mjs';
const bits = new DataView(new ArrayBuffer(4));
const f = value => { bits.setFloat32(0, value, true); return bits.getUint32(0, true); };
const check = (condition, text) => { if (!condition) throw Error(text); };
export async function prove() {
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 4;
  const memory = new WebAssembly.Memory({ initial: 1 }), h = await WebGPUHost.open(canvas, () => memory,{baseline:true});
  try {
    const a = h.create(1, [4,0], []), b = h.create(1, [4,0], []), c = h.create(1, [4,0], []);
    const bytes = new Uint8Array([1,0,0,0,2,0,0,0]);
    h.submit([1,4,a,0,0,4,3,5,a,0,b,0,4,1,4,a,0,4,4,3,5,a,0,c,0,4], bytes);
    bytes.fill(99);
    async function read(kind, object, words, expected) {
      const id = h.read(kind, object, words); check(h.object(id,8).state === 0, 'readback must return pending');
      let refused = false; try { h.take(id, new Uint8Array(64)); } catch { refused = true; } check(refused, 'premature readback was accepted');
      const until = performance.now() + 5000;
      while (h.object(id,8).state === 0 && performance.now() < until) await new Promise(r=>setTimeout(r,5));
      check(h.object(id,8).state === 1, 'readback did not complete');
      const out = new Uint8Array(h.object(id,8).bytes.length); h.take(id,out);
      check(expected.every((n,i)=>out[i]===n), `readback differs: ${out.slice(0,16)}`); return out;
    }
    await read(1,b,[0,4],[1,0,0,0]); await read(1,c,[0,4],[2,0,0,0]);
    const shader = (stage, name, code, uniforms = 0) => { const n = new TextEncoder().encode(name), b = new TextEncoder().encode(`${name}\0${code}`); return h.create(4,[stage,0,0,0,0,0,uniforms,n.length],b); };
    const vs = shader(0,'v','@vertex fn v(@builtin(vertex_index) i:u32)->@builtin(position) vec4f{let p=array<vec2f,3>(vec2f(-1.,-1.),vec2f(3.,-1.),vec2f(-1.,3.));return vec4f(p[i],0.,1.);}');
    const fs = shader(1,'f','@group(3) @binding(0) var<uniform> color:vec4f; @fragment fn f()->@location(0) vec4f{return color;}',1);
    const pipe = h.create(5,[vs,fs,0,1,0,0,0,0,0,0,1,0,0,0,2,0],[]);
    const red = h.create(2,[4,4,2,0,1,1,1,3],[]), green = h.create(2,[4,4,2,0,1,1,1,3],[]);
    const commands = [];
    const pass = (target,uniform,out=commands) => { const push=(op,args=[])=>out.push(op,args.length,...args);push(4,[1,0,uniform,16]); push(5,[1,0,0,f(1),0,0,target,0,0,1,0,0,0,f(1),0]); push(7,[pipe]); push(15,[3,1,0,0]); push(6); };
    pass(red,0); pass(green,256);
    const data = new Uint8Array(272); new Float32Array(data.buffer,0,4).set([1,0,0,1]); new Float32Array(data.buffer,256,4).set([0,1,0,1]);
    h.submit(commands,data); data.fill(0);
    await read(2,red,[0,0],[255,0,0,255]); await read(2,green,[0,0],[0,255,0,255]);
    // Both lists are submitted before yielding; their source bytes and uniform offsets must stay independent.
    const first=[],second=[],redBytes=new Uint8Array(16),greenBytes=new Uint8Array(16);
    new Float32Array(redBytes.buffer).set([1,0,0,1]);new Float32Array(greenBytes.buffer).set([0,1,0,1]);
    pass(red,0,first);pass(green,0,second);
    h.submit(first,redBytes);first.fill(99);redBytes.fill(0);
    h.submit(second,greenBytes);second.fill(99);greenBytes.fill(0);
    await read(2,red,[0,0],[255,0,0,255]);await read(2,green,[0,0],[0,255,0,255]);
    const minimum={request:h.deviceRequest,features:[...h.device.features],buffers:h.device.limits.maxStorageBuffersPerShaderStage,textures:h.device.limits.maxStorageTexturesPerShaderStage};
    check(!minimum.request.requiredFeatures.length&&minimum.buffers===8&&minimum.textures===4,'not the minimum rendering device');
    const wide=1024,tall=512,pixels=new Uint8Array(wide*tall*4),expected=new Uint8Array(pixels.length);
    for(let i=0;i<pixels.length;i+=4)pixels.set([(i/4)%251,Math.floor(i/(wide*4))%253,85,255],i);
    expected.set(pixels);
    const texture=h.create(2,[wide,tall,2,0,1,1,1,3],[]),large=[],destroyed=new WeakSet(),create=h.device.createBuffer.bind(h.device),destroy=GPUBuffer.prototype.destroy;
    h.device.createBuffer=desc=>{const b=create(desc);if(desc.size>h.cacheReport().arenaLimit)large.push(b);return b;};
    GPUBuffer.prototype.destroy=function(){destroyed.add(this);return Reflect.apply(destroy,this,[]);};
    let largeUpload;
    try{
      h.submit([2,7,texture,0,0,0,tall,0,pixels.length],pixels);pixels.fill(99);
      check(large.length===2&&large.every(b=>!destroyed.has(b)),'loading buffers retired before submit completion');
      h.device.createBuffer=create;
      const ordinary=new Uint8Array(32768);new Float32Array(ordinary.buffer,0,4).set([0,0,1,1]);
      const draw=[];pass(red,0,draw);for(let i=0;i<100;i++)h.submit(draw,ordinary);
      await read(2,texture,[0,0],expected);await read(2,red,[0,0],[0,0,255,255]);
      await h.device.queue.onSubmittedWorkDone();await new Promise(r=>setTimeout(r,0));
      const cache=h.cacheReport(),memory=h.memoryReport();
      check(large.every(b=>destroyed.has(b)),'large loading buffers were retained');
      check(cache.arenaBytes===32768&&cache.arenaBytes<=cache.arenaLimit,'loading spike grew retained arena');
      check(memory.arenaBytes===cache.arenaBytes&&memory.buffers>=cache.arenaBytes,'retained arena missing from memory report');
      largeUpload={textureBytes:expected.length,ordinaryFrames:100,loadingBufferBytes:large.map(b=>b.size),destroyed:true,arenaBytes:cache.arenaBytes,arenaLimit:cache.arenaLimit,pictureMatches:true};
    }finally{h.device.createBuffer=create;GPUBuffer.prototype.destroy=destroy;}
    await h.device.queue.onSubmittedWorkDone(); await new Promise(r=>setTimeout(r,0));
    check(h.errors.length === 0, h.errors.join('\n'));
    return { orderedUploads:true, distinctUniformSnapshots:true, orderedSubmissions:true, asynchronousPackedReadback:true,minimum,largeUpload,errors:h.errors };
  } finally { h.close(); }
}
