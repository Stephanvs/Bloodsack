// Actual browser composition, plain-text paste and mobile text focus, replayed natively without a window or sound.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {spawnSync} from 'node:child_process';
import {withEdge,decodePNG} from './edge.mjs';

const [delivery,executable,folder='.scratch/text-proof']=process.argv.slice(2);
assert(delivery&&executable,'usage: node tools/web/text-prove.mjs DELIVERY NATIVE_EXE [OUTPUT] [--omit-composition] [--omit-paste] [--omit-focus] [--omit-range] [--omit-caret]');
const root=resolve(delivery),out=resolve(folder),nativeExe=resolve(executable);
mkdirSync(out,{recursive:true});
const server=createServer((req,res)=>{
  try{
    const name=new URL(req.url,'http://localhost').pathname.slice(1)||'index.html',path=resolve(root,name);
    if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
    let bytes=readFileSync(path);
    if(name==='host.mjs'){
      let source=bytes.toString();
      for(const [flag,before,after] of [
        ['--omit-composition',"this.host.send({kind:'composition',text:this.preview});",''],
        ['--omit-paste',"this.commit(e.clipboardData?.getData('text/plain')||'');","this.commit('');"],
        ['--omit-focus','this.element.focus({preventScroll:true});',''],
        ['--omit-range',"this.host.send({kind:'compositionrange',start,length});",''],
        ['--omit-caret','where.x*r.width','0*r.width']
      ])if(process.argv.includes(flag)){assert(source.includes(before),flag);source=source.replaceAll(before,after);}
      bytes=Buffer.from(source);
    }
    res.writeHead(200,{'Content-Type':{'.html':'text/html','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json'}[extname(path)]||'application/octet-stream','Cache-Control':'no-store'}).end(bytes);
  }catch{res.writeHead(404).end();}
});

