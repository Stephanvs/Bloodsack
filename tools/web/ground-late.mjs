// Hold the new terrain's shadow programs while its colour programs finish on a real WebGPU device.
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';

const state=`(()=>{const r=sack.renderer,p=groundProof;sack.inspect();return {
  stopped:sack.stopped,basic:r.lastSubmittedFrame?.basic,problems:sack.problems,gpu:r.errors,
  counts:p.counts,held:p.held.map(h=>h.name),frames:sack.frames,text:sack.snapshotText,
  second:sack.snapshot.world.resources.second,
  programs:[...(r.pipelineCache?.entries()||[])].map(([key,t])=>({name:JSON.parse(key)[2][0][1],state:t.state})).filter(t=>t.name.startsWith('ground_'))
}})()`;
const oldDraws=(s,paged)=>s.counts[paged?'paged':'ordinary']>0&&s.counts[paged?'pagedShadow':'ordinaryShadow']>0;
const noNew=(s,paged)=>s.counts[paged?'ordinary':'paged']===0&&s.counts[paged?'ordinaryShadow':'pagedShadow']===0;
function healthy(s,c){assert(!s.stopped&&s.basic,JSON.stringify(s));assert.deepEqual(s.problems,[]);assert.deepEqual(s.gpu,[]);assert.deepEqual(c.errors,[]);}

async function redrawUntil(c,label,accept,check=()=>{}){
  const before=await c.evaluate('sack.inspect();({frames:sack.frames,text:sack.snapshotText})');
  const deadline=Date.now()+120000;let progress=Date.now()+10000;
  for(;;){
    const s=await c.evaluate(state);check(s);
    if(accept(s)){
      assert.deepEqual({frames:s.frames,text:s.text},before,'cached terrain redraw advanced the game');
      return s;
    }
    assert(Date.now()<deadline,`${label} timed out: ${JSON.stringify(s)}`);
    if(Date.now()>progress){console.log(JSON.stringify({lateTerrain:label,held:s.held,programs:s.programs}));progress=Date.now()+10000;}
    await c.evaluate('new Promise(r=>setTimeout(r,500))');
    await c.evaluate('sack.exports.sack_web_redraw(sack.id);sack.renderer.flush()');
  }
}

function install(firstPaged){return `(()=>{
  const r=sack.renderer,p=globalThis.groundProof={counts:{ordinary:0,ordinaryShadow:0,paged:0,pagedShadow:0},held:[],released:false};
  const submit=r.submit.bind(r);
  r.submit=(words,bytes)=>{
    const counts={ordinary:0,ordinaryShadow:0,paged:0,pagedShadow:0};let name='';
    for(let at=0;at<words.length;){const op=words[at++],n=words[at++],w=words.subarray(at,at+n);at+=n;
      if([5,6,18,22].includes(op))name='';
      if(op===7)name=r.object(w[0],5).vs.entry;
      if([15,16,17].includes(op)&&name.startsWith('ground_'))counts[(name.includes('page')?'paged':'ordinary')+(name.includes('shadow')?'Shadow':'')]++;
    }
    if(!r.discardNext)p.counts=counts;
    return submit(words,bytes);
  };
  const make=r.device.createRenderPipelineAsync.bind(r.device);
  r.device.createRenderPipelineAsync=descriptor=>{
    const name=descriptor.vertex.entryPoint;
    if(!p.released&&name.startsWith('ground_')&&name.includes('shadow')&&name.includes('page')!==${firstPaged})
      return new Promise((resolve,reject)=>p.held.push({name,release:()=>make(descriptor).then(resolve,reject)}));
    return make(descriptor);
  };
})()`;}

function changed(a,b){
  assert.equal(a.width,b.width);assert.equal(a.height,b.height);
  let pixels=0;for(let p=0;p<a.pixels.length;p+=4)if([0,1,2].some(ch=>Math.abs(a.pixels[p+ch]-b.pixels[p+ch])>6))pixels++;
  return pixels;
}

