import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const html=readFileSync(new URL('../../engine/web/index.html',import.meta.url),'utf8');
function page(loadHost){
  const nodes=new Map(),timers=[];
  const document={querySelector:id=>{
    if(!nodes.has(id))nodes.set(id,{hidden:id==='#message',textContent:'',dataset:{},files:[],addEventListener(){},setAttribute(){},replaceChildren(){},focus(){}});
    return nodes.get(id);
  }};
  const match=/<script([^>]*)>([\s\S]*?)<\/script>/.exec(html);
  let script=match[2].replace("import { Host } from './host.mjs';",'const {Host}=await loadHost();').replace("import('./host.mjs')",'loadHost()');
  if(match[1].includes('module'))script=`(async()=>{${script}})()`;
  const context={document,window:{},navigator:{gpu:{}},location:{search:''},URLSearchParams,console,loadHost,addEventListener(){},setTimeout:fn=>{timers.push(fn);return timers.length;},clearTimeout(){}};
  const done=runInNewContext(script,context);done?.catch(()=>{});
  return {nodes,timers,done};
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
