// Real WebGPU glyphs, bounded live preparation, input and an exact native replay of the same game.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {spawnSync} from 'node:child_process';
import {withEdge,decodePNG} from './edge.mjs';

const [delivery,nativeProgram,fontFile,folder='.scratch/glyph-proof']=process.argv.slice(2);
assert(delivery&&nativeProgram&&fontFile,'usage: node tools/web/glyph-prove.mjs DELIVERY NATIVE_EXE FONT.otf [OUTPUT] [--force-exact]');
const smallText=process.argv.includes('--small-text');
assert(!(smallText&&process.argv.includes('--force-exact')),'the small shaping fixture has no scheduling-budget control');
const root=resolve(delivery),out=resolve(folder),font=resolve(fontFile),native=resolve(nativeProgram);
mkdirSync(out,{recursive:true});let downloadBytes=0;
const server=createServer((req,res)=>{
  try{
    const path=resolve(root,new URL(req.url,'http://localhost').pathname.slice(1)||'index.html');
    if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
    const bytes=readFileSync(path);downloadBytes+=bytes.length;
    res.writeHead(200,{'Content-Type':{'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
  }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{
  const width=960,height=800;
  let png;
  const recorded=await withEdge(async c=>{
    await c.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
    await c.call('Page.addScriptToEvaluateOnNewDocument',{source:'Object.defineProperty(navigator,"getGamepads",{configurable:true,value:()=>[]});Object.defineProperty(navigator,"clipboard",{configurable:true,value:{readText(){throw Error("clipboard unavailable in this proof")},writeText(){throw Error("clipboard unavailable in this proof")}}})'});
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});
    await c.evaluate('new Promise((r,j)=>{const end=Date.now()+20000;const f=()=>window.sack?.ready?r():Date.now()>end?j(Error("glyph page did not start")):setTimeout(f,20);f()})');
    assert.equal(await c.evaluate(`sack.exports.sack_web_live_picture(sack.id,${process.argv.includes('--force-exact')?0:1})`),1);
    // Inspect only this fixture's GUI vertex uploads, without changing production rendering.
    await c.evaluate(`window.records=[];window.states=[];window.costs=[];window.ink=0;window.temporaryInk=0;window.fontAt=-1;window.atlasEvents=[];window.submitMs=0;window.textureBytes=0;
      const renderer=sack.renderer,submit=renderer.submit.bind(renderer),create=renderer.create.bind(renderer);
      renderer.create=(kind,words,data)=>{const start=performance.now();const result=create(kind,words,data);if(kind===2&&words[0]===1024)atlasEvents.push({width:words[0],height:words[1],ms:performance.now()-start});return result;};
      renderer.submit=(words,bytes)=>{let vertex=0,letters=0,temporary=0;const uploads=new Map();const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
        for(let at=0;at<words.length;){const op=words[at++],n=words[at++],w=words.subarray?words.subarray(at,at+n):words.slice(at,at+n);at+=n;
          if(op===2)textureBytes+=w[6];if(op===1)uploads.set(w[0],{offset:w[2],bytes:w[3]});
          if(op===10&&w[0]===1)vertex=w[1];
          if(op===15&&uploads.has(vertex)){const upload=uploads.get(vertex);for(let i=w[3];i<w[3]+w[1];i++){const index=upload.offset+(i*24+16)*4;if(index+4<=upload.offset+upload.bytes&&view.getFloat32(index,true)===1){letters++;if(view.getFloat32(index+12,true)===1)temporary++;}}}
        }window.ink=letters;window.temporaryInk=temporary;const start=performance.now();const result=submit(words,bytes);submitMs+=performance.now()-start;return result;};
      window.tick=async()=>{const font=sack.files.some(f=>f.path==='cjk.otf'),events=sack.queue.map(e=>({...e}));if(font)fontAt=records.length;
        records.push({font,events});atlasEvents=[];submitMs=0;textureBytes=0;const start=performance.now();sack.step();const ms=performance.now()-start;await sack.settled();sack.inspect();states.push(sack.snapshotText);
        costs.push({frame:records.length-1,ms,letters:ink,temporary:temporaryInk,atlas:atlasEvents,textureBytes,submitMs,basic:!!sack.renderer.lastSubmittedFrame?.basic});return JSON.parse(sack.snapshotText).world.resources;}`);
    const tick=()=>c.evaluate('tick()');
    let state,loadedAt=-1;
    for(let i=0;i<60;i++){state=await tick();if(state.loaded){loadedAt=i;break;}}
    assert(loadedAt>=0,'the supplied font never reached the game');
    const key=async(code,key,number)=>{await c.call('Input.dispatchKeyEvent',{type:'keyDown',code,key,windowsVirtualKeyCode:number});await c.call('Input.dispatchKeyEvent',{type:'keyUp',code,key,windowsVirtualKeyCode:number});};
    await key('Enter','Enter',13);await tick();
    const typed=smallText?'\u304b\u3099\u1112\u1161\u11ab\u1100\u1173\u11af':'AVATAR';
    if(smallText)assert(typed.length===8&&typed.normalize('NFC').length===3,'small fixture must type decomposed CJK bytes');
    await c.call('Input.insertText',{text:typed});state=await tick();
    assert.equal(state.name,typed,'input did not reach the live field');
    const deadline=Date.now()+90000;let fullAt=-1;
    for(let i=0;i<4000;i++){
      await tick();const {count,temporary}=await c.evaluate('({count:ink,temporary:temporaryInk})');
      if(count>=(smallText?6:3000)&&temporary===0){fullAt=await c.evaluate('records.length-1');break;}
      assert(Date.now()<deadline,`glyphs did not finish: ${count} ready`);
    }
    assert(fullAt>=0,'the fixture glyphs never appeared');
    for(let i=0;i<32;i++)await tick();
    assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(await c.evaluate('sack.renderer.errors'),[]);assert.deepEqual(c.errors,[]);
    await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');await c.evaluate('sack.renderer.presented');
    png=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,'edge.png'),png);
    const data=await c.evaluate('({frames:records,states,costs,fontAt,letters:ink,firstPictureMs:sack.renderer.firstGamePictureMs})');
    await c.evaluate('sack.close()');return {...data,loadedAt,fullAt};
  });
  if(smallText)assert.equal(recorded.letters,9,'six composed static and three decomposed typed characters must reach the GPU');
  const replay=join(out,'replay.json'),reference=join(out,'native');
  writeFileSync(replay,JSON.stringify({width,height,frames:recorded.frames}));
  const {states,frames,...timings}=recorded;writeFileSync(join(out,'timings.json'),JSON.stringify(timings));
  const made=spawnSync(native,[font,replay,reference],{windowsHide:true,encoding:'utf8',maxBuffer:8*1024*1024});
  assert.equal(made.status,0,made.stderr||made.stdout);
  const expectedStates=JSON.parse(readFileSync(join(reference,'states.json')));assert.equal(recorded.states.length,expectedStates.length);
  for(let i=0;i<recorded.states.length;i++)if(recorded.states[i]!==expectedStates[i]){
    writeFileSync(join(out,'actual-state.json'),recorded.states[i]);writeFileSync(join(out,'expected-state.json'),expectedStates[i]);
    throw Error(`native and live game states differ in frame ${i}; wrote the two states`);
  }
  assert.equal(recorded.letters,JSON.parse(readFileSync(join(reference,'letters.json'))),'some letters never reached the GPU');
  const a=decodePNG(png),b=decodePNG(readFileSync(join(reference,'final.png')));assert.deepEqual([a.width,a.height],[b.width,b.height]);
  let changed=0,maxDelta=0;for(let i=0;i<a.pixels.length;i+=4){let delta=0;for(let k=0;k<4;k++)delta=Math.max(delta,Math.abs(a.pixels[i+k]-b.pixels[i+k]));maxDelta=Math.max(maxDelta,delta);if(delta>0)changed++;}
  assert.equal(changed,0,`${changed} pixels differ from the complete native picture, maximum ${maxDelta}`);
  const cold=recorded.costs.filter(s=>s.frame>recorded.loadedAt+1&&s.frame<recorded.fullAt-1&&s.basic).map(s=>s.ms).sort((a,b)=>a-b);
  if(!smallText)assert(cold.length>10,'this did not exercise gradual preparation; --force-exact must fail');
  const median=cold[Math.floor(cold.length/2)]??0,p95=cold[Math.floor(cold.length*.95)]??0;
  if(!smallText)assert(median<12&&p95<25,`live frames stalled while glyphs arrived: median ${median}, p95 ${p95}`);
  const proof={status:'PASS',fixture:smallText?'CJK shaping and original typed bytes':'large live glyphs',glyphs:smallText?6:3000,frames:recorded.frames.length,states:recorded.states.length,letters:recorded.letters,pixels:a.width*a.height,changed,maxDelta,downloadBytes,firstPictureMs:recorded.firstPictureMs,loadedAt:recorded.loadedAt,fullAt:recorded.fullAt,cold:smallText?null:{samples:cold.length,medianMs:median,p95Ms:p95,maxMs:cold.at(-1)},limits:'Headless Edge, one fresh private profile, no clipboard or physical input device. Font parse/arrival frame and asynchronous GPU waits are excluded from the per-frame CPU glyph-preparation measurement.'};
  writeFileSync(join(out,'proof.json'),JSON.stringify(proof,null,2));console.log(JSON.stringify(proof));
}finally{await new Promise(r=>server.close(r));}
