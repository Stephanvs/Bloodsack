// Adds only a test-driver package to an unchanged sack-new project.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import assert from 'node:assert/strict';

const root = resolve(process.argv[2] || '');
const manifest = readFileSync(join(root, 'game/package.blood'), 'utf8');
const name = manifest.match(/name:\s*"([a-z][a-z0-9_]*)"/)?.[1];
assert(name, 'usage: node tools/web/prepare-menu.mjs SACK_NEW_PROJECT');
const folder = join(root, 'tools/menu_proof'); mkdirSync(folder, { recursive: true });
writeFileSync(join(folder, 'package.blood'), `Package {
 name: "menu_proof"
 entry: "menu_proof.main"
 caps: [.Fs, .Stdio, .Env, .Scheduler]
 deps: [Dep { name: "${name}", allow_ffi: true, caps: [.Fs, .Stdio, .Env, .Scheduler] }, Dep { name: "sack" }, Dep { name: "headless", caps: [.Fs, .Stdio, .Env, .Scheduler] }, Dep { name: "gpu" }, Dep { name: "render" }, Dep { name: "screen" }, Dep { name: "gui" }, Dep { name: "platform", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }, Dep { name: "image", source: .Blood }, Dep { name: "math", source: .Blood }]
}
`);
writeFileSync(join(folder, 'proof.blood'), readFileSync(new URL('./menu-native.blood.in', import.meta.url), 'utf8').replaceAll('GAME.', `${name}.`));
console.log(`prepared menu_proof.main in ${root}; game source unchanged`);
