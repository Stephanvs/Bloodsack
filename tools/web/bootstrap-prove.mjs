// Real module-loading failures, before Host exists. No game or graphics commands are needed.
// Usage: node tools/web/bootstrap-prove.mjs [REPORT.json]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {withEdge} from './edge.mjs';

const page=readFileSync(new URL('../../engine/web/index.html',import.meta.url));
const host=readFileSync(new URL('../../engine/web/host.mjs',import.meta.url));
let mode,faviconRequests=0;const rows=[];
const server=createServer((request,response)=>{
  const path=new URL(request.url,'http://localhost').pathname;
  if(path==='/favicon.ico')faviconRequests++;
  if(path==='/')response.writeHead(200,{'Content-Type':'text/html'}).end(page);
  else if(path==='/host.mjs'){
    if(mode==='recovered'){response.writeHead(200,{'Content-Type':'text/javascript'}).end('export class Host { async load() {} start() { window.recovered=true; } close() {} }');return;}
    if(mode==='stalled')return;
    if(mode==='missing'){response.writeHead(404).end();return;}
    response.writeHead(200,{'Content-Type':mode==='mime'?'text/plain':'text/javascript'}).end(mode==='syntax'?'export broken syntax':host);
  }else response.writeHead(404).end();
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{
  for(mode of ['missing','mime','syntax','transitive','stalled'])await withEdge(async c=>{
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute`});
    const until=Date.now()+7000;let state;
    do{
      state=await c.evaluate('({visible:!document.querySelector("#message").hidden,heading:document.querySelector("#message-title").textContent,words:document.querySelector("#message-text").textContent})');
      if(state.visible)break;
      await new Promise(r=>setTimeout(r,50));
    }while(Date.now()<until);
    assert(state.visible,mode+' stayed silently on Loading');
    assert.match(state.words,/text\/javascript/);assert.match(state.words,/application\/wasm/);
    assert.match(state.words,/HTTP|server/);assert.deepEqual(c.errors,[]);
    rows.push({mode,...state});
    if(mode==='missing'){
      mode='recovered';await c.evaluate('document.querySelector("#again").click()');
      const deadline=Date.now()+3000;let recovered=false;
      do{try{recovered=await c.evaluate('window.recovered===true');}catch{}if(recovered)break;await new Promise(r=>setTimeout(r,50));}while(Date.now()<deadline);
      assert(recovered,'Try again reused the refused module instead of starting the fixed page');
    }
  });
  assert.equal(faviconRequests,0,'the page requested a separate favicon file');
  const result={status:'PASS',faviconRequests,rows};if(process.argv[2])writeFileSync(process.argv[2],JSON.stringify(result,null,2));
  console.log(JSON.stringify(result));
}finally{server.closeAllConnections();await new Promise(r=>server.close(r));}
