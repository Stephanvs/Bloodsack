// Validate every generated Vfx WGSL module in real baseline Edge, before building a game.
// node tools/web/vfx-validate.mjs REPORT.json
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {withEdge} from './edge.mjs';
const destination=process.argv[2];assert(destination,'need report path');
const source=readFileSync('engine/wgpu/web_vfx.blood','utf8'),programs=[];
for(const m of source.matchAll(/^\s*"([^"]+)" => \(("(?:\\.|[^"\\])*"), ("(?:\\.|[^"\\])*")\)/gm))programs.push({entry:m[1],code:JSON.parse(m[2]),why:JSON.parse(m[3])});
assert.equal(programs.length,54);assert(programs.every(p=>p.code&&!p.why));
const server=createServer((req,res)=>{if(req.url==='/programs.json')res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify(programs));else res.writeHead(200,{'Content-Type':'text/html'}).end('<!doctype html><title>WGSL module proof</title>');});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{await withEdge(async c=>{
 await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/`});
 const rows=await c.evaluate(`(async()=>{const a=await navigator.gpu.requestAdapter(),d=await a.requestDevice({requiredFeatures:[],requiredLimits:{}}),programs=await(await fetch('/programs.json')).json(),rows=[];for(const p of programs){d.pushErrorScope('validation');const m=d.createShaderModule({code:p.code,label:p.entry}),info=await m.getCompilationInfo(),error=await d.popErrorScope();rows.push({entry:p.entry,error:error?.message,messages:info.messages.map(m=>({type:m.type,message:m.message,line:m.lineNum}))});}d.destroy();return rows;})()`);
 const refusals=rows.filter(r=>r.error||r.messages.some(m=>m.type==='error'));
 writeFileSync(destination,JSON.stringify({status:refusals.length?'FAIL':'PASS',method:'All54 generated Vfx WGSL modules parsed and validated by actual baseline Edge GPUDevice, without optional device features.',rows},null,2));
 console.log(JSON.stringify({entries:rows.length,refusals},null,2));assert.equal(refusals.length,0);assert.deepEqual(c.errors,[]);
});}finally{await new Promise(r=>server.close(r));}
