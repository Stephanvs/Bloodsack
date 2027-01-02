// Startup bytes, as individual responses. PNGs stay compressed as files; text and wasm use level6.
import { existsSync, readFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { gzipSync, brotliCompressSync, constants } from 'node:zlib';
const root=resolve(process.argv[2] || 'build/web/swarm');
const files=['index.html','host.mjs','wgpu.mjs','game.wasm','images.json',...['baked.json','files.json'].filter(name=>existsSync(join(root,name))),...JSON.parse(readFileSync(join(root,'images.json'),'utf8')).map(name=>`assets/${name}`)];
const result={files:files.length,raw:0,gzip:0,brotli:0,method:'Per-response gzip level6 and Brotli quality6; precompressed image bytes unchanged'};
for(const name of files){const bytes=readFileSync(join(root,name));result.raw+=bytes.length;const image=/\.(png|jpe?g|webp)$/.test(name);result.gzip+=image?bytes.length:gzipSync(bytes,{level:6}).length;result.brotli+=image?bytes.length:brotliCompressSync(bytes,{params:{[constants.BROTLI_PARAM_QUALITY]:6}}).length;}
console.log(JSON.stringify(result,null,2));
