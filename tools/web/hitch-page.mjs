export function installHitches() {
 const t=window.hitches={frames:[],events:[],active:null,ready:false};let host;
 function span(target,name,label,bytes){const original=target?.[name];if(typeof original!=='function')return;
  target[name]=function(...args){const row=t.active,at=performance.now();try{return Reflect.apply(original,this,args);}finally{const ms=performance.now()-at;if(row){const s=row.calls[label]||={count:0,ms:0,bytes:0};s.count++;s.ms+=ms;if(bytes)s.bytes+=bytes(args);}else if(ms>1)t.events.push({event:'outside-call',name:label,at,returned:at+ms});}};
 }
 function creation(target,name,label){const original=target?.[name];if(typeof original!=='function')return;
  target[name]=function(...args){const d=args[0],at=performance.now(),row={event:label,at,frame:t.frames.length,name:d?.fragment?.entryPoint||d?.compute?.entryPoint||d?.label||'',bytes:d?.size||0};
   const result=Reflect.apply(original,this,args);row.returned=performance.now();t.events.push(row);
   if(result?.then)result.then(()=>row.finished=performance.now(),e=>row.error=String(e));return result;
  };
 }
 for(const name of ['createShaderModule','createRenderPipeline','createRenderPipelineAsync','createComputePipeline','createComputePipelineAsync','createTexture','createBuffer'])creation(GPUDevice.prototype,name,name);
 for(const name of ['writeBuffer','writeTexture'])span(GPUQueue.prototype,name,'queue.'+name,a=>a[2]?.byteLength||a[1]?.byteLength||0);
 if(globalThis.AudioContext){span(AudioContext.prototype,'decodeAudioData','audio.decode',a=>a[0]?.byteLength||0);const original=globalThis.AudioContext;globalThis.AudioContext=new Proxy(original,{construct(target,args,newTarget){const at=performance.now(),value=Reflect.construct(target,args,newTarget);t.events.push({event:'audio-context',at,returned:performance.now(),state:value.state});return value;}});}
 addEventListener('keydown',e=>t.events.push({event:'dom-key',at:performance.now(),code:e.code}),{capture:true});
 Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const load=h.load;h.load=async function(...args){const result=await Reflect.apply(load,this,args);
   for(const name of ['samples','save','checkpoint','storeRun','withBytes','deliverFiles','deliverModelFiles'])span(h,name,'host.'+name);
   creation(h,'wake','audio-wake');
   for(const name of ['submit','encode','groups','upload','flush'])span(h.renderer,name,'renderer.'+name);
   const group=h.renderer.groups;h.renderer.groups=function(state,...args){if(t.active){const name=(state.pipeline?.fs?.entry||state.pipeline?.vs?.entry||'unknown');t.active.entries[name]=(t.active.entries[name]||0)+1;}return Reflect.apply(group,this,[state,...args]);};
   for(const name of Object.keys(h.gpuImports))span(h.gpuImports,name,'bridge.'+name);
   const exports=h.exports;h.exports={...exports};for(const name of ['sack_web_frame','sack_web_checkpoint'])span(h.exports,name,'wasm.'+name);
   const originalStep=h.step;let last,elapsed=0,index=0;
   h.step=function(ns){const at=performance.now(),wasPlaying=h.windowRequest?.playing===true;
    if(wasPlaying){t.playAt??=at;elapsed+=Number(ns)/1e6;}
    if(t.schedule&&t.playAt!==undefined)while(index<t.schedule.length&&t.schedule[index].ms<=elapsed){const e=t.schedule[index++];h.send(e.event);t.events.push({event:'input',at:performance.now(),playMs:elapsed,value:e.event});}
    const row={frame:t.frames.length,at,gapMs:last===undefined?0:at-last,playMs:elapsed,playing:wasPlaying,afterPlay:t.startedAt!==undefined&&at>=t.startedAt,calls:{},entries:{},memoryBefore:h.exports.memory.buffer.byteLength};last=at;t.active=row;
    let result;try{result=Reflect.apply(originalStep,this,[ns]);}finally{row.cpuMs=performance.now()-at;row.memoryAfter=h.exports.memory.buffer.byteLength;row.basic=!!h.renderer.lastSubmittedFrame?.basic;row.guarded=!!h.renderer.lastSubmittedFrame?.guarded;row.playingAfter=h.windowRequest?.playing===true;t.active=null;t.frames.push(row);}
    const presented=h.renderer.presented;if(presented?.then)presented.then(()=>row.presentedAt=performance.now());
    if(t.playAt!==undefined&&!row.playingAfter){t.endAt??=performance.now();if(t.endAt&&performance.now()-t.endAt>3000)t.done=true;}
    return result;
   };
   const settled=h.settled;h.settled=async function(...args){const row=t.frames.at(-1),at=performance.now();const result=await Reflect.apply(settled,this,args);if(row)row.settledMs=(row.settledMs||0)+performance.now()-at;return result;};
   t.ready=true;return result;
  };}});
 t.longTasks=[];try{new PerformanceObserver(list=>{for(const e of list.getEntries())t.longTasks.push({at:e.startTime,ms:e.duration});}).observe({type:'longtask',buffered:true});}catch{}
}
