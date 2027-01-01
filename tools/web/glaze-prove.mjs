// A built game whose first picture uses a sprite glaze: ordinary startup and a compiler refusal.
// Usage: node tools/web/glaze-prove.mjs DELIVERY [REPORT.json]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,extname,sep} from 'node:path';
import {withEdge,pictureReady} from './edge.mjs';

const root=resolve(process.argv[2]),output=process.argv[3],rows=[];
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.png':'image/png'};
const server=createServer((request,response)=>{
  try{
    const name=new URL(request.url,'http://localhost').pathname;
    const path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));
    if(!path.startsWith(root+sep)){response.writeHead(403).end();return;}
    const bytes=readFileSync(path);response.writeHead(200,{'Content-Type':mime[extname(path)]||'application/octet-stream'}).end(bytes);
  }catch{response.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{
  for(const refused of [false,true])await withEdge(async c=>{
    const warnings=[];c.onEvent=(method,p)=>{if(method==='Runtime.consoleAPICalled' && p.type==='warning')warnings.push(p.args.map(a=>a.value||a.description).join(' '));};
    if(refused)await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`const make=GPUDevice.prototype.createShaderModule;GPUDevice.prototype.createShaderModule=function(spec){return make.call(this,spec.label==='glaze_fs'?{...spec,code:spec.code+${JSON.stringify('\ninvalid_sprite_program;')}}:spec);};`});
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute`});
    const until=Date.now()+10000;let state;
    do{
      state=await c.evaluate('(()=>{const h=window.sack,r=h?.renderer;return {ready:h?.ready,game:r?.firstGamePictureMs,basic:r?.lastSubmittedFrame?.basic,problems:h?.problems,frames:h?.frames,failed:[...(r?.pipelineCache?.values()||[])].filter(t=>t.state===\'failed\').length,errors:r?.errors};})()');
      if(state.ready && state.game && state.basic && (!refused || state.problems.length))break;
      await new Promise(r=>setTimeout(r,50));
    }while(Date.now()<until);
    assert(state.game && state.basic,'no complete first picture: '+JSON.stringify({...state,problems:state.problems?.slice(0,3)}));
    const before=state.frames;await new Promise(r=>setTimeout(r,300));
    assert(await c.evaluate('sack.frames')>before,'the ordinary loop froze');
    await c.evaluate('sack.pagePaused=true;cancelAnimationFrame(sack.animation);true');
    assert.deepEqual(state.errors,[]);assert.deepEqual(c.errors,[]);
    if(refused){
      assert(state.failed>0,'the proof did not plant a refused program');
      assert.equal(state.problems.length,1,JSON.stringify(state.problems));
      assert.match(state.problems[0],/sprite program.*glaze_fs/s);
      assert.match(state.problems[0],/glaze_fs:\d+:\d+: unexpected token/);
      assert.equal(warnings.filter(w=>w===state.problems[0]).length,1);
      await assert.rejects(pictureReady(c),/glaze_fs:\d+:\d+: unexpected token/);
      assert.equal(await c.evaluate('sack.problems.length'),1,'the program was reported again');
    }else{
      assert.deepEqual(state.problems,[]);assert.equal(state.failed,0);
      await pictureReady(c);
    }
    rows.push({refused,...state});await c.evaluate('sack.close()');
  });
  const report={status:'PASS',method:'Two fresh muted profiles; real ordinary first frames with no Enter, then a refused glaze_fs module. A refused effect must still present and keep stepping, report its compiler words once in host and console, and fail a proof with those words.',rows};
  if(output)writeFileSync(output,JSON.stringify(report,null,2));
  console.log(JSON.stringify(report));
}finally{await new Promise(r=>server.close(r));}
