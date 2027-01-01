// Actual downloads and file-input imports in a disposable Edge profile. No owner files are read.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {existsSync,readFileSync,writeFileSync,mkdirSync,mkdtempSync} from 'node:fs';
import {resolve,join,extname,sep} from 'node:path';
import {withEdge} from './edge.mjs';

const root=resolve(process.argv[2]||'build/web/swarm'),out=resolve(process.argv[3]||'.scratch/saves-proof');mkdirSync(out,{recursive:true});
const run=mkdtempSync(join(out,'run-')),downloads=join(run,'downloads');mkdirSync(downloads);
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const entries=[{key:'best',text:'123'},{key:'names',text:'{"name":"Zoë\\n<&","id":9007199254740993}'}];
const server=createServer((req,res)=>{
  try{
    const name=new URL(req.url,'http://localhost').pathname.slice(1)||'index.html',path=resolve(root,name);
    if(!path.startsWith(root+sep)){res.writeHead(403).end();return;}
    let bytes=readFileSync(path);
    for(const [flag,file,before,after] of [
      ['--omit-export','index.html','link.click();',''],
      ['--omit-storage','host.mjs','await this.gameStore.write(entries,null);','void 0;'],
      ['--omit-game-check','host.mjs',"if(file.game!==game)throw Error('This save file belongs to another game.');",'']
    ])if(name===file&&process.argv.includes(flag)){const source=bytes.toString();assert(source.includes(before),flag);bytes=Buffer.from(source.replaceAll(before,after));}
    res.setHeader('content-type',extname(path)==='.wasm'?'application/wasm':extname(path)==='.mjs'?'text/javascript':'text/html');res.end(bytes);
  }catch{res.writeHead(404).end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{
  const proof=await withEdge(async c=>{
    await c.call('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:downloads});
    await c.call('Page.navigate',{url:`http://127.0.0.1:${server.address().port}/?manual&mute&seed=1`});
    await c.evaluate('new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>window.sack?.ready?r():Date.now()>end?j(Error("game did not open")):setTimeout(f,20);f()})');
    const key=async(code,key,virtual,modifiers=0)=>{
      for(const type of ['keyDown','keyUp'])await c.call('Input.dispatchKeyEvent',{type,code,key,windowsVirtualKeyCode:virtual,modifiers,...(type==='keyDown'&&key==='Enter'?{text:'\r'}:{})});
    };
    const menu=async()=>{await key('Escape','Escape',27,8);assert.equal(await c.evaluate('document.activeElement.id'),'page-menu');await key('Enter','Enter',13);assert.equal(await c.evaluate('document.querySelector("#page-menu").getAttribute("aria-expanded")'),'true');};
    const choose=async file=>{const doc=await c.call('DOM.getDocument');const {nodeId}=await c.call('DOM.querySelector',{nodeId:doc.root.nodeId,selector:'#save-file'});await c.call('DOM.setFileInputFiles',{nodeId,files:[file]});};
    const note=()=>c.evaluate('document.querySelector("#save-note").textContent');
    await c.evaluate(`sack.save(${JSON.stringify(entries)})`);await menu();
    await key('Tab','Tab',9,8);await key('Tab','Tab',9,8);assert.equal(await c.evaluate('document.activeElement.id'),'export-save','export must be reachable by keyboard');
    const ax=(await c.call('Accessibility.getFullAXTree')).nodes;
    for(const label of ['Export save','Import save and restart'])assert(ax.some(n=>n.role?.value==='button'&&n.name?.value===label),`${label} must be accessible`);
    await key('Enter','Enter',13);
    const game=await c.evaluate('sack.name'),file=join(downloads,`${game}-save.json`),deadline=Date.now()+4000;
    while(!existsSync(file)&&Date.now()<deadline)await wait(20);
    assert(existsSync(file),'export must download a real file');const exported=readFileSync(file,'utf8');assert.deepEqual(JSON.parse(exported).entries,entries);
    await c.evaluate('sack.save([{key:"best",text:"7"},{key:"extra",text:"replace me"}]);window.beforeImport=sack;void 0');
    await choose(file);
    await c.evaluate('new Promise((r,j)=>{const end=Date.now()+14000;const f=()=>sack!==beforeImport&&sack.ready?r():Date.now()>end?j(Error("import did not restart the game")):setTimeout(f,20);f()})');
    assert.equal(await c.evaluate('beforeImport.stopped'),true);
    const after=await c.evaluate('({best:sack.inspect().world.resources.score.best,entries:[...sack.saved].map(([key,text])=>({key,text}))})');
    assert.equal(after.best,123,'the unchanged game must read the imported high score on restart');assert.deepEqual(after.entries,entries,'import replaces all of this game saved keys');
    await menu();await c.evaluate('(async()=>{window.beforeRejected=sack;await sack.persistence;window.beforeSave=JSON.stringify((await sack.gameStore.read()).entries);})()');
    async function rejects(file,words){
      await choose(file);
      await c.evaluate(`new Promise((r,j)=>{const end=Date.now()+4000;const f=()=>sack!==beforeRejected||document.querySelector('#save-note').textContent.includes(${JSON.stringify(words)})?r():Date.now()>end?j(Error('import result did not arrive')):setTimeout(f,10);f()})`);
      assert.equal(await c.evaluate('sack===beforeRejected'),true,'a refused file must not restart the current game');
      assert((await note()).includes(words));assert.equal(await c.evaluate('sack.gameStore.read().then(d=>JSON.stringify(d.entries)===beforeSave)'),true,'a refused file must keep the stored save');
      assert.equal(await c.evaluate('document.activeElement.id'),'import-save');
    }
    const other=join(run,'another-game.json');writeFileSync(other,JSON.stringify({...JSON.parse(exported),game:'another game'}));await rejects(other,'another game');
    const bad=join(run,'broken.json');writeFileSync(bad,'{');await rejects(bad,'JSON');
    await c.evaluate('sack.gameStore.write=()=>{throw Error("test quota")};void 0');await rejects(file,'unchanged');
    const doc=await c.call('DOM.getDocument'),{nodeId}=await c.call('DOM.querySelector',{nodeId:doc.root.nodeId,selector:'#save-note'});
    const status=(await c.call('Accessibility.getPartialAXTree',{nodeId})).nodes;assert(status.some(n=>n.role?.value==='status'),'import errors must have a status role');
    assert.deepEqual(await c.evaluate('sack.problems'),[]);assert.deepEqual(c.errors,[]);await c.evaluate('sack.close()');
    return {status:'PASS',game,exportBytes:Buffer.byteLength(exported),entries:entries.length,gameBest:after.best,keyboardExport:true,validImports:1,rejectedImports:['another game','malformed JSON','storage quota'],limits:'Fresh disposable profile, local proof files only; importing restarts the game and replaces its saved key/value strings.'};
  });
  writeFileSync(join(out,'saves.json'),JSON.stringify(proof,null,2));console.log(JSON.stringify(proof,null,2));
}finally{await new Promise(r=>server.close(r));}
