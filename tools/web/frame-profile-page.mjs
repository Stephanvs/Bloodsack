// Optional attribution after the uninstrumented comparison. Inclusive times overlap by design.
export function profileFrameCost(host) {
  const bench=window.frameCost,stats={},restore=[],commands={};
  function wrap(target,name,label,bytes) {
    const original=target[name];if(typeof original!=='function')return;
    const wrapper=function(...args){
      if(!bench.running||!bench.active)return Reflect.apply(original,this,args);
      const start=performance.now();
      try{return Reflect.apply(original,this,args);}
      finally{const key=label==='device.createBindGroup'&&args[0].entries.length===0?label+'.empty':label;
        const row=stats[key]||={calls:0,ms:0,bytes:0};row.calls++;row.ms+=performance.now()-start;if(bytes)row.bytes+=bytes(args);
        if(label==='host.submit')for(let at=0;at<args[0].length;){const op=args[0][at++],n=args[0][at++];commands[op]=(commands[op]||0)+1;at+=n;}
      }
    };
    target[name]=wrapper;restore.push(()=>{if(target[name]===wrapper)target[name]=original;});
  }
  for(const name of ['submit','frameInfo','encode','groups','view','upload','stretch'])wrap(host.renderer,name,'host.'+name,name==='submit'?a=>a[0].byteLength+a[1].byteLength:name==='upload'?a=>a[0].byteLength:null);
  for(const name of ['createBindGroup','createBuffer','createSampler','createTexture','createCommandEncoder'])wrap(host.renderer.device,name,'device.'+name,name==='createBuffer'?a=>a[0].size:null);
  for(const name of ['submit','writeBuffer','onSubmittedWorkDone'])wrap(host.renderer.device.queue,name,'queue.'+name);
  for(const name of Object.keys(host.gpuImports))wrap(host.gpuImports,name,'bridge.'+name,name==='sack_wgpu_put'?a=>Number(a[2]):null);
  return{result:()=>stats,commands:()=>commands,close(){for(const undo of restore.reverse())undo();}};
}
