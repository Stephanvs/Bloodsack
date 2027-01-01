import test from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {pictureReady} from './edge.mjs';

function fixture({advance=false,basic=false,missingMarker=false,pending=false,stateOnly=false,frameOnly=false}={}){
  let compiled=basic&&!pending,tick=1,redraws=0;
  const renderer={lastSubmittedFrame:{basic},firstPictureMs:1,firstGamePictureMs:basic&&!missingMarker?2:undefined,errors:[],pipelineCache:new Map(),flush:async()=>{},device:{queue:{onSubmittedWorkDone:async()=>{}}}};
  if(!basic||pending){const ticket={state:'pending',finished:new Promise(resolve=>setImmediate(()=>{compiled=true;ticket.state='ready';resolve();}))};renderer.pipelineCache.set('required',ticket);}
  const sack={id:1,frames:1,problems:[],renderer,settled:async()=>{},inspect(){this.snapshotText=`{"tick":${tick},"id":9007199254740993}`;},exports:{sack_web_redraw(){
    assert(compiled,'redraw ran before already-started compilation completed');redraws++;
    if(advance){tick++;sack.frames++;}
    if(stateOnly)tick++;
    if(frameOnly)sack.frames++;
    renderer.lastSubmittedFrame={basic:true};renderer.firstGamePictureMs=2;return 1;
  }}};
  const timers=new Set();
  const cdp={timeoutMs:100,evaluate:source=>runInNewContext(source,{sack,Date,JSON,Promise,Error,Math,setTimeout:(fn,ms)=>{const timer=setTimeout(fn,ms);timers.add(timer);return timer;},requestAnimationFrame:fn=>setImmediate(fn)})};
  return {cdp,sack,redraws:()=>redraws,close:()=>{for(const timer of timers)clearTimeout(timer);}};
}

test('a pending first game picture waits for started work and redraws with the raw state and frame count intact',async()=>{
  const f=fixture();try{
    const result=await pictureReady(f.cdp);
    assert.equal(result.redraws,1);assert.equal(result.firstPictureMs,1);assert.equal(result.firstGamePictureMs,2);
    assert.equal(f.sack.frames,1);assert.equal(f.sack.snapshotText,'{"tick":1,"id":9007199254740993}');assert.equal(f.cdp.timeoutMs,100);
  }finally{f.close();}
});

test('the proof refuses an extra game step during redraw and restores the debugger timeout',async()=>{
  const f=fixture({advance:true});try{
    await assert.rejects(pictureReady(f.cdp),/redrawing a pending picture advanced the game/);
    assert.equal(f.redraws(),1);assert.equal(f.cdp.timeoutMs,100);
  }finally{f.close();}
});

test('a drawn game loading screen still waits for started preparation before its next recorded frame',async()=>{
  const f=fixture({basic:true,pending:true});try{
    const result=await pictureReady(f.cdp);assert.equal(result.redraws,1);assert.equal(f.sack.frames,1);
  }finally{f.close();}
});

test('a redraw cannot change raw game state even if the host frame count stays the same',async()=>{
  const f=fixture({stateOnly:true});try{await assert.rejects(pictureReady(f.cdp),/redrawing a pending picture advanced the game/);}finally{f.close();}
});

test('a redraw cannot advance the host frame count even if the raw state stays the same',async()=>{
  const f=fixture({frameOnly:true});try{await assert.rejects(pictureReady(f.cdp),/redrawing a pending picture advanced the game/);}finally{f.close();}
});

test('a loading-only completion cannot stand in for the actual game marker',async()=>{
  const f=fixture({basic:true,missingMarker:true});try{await assert.rejects(pictureReady(f.cdp),/a loading picture is not a game picture/);}finally{f.close();}
});

test('a proof prints a refused optional program even when its plain picture is ready',async()=>{
  const f=fixture({basic:true});f.sack.problems.push('sprite ember (glaze_fs):235:6: compiler words');
  try { await assert.rejects(pictureReady(f.cdp),/sprite ember \(glaze_fs\):235:6: compiler words/); }
  finally { f.close(); }
});
