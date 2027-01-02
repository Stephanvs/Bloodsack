// A small real-device protocol proof, without a game, audio or a visible window.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {dirname,resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {withEdge} from './edge.mjs';
const server=createServer((req,res)=>{
  const path=new URL(req.url,'http://localhost').pathname;
  if(path==='/')return res.writeHead(200,{'Content-Type':'text/html'}).end('<!doctype html><meta charset="utf-8">');
  const source=path==='/wgpu.mjs'?'../../engine/web/wgpu.mjs':path==='/proof.mjs'?'./wgpu-proof.mjs':null;
  if(!source)return res.writeHead(404).end();
  res.writeHead(200,{'Content-Type':'text/javascript'}).end(readFileSync(new URL(source,import.meta.url)));
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{await withEdge(async c=>{
  await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/`});
  const proof=await c.evaluate("import('/proof.mjs').then(m=>m.prove())");
  assert(proof.orderedUploads&&proof.distinctUniformSnapshots&&proof.orderedSubmissions&&proof.asynchronousPackedReadback&&proof.largeUpload.pictureMatches&&proof.largeUpload.destroyed);
  assert.deepEqual(proof.errors,[]);assert.deepEqual(c.errors,[]);
  if(process.argv[2]){const output=resolve(process.argv[2]);mkdirSync(dirname(output),{recursive:true});writeFileSync(output,JSON.stringify({...proof,driver:createHash('sha256').update(readFileSync(new URL('../../engine/web/wgpu.mjs',import.meta.url))).digest('hex')})+'\n');}
  console.log('PASS ordered uploads, uniform snapshots, consecutive submissions and asynchronous readback');
});}finally{await new Promise(r=>server.close(r));}
