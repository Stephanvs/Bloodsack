// Tests game haptics only with in-page simulated actuators. No owner's hardware is touched.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';

const root=resolve(process.argv[2]||'build/web/web_rumble_check'),out=resolve(process.argv[3]||'.scratch/rumble-proof');mkdirSync(out,{recursive:true});
const server=createServer((req,res)=>{
  try{
    const name=new URL(req.url,'http://localhost').pathname.slice(1)||'index.html',path=resolve(root,name);
    if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
    let bytes=readFileSync(path);
    if(name==='host.mjs'){
      let source=bytes.toString();
      for(const [flag,before,after] of [
        ['--omit-rumble','else if (kind === 14) this.rumble(JSON.parse(text));',''],
        ['--swap-motors','strongMagnitude:low,weakMagnitude:high','strongMagnitude:high,weakMagnitude:low'],
        ['--omit-stop','stopRumbles(number) {','stopRumbles(number) { return;']
      ])if(process.argv.includes(flag)){assert(source.includes(before),flag);source=source.replaceAll(before,after);}
      bytes=Buffer.from(source);
    }
    res.setHeader('content-type',extname(path)==='.wasm'?'application/wasm':extname(path)==='.mjs'?'text/javascript':'text/html');res.end(bytes);
  }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{
  const proof=await withEdge(async c=>{
    await c.call('Page.addScriptToEvaluateOnNewDocument',{source:`
      window.hapticCalls=[];window.hapticEnds=[];
      const makePad=index=>({index,connected:true,axes:[0,0,0,0],buttons:Array.from({length:16},()=>({pressed:false})),vibrationActuator:{
        playEffect:(kind,how)=>{hapticCalls.push({pad:index+1,kind,...how});return new Promise(resolve=>hapticEnds.push(resolve));},
        reset:()=>{hapticCalls.push({pad:index+1,reset:true});return Promise.resolve();}
      }});
      window.fakePads=[makePad(0),makePad(1)];Object.defineProperty(navigator,'getGamepads',{configurable:true,value:()=>fakePads});
    `});
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute`});
    await c.evaluate('new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>window.sack?.ready?r():Date.now()>end?j(Error("game did not open")):setTimeout(f,20);f()})');
    const tick=()=>c.evaluate('(async()=>{sack.step();await sack.settled();sack.inspect();})()');
    const key=async letter=>{
      for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,code:`Key${letter}`,key:letter.toLowerCase(),windowsVirtualKeyCode:letter.charCodeAt(0)});
      await tick();
    };
    await tick();await c.evaluate('fakePads[1].buttons[9].pressed=true');await tick();await c.evaluate('fakePads[1].buttons[9].pressed=false');await tick();
    await key('A');
    assert.deepEqual(await c.evaluate('hapticCalls'),[1,2].map(pad=>({pad,kind:'dual-rumble',startDelay:0,duration:5000,strongMagnitude:.25,weakMagnitude:.75})),'game output must reach both simulated motors');
    await key('B');assert.deepEqual(await c.evaluate('hapticCalls.at(-1)'),{pad:2,kind:'dual-rumble',startDelay:0,duration:400,strongMagnitude:0,weakMagnitude:.5},'the first player owns pad two');
    await key('C');assert.deepEqual(await c.evaluate('hapticCalls.slice(-2)'),[{pad:1,reset:true},{pad:2,reset:true}],'zero duration stops both pads');
    await key('A');await c.evaluate('fakePads[0]=null');await tick();assert.deepEqual(await c.evaluate('hapticCalls.at(-1)'),{pad:1,reset:true},'disconnect stops only that pad');
    await c.evaluate('sack.pauseForPage()');assert.deepEqual(await c.evaluate('hapticCalls.at(-1)'),{pad:2,reset:true},'page controls stop the remaining pad');
    await c.evaluate('document.querySelector("#page-menu").focus();sack.canvas.focus()');await key('A');
    assert.equal(await c.evaluate('sack.rumbling.size'),1);await c.evaluate('sack.close()');assert.deepEqual(await c.evaluate('hapticCalls.at(-1)'),{pad:2,reset:true},'closing stops the game effect');
    assert.deepEqual(c.errors,[]);assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(await c.evaluate('sack.renderer.errors'),[]);
    return {status:'PASS',requests:await c.evaluate('sack.snapshot.world.resources.shakes'),calls:await c.evaluate('hapticCalls'),limits:'Simulated dual actuators in a fresh headless Edge profile; physical gamepad hardware is unproven.'};
  });
  writeFileSync(join(out,'rumble.json'),JSON.stringify(proof,null,2));console.log(JSON.stringify(proof,null,2));
}finally{await new Promise(r=>server.close(r));}
