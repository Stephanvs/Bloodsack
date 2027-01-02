// High calm sea: real far-fragment coverage, then 0/50/100% colour averages on those pixels.
// node tools/web/sea-horizon-prove.mjs DELIVERY OUTPUT [--require-colour]
// DELIVERY is a fixed-meter high-view fixture from sea-horizon-views.py.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {createHash} from 'node:crypto';
import {withEdge,decodePNG} from './edge.mjs';
const [delivery,destination]=process.argv.slice(2);assert(destination,'usage: sea-horizon-prove.mjs DELIVERY OUTPUT [--require-colour]');
const root=resolve(delivery),out=resolve(destination);mkdirSync(out,{recursive:true});
const rows=[],captures={};
const server=createServer((req,res)=>{try{
  const name=new URL(req.url,'http://localhost').pathname,path=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));assert(path.startsWith(root+sep));let bytes=readFileSync(path);
  if(name==='/wgpu.mjs'){
    const source=bytes.toString(),seam='this.groups(state);';assert(source.includes(seam));
    bytes=Buffer.from(source.replaceAll(seam,`if(['liquid_sea_mean_fs','liquid_sea_horizon_fs'].includes(state.pipeline.fs?.entry)){
      const u=state.stages[1].uniforms.get(2),f=state.stages[1].uniforms.get(0);
      if(u)(this.seaPackets??=[]).push({entry:state.pipeline.fs.entry,amount:new Float32Array(data.buffer,data.byteOffset+u.offset,u.size/4)[3]});
      if(f)this.seaFrame=Array.from(new Float32Array(data.buffer,data.byteOffset+f.offset,f.size/4));
    }`+seam));
  }
  res.writeHead(200,{'Content-Type':{'.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
}catch(e){res.writeHead(404).end(String(e));}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
function observe(mask){
  window.seaHeld=[];let host;
  const module=GPUDevice.prototype.createShaderModule;
  GPUDevice.prototype.createShaderModule=function(d){
    if(mask&&d.label==='liquid_sea_mean_fs'){
      const signature=d.code.match(/fn (sea_mean_\d+)\(([^]*?)\)\s*->\s*vec4<f32>/);assertLocal(signature,'no mean helper');
      const name=signature[1],parameters=signature[2],argumentsText=parameters.split(',').map(p=>p.split(':')[0].trim()).join(',');
      // The uniform condition keeps every original resource live, preserving the real pipeline layout.
      const code=d.code.replace('fn '+name+'(','fn '+name+'_original(')+`\nfn ${name}(${parameters})->vec4<f32>{return select(${name}_original(${argumentsText}),vec4<f32>(1,0,1,1),frame_0.expose_0.x>=0);}\n`;
      d={...d,code};window.seaMaskShader=true;
    }
    return Reflect.apply(module,this,[d]);
  };
  const make=GPUDevice.prototype.createRenderPipelineAsync;
  GPUDevice.prototype.createRenderPipelineAsync=function(d){const p=Reflect.apply(make,this,[d]);if(d.fragment?.entryPoint!=='liquid_sea_horizon_fs')return p;
    const row={ready:false};seaHeld.push(row);return p.then(actual=>{row.ready=true;return new Promise(r=>row.release=()=>r(actual));});};
  Object.defineProperty(window,'sack',{get:()=>host,set(h){host=h;const imports=h.imports;h.imports=function(...args){const result=Reflect.apply(imports,this,args),now=result.env.sack_wgpu_now;result.env.sack_wgpu_now=()=>window.seaClock===undefined?now():BigInt(seaClock);return result;};}});
  function assertLocal(value,message){if(!value)throw Error(message);}
}
try{for(const mask of [true,false]){
  await withEdge(async c=>{
    c.timeoutMs=180000;
    await c.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false});
    await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`(${observe.toString()})(${mask})`});
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});
    await c.evaluate("new Promise((r,j)=>{const end=Date.now()+150000;const f=()=>window.sack?.ready?r(true):Date.now()>end?j(Error('host open timeout')):setTimeout(f,20);f()})");
    await c.evaluate("sack.exports.sack_web_live_picture(sack.id,1);sack.setQuality('native');document.querySelector('#page-menu').style.visibility='hidden';true");
    let turns=0;
    async function frame(ns='0n'){
      const f=await c.evaluate(`(async()=>{sack.renderer.seaPackets=[];sack.step(${ns});await sack.settled();await sack.renderer.presented;const s=sack.inspect(),f=sack.renderer.lastSubmittedFrame;
        return{basic:!!f?.basic,page:s.world.resources.front.page,tick:s.tick,packets:sack.renderer.seaPackets,pending:[...sack.renderer.pipelineCache].filter(([key,p])=>p.state==='pending'&&!JSON.parse(key)[2].some(s=>s[1]==='liquid_sea_horizon_fs')).length,held:seaHeld.map(p=>p.ready),problems:sack.problems,gpu:sack.renderer.errors};})()`);
      assert.deepEqual(f.problems,[]);assert.deepEqual(f.gpu,[]);rows.push({event:'frame',mask,turn:turns++,...f});return f;
    }
    async function capture(label){
      await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
      const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,label+'.png'),bytes);captures[label]=decodePNG(bytes);
      const facts=await c.evaluate('({frame:sack.renderer.seaFrame,packets:sack.renderer.seaPackets,mask:!!window.seaMaskShader})');rows.push({event:'picture',label,sha256:createHash('sha256').update(bytes).digest('hex'),...facts});
      return facts;
    }
    const end=Date.now()+150000;let f;
    do{f=await frame('16666667n');assert(Date.now()<end,'title timeout');await new Promise(r=>setTimeout(r,16));}while(!f.basic||f.page!=='Title');
    await c.evaluate("sack.send({kind:'down',button:'Enter'});sack.send({kind:'up',button:'Enter'});true");
    for(let i=0;i<8;i++)f=await frame('16666667n');assert.equal(f.page,'Play');
    let stable=0;
    do{f=await frame();stable=f.pending?0:stable+1;assert(Date.now()<end,'preparation timeout');await new Promise(r=>setTimeout(r,16));}while(stable<8||!f.held.length||!f.held.every(Boolean));
    for(let i=0;i<180;i++)f=await frame();
    await c.evaluate('seaClock=1000000000000;true');
    assert(f.packets.some(p=>p.entry==='liquid_sea_mean_fs'));
    if(mask){const facts=await capture('far-mask');assert(facts.mask);}
    else{
      const world='(()=>{const s=structuredClone(sack.inspect());s.engine.time.frame=0;s.world.resources.front.ui.state.frame=0;return JSON.stringify(s)})()';
      const before=await c.evaluate(world);const zero=await capture('fade-0');
      await c.evaluate('seaHeld.forEach(p=>p.release());true');
      do{f=await frame();assert(Date.now()<end);}while(!f.packets.some(p=>p.entry==='liquid_sea_horizon_fs'));
      assert(f.packets.every(p=>p.amount===0));
      await c.evaluate('seaClock+=150000000;true');for(let i=0;i<180;i++)f=await frame();assert(f.packets.every(p=>p.amount===0.5));const middle=await capture('fade-50');
      await c.evaluate('seaClock+=150000000;true');for(let i=0;i<180;i++)f=await frame();assert(f.packets.every(p=>p.amount===1));const full=await capture('fade-100');
      assert.equal(await c.evaluate(world),before,'fade changed the game state or clock');
      assert.equal(zero.frame[116],full.frame[116],'physical exposure changed');assert.equal(middle.frame[116],full.frame[116]);
    }
    assert.deepEqual(c.errors,[]);await c.evaluate('sack.close()');
  });
}
const witness=captures['far-mask'],width=witness.width,height=witness.height,inside=(x,y)=>{const i=(y*width+x)*4,p=witness.pixels;return p[i]>60&&p[i+2]>60&&p[i+1]<20;};
const indices=[];let minX=width,maxX=0,minY=height,maxY=0;
for(let y=2;y<height-2;y++)for(let x=2;x<width-2;x++)if(inside(x,y)&&inside(x-2,y)&&inside(x+2,y)&&inside(x,y-2)&&inside(x,y+2)){indices.push((y*width+x)*4);minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);}
assert(indices.length>width*height*0.2,'far water covers less than one fifth of the picture');
function mean(image){return [0,1,2].map(k=>indices.reduce((s,i)=>s+image.pixels[i+k],0)/indices.length);}
const colours=Object.fromEntries([0,50,100].map(p=>[p,mean(captures['fade-'+p])])),difference=colours[0].map((n,k)=>Math.abs(n-colours[100][k])/255);
const result={event:'result',status:'PASS',method:'Calm high sea, ordinary clear sky. Separate magenta witness replaces only the real mean fragment colour under a uniform condition; silhouettes, depth tests and resource layout remain original. Eroded witness pixels define the far band. Real detailed compilation held, then driver-clock 0/150/300ms captures with fixed world/game time and physical exposure.',maskPixels:indices.length,screenPixels:width*height,maskBounds:[minX,minY,maxX,maxY],meanRGB:colours,absoluteFullScaleDifference:difference,maxFullScaleDifference:Math.max(...difference),source:{wasmSha256:createHash('sha256').update(readFileSync(join(root,'game.wasm'))).digest('hex')}};
result.colourWithinTenPercent=result.maxFullScaleDifference<=0.1;
rows.push(result);writeFileSync(join(out,'horizon.jsonl'),rows.map(r=>JSON.stringify(r)).join('\n')+'\n');console.log(JSON.stringify(result));
if(process.argv.includes('--require-colour'))assert(result.colourWithinTenPercent,'mean far-band colour differs by more than ten percent of full scale');
}finally{await new Promise(r=>server.close(r));}
