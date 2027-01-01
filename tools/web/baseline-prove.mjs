// Fast default-device gate beside the native model comparison. Build both deliveries first.
// Usage: node tools/web/baseline-prove.mjs STARTER_DELIVERY OUTPUT [MODEL_DELIVERY] [TERRAIN_DELIVERY] [LATE_TERRAIN_DELIVERY]
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';

const [starter,output,models='build/web/web_solid_check',terrain='build/web/web_ground_modes',lateTerrain='build/web/web_ground_late']=process.argv.slice(2);
assert(starter&&output,'need STARTER_DELIVERY OUTPUT [MODEL_DELIVERY] [TERRAIN_DELIVERY] [LATE_TERRAIN_DELIVERY]');
const layout=spawnSync(process.platform==='win32'?'python':'python3',[fileURLToPath(new URL('./ground-layout-test.py',import.meta.url))],{stdio:'inherit',windowsHide:true});
if(layout.error)throw layout.error;
assert.equal(layout.status,0,'ground uniform layout check failed');
const folder=resolve(output);mkdirSync(folder,{recursive:true});
const cases=join(folder,'baseline-cases.json');
writeFileSync(cases,JSON.stringify([
  {name:'phone_3d',delivery:resolve(starter),phone:true,spatial:true},
  {name:'solid_basic',delivery:resolve(models),compare:true,recovery:true},
  {name:'terrain_modes',delivery:resolve(terrain),terrain:true},
  {name:'terrain_late',delivery:resolve(lateTerrain),lateTerrain:true}
],null,2));
const result=spawnSync(process.execPath,[fileURLToPath(new URL('./phone-prove.mjs',import.meta.url)),cases,folder,'--baseline-only'],{stdio:'inherit',windowsHide:true});
if(result.error)throw result.error;
process.exitCode=result.status??1;
