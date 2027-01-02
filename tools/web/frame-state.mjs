// Test-only rollback of this fixture's CPU and GPU state between exact cached draws.
export async function snapshotFrameState(host){
  const r=host.renderer,d=r.device;await host.settled();await d.queue.onSubmittedWorkDone();await r.waitValidation();
  if(r.memoryReport().total>512*1024*1024)throw Error('fixture exceeds the GPU snapshot budget');
  const objects=[...r.objects].map(([id,o])=>[id,{...o,...(o.views?{views:new Map(o.views)}:{})}]);
  const buffers=[],textures=[];d.pushErrorScope('validation');
  for(const [,o]of objects){
    if(o.kind===1){const size=o.buffer.size,copy=d.createBuffer({size,usage:GPUBufferUsage.COPY_SRC|GPUBufferUsage.COPY_DST});buffers.push({source:o.buffer,copy,size});}
    if(o.kind===2&&!o.borrowed){
      const source=o.texture;if(source.sampleCount!==1||!(source.usage&GPUTextureUsage.COPY_DST))throw Error('fixture texture cannot be restored');
      const copy=d.createTexture({size:[source.width,source.height,source.depthOrArrayLayers],format:source.format,dimension:source.dimension,mipLevelCount:source.mipLevelCount,usage:GPUTextureUsage.COPY_SRC|GPUTextureUsage.COPY_DST});
      textures.push({source,copy});
    }
  }
  async function copyAll(restore=false){
    const encoder=d.createCommandEncoder();
    for(const b of buffers)if(b.size)encoder.copyBufferToBuffer(restore?b.copy:b.source,0,restore?b.source:b.copy,0,b.size);
    for(const t of textures)for(let mip=0;mip<t.source.mipLevelCount;mip++)encoder.copyTextureToTexture({texture:restore?t.copy:t.source,mipLevel:mip},{texture:restore?t.source:t.copy,mipLevel:mip},[Math.max(1,t.source.width>>mip),Math.max(1,t.source.height>>mip),t.source.dimension==='3d'?Math.max(1,t.source.depthOrArrayLayers>>mip):t.source.depthOrArrayLayers]);
    d.queue.submit([encoder.finish()]);await d.queue.onSubmittedWorkDone();
  }
  await copyAll();const error=await d.popErrorScope();if(error)throw Error('GPU snapshot: '+error.message);
  host.inspect();const world=host.snapshotText,memory=Uint8Array.from(new Uint8Array(host.exports.memory.buffer));
  const flags={validationNeeded:r.validationNeeded,validatedSize:r.validatedSize,forceValidation:r.forceValidation,steadyDirect:r.steadyDirect};
  const bufferDestroy=GPUBuffer.prototype.destroy,textureDestroy=GPUTexture.prototype.destroy,now=host.gpuImports.sack_wgpu_now;
  // Keep resources removed by one replay alive until both replays have finished.
  GPUBuffer.prototype.destroy=function(){};GPUTexture.prototype.destroy=function(){};
  host.gpuImports.sack_wgpu_now=()=>0n;
  return{
    meta:{buffers:buffers.length,textures:textures.length,wasmBytes:memory.length,gpuBytes:r.memoryReport().total},
    async restore(){
      await host.settled();await d.queue.onSubmittedWorkDone();
      if(host.exports.memory.buffer.byteLength!==memory.length)throw Error('fixture heap grew during a cached replay');
      new Uint8Array(host.exports.memory.buffer).set(memory);r.objects=new Map(objects.map(([id,o])=>[id,{...o,...(o.views?{views:new Map(o.views)}:{})}]));Object.assign(r,flags);
      r.toPresent=null;r.lastSubmittedFrame=null;await copyAll(true);
    },
    unchanged(){if(host.renderer!==r||r.closed||r.lost)return false;host.inspect();return host.snapshotText===world;},
    close(){
      host.close();GPUBuffer.prototype.destroy=bufferDestroy;GPUTexture.prototype.destroy=textureDestroy;host.gpuImports.sack_wgpu_now=now;
      for(const b of buffers)bufferDestroy.call(b.copy);for(const t of textures)textureDestroy.call(t.copy);
    }
  };
}