function native(run,name){
  const record=join(out,`${name}.json`),place=join(out,`${name}-native`);writeFileSync(record,JSON.stringify(run));
  const made=spawnSync(nativeExe,[record,place],{encoding:'utf8',windowsHide:true,maxBuffer:4*1024*1024});
  assert.equal(made.status,0,made.stderr||made.stdout);
  return {place,states:JSON.parse(readFileSync(join(place,'states.json'))),places:JSON.parse(readFileSync(join(place,'places.json')))};
}
function compare(bytes,want,name){
  const a=decodePNG(bytes),b=decodePNG(want);assert.deepEqual([a.width,a.height],[b.width,b.height]);
  let changed=0,maxDelta=0;for(let p=0;p<a.pixels.length;p+=4){let d=0;for(let c=0;c<4;c++)d=Math.max(d,Math.abs(a.pixels[p+c]-b.pixels[p+c]));maxDelta=Math.max(maxDelta,d);if(d>0)changed++;}
  assert.equal(changed,0,`${name}: ${changed} pixels differ,max${maxDelta}`);return {pixels:a.width*a.height,changed,maxDelta};
}
await new Promise(r=>server.listen(0,'127.0.0.1',r));const url=`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`;
const results=[];
try{
  for(const mobile of [false,true]){
    const name=mobile?'phone':'desktop',width=mobile?390:640,height=mobile?844:360,density=mobile?2:1;
    const layout=native({width,height,density,frames:[[],[]],captures:[]},`${name}-layout`).places.at(-1);
    const pictures=[];
    const recorded=await withEdge(async c=>{
      await c.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:density,mobile,screenWidth:width,screenHeight:height});
      if(mobile)await c.call('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5});
      // No test reads or writes the owner's clipboard. Paste below supplies only its event's local DataTransfer.
      await c.call('Page.addScriptToEvaluateOnNewDocument',{source:'Object.defineProperty(navigator,"clipboard",{configurable:true,value:{readText(){throw Error("test clipboard access")},writeText(){throw Error("test clipboard access")}}})'});
      await c.call('Page.navigate',{url});
      await c.evaluate('new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>window.sack?.ready?r():Date.now()>end?j(Error(document.querySelector("#message-text")?.textContent)):setTimeout(f,20);f()})');
      // Manual functional replay gives already-started compilation time before the next game frame.
      // Production presentation stays non-blocking; this is not a startup timing measurement.
      await c.evaluate('window.framesTaken=[];window.statesTaken=[];window.tick=async()=>{await Promise.all([...(sack.renderer.pipelineCache?.values()||[])].map(ticket=>ticket.finished));framesTaken.push(sack.queue.map(e=>({...e})));sack.step();await sack.settled();sack.inspect();statesTaken.push(sack.snapshotText);return statesTaken.length-1}');
      const tick=()=>c.evaluate('tick()');
      const state=()=>c.evaluate('sack.inspect().world.resources');
      const key=async(code,key,virtual,modifiers=0)=>{await c.call('Input.dispatchKeyEvent',{type:'keyDown',code,key,windowsVirtualKeyCode:virtual,modifiers});await c.call('Input.dispatchKeyEvent',{type:'keyUp',code,key,windowsVirtualKeyCode:virtual});};
      const capture=async()=>{
        const index=await c.evaluate('statesTaken.length-1');await c.evaluate('sack.renderer.device.queue.onSubmittedWorkDone()');await c.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
        const anchor=await c.evaluate('(()=>{const e=sack.textInput.element,c=sack.canvas,r=e.getBoundingClientRect(),v=c.getBoundingClientRect();return [(r.left-v.left)*c.width/v.width,(r.top-v.top)*c.height/v.height,r.width*c.width/v.width,r.height*c.height/v.height]})()');
        const bytes=Buffer.from((await c.call('Page.captureScreenshot',{format:'png'})).data,'base64');writeFileSync(join(out,`${name}-${index}-edge.png`),bytes);pictures.push({index,bytes,anchor,editing:await c.evaluate('!!sack.windowRequest.typing')});
      };
      await tick();await tick();
      if(mobile){
        await c.call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:layout[0]/density,y:layout[1]/density,id:3}]});await tick();
        await c.call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await tick();
      }else{await key('Enter','Enter',13);await tick();}
      await tick();
      assert.equal(await c.evaluate('document.activeElement===sack.textInput.element && sack.textInput.element.inputMode==="text" && !sack.textInput.element.readOnly'),true,`${name}: a real browser text input must have focus`);
      assert.equal(await c.evaluate('sack.textInput.element.getAttribute("aria-label")'),'Name');
      const ax=(await c.call('Accessibility.getFullAXTree')).nodes;assert(ax.some(n=>n.role?.value==='textbox'&&n.name?.value==='Name'),`${name}: field is absent from the accessibility tree`);
      await c.call('Input.imeSetComposition',{text:'e',selectionStart:1,selectionEnd:1});await tick();
      assert.equal((await state()).name,'');assert.equal((await state()).ui.state.edit.compose,'e','composition preview must reach the GUI');
      await c.call('Input.imeSetComposition',{text:'é',selectionStart:2,selectionEnd:2});await tick();
      assert.equal((await state()).name,'');assert.equal((await state()).ui.state.edit.compose,'é','updated composition preview must reach the GUI');await capture();
      await c.call('Input.insertText',{text:'é'});await tick();
      assert.equal((await state()).name,'é','IME commit must insert once');assert.equal((await state()).changes,1);assert.equal((await state()).ui.state.edit.compose,'','a commit must clear its preview');
      await c.call('Input.insertText',{text:'ab'});await tick();assert.equal((await state()).name,'éab');
      for(const e of [
        {type:'keyDown',code:'ControlLeft',key:'Control',windowsVirtualKeyCode:17,modifiers:2},
        {type:'keyDown',code:'KeyA',key:'a',windowsVirtualKeyCode:65,modifiers:2},
        {type:'keyUp',code:'KeyA',key:'a',windowsVirtualKeyCode:65,modifiers:2},
        {type:'keyUp',code:'ControlLeft',key:'Control',windowsVirtualKeyCode:17}
      ])await c.call('Input.dispatchKeyEvent',e);
      await tick();
      await c.call('Input.imeSetComposition',{text:'ébx',selectionStart:2,selectionEnd:3});await tick();
      assert.equal((await state()).name,'éab','selected committed text stays untouched during preview');
      assert.deepEqual((await state()).ui.state.edit.clause,{start:3,end:4},'DOM selected text must become one scalar clause');await capture();
      await c.evaluate('(()=>{const i=sack.textInput.element,at=i.value.lastIndexOf(sack.textInput.preview);i.setSelectionRange(at,at+1)})();new Promise(r=>setTimeout(r,0))');await tick();
      assert.deepEqual((await state()).ui.state.edit.clause,{start:0,end:3},'a selection-only change must highlight the whole combining grapheme');await capture();
      await c.call('Input.imeSetComposition',{text:'',selectionStart:0,selectionEnd:0});await tick();
      assert.equal((await state()).name,'éab','cancel restores the original selected text');
      // The complete modifier chord and its replacement fit in one native frame.
      for(const e of [
        {type:'keyDown',code:'ControlLeft',key:'Control',windowsVirtualKeyCode:17,modifiers:2},
        {type:'keyDown',code:'KeyA',key:'a',windowsVirtualKeyCode:65,modifiers:2},
        {type:'keyUp',code:'KeyA',key:'a',windowsVirtualKeyCode:65,modifiers:2},
        {type:'keyUp',code:'ControlLeft',key:'Control',windowsVirtualKeyCode:17}
      ])await c.call('Input.dispatchKeyEvent',e);
      await c.call('Input.insertText',{text:'Z'});await tick();assert.equal((await state()).name,'Z');await capture();
      await c.evaluate('const paste=new DataTransfer();paste.setData("text/plain","Zoë\\n<&");sack.textInput.element.dispatchEvent(new ClipboardEvent("paste",{bubbles:true,cancelable:true,clipboardData:paste}))');
      await tick();assert.equal((await state()).name,'ZZoë <&','paste must use the event plain text once');await capture();
      if(mobile)await c.evaluate('sack.textInput.element.dispatchEvent(new InputEvent("beforeinput",{bubbles:true,cancelable:true,inputType:"deleteContentBackward"}))');
      else await key('Backspace','Backspace',8);
      await tick();assert.equal((await state()).name,'ZZoë <');
      await c.call('Input.imeSetComposition',{text:'u',selectionStart:1,selectionEnd:1});await tick();
      assert.equal((await state()).ui.state.edit.compose,'u');
      await c.call('Input.imeSetComposition',{text:'',selectionStart:0,selectionEnd:0});await tick();
      assert.equal((await state()).name,'ZZoë <','cancelling composition must preserve committed text');assert.equal((await state()).ui.state.edit.compose,'');
      await key('Enter','Enter',13);await tick();
      assert.equal(await c.evaluate('!sack.windowRequest.typing && document.activeElement===sack.canvas && sack.textInput.element.readOnly'),true,'ending a field must return control and close text input');await capture();
      assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(await c.evaluate('sack.renderer.errors'),[]);assert.deepEqual(c.errors,[]);
      const data=await c.evaluate('({frames:framesTaken,states:statesTaken})');await c.evaluate('sack.close()');
      return data;
    });
    const expected=native({width,height,density,frames:recorded.frames,captures:pictures.map(p=>p.index)},name);
    assert.deepEqual(recorded.states,expected.states,`${name}: raw state dumps differ from native, including integer identities`);
    for(const p of pictures.filter(p=>p.editing))for(let k=0;k<4;k++)assert(Math.abs(p.anchor[k]-expected.places[p.index][k+4])<.1,`${name} frame${p.index}: candidate rectangle ${p.anchor} differs from painted caret ${expected.places[p.index].slice(4)}`);
    const images=pictures.map(p=>({frame:p.index,...compare(p.bytes,readFileSync(join(expected.place,`${p.index}.png`)),`${name} frame${p.index}`)}));
    results.push({name,frames:recorded.frames.length,states:recorded.states.length,images,realTextarea:true,inputMethod:true,eventPaste:true,selectedClauses:true,caretAnchors:pictures.filter(p=>p.editing).length});
  }
  const proof={status:'PASS',results,limits:'Mobile emulation proves editable focus and inputmode, not a physical phone keyboard. Paste uses a local event DataTransfer, never the system clipboard.'};
  writeFileSync(join(out,'text.json'),JSON.stringify(proof,null,2));console.log(JSON.stringify(proof,null,2));
}finally{await new Promise(r=>server.close(r));}
