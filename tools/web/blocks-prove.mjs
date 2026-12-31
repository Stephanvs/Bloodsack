// Validates the generated mask compute shader in an isolated headless Edge.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';
import {resolve,sep,extname} from 'node:path';
import {withEdge} from './edge.mjs';

const root=resolve(process.argv[2]||'');
const table=readFileSync(new URL('../../engine/wgpu/web_light2.blood',import.meta.url),'utf8');
const line=table.split('\n').find(l=>l.trim().startsWith('"blocks_cs" =>'));
let code=JSON.parse(line.match(/=> \(("(?:[^"\\]|\\.)*"),/)[1]);assert(code,'blocks_cs has no generated WGSL');
if(process.argv.includes('--omit-upper')){assert(code.includes('= high_0;'));code=code.replace('= high_0;','= u32(0);');}
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'};
const server=createServer((req,res)=>{
  try {
    const url=new URL(req.url,'http://localhost');
    if(url.pathname==='/__test/blocks.json'){res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify({code}));return;}
    if(url.pathname==='/__test/blocks-proof.mjs'){res.writeHead(200,{'Content-Type':'text/javascript'}).end(readFileSync(new URL('./blocks-proof.mjs',import.meta.url)));return;}
    const path=resolve(root,url.pathname==='/'?'index.html':decodeURIComponent(url.pathname).slice(1));assert(path.startsWith(root+sep));
    const bytes=readFileSync(path);res.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
  }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try {await withEdge(async cdp=>{
  await cdp.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute`});
  await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+14000;const check=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error(document.querySelector('#status')?.textContent)):setTimeout(check,20);check()})`);
  const proof=await cdp.evaluate("import('/__test/blocks-proof.mjs').then(m=>m.prove(sack.renderer.device))");
  await cdp.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');assert.deepEqual(await cdp.evaluate('sack.renderer.errors'),[]);assert.deepEqual(cdp.errors,[]);
  await cdp.evaluate('sack.close()');console.log(JSON.stringify({status:'PASS',proof}));
});}finally{await new Promise(r=>server.close(r));}
