// Actual caption Painter geometry and pixels, with ordinary pages and visible phone controls.
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';

const install=`(()=>{
  const r=sack.renderer,submit=r.submit.bind(r),buffers=new Map();
  r.submit=(words,bytes)=>{
    let pipeline='',buffer=0,pass=null,last=null;
    for(let at=0;at<words.length;){const op=words[at++],n=words[at++],w=words.subarray(at,at+n);at+=n;
      if(op===1){const data=Array.from(new Float32Array(bytes.buffer,bytes.byteOffset+w[2],w[3]/4));let b=buffers.get(w[0])||[];for(let i=0;i<data.length;i++)b[w[1]/4+i]=data[i];buffers.set(w[0],b);}
      if(op===5){pass={quads:[]};pipeline='';buffer=0;}
      if(op===7)pipeline=r.object(w[0],5).vs.entry;
      if(op===10)buffer=w[1];
      if(op===15&&pipeline==='screen_vs'){
        const b=buffers.get(buffer);if(!b)throw Error('caption audit missed the actual vertex upload');
        for(let i=w[3];i<w[3]+w[1];i++)pass.quads.push(b.slice(i*24,(i+1)*24));
      }
      if(op===6){if(pass?.quads.length)last=pass;pass=null;}
    }
    if(!r.discardNext&&last)globalThis.captionProof=last;
    return submit(words,bytes);
  };
})()`;

