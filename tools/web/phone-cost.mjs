// Repeated browser measurements. Run GPU timing under the workstation's shared-card coordinator.
// Usage: node tools/web/phone-cost.mjs CASES.json OUTPUT [--checkpoint-only]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync,readdirSync,statSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {gzipSync,brotliCompressSync} from 'node:zlib';
import {withEdge} from './edge.mjs';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';

const [caseFile,output]=process.argv.slice(2),checkpointOnly=process.argv.includes('--checkpoint-only');
assert(caseFile&&output);mkdirSync(output,{recursive:true});
const onlyAt=process.argv.indexOf('--only'),only=onlyAt<0?'':process.argv[onlyAt+1];
const cases=JSON.parse(readFileSync(caseFile,'utf8')).filter(c=>!only||c.name===only),results=[];
const sourceSHA=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
let root;
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.png':'image/png'};
const server=createServer((req,res)=>{
  try{
    const path=new URL(req.url,'http://localhost').pathname,file=resolve(root,path==='/'?'index.html':decodeURIComponent(path).slice(1));
    if(!file.startsWith(root+sep)){res.writeHead(403).end();return;}
    const bytes=readFileSync(file);
    res.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
  }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function downloads(folder){
  const files=[];
  function walk(at){for(const name of readdirSync(at)){const p=join(at,name);if(statSync(p).isDirectory())walk(p);else if(!name.endsWith('.txt')){const b=readFileSync(p);files.push({path:p.slice(folder.length+1),raw:b.length,gzip:gzipSync(b).length,brotli:brotliCompressSync(b).length});}}}
  walk(folder);return {raw:files.reduce((n,f)=>n+f.raw,0),gzip:files.reduce((n,f)=>n+f.gzip,0),brotli:files.reduce((n,f)=>n+f.brotli,0),files:files.sort((a,b)=>b.raw-a.raw)};
}
try{
  for(const entry of cases){
    root=resolve(entry.delivery);
    const hashes=Object.fromEntries(['game.wasm','host.mjs','wgpu.mjs'].map(name=>[name,createHash('sha256').update(readFileSync(join(root,name))).digest('hex')]));
    const row={name:entry.name,delivery:entry.delivery,sourceSHA,hashes,quality:entry.quality||'auto',downloads:checkpointOnly?undefined:downloads(root),runs:[]};
    for(const rate of [1,4])for(let repeat=0;repeat<3;repeat++){
      const run=await withEdge(async c=>{
        await c.call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:3,mobile:true});
        await c.call('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5});
        await c.call('Emulation.setCPUThrottlingRate',{rate});
        await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&test-device=baseline`});
        const first=await c.evaluate(`(async()=>{const end=performance.now()+60000;while(!window.sack?.ready){if(performance.now()>end)throw Error('load timed out');await new Promise(r=>setTimeout(r,10));}sack.setQuality(${JSON.stringify(entry.quality||'auto')});for(let i=0;i<180;i++){sack.step(0n);await sack.settled();await sack.renderer.device.queue.onSubmittedWorkDone();if(sack.renderer.lastSubmittedFrame?.basic){sack.inspect();return performance.now();}await new Promise(r=>setTimeout(r,10));}throw Error('no complete first picture');})()`);
        if(entry.play){
          const target=await c.evaluate(`(async()=>{for(let i=0;i<120;i++){sack.step(0n);await sack.settled();sack.inspect();const w=sack.widgets?.find(w=>w.label==='Play'&&w.enabled);if(w){const r=sack.canvas.getBoundingClientRect();return {x:r.x+w.x*r.width/sack.canvas.width,y:r.y+w.y*r.height/sack.canvas.height};}await new Promise(r=>setTimeout(r,10));}throw Error('no Play button');})()`);
          await c.call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{...target,id:1}]});await c.evaluate('sack.step();sack.settled()');
          await c.call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await c.evaluate('sack.step();sack.settled()');
        }
        const measured=await c.evaluate(`(async()=>{
          for(let i=0;i<20;i++){sack.step(0n);await sack.settled();await sack.renderer.device.queue.onSubmittedWorkDone();}
          const frames=[];
          if(!${checkpointOnly})for(let i=0;i<30;i++){
            const start=performance.now();sack.step();const cpu=performance.now()-start;
            await sack.settled();const flushed=performance.now();await sack.renderer.device.queue.onSubmittedWorkDone();
            frames.push({cpu,flush:flushed-start,queueWait:performance.now()-flushed,total:performance.now()-start});
          }
          const checkpoints=[];
          for(let i=0;i<9;i++){
            const start=performance.now(),saved=sack.checkpoint(),cpu=performance.now()-start;
            const ok=await saved;checkpoints.push({cpu,total:performance.now()-start,ok});
          }
          const sizes={wasm:sack.exports.memory.buffer.byteLength,gpu:sack.renderer.memoryReport(),canvas:[sack.canvas.width,sack.canvas.height],quality:sack.sceneQuality};
          const stored=sack.storage?.getItem?.(sack.storageKey+':run');
          const snapshotBytes=stored?Math.floor(JSON.parse(stored).bytes.length*3/4):sack.runBytes;
          const problems=sack.problems.slice(),gpuErrors=sack.renderer.errors.slice();sack.close();
          return {frames,checkpoints,sizes,snapshotBytes,problems,gpuErrors};
        })()`);
        assert.deepEqual(c.errors,[]);assert.deepEqual(measured.problems,[]);assert.deepEqual(measured.gpuErrors,[]);assert(measured.checkpoints.every(x=>x.ok),'a checkpoint was not saved');
        return {rate,repeat,firstPicture:first,...measured};
      });
      row.runs.push(run);writeFileSync(join(output,'cost.json'),JSON.stringify({method:'Fresh muted headless Edge; actual default WebGPU device; 390x844 CSS points DPR3; three fresh profiles at each CPU rate. Twenty zero-time warmups then thirty frames; nine checkpoints per profile. Queue wait is a CPU-observed completion wait, not GPU timestamps. CPU throttling is emulation, not a phone processor.',rows:[...results,row]},null,2));
      console.log(JSON.stringify({name:entry.name,rate,repeat,first:run.firstPicture,checkpoint:run.checkpoints.map(x=>x.cpu),bytes:run.snapshotBytes}));
    }
    results.push(row);
  }
}finally{await new Promise(r=>server.close(r));}
