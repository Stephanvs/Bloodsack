// A static browser delivery. Example: node tools/web/build.mjs swarm_web.main build/web/swarm
import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync, cpSync, copyFileSync, readdirSync, statSync } from 'node:fs';
import { resolve, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(fileURLToPath(new URL('../..', import.meta.url)));
const [entry = 'swarm_web.main', target = 'build/web/swarm', ...options] = process.argv.slice(2);
if (!/^[a-zA-Z_][\w.]*$/.test(entry) || options.some(x => !['--dev'].includes(x))) throw Error('usage: node tools/web/build.mjs ENTRY OUT [--dev]');
const out = resolve(target);
if (out === root || !relative(root, out) || /^engine[\\/]|^examples[\\/]|^tools[\\/]/.test(relative(root, out))) throw Error('choose a separate delivery folder');
mkdirSync(out, { recursive: true });
const result = spawnSync(process.env.BLOOD || 'blood', ['build', entry, '--target', 'wasm32-unknown-unknown', '--emit', 'cdylib', ...(options.includes('--dev') ? ['--dev'] : []), '-o', join(out, 'game.wasm')], { cwd: root, stdio: 'inherit', windowsHide: true });
if (result.error) throw result.error;
if (result.status !== 0) process.exit(result.status || 1);
for (const name of ['host.mjs', 'simple2d.mjs', 'wgpu.mjs', 'index.html']) copyFileSync(join(root, 'engine/web', name), join(out, name));
copyFileSync(join(root, 'THIRD_PARTY.md'), join(out, 'THIRD_PARTY.md'));
writeFileSync(join(out, 'index.html'), readFileSync(join(out, 'index.html'), 'utf8').replace("name: 'swarm'", `name: '${entry.split('.')[0]}'`));
function size(folder) { return readdirSync(folder).reduce((sum, name) => { const p = join(folder, name), st = statSync(p); return sum + (st.isDirectory() ? size(p) : st.size); }, 0); }
console.log(`Static delivery: ${out} (${size(out)} bytes). Serve this folder over HTTP or HTTPS.`);