export async function proveCaptions(c,{entry,base,output,inspect,screenshot}){
  const width=entry.width||1280,height=entry.height||720,density=entry.density||1,mobile=density>1,pictures=[],reports=[];
  c.timeoutMs=45000;
  await c.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:density,mobile});
  await c.call('Emulation.setTouchEmulationEnabled',{enabled:mobile,maxTouchPoints:5});
  await c.call('Page.navigate',{url:base+'?manual&mute'});
  const end=Date.now()+25000;let s;
  do{s=await c.evaluate(inspect);if(s.ready||s.stopped)break;await new Promise(r=>setTimeout(r,40));}while(Date.now()<end);
  assert(s.ready&&!s.stopped,'caption fixture did not start: '+JSON.stringify(s));
  const insets=mobile?{top:24,right:9,bottom:21,left:7}:{top:0,right:0,bottom:0,left:0};
  const protocol=await(await fetch(`http://${new URL(c.ws.url).host}/json/protocol`)).json();
  const safe=protocol.domains.find(d=>d.domain==='Emulation').commands.find(x=>/setSafeAreaInsets/.test(x.name));
  if(safe)await c.call('Emulation.'+safe.name,{insets});
  else await c.evaluate(`(()=>{for(const style of document.querySelectorAll('style'))style.textContent=style.textContent.replace(/env\(safe-area-inset-(top|right|bottom|left)\)/g,'var(--caption-safe-$1,0px)');for(const [side,n] of Object.entries(${JSON.stringify(insets)}))document.documentElement.style.setProperty('--caption-safe-'+side,n+'px');})()`);
  await c.evaluate("document.querySelector('#page-menu').style.visibility='hidden';document.querySelector('#status').style.display='none';sack.canvas.focus();sack.pollPads=()=>{};");
  await c.evaluate(install);
  const advance=async(ns='16666667')=>{
    await c.evaluate(`sack.step(${ns}n);sack.settled()`);s=await c.evaluate(inspect);
    assert(!s.stopped,JSON.stringify(s));assert.deepEqual(s.problems,[]);assert.deepEqual(s.gpu,[]);assert.deepEqual(c.errors,[]);
    return s;
  };
  async function until(page){const deadline=Date.now()+30000;for(;;){s=await advance();if(s.basic&&s.front===page)return s;assert(Date.now()<deadline,'caption page did not reach '+page+': '+JSON.stringify(s));await new Promise(r=>setTimeout(r,30));}}
  async function key(code){const named=['Enter','Escape'].includes(code);for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,key:named?code:code.toLowerCase(),code:named?code:'Key'+code,windowsVirtualKeyCode:code==='Enter'?13:code==='Escape'?27:code.charCodeAt(0)});}
  async function touch(){
    if(!mobile)return;
    const r=await c.evaluate('(()=>{const r=sack.canvas.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};})()');
    await c.call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:r.x+r.width/2,y:r.y+r.height/2,id:1}]});await advance();
    await c.call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await advance();
  }
  const geometry=()=>c.evaluate(`(()=>{const q=captionProof.quads,r=sack.canvas.getBoundingClientRect();return {image:q.filter(x=>x[16]===2).map(x=>x.slice(0,4)),boxes:q.filter(x=>x[16]===0).map(x=>x.slice(0,4)),letters:q.filter(x=>x[16]===1).map(x=>x.slice(0,4)),bottom:sack.captionBottom||0,canvas:[sack.canvas.width,sack.canvas.height],rect:{x:r.x,y:r.y,width:r.width,height:r.height},controls:(sack.thumbElements||[]).filter(n=>!n.hidden).map(n=>{const b=n.getBoundingClientRect(),style=getComputedStyle(n),range=document.createRange();range.selectNodeContents(n);return {x:b.x,y:b.y,width:b.width,height:b.height,text:n.textContent,title:n.title,font:parseFloat(style.fontSize),whiteSpace:style.whiteSpace,lines:range.getClientRects().length};})};})()`);
  function ink(g){
    assert(g.letters.length>10,'caption letters were not submitted');
    assert(Math.max(...g.letters.map(r=>r[3]))>=40*density,'caption glyphs lost the requested doubled size');
    assert(g.letters.every(r=>r[1]>=0&&r[1]+r[3]<=g.canvas[1]-g.bottom+1),'caption glyphs overlap thumb controls');
  }
  function full(g){assert.deepEqual(g.image,[[0,0,...g.canvas]],'caption plate scaled or moved the full picture');}
  async function capture(label){const g=await geometry(),got=await screenshot(c,entry.name+'-'+label,3);pictures.push(got.picture);reports.push({label,...g});writeFileSync(join(output,entry.name+'-captions.json'),JSON.stringify({name:entry.name,status:'INCOMPLETE',reports,pictures},null,2));return g;}
  await until('Title');await advance();
  const title=await capture('title');full(title);ink(title);
  assert(title.rect.x>=insets.left&&title.rect.y>=insets.top);
  assert(title.rect.x+title.rect.width<=width-insets.right+.1&&title.rect.y+title.rect.height<=height-insets.bottom+.1);
  await key('Enter');await until('Play');await advance();
  await touch();
  const plate=await capture('plate');full(plate);ink(plate);assert.equal(plate.boxes.length,1);
  assert(Math.abs(plate.boxes[0][0]+plate.boxes[0][2]/2-plate.canvas[0]/2)<=1,'caption plate is not centred');
  if(!mobile||width>height)assert(plate.boxes[0][2]<plate.canvas[0]*.95,'short caption still spans the full width');
  if(mobile){assert.equal(plate.controls.length,6);assert(plate.bottom>0);assert(plate.boxes[0][1]+plate.boxes[0][3]<=plate.canvas[1]-plate.bottom+1);}
  if(mobile){
    const recover=plate.controls.find(n=>n.title==='Recover'),long=plate.controls.find(n=>n.title==='Recover abandoned vehicle');
    assert(recover&&recover.text==='Recover'&&recover.font>=10&&recover.font<14,'Recover did not shrink before abbreviating');
    assert(long&&long.text==='RAV','a long round action did not use its initials');
    for(const n of [recover,long])assert(n.whiteSpace==='nowrap'&&n.lines===1,'round action wrapped its name');
  }
  await key('C');await advance();for(let i=0;i<4;i++)await advance('1000000000');
  await touch();const quiet=await capture('quiet');full(quiet);assert.deepEqual(quiet.boxes,[]);assert.deepEqual(quiet.letters,[]);
  await key('B');await advance();await key('C');await advance();await advance();
  await touch();const band=await capture('band');ink(band);assert.equal(band.image.length,1);assert(band.image[0][3]<band.canvas[1]);
  if(mobile)assert.equal(band.controls.length,6);
  const aspect=band.canvas[0]/band.canvas[1];
  assert(Math.abs(band.image[0][2]-band.image[0][3]*aspect)<=1+aspect,'reserved picture changed aspect beyond whole-pixel rounding');
  await key('B');await advance();await advance();await key('Escape');await until('Pause');await advance();
  const pause=await capture('pause');full(pause);ink(pause);
  await c.evaluate('sack.close()');
  const result={name:entry.name,status:'PASS',safeArea:safe?'Edge '+safe.name:'injected CSS environment values',reports,pictures};
  writeFileSync(join(output,entry.name+'-captions.json'),JSON.stringify(result,null,2));
  return result;
}
