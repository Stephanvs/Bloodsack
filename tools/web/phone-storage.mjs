import assert from 'node:assert/strict';

// Real IndexedDB transactions from two game names at one address, with localStorage already nearly full.
export async function proveStorage(c){
  const result=await c.evaluate(`(async()=>{
    const {GameStore}=await import('./host.mjs');
    localStorage.setItem('proof-space','x'.repeat(2400000));
    const before=JSON.stringify(Object.entries(localStorage));
    const a=new GameStore(location.pathname,'proof-one'),b=new GameStore(location.pathname,'proof-two');
    await Promise.all([a.read(),b.read()]);
    await Promise.all([
      a.write([{key:'best',text:'7'}],{version:1,build:'a',bytes:new Uint8Array(2097152).fill(49)}),
      b.write([{key:'best',text:'9'}],{version:1,build:'b',bytes:new Uint8Array(2097152).fill(66)})
    ]);
    let refused=false;try{a.write([{key:'huge',text:'x'.repeat(1048576)}]);}catch{refused=true;}
    const again=new GameStore(location.pathname,'proof-one'),[one,two]=await Promise.all([again.read(),b.read()]);
    const answer={refused,separateNames:a.name!==b.name,one:{best:one.entries[0].text,build:one.run.build,bytes:one.run.bytes.length,first:one.run.bytes[0],last:one.run.bytes.at(-1)},two:{best:two.entries[0].text,build:two.run.build,bytes:two.run.bytes.length,first:two.run.bytes[0],last:two.run.bytes.at(-1)},localUnchanged:before===JSON.stringify(Object.entries(localStorage)),localCharacters:localStorage.getItem('proof-space').length};
    a.close();b.close();again.close();localStorage.removeItem('proof-space');return answer;
  })()`);
  assert(result.refused&&result.separateNames&&result.localUnchanged,'one game consumed another game’s storage identity or allowance');
  assert.deepEqual(result.one,{best:'7',build:'a',bytes:2097152,first:49,last:49});
  assert.deepEqual(result.two,{best:'9',build:'b',bytes:2097152,first:66,last:66});
  return result;
}
