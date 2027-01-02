// A loopback-only functional proof page. It opens no game, renderer or sound device.
// Run from the repository root, open the printed URL, then use the exports of window.proof.
import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const root=new URL('../../',import.meta.url);
const files=new Set(['/engine/web/overlays.mjs','/engine/web/overlay_worker.mjs','/engine/web/host.mjs','/engine/web/wgpu.mjs','/tools/web/overlay-prove.mjs','/tools/web/overlay-cut-worker.mjs','/tools/web/overlay-wire.json']);
const proof='<!doctype html><title>Ground transaction proof</title><script type="module">window.proof=await import("/tools/web/overlay-prove.mjs");</script>';
const idle=`<!doctype html><canvas></canvas><script type="module">
window.idle={workers:0,opens:0};const NativeWorker=window.Worker;window.Worker=class extends NativeWorker{constructor(...a){idle.workers++;super(...a);}};const open=indexedDB.open.bind(indexedDB);indexedDB.open=(...a)=>{idle.opens++;return open(...a);};
const {Host}=await import('/engine/web/host.mjs');window.host=new Host(document.querySelector('canvas'),{name:'idle-proof',storage:null,muted:true});idle.overlays=performance.getEntriesByType('resource').filter(x=>/overlay/.test(new URL(x.name).pathname)).length;idle.ready=true;
</script>`;
const server=http.createServer(async(req,res)=>{
  try{
    const path=new URL(req.url,'http://127.0.0.1').pathname;
    res.setHeader('Cache-Control','no-store');res.setHeader('Cross-Origin-Opener-Policy','same-origin');res.setHeader('Cross-Origin-Embedder-Policy','require-corp');
    if(path==='/'||path==='/idle'){res.setHeader('Content-Type','text/html');res.end(path==='/idle'?idle:proof);return;}
    if(!files.has(path)){res.writeHead(404);res.end();return;}
    res.setHeader('Content-Type',path.endsWith('.json')?'application/json':'text/javascript');res.end(await readFile(fileURLToPath(new URL(path.slice(1),root))));
  }catch(error){res.writeHead(500);res.end(error.message);}
});
server.listen(0,'127.0.0.1',()=>process.stdout.write(`http://localhost:${server.address().port}/?proof=ground-store-proof\n`));
process.stdin.setEncoding('utf8');process.stdin.on('data',data=>{if(data.trim()==='stop')server.close();});
