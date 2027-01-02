// Exact API counts, without timers around individual calls. Installed only by measurement tools.
export function installFrameCounts(){
  const views=new WeakMap(),passes=new WeakMap(),kernels=new WeakMap();let counts={},frames=[],pipelines=new Map();
  const perFrame=new Set(['bindGroups','emptyBindGroups','buffers','bufferBytes','writeBuffer','writeBytes','mappedRanges','unmaps','views','renderPasses','computePasses','draw','drawIndexed','drawVertices','drawIndexedVertices','drawIndirect','drawIndexedIndirect','dispatches','workgroups','submissions']);
  const active=()=>window.frameCost?.running&&window.frameCost.active;
  function count(key,n=1){counts[key]=(counts[key]||0)+n;if(perFrame.has(key)){const index=window.frameCost.samples.length,row=frames[index]||={};row[key]=(row[key]||0)+n;}}
  function wrap(prototype,name,key,observe){
    const original=prototype[name];if(!original)return;
    prototype[name]=function(...args){const result=Reflect.apply(original,this,args);if(observe)observe(this,args,result);if(active())count(key);return result;};
  }
  wrap(GPUDevice.prototype,'createBindGroup','bindGroups',(_,a)=>{if(active()&&!a[0].entries.length)count('emptyBindGroups');});
  wrap(GPUDevice.prototype,'createBuffer','buffers',(_,a)=>{if(active())count('bufferBytes',a[0].size);});
  wrap(GPUDevice.prototype,'createSampler','samplers');wrap(GPUDevice.prototype,'createTexture','textures');
  wrap(GPUDevice.prototype,'createCommandEncoder','encoders');
  wrap(GPUQueue.prototype,'writeBuffer','writeBuffer',(_,a)=>{if(active()){const unit=a[2].BYTES_PER_ELEMENT||1;count('writeBytes',a[4]===undefined?a[2].byteLength-(a[3]||0)*unit:a[4]*unit);}});
  wrap(GPUQueue.prototype,'submit','submissions');
  wrap(GPUBuffer.prototype,'getMappedRange','mappedRanges');wrap(GPUBuffer.prototype,'unmap','unmaps');
  wrap(GPUTexture.prototype,'createView','views',(texture,args,view)=>{const mip=args[0]?.baseMipLevel||0;views.set(view,[Math.max(1,texture.width>>mip),Math.max(1,texture.height>>mip)]);});
  wrap(GPUCommandEncoder.prototype,'beginRenderPass','renderPasses',(_,args,pass)=>passes.set(pass,views.get(args[0].colorAttachments?.find(a=>a)?.view)));
  wrap(GPUCommandEncoder.prototype,'beginComputePass','computePasses');
  wrap(GPURenderPassEncoder.prototype,'setPipeline','renderPipelines',(pass,args)=>{if(active()&&pipelines.get(args[0])?.fs?.startsWith('solid')){const size=passes.get(pass);if(size)count('solidPixels:'+size.join('x'));}});
  wrap(GPUComputePassEncoder.prototype,'setPipeline','computePipelines',(pass,args)=>kernels.set(pass,pipelines.get(args[0])?.cs||'unknown'));
  for(const name of ['draw','drawIndexed','drawIndirect','drawIndexedIndirect'])wrap(GPURenderPassEncoder.prototype,name,name,(_,a)=>{if(active()&&(name==='draw'||name==='drawIndexed'))count(name+'Vertices',a[0]*(a[1]??1));});
  wrap(GPUComputePassEncoder.prototype,'dispatchWorkgroups','dispatches',(pass,a)=>{if(active()){const groups=a[0]*(a[1]??1)*(a[2]??1);count('workgroups',groups);count('dispatch:'+kernels.get(pass));count('groups:'+kernels.get(pass),groups);}});
  wrap(GPUComputePassEncoder.prototype,'dispatchWorkgroupsIndirect','indirectDispatches');
  window.frameCounts={reset(host){counts={};frames=[];pipelines=new Map([...host.renderer.objects.values()].filter(o=>o.kind===5||o.kind===6).map(o=>[o.pipeline,{fs:o.fs?.entry,cs:o.vs?.entry}]));},result:()=>counts,frames:()=>frames};
}
