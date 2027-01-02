// Check the timer brackets separately from game drawing, including a real canvas clear.
import {withEdge} from './edge.mjs';
import {createServer} from 'node:http';
import {writeFileSync} from 'node:fs';
const server=createServer((_,res)=>res.writeHead(200,{'Content-Type':'text/html'}).end('<canvas id="c" width="1920" height="1080"></canvas>'));
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{await withEdge(async c=>{
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/`});
  const result=await c.evaluate(`(async()=>{
    const adapter=await navigator.gpu.requestAdapter(),device=await adapter.requestDevice({requiredFeatures:['timestamp-query']});
    const context=document.querySelector('#c').getContext('webgpu');context.configure({device,format:'rgba8unorm',alphaMode:'opaque'});
    const query=device.createQuerySet({type:'timestamp',count:2}),resolve=device.createBuffer({size:256,usage:GPUBufferUsage.QUERY_RESOLVE|GPUBufferUsage.COPY_SRC}),read=device.createBuffer({size:256,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ});
    const rows=[];
    for(const clear of [false,true,false,true]){
      const times=[];
      for(let i=0;i<60;i++){
        await new Promise(requestAnimationFrame);
        const a=device.createCommandEncoder(),b=device.createCommandEncoder();
        a.beginComputePass({timestampWrites:{querySet:query,beginningOfPassWriteIndex:0}}).end();
        if(clear)a.beginRenderPass({colorAttachments:[{view:context.getCurrentTexture().createView(),loadOp:'clear',storeOp:'store',clearValue:{r:0.1,g:0.2,b:0.3,a:1}}]}).end();
        b.beginComputePass({timestampWrites:{querySet:query,beginningOfPassWriteIndex:1}}).end();b.resolveQuerySet(query,0,2,resolve,0);b.copyBufferToBuffer(resolve,0,read,0,16);
        device.queue.submit([a.finish(),b.finish()]);await read.mapAsync(GPUMapMode.READ);const v=new BigUint64Array(read.getMappedRange(),0,2);times.push(Number(v[1]-v[0])/1e6);read.unmap();
      }
      rows.push({clear,times});
    }
    query.destroy();resolve.destroy();read.destroy();context.unconfigure();device.destroy();return rows;
  })()`);
  writeFileSync(process.argv[2],JSON.stringify(result,null,2));
  console.log(JSON.stringify(result.map(r=>({clear:r.clear,min:Math.min(...r.times),median:r.times.toSorted((a,b)=>a-b)[30],max:Math.max(...r.times)}))));
});}finally{await new Promise(r=>server.close(r));}
