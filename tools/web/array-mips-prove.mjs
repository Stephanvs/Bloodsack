// Real baseline Edge readback: every mip of differently coloured array slices, then an array blit.
// node tools/web/array-mips-prove.mjs REPORT.json
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {withEdge} from './edge.mjs';
const destination=process.argv[2];assert(destination,'need report path');
const server=createServer((req,res)=>{if(req.url==='/wgpu.mjs')res.writeHead(200,{'Content-Type':'text/javascript'}).end(readFileSync(resolve('engine/web/wgpu.mjs')));else res.writeHead(200,{'Content-Type':'text/html'}).end(`<!doctype html><canvas width="64" height="32"></canvas><script type="module">import {WebGPUHost} from '/wgpu.mjs';window.r=await WebGPUHost.open(document.querySelector('canvas'),()=>({buffer:new ArrayBuffer(4)}),{baseline:true});window.ready=true;</script>`);});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{await withEdge(async c=>{
 await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/`});
 await c.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+15000;const f=()=>window.ready?resolve(true):Date.now()>end?reject(Error('GPU open timeout')):setTimeout(f,20);f()})`);
 const result=await c.evaluate(`(async()=>{
  const colors=[[255,32,8,255],[8,220,48,255],[20,40,240,255]],source=r.create(2,[16,8,2,1,3,5,1,3],new Uint8Array()),target=r.create(2,[8,4,2,1,3,1,1,3],new Uint8Array());
  for(let layer=0;layer<3;layer++){const bytes=new Uint8Array(16*8*4);for(let i=0;i<bytes.length;i+=4)bytes.set(colors[layer],i);r.device.queue.writeTexture({texture:r.object(source,2).texture,origin:[0,0,layer]},bytes,{bytesPerRow:64,rowsPerImage:8},[16,8,1]);}
  r.submit(Uint32Array.from([23,1,source,24,2,source,target]),new Uint8Array());await r.flush();await r.device.queue.onSubmittedWorkDone();
  const rows=[];
  for(const [name,id,mips] of [['mips',source,5],['blit',target,1]])for(let layer=0;layer<3;layer++)for(let mip=0;mip<mips;mip++){
   const o=r.object(id,2),width=Math.max(1,o.words[0]>>mip),height=Math.max(1,o.words[1]>>mip),pitch=256,b=r.device.createBuffer({size:pitch*height,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ}),e=r.device.createCommandEncoder();e.copyTextureToBuffer({texture:o.texture,mipLevel:mip,origin:[0,0,layer]},{buffer:b,bytesPerRow:pitch,rowsPerImage:height},[width,height,1]);r.device.queue.submit([e.finish()]);await b.mapAsync(GPUMapMode.READ);const bytes=new Uint8Array(b.getMappedRange());let max=0;for(let y=0;y<height;y++)for(let x=0;x<width;x++)for(let k=0;k<4;k++)max=Math.max(max,Math.abs(bytes[y*pitch+x*4+k]-colors[layer][k]));rows.push({name,layer,mip,width,height,max});b.unmap();b.destroy();
  }
  const result={rows,errors:r.errors,limits:{buffers:r.device.limits.maxStorageBuffersPerShaderStage,textures:r.device.limits.maxStorageTexturesPerShaderStage}};r.close();return result;
 })()`);
 assert.deepEqual(result.errors,[]);assert.deepEqual(c.errors,[]);assert.equal(result.rows.length,18);assert(result.rows.every(row=>row.max<=1),JSON.stringify(result.rows));writeFileSync(destination,JSON.stringify({status:'PASS',method:'Three distinct slice colours read back from all five mips and a smaller array blit, on real baseline Edge WebGPU.',...result},null,2));console.log(JSON.stringify({status:'PASS',subresources:result.rows.length,max:Math.max(...result.rows.map(r=>r.max)),limits:result.limits}));
});}finally{await new Promise(r=>server.close(r));}
