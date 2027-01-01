import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

test('the game page carries its own tiny SVG favicon without a file request',()=>{
  const html=readFileSync(new URL('../../engine/web/index.html',import.meta.url),'utf8');
  const icon=/<link rel="icon" type="image\/svg\+xml" href="(data:image\/svg\+xml,[^"]+)"\s*\/?>/.exec(html);
  assert(icon,'no embedded SVG favicon');
  const svg=decodeURIComponent(icon[1].slice('data:image/svg+xml,'.length));
  assert.match(svg,/<svg\b/);assert.match(svg,/viewBox='0 0 16 16'/);assert.match(svg,/<path\b/);
  assert(!/href=|<script|<image/.test(svg));assert(icon[1].length<512);
});
