// Restricted-device pictures first; phone layout, touch and lifecycle proofs share this runner.
// Usage: node tools/web/phone-prove.mjs CASES.json OUTPUT [--only NAME] [--baseline-only] [--full-device]
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,extname,sep,join} from 'node:path';
import {withEdge,decodePNG} from './edge.mjs';
import {provePhone} from './phone-flows.mjs';
import {proveGroundModes} from './ground-modes.mjs';
import {proveGroundLate} from './ground-late.mjs';
import {proveCaptions} from './captions.mjs';

const [caseFile,output]=process.argv.slice(2);assert(caseFile&&output,'need CASES.json OUTPUT');
const onlyAt=process.argv.indexOf('--only'),only=onlyAt<0?'':process.argv[onlyAt+1],breakMotion=process.argv.includes('--break-motion'),omitModels=process.argv.includes('--omit-model-files'),brokenModel=process.argv.includes('--broken-model');
const cases=JSON.parse(readFileSync(caseFile,'utf8')).filter(c=>!only||c.name===only),rows=[];
const modelsOnly=process.argv.includes('--models-only'),baselineOnly=process.argv.includes('--baseline-only');
assert(!(modelsOnly&&baselineOnly),'choose models-only or baseline-only');
const software=process.argv.includes('--software');
const fault=process.argv.find(a=>['--break-thumbs','--break-checkpoint','--break-page-pause','--break-density','--break-checkpoint-policy','--break-storage-identity','--break-control-consumption'].includes(a)),servedFaults=new Set();
assert(cases.length,'no cases');mkdirSync(output,{recursive:true});
let root,mutateMotion=false,coreFilm=false;
const mime={'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.png':'image/png'};
const server=createServer((request,response)=>{
  try{
    const name=new URL(request.url,'http://localhost').pathname;
    const file=resolve(root,name==='/'?'index.html':decodeURIComponent(name).slice(1));
    if(!file.startsWith(root+sep)){response.writeHead(403).end();return;}
    if(omitModels&&name==='/assets/skin.glb'){response.writeHead(404).end();return;}
    let bytes=readFileSync(file);
    if(fault&&name==='/host.mjs'){
      const faults={
        '--break-thumbs':["if([...this.owners.values()].some(t=>t.side===side))return false;","if(false)return false;"],
        '--break-checkpoint':['if(resume)this.restoreRun();','if(false)this.restoreRun();'],
        '--break-page-pause':['if(this.pagePaused||globalThis.document?.hidden)return true;','if(false)return true;'],
        '--break-density':['scale=globalThis.devicePixelRatio || 1','scale=1'],
        '--break-checkpoint-policy':['else if(this.checkpointWanted){','else if(this.checkpointWanted||performance.now()-(this.lastCheckpoint||0)>5000){'],
        '--break-storage-identity':['JSON.stringify([path,name])','JSON.stringify([path])'],
        '--break-control-consumption':[["if(!control)this.send({kind:'touchstart'","if(true)this.send({kind:'touchstart'"],["if(!this.touches.get(e.pointerId).control){","if(true){"]]
      };
      let source=bytes.toString();const pairs=Array.isArray(faults[fault][0])?faults[fault]:[faults[fault]];
      for(const [from,to] of pairs){assert(source.includes(from),'phone failure control lost its seam');source=source.replace(from,to);}
      bytes=Buffer.from(source);servedFaults.add(fault);
    }
    if(name==='/wgpu.mjs'){
      let source=bytes.toString();const seam='if (op === 1) {';
      if(software){const adapter="requestAdapter({ powerPreference: 'high-performance' })";assert(source.includes(adapter),'software adapter seam disappeared');source=source.replace(adapter,'requestAdapter({ forceFallbackAdapter: true })');}
      assert(source.includes(seam),'the uniform comparison lost its command seam');
      bytes=Buffer.from(source.replace(seam,"if(op===4&&w[0]===0&&w[1]===0&&w[3]>=512)this.proofUniforms=Array.from(new Float32Array(data.buffer,data.byteOffset+w[2],128)); "+seam));
    }
    if(brokenModel&&name==='/assets/skin.glb')bytes=Buffer.from('broken model');
    if(coreFilm&&name==='/wgpu.mjs'){
      const source=bytes.toString(),seam='optional.filter(f => adapter.features.has(f))';
      assert(source.includes(seam),'the core Film comparison lost its device-request seam');
      bytes=Buffer.from(source.replace(seam,"optional.filter(f => f!=='rg11b10ufloat-renderable' && adapter.features.has(f))"));
    }
    if(mutateMotion&&name==='/wgpu.mjs'){
      const source=bytes.toString(),seam="const entry = decoder.decode(data.subarray(0, w[7])), code = decoder.decode(data.subarray(w[7] + 1));";
      assert(source.includes(seam),'the motion failure control lost its shader seam');
      bytes=Buffer.from(source.replace(seam,"const entry = decoder.decode(data.subarray(0, w[7])); let code = decoder.decode(data.subarray(w[7] + 1)); if(entry.startsWith('surface_')){const before=code;code=code.replace(/(\\w+\\.motion_\\d+)\\s*=\\s*[^;]+;/g,'$1 = vec2<f32>(0.25f, 0.25f);');if(code!==before)this.motionMutations=(this.motionMutations||0)+1;}"));
    }
    response.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
  }catch(e){if(e.code!=='ENOENT')console.error(`phone proof could not serve ${request.url}: ${e.message}`);response.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const inspect=`(()=>{const h=window.sack,r=h?.renderer,d=r?.device;if(h?.id&&!h.stopped)h.inspect();return {ready:h?.ready,stopped:h?.stopped,basic:r?.lastSubmittedFrame?.basic,gamePicture:r?.firstGamePictureMs,problems:h?.problems?.slice(0,8),gpu:r?.errors,front:h?.snapshot?.world?.resources?.front?.page,resources:h?.snapshot?.world?.resources,models:[...(h?.modelReports?.values()||[])],frames:h?.frames,wasmBytes:h?.wasmBytes,wasmMemory:h?.exports?.memory?.buffer.byteLength,request:r?.deviceRequest,deviceReport:r?.deviceReport,features:d?[...d.features]:[],limits:d?{storageTextures:d.limits.maxStorageTexturesPerShaderStage,colourBytes:d.limits.maxColorAttachmentBytesPerSample,storageBuffers:d.limits.maxStorageBuffersPerShaderStage}:null,message:document.querySelector('#message-text')?.textContent};})()`;

async function screenshot(c,name,minimumColours=20){
  await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');
  await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
  const png=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64'),decoded=decodePNG(png);
  const colours=new Set();for(let i=0;i<decoded.pixels.length;i+=4)colours.add(decoded.pixels.readUInt32LE(i));
  assert(colours.size>minimumColours,'the complete-picture marker hid an empty surface');
  const picture=resolve(output,name+'.png');writeFileSync(picture,png);return {picture,colours:colours.size,decoded};
}
function healthy(state,c,allowed=[]){
  assert(!state.stopped&&state.basic&&state.gamePicture,'no complete picture: '+JSON.stringify(state));
  assert.deepEqual(state.gpu,[]);assert.deepEqual(c.errors,[]);
  assert((state.problems||[]).every(p=>allowed.some(word=>p.includes(word))),'unexpected problem: '+JSON.stringify(state.problems));
}
async function compareSolids(c,entry){
  const pictures=new Map(),reports=[],differences=[];
  if(modelsOnly)assert(entry.native,'--models-only needs a desktop reference');
  for(const profile of baselineOnly?['baseline']:modelsOnly?['desktop']:[...(entry.native?['desktop']:[]),'full','full-core','baseline']){
    const baseline=profile==='baseline';coreFilm=profile==='full-core';
    mutateMotion=baseline&&breakMotion;
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute${baseline?'&test-device=baseline':''}`});
    let state,ready=false;const warmup=[];
    for(let i=0;i<150;i++){
      state=await c.evaluate(inspect);
      if(state.ready){
        // Native references contain the game canvas alone, without the browser host's menu chrome.
        await c.evaluate("document.querySelector('#page-menu').style.visibility='hidden'");
        // The desktop draws in full quality. A page on a touch screen would choose smaller shadow maps by itself.
        await c.evaluate("sack.quality==='native'||sack.setQuality('native')");
        await c.evaluate('sack.step();sack.settled()');state=await c.evaluate(inspect);
        warmup.push({step:state.frames,basic:state.basic,models:state.models.length,renderedFrame:await c.evaluate('sack.renderer.proofUniforms?.[118]')});
        if((entry.compare==='still'||state.models.length===5)&&state.basic){
          // Presentation completes asynchronously. Waiting for it must not add another game picture.
          await c.evaluate('(async()=>{await sack.renderer.device.queue.onSubmittedWorkDone();await sack.renderer.presented;})()');
          state=await c.evaluate(inspect);assert(state.gamePicture,'a submitted model picture never reached presentation');ready=true;break;
        }
      }
      if((state.problems||[]).some(p=>!(entry.allowedProblems||[]).some(word=>p.includes(word))))break;
      if(state.stopped)break;
      await new Promise(r=>setTimeout(r,40));
    }
    assert(ready,'the fixture never loaded its models: '+JSON.stringify(state));
    writeFileSync(join(output,`${entry.name}-${profile}-warmup.json`),JSON.stringify(warmup,null,2));
    healthy(state,c,entry.allowedProblems);
    if(entry.compare!=='still'){
      assert(state.models.some(m=>m.skinned>0)&&state.models.some(m=>m.cutouts>0)&&state.models.some(m=>m.two_sided>0)&&state.models.some(m=>m.glass>0),'the picture used placeholders or omitted model states');
      assert(state.models.every(m=>m.parts>0));
    }
    if(baseline){
      assert.deepEqual(state.request,{requiredFeatures:[],requiredLimits:{}});
      assert.deepEqual(state.limits,{storageTextures:4,colourBytes:32,storageBuffers:8});
      assert.deepEqual(state.features.filter(f=>f!=='core-features-and-limits'),[]);
    }else assert(state.limits.colourBytes>=36,'full-limit reference did not use the combined pass');
    await c.call('Input.dispatchKeyEvent',{type:'keyDown',key:' ',code:'Space',windowsVirtualKeyCode:32});
    await c.call('Input.dispatchKeyEvent',{type:'keyUp',key:' ',code:'Space',windowsVirtualKeyCode:32});
    for(let frame=1;frame<=36;frame++){
      await c.evaluate('sack.step();sack.settled()');
      if(![12,24,36].includes(frame))continue;
      state=await c.evaluate(inspect);healthy(state,c,entry.allowedProblems);
      if(entry.compare!=='still')assert.equal(state.resources.frame,frame,'the fixture movement did not start');
      if(entry.compare!=='still')assert.equal(await c.evaluate('sack.renderer.proofUniforms?.[118]'),frame+1,'native and browser temporal sample counters differ');
      const got=await screenshot(c,`${entry.name}-${profile}-${frame}`);
      reports.push({profile,frame,picture:got.picture,deviceReport:state.deviceReport,limits:state.limits,problems:state.problems,models:state.models});
      writeFileSync(join(output,entry.name+'-frames.json'),JSON.stringify({status:'INCOMPLETE',reports,differences},null,2));
      if(entry.native&&profile==='desktop'){
        writeFileSync(join(output,`${frame}-uniforms.json`),JSON.stringify(await c.evaluate('sack.renderer.proofUniforms')));
        const want=decodePNG(readFileSync(join(entry.native,frame+'.png'))),max=[0,0,0,0];let pixelsOver=0;
        assert.equal(got.decoded.width,want.width);assert.equal(got.decoded.height,want.height);
        for(let p=0;p<want.width*want.height;p++){let worst=0;for(let ch=0;ch<4;ch++){const d=Math.abs(want.pixels[p*4+ch]-got.decoded.pixels[p*4+ch]);max[ch]=Math.max(max[ch],d);worst=Math.max(worst,d);}if(worst>6)pixelsOver++;}
        differences.push({reference:'desktop',frame,maxChannelDifference:max,pixelsOverSix:pixelsOver,pixels:want.width*want.height});
      }
      if(!baseline)pictures.set(`${profile}-${frame}`,got.decoded);
      else if(!baselineOnly){
        for(const reference of ['full','full-core']){
        const want=pictures.get(`${reference}-${frame}`),max=[0,0,0,0];let pixelsOver=0;
        assert.equal(got.decoded.width,want.width);assert.equal(got.decoded.height,want.height);
        for(let p=0;p<want.width*want.height;p++){let worst=0;for(let ch=0;ch<4;ch++){const d=Math.abs(want.pixels[p*4+ch]-got.decoded.pixels[p*4+ch]);max[ch]=Math.max(max[ch],d);worst=Math.max(worst,d);}if(worst>2)pixelsOver++;}
        differences.push({reference,frame,maxChannelDifference:max,pixelsOverTwo:pixelsOver});
        }
      }
    }
    if(baseline&&breakMotion)assert(await c.evaluate('sack.renderer.motionMutations>0'),'the negative control did not change motion');
    if(entry.recovery&&(baseline||modelsOnly)&&!breakMotion){
      const before=await c.evaluate('sack.inspect();sack.snapshotText');
      await c.evaluate('sack.renderer.device.destroy();true');
      const end=Date.now()+20000;let recovered;
      do{recovered=await c.evaluate('({stopped:sack.stopped,count:sack.recoveries.length,models:sack.modelReports.size,basic:sack.renderer.lastSubmittedFrame?.basic,problems:sack.problems})');if(recovered.count===1&&recovered.models===5&&recovered.basic)break;if(recovered.stopped)break;await new Promise(r=>setTimeout(r,60));}while(Date.now()<end);
      assert(!recovered.stopped&&recovered.count===1&&recovered.models===5&&recovered.basic,'models did not return after device loss: '+JSON.stringify(recovered));
      assert.equal(await c.evaluate('sack.inspect();sack.snapshotText'),before,'device recovery advanced the live world');
      const got=await screenshot(c,entry.name+'-recovered');reports.push({recovered:true,picture:got.picture,...recovered});
    }
    await c.evaluate('sack.close()');
  }
  const passed=differences.filter(d=>d.reference==='full-core').every(d=>d.pixelsOverTwo===0)&&differences.filter(d=>d.reference==='desktop').every(d=>d.pixelsOverSix*1000<=d.pixels);
  const result={name:entry.name,status:passed?'PASS':'FAIL',mode:baselineOnly?'baseline execution':'pixel comparison',reports,differences};
  writeFileSync(join(output,entry.name+'-comparison.json'),JSON.stringify(result,null,2));
  assert(passed,'solid pictures differ beyond rounding with the same Film format: '+JSON.stringify(differences));
  return result;
}
try{
  for(const entry of cases){root=resolve(entry.delivery);let row;
    try{row=await withEdge(async c=>{
      await c.call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:2,mobile:true});
      await c.call('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5});
      if(entry.phone)return provePhone(c,{entry,base:`http://127.0.0.1:${server.address().port}/`,output,inspect,screenshot});
      if(entry.terrain)return proveGroundModes(c,{entry,base:`http://127.0.0.1:${server.address().port}/`,output,inspect,screenshot});
      if(entry.lateTerrain)return proveGroundLate(c,{entry,base:`http://127.0.0.1:${server.address().port}/`,output,inspect,screenshot});
      if(entry.captions)return proveCaptions(c,{entry,base:`http://127.0.0.1:${server.address().port}/`,output,inspect,screenshot});
      if(entry.compare)return compareSolids(c,entry);
      await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?mute&test-device=baseline`});
      const deadline=Date.now()+15000;let state;
      do{state=await c.evaluate(inspect);if(state.ready&&state.basic&&state.gamePicture&&(!entry.front||state.front===entry.front))break;if(state.stopped)break;await new Promise(r=>setTimeout(r,80));}while(Date.now()<deadline);
      if(entry.play){
        await c.call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:195,y:409,id:1}]});
        await new Promise(r=>setTimeout(r,80));
        await c.call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
        const end=Date.now()+15000;
        do{state=await c.evaluate(inspect);if(state.front==='Play'&&state.basic)break;if(state.stopped)break;await new Promise(r=>setTimeout(r,80));}while(Date.now()<end);
        assert.equal(state.front,'Play','touch did not reach gameplay');
      }
      assert.deepEqual(state.request,{requiredFeatures:[],requiredLimits:{}});
      assert.deepEqual(state.limits,{storageTextures:4,colourBytes:32,storageBuffers:8});
      assert.deepEqual(state.features.filter(f=>f!=='core-features-and-limits'),[]);
      healthy(state,c,entry.allowedProblems);
      await c.evaluate('sack.pagePaused=true;cancelAnimationFrame(sack.animation);sack.settled()');
      const got=await screenshot(c,entry.name+'-portrait');
      await c.evaluate('sack.close()');return {name:entry.name,status:'PASS',picture:got.picture,colours:got.colours,...state,resources:undefined};
    },{software});}catch(error){row={name:entry.name,status:'FAIL',why:error.message};}
    rows.push(row);writeFileSync(join(output,'phone.json'),JSON.stringify({method:modelsOnly?'Fresh muted Edge, ordinary device, 390x844 points, DPR 2, native animated-model and recovery comparison. Not a physical phone.':'Fresh muted Edge; phone flows use 390x844 and 844x390 points, DPR 3, touch, native safe-area emulation and frozen/active lifecycle with focus emulation. The test device requests default limits and no optional features. Not a physical phone.',servedFaults:[...servedFaults],rows},null,2));
    console.log(JSON.stringify({name:row.name,status:row.status,picture:row.picture,differences:row.differences,why:row.why}));
  }
}finally{await new Promise(r=>server.close(r));}
assert(rows.every(r=>r.status==='PASS'),'phone proof has failed cases');
