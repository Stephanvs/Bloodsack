// Adds native page references to a fresh sack-new project without changing its game.
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import assert from 'node:assert/strict';
const root=resolve(process.argv[2]||'');
const name=readFileSync(join(root,'game/package.blood'),'utf8').match(/name:\s*"([a-z][a-z0-9_]*)"/)?.[1];
assert(name,'usage: node tools/web/prepare-page.mjs SACK_NEW_PROJECT');
const folder=join(root,'tools/page_proof');mkdirSync(folder,{recursive:true});
writeFileSync(join(folder,'package.blood'),`Package {
 name: "page_proof"
 entry: "page_proof.main"
 caps: [.Fs,.Stdio,.Env,.Scheduler]
 deps: [Dep { name: "${name}", allow_ffi: true, caps: [.Fs,.Stdio,.Env,.Scheduler] }, Dep { name: "sack" }, Dep { name: "headless", caps: [.Fs,.Stdio,.Env,.Scheduler] }, Dep { name: "gpu" }, Dep { name: "render" }, Dep { name: "screen" }, Dep { name: "gui" }, Dep { name: "platform", allow_ffi: true, caps: [.Fs,.Stdio,.Scheduler] }, Dep { name: "image", source: .Blood }, Dep { name: "math", source: .Blood }]
}
`);
writeFileSync(join(folder,'proof.blood'),readFileSync(new URL('./page-native.blood.in',import.meta.url),'utf8').replaceAll('GAME.',`${name}.`));
console.log(`prepared page_proof.main; game source unchanged`);
