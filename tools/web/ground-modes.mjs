// Four real terrain paths on ordinary and default-limit Edge devices, with a hidden-terrain control.
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';

async function terrainReady(c){
  const before=await c.evaluate('sack.inspect();({frames:sack.frames,text:sack.snapshotText})');
  const deadline=Date.now()+120000;let progress=Date.now();
  for(;;){
    const state=await c.evaluate(`(()=>{const r=sack.renderer;return {basic:r.lastSubmittedFrame?.basic,gpu:r.errors,problems:sack.problems,pending:[...(r.pipelineCache?.entries()||[])].filter(([,t])=>t.state==='pending').map(([key])=>JSON.parse(key)[2].map(s=>s[1]).join('/'))}})()`);
    assert.deepEqual(state.gpu,[]);assert.deepEqual(state.problems,[]);
    if(!state.pending.length&&state.basic)break;
    assert(Date.now()<deadline,'terrain compilation timed out: '+JSON.stringify(state));
    if(Date.now()>progress){console.log(JSON.stringify({terrainCompiling:state.pending}));progress=Date.now()+10000;}
    await c.evaluate('Promise.race([Promise.all([...(sack.renderer.pipelineCache?.values()||[])].filter(t=>t.state==="pending").map(t=>t.finished)),new Promise(r=>setTimeout(r,500))])');
    await c.evaluate('sack.exports.sack_web_redraw(sack.id);sack.renderer.flush()');
  }
  await c.evaluate('sack.settled();sack.renderer.device.queue.onSubmittedWorkDone()');
  assert.deepEqual(await c.evaluate('sack.inspect();({frames:sack.frames,text:sack.snapshotText})'),before,'finishing terrain programs changed the game');
}

const modes=[
  {name:'ordinary_plain',paged:false,layered:false},
  {name:'ordinary_layers',paged:false,layered:true,key:'L'},
  {name:'paged_layers',paged:true,layered:true,key:'P'},
  {name:'paged_plain',paged:true,layered:false,key:'L'}
];
function changed(a,b){
  assert.equal(a.width,b.width);assert.equal(a.height,b.height);
  let pixels=0;
  for(let p=0;p<a.pixels.length;p+=4)if([0,1,2].some(c=>Math.abs(a.pixels[p+c]-b.pixels[p+c])>6))pixels++;
  return pixels;
}
async function key(c,key){
  for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,key:key.toLowerCase(),code:`Key${key}`,windowsVirtualKeyCode:key.charCodeAt(0)});
}
export async function proveGroundModes(c,{entry,base,output,inspect,screenshot}){
  const reports=[];
  c.timeoutMs=45000;
  await c.call('Emulation.setDeviceMetricsOverride',{width:480,height:270,deviceScaleFactor:1,mobile:false});
  await c.call('Emulation.setTouchEmulationEnabled',{enabled:false});
  for(const profile of ['full','baseline']){
    const pictures=[];
    try{
      c.errors.length=0;
      await c.call('Page.navigate',{url:`${base}?manual&mute${profile==='baseline'?'&test-device=baseline':''}`});
      const deadline=Date.now()+25000;let state;
      do{
        state=await c.evaluate(inspect);
        if(state.ready||state.stopped)break;
        await new Promise(r=>setTimeout(r,40));
      }while(Date.now()<deadline);
      assert(state.ready&&!state.stopped,'terrain fixture did not start: '+JSON.stringify(state));
      await c.evaluate("sack.canvas.width=480;sack.canvas.height=270;document.querySelector('#page-menu').style.visibility='hidden';document.querySelector('#status').style.display='none';sack.canvas.focus();sack.pollPads=()=>{};");
      for(const mode of modes){
        if(mode.key)await key(c,mode.key);
        await c.evaluate('sack.step();sack.settled()');
        await terrainReady(c);
        state=await c.evaluate(inspect);
        assert(!state.stopped&&state.basic&&state.gamePicture,JSON.stringify(state));
        assert.deepEqual(state.gpu,[]);assert.deepEqual(state.problems,[]);assert.deepEqual(c.errors,[]);
        assert.equal(state.resources.paged,mode.paged);assert.equal(state.resources.layered,mode.layered);
        if(profile==='baseline'){
          assert.deepEqual(state.request,{requiredFeatures:[],requiredLimits:{}});
          assert.deepEqual(state.limits,{storageTextures:4,colourBytes:32,storageBuffers:8});
          assert.deepEqual(state.features.filter(f=>f!=='core-features-and-limits'),[]);
        }else assert(state.limits.colourBytes>=36,'ordinary device did not request the full solid pass');
        const got=await screenshot(c,`${entry.name}-${profile}-${mode.name}`);
        pictures.push({mode,got});
        reports.push({profile,mode:mode.name,picture:got.picture,deviceReport:state.deviceReport,status:'PASS'});
      }
      await key(c,'H');await c.evaluate('sack.step();sack.settled()');await terrainReady(c);
      const hidden=await screenshot(c,`${entry.name}-${profile}-hidden`);
      for(const {mode,got} of pictures){
        const pixels=changed(got.decoded,hidden.decoded);
        assert(pixels>1000,`${profile}/${mode.name} did not draw visible terrain (${pixels} pixels)`);
        reports.find(r=>r.profile===profile&&r.mode===mode.name).terrainPixels=pixels;
      }
      assert(changed(pictures[0].got.decoded,pictures[1].got.decoded)>1000,'ordinary material layers did not change the terrain');
      assert(changed(pictures[2].got.decoded,pictures[3].got.decoded)>1000,'paged material layers did not change the terrain');
      await c.evaluate('sack.close()');
    }catch(error){reports.push({profile,status:'FAIL',why:error.message});try{await c.evaluate('sack?.close();true');}catch{}}
    writeFileSync(join(output,entry.name+'-terrain.json'),JSON.stringify({name:entry.name,reports},null,2));
  }
  const status=reports.every(r=>r.status==='PASS')?'PASS':'FAIL';
  assert.equal(status,'PASS','terrain modes failed: '+JSON.stringify(reports.filter(r=>r.status==='FAIL')));
  return {name:entry.name,status,reports};
}