export async function proveGroundLate(c,{entry,base,output,inspect,screenshot}){
  const reports=[];c.timeoutMs=45000;
  await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
  await c.call('Emulation.setTouchEmulationEnabled',{enabled:false});
  for(const profile of ['full','baseline'])for(const firstPaged of [false,true]){
    const name=`${entry.name}-${profile}-${firstPaged?'paged':'ordinary'}-first`;
    try{
      c.errors.length=0;
      await c.call('Page.navigate',{url:`${base}?manual&mute&seed=${firstPaged?1:2}${profile==='baseline'?'&test-device=baseline':''}`});
      const deadline=Date.now()+25000;let s;
      do{s=await c.evaluate(inspect);if(s.ready||s.stopped)break;await new Promise(r=>setTimeout(r,40));}while(Date.now()<deadline);
      assert(s.ready&&!s.stopped,'late terrain fixture did not start: '+JSON.stringify(s));
      await c.evaluate("sack.canvas.width=480;sack.canvas.height=270;document.querySelector('#page-menu').style.visibility='hidden';document.querySelector('#status').style.display='none';sack.canvas.focus();sack.pollPads=()=>{};");
      await c.evaluate(install(firstPaged));
      await c.evaluate('sack.step();sack.settled()');
      const initial=await redrawUntil(c,name+' initial',s=>s.basic&&oldDraws(s,firstPaged));healthy(initial,c);
      assert(noNew(initial,firstPaged));assert.equal(initial.second,false);
      assert(initial.programs.length>0&&initial.programs.every(t=>t.name.includes('page')===firstPaged),'initial inventory included the unused terrain family');
      const before=await screenshot(c,name+'-initial');
      const device=await c.evaluate(inspect);
      if(profile==='baseline'){
        assert.deepEqual(device.request,{requiredFeatures:[],requiredLimits:{}});
        assert.deepEqual(device.limits,{storageTextures:4,colourBytes:32,storageBuffers:8});
        assert.deepEqual(device.features.filter(f=>f!=='core-features-and-limits'),[]);
      }else assert(device.limits.colourBytes>=36);
      await c.evaluate('sack.exports.sack_web_live_picture(sack.id,1)');
      for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,key:'n',code:'KeyN',windowsVirtualKeyCode:78});
      await c.evaluate('sack.step();sack.settled()');
      const arriving=await c.evaluate(state);healthy(arriving,c);
      assert(arriving.second&&oldDraws(arriving,firstPaged)&&noNew(arriving,firstPaged),'arrival interrupted the existing terrain or drew part of the new family');
      const pending=await redrawUntil(c,name+' held shadows',s=>s.held.length===4&&s.programs.filter(t=>t.name.includes('page')!==firstPaged&&!t.name.includes('shadow')).length===2&&s.programs.filter(t=>t.name.includes('page')!==firstPaged&&!t.name.includes('shadow')).every(t=>t.state==='ready'),s=>{
        healthy(s,c);assert(oldDraws(s,firstPaged)&&noNew(s,firstPaged),'new colour appeared before its shadows');
      });
      const held=await screenshot(c,name+'-pending');
      // The input step and shadow cadence can move a few edge pixels; a second island is much larger.
      const existingChangedPixels=changed(before.decoded,held.decoded);
      assert(existingChangedPixels<1000,'waiting for the new family replaced the existing picture');
      await c.evaluate('groundProof.released=true;groundProof.held.forEach(h=>h.release());true');
      const final=await redrawUntil(c,name+' released',s=>oldDraws(s,firstPaged)&&oldDraws(s,!firstPaged),s=>{
        healthy(s,c);assert(oldDraws(s,firstPaged));
        assert(noNew(s,firstPaged)||oldDraws(s,!firstPaged),'new colour and shadow appeared in different pictures');
      });
      const after=await screenshot(c,name+'-ready'),pixels=changed(held.decoded,after.decoded);
      assert(pixels>1000,'ready terrain did not add a visible island');
      reports.push({profile,firstPaged,status:'PASS',initial:initial.counts,pending:pending.counts,final:final.counts,held:pending.held,pictures:[before.picture,held.picture,after.picture],existingChangedPixels,newTerrainPixels:pixels,deviceReport:device.deviceReport});
      await c.evaluate('sack.close()');
    }catch(error){reports.push({profile,firstPaged,status:'FAIL',why:error.message});try{await c.evaluate('sack?.close();true');}catch{}}
    writeFileSync(join(output,entry.name+'-late-terrain.json'),JSON.stringify({name:entry.name,reports},null,2));
    console.log(JSON.stringify({lateTerrain:name,...reports.at(-1),pictures:undefined}));
  }
  assert(reports.every(r=>r.status==='PASS'),'late terrain failed: '+JSON.stringify(reports.filter(r=>r.status==='FAIL')));
  return {name:entry.name,status:'PASS',reports};
}
