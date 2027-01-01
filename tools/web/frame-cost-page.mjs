// Installed before the ordinary page. Timing is opt-in and never linked into a delivery.
export function installFrameCost() {
  const bench=window.frameCost={samples:[],gpu:[],pending:new Set(),ring:[],requests:[],running:false,gpuOn:false};
  const request=GPUAdapter.prototype.requestDevice;
  GPUAdapter.prototype.requestDevice=async function(options={}) {
    const features=[...(options.requiredFeatures||[])];
    if(this.features.has('timestamp-query')&&!features.includes('timestamp-query'))features.push('timestamp-query');
    bench.requests.push({authored:options,measured:{...options,requiredFeatures:features}});
    return Reflect.apply(request,this,[{...options,requiredFeatures:features}]);
  };
  bench.prepare=host=>{
    const d=host.renderer.device;
    bench.timestampAvailable=d.features.has('timestamp-query');
    if(bench.timestampAvailable)for(let i=0;i<8;i++)bench.ring.push({busy:false,queries:d.createQuerySet({type:'timestamp',count:2}),resolve:d.createBuffer({size:256,usage:GPUBufferUsage.QUERY_RESOLVE|GPUBufferUsage.COPY_SRC}),read:d.createBuffer({size:256,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ})});
    const submit=d.queue.submit.bind(d.queue);
    d.queue.submit=commands=>{
      const slot=bench.running&&bench.gpuOn&&bench.active&&bench.ring.find(x=>!x.busy);
      if(!slot){if(bench.running&&bench.gpuOn&&bench.active&&bench.timestampAvailable)bench.skipped++;return submit(commands);}
      const frame=bench.samples.length;
      slot.busy=true;
      const begin=d.createCommandEncoder(),end=d.createCommandEncoder();
      begin.beginComputePass({timestampWrites:{querySet:slot.queries,beginningOfPassWriteIndex:0}}).end();
      end.beginComputePass({timestampWrites:{querySet:slot.queries,beginningOfPassWriteIndex:1}}).end();
      end.resolveQuerySet(slot.queries,0,2,slot.resolve,0);end.copyBufferToBuffer(slot.resolve,0,slot.read,0,16);
      submit([begin.finish(),...commands,end.finish()]);
      const task=slot.read.mapAsync(GPUMapMode.READ).then(()=>{
        const ticks=new BigUint64Array(slot.read.getMappedRange(),0,2);
        bench.gpu.push({frame,ms:Number(ticks[1]-ticks[0])/1e6});slot.read.unmap();
      }).finally(()=>{slot.busy=false;bench.pending.delete(task);});
      bench.pending.add(task);
    };
    const step=host.step.bind(host);
    host.step=(...args)=>{
      bench.active=bench.running;
      const began=performance.now();
      let alive;
      try{alive=step(...args);}finally{bench.active=false;}
      if(bench.running){
        const f=host.renderer.lastSubmittedFrame;
        bench.samples.push({cpu:performance.now()-began,at:began,basic:!!f?.basic,guarded:!!f?.guarded});
        if(bench.samples.length===bench.count){
          bench.running=false;
          Promise.resolve(host.settled()).then(bench.done,bench.reject);
          return false;
        }
      }
      return alive;
    };
  };
  bench.run=(count,gpuOn=false)=>new Promise((resolve,reject)=>{
    const h=window.sack;
    if(h.stopped||h.failed)throw Error('the game stopped before measurement');
    bench.samples=[];bench.gpu=[];bench.skipped=0;bench.count=count;bench.gpuOn=gpuOn;bench.done=resolve;bench.reject=reject;bench.running=true;
    h.start();
  });
  bench.stop=async()=>{
    const h=window.sack;cancelAnimationFrame(h.animation);await h.settled();cancelAnimationFrame(h.animation);
  };
  bench.finish=async()=>{
    await Promise.all([...bench.pending]);
    const h=window.sack;
    const gpu=bench.gpuOn&&bench.timestampAvailable?Array(bench.samples.length).fill(0):[],submissions=Array(gpu.length).fill(0);
    for(const sample of bench.gpu){gpu[sample.frame]+=sample.ms;submissions[sample.frame]++;}
    return{samples:bench.samples,gpu,submissions,gpuSubmissions:bench.gpu,gpuSkipped:bench.skipped,errors:h.renderer.errors,problems:h.problems,failed:h.failed,stopped:h.stopped};
  };
  bench.close=()=>{for(const r of bench.ring){r.queries.destroy();r.resolve.destroy();r.read.destroy();}bench.ring=[];};
}
