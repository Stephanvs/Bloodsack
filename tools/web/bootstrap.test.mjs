import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const html=readFileSync(new URL('../../engine/web/index.html',import.meta.url),'utf8');
function page(loadHost){
  const nodes=new Map(),timers=[],state={reloads:0};
  const document={querySelector:id=>{
    if(!nodes.has(id))nodes.set(id,{hidden:id==='#message',textContent:'',dataset:{},files:[],handlers:{},addEventListener(name,fn){this.handlers[name]=fn;},setAttribute(){},replaceChildren(){},focus(){}});
    return nodes.get(id);
  }};
  const match=/<script([^>]*)>([\s\S]*?)<\/script>/.exec(html);
  let script=match[2].replace("import { Host } from './host.mjs';",'const {Host}=await loadHost();').replace("import('./host.mjs')",'loadHost()');
  if(match[1].includes('module'))script=`(async()=>{${script}})()`;
  const context={document,window:{},navigator:{gpu:{}},location:{search:'',reload(){state.reloads++;}},URLSearchParams,console,loadHost,addEventListener(){},setTimeout:fn=>{timers.push(fn);return timers.length;},clearTimeout(){}};
  const done=runInNewContext(script,context);done?.catch(()=>{});
  return {nodes,timers,done,state};
}
test('a refused module shows useful hosting advice without loading any other module',async()=>{
  for(const reason of ['wrong MIME type text/plain','HTTP 404 host.mjs','module syntax error']){
    const p=page(async()=>{throw Error(reason);});await p.done?.catch(()=>{});
    assert.equal(p.nodes.get('#message')?.hidden,false);
    const words=p.nodes.get('#message-text').textContent;
    assert.match(words,/text\/javascript/);assert.match(words,/application\/wasm/);assert.match(words,/HTTP|server/);assert(words.includes(reason));
  }
});
test('a stalled module has a visible actionable watchdog after five seconds',async()=>{
  const p=page(()=>new Promise(()=>{}));
  assert(p.timers.length>0,'bootstrap installed no independent timeout');
  p.timers[0]();
  assert.equal(p.nodes.get('#message').hidden,false);assert.match(p.nodes.get('#message-text').textContent,/modules|files/);
});

test('retrying a refused module reloads the document rather than reusing its failed import',async()=>{
  let imports=0;const p=page(async()=>{imports++;throw Error('wrong MIME');});await p.done;
  p.nodes.get('#again').handlers.click();
  assert.equal(p.state.reloads,1);assert.equal(imports,1);
});
