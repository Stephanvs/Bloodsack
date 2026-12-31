// Checks the WGSL-only workgroup gather against the mask's CPU definition.
export async function prove(device) {
  const {code}=await (await fetch('/__test/blocks.json')).json();
  const module=device.createShaderModule({code});
  const errors=(await module.getCompilationInfo()).messages.filter(m=>m.type==='error');
  if(errors.length)throw Error(errors.map(e=>e.message).join('\n'));
  const pipeline=device.createComputePipeline({layout:'auto',compute:{module,entryPoint:'blocks_cs'}});
  const width=128,height=64,mask=new Uint8Array(width*height);
  for(const [x,y] of [[0,0],[7,7],[8,8],[63,63],[64,0],[127,63],[30,28],[97,20]])mask[y*width+x]=255;
  const texture=device.createTexture({size:[width,height],format:'r8unorm',usage:GPUTextureUsage.COPY_DST|GPUTextureUsage.TEXTURE_BINDING});
  const output=device.createBuffer({size:16,usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_SRC});
  const uniform=device.createBuffer({size:16,usage:GPUBufferUsage.UNIFORM|GPUBufferUsage.COPY_DST});
  const read=device.createBuffer({size:16,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ});
  try {
    device.queue.writeTexture({texture},mask,{bytesPerRow:width},[width,height]);
    device.queue.writeBuffer(uniform,0,new Uint32Array([width,height,0,0]));
    const groups=[
      device.createBindGroup({layout:pipeline.getBindGroupLayout(0),entries:[{binding:0,resource:texture.createView()},{binding:1,resource:device.createSampler({minFilter:'linear',magFilter:'linear'})}]}),
      device.createBindGroup({layout:pipeline.getBindGroupLayout(1),entries:[{binding:0,resource:{buffer:output}}]}),
      device.createBindGroup({layout:pipeline.getBindGroupLayout(2),entries:[{binding:1,resource:{buffer:uniform}}]})
    ];
    const encoder=device.createCommandEncoder(),pass=encoder.beginComputePass();pass.setPipeline(pipeline);groups.forEach((g,i)=>pass.setBindGroup(i,g));pass.dispatchWorkgroups(2,1);pass.end();
    encoder.copyBufferToBuffer(output,0,read,0,16);device.queue.submit([encoder.finish()]);await read.mapAsync(GPUMapMode.READ);
    const got=[...new Uint32Array(read.getMappedRange())],want=new Uint32Array(4);read.unmap();
    for(let patch=0;patch<2;patch++)for(let lane=0;lane<64;lane++){
      const x=patch*64+(lane%8)*8,y=Math.floor(lane/8)*8;let covered=false;
      for(let iy=y-1;iy<=y+8;iy++)for(let ix=x-1;ix<=x+8;ix++)covered ||= mask[Math.max(0,Math.min(height-1,iy))*width+Math.max(0,Math.min(width-1,ix))]>0;
      if(covered)want[patch*2+(lane>=32?1:0)]|=(1<<(lane%32));
    }
    if(got.some((word,i)=>word!==want[i]))throw Error(`blocks gather differs: ${got} != ${[...want]}`);
    return {words:got,blocks:128,pixels:width*height};
  } finally {texture.destroy();output.destroy();uniform.destroy();read.destroy();}
}
