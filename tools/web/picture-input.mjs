// Same incoming-arrival trace pattern as the progressive full-light fixture, without pipeline inventory instrumentation.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {join,dirname,basename} from 'node:path';
import {spawnSync} from 'node:child_process';

// Message 1001 exists only in the copied scratch wasm made by prepare-picture-input.py.
export async function recordPictureInput(cdp){
  await cdp.call('Page.addScriptToEvaluateOnNewDocument',{source:`
    let current;
    Object.defineProperty(window,'sack',{configurable:true,get:()=>current,set(host){
      current=host;host.pictureProgress=[];const imports=host.imports;
      host.imports=function(...args){const result=Reflect.apply(imports,this,args),message=result.env.sack_web_message;
        result.env.sack_web_message=(kind,p,n)=>{if(kind===1001){this.pictureProgress.push(JSON.parse(this.text(p,n)));return;}return message(kind,p,n);};return result;
      };
    }});
  `});
}

// Run the native driver against the browser's exact per-frame progress, before comparing states and pictures.
export function replayPictureInput(folder,runs,omit=false){
  const replay=runs.map(run=>({...run,frames:run.frames.map(frame=>({...frame,picture:omit?null:frame.picture}))}));
  writeFileSync(join(folder,'browser-replay.json'),JSON.stringify(replay));
  const project=dirname(folder),program=join(project,basename(folder)),executable=existsSync(program+'.exe')?program+'.exe':program;
  const result=spawnSync(executable,['--replay'],{cwd:project,encoding:'utf8',windowsHide:true,timeout:60000});
  assert.equal(result.status,0,`native picture-input replay failed:\n${result.stdout}\n${result.stderr}`);
  return JSON.parse(readFileSync(join(folder,'replayed.json'),'utf8'));
}
