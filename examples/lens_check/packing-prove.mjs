// Compare six native720p bulb frames with and without temporal AA.
// Usage: node examples/lens_check/packing-prove.mjs BEFORE_BULB AFTER_BULB OUTPUT.json
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {decodePNG} from '../../tools/web/edge.mjs';

const [before,after,output]=process.argv.slice(2);
assert(before&&after&&output,'need BEFORE_BULB AFTER_BULB OUTPUT.json');
const rows=[];
for(const mode of ['moving','jitter'])for(let frame=30;frame<=35;frame++){
  const a=decodePNG(readFileSync(join(before,`720-${mode}`,`${frame}.png`)));
  const b=decodePNG(readFileSync(join(after,`720-${mode}`,`${frame}.png`)));
  assert.equal(a.width,b.width);assert.equal(a.height,b.height);
  let maximum=0,pixelsOverSix=0,total=0;
  for(let i=0;i<a.pixels.length;i+=4){
    let worst=0;
    for(let ch=0;ch<4;ch++){
      const difference=Math.abs(a.pixels[i+ch]-b.pixels[i+ch]);
      maximum=Math.max(maximum,difference);worst=Math.max(worst,difference);total+=difference;
    }
    if(worst>6)pixelsOverSix++;
  }
  const row={mode,frame,maximum,pixelsOverSix,pixels:a.width*a.height,meanRGBA:total/a.pixels.length};
  rows.push(row);console.log(JSON.stringify(row));
}
writeFileSync(output,JSON.stringify({tolerance:'At most one pixel in a thousand over6/255 in any RGBA channel.',rows},null,2));
assert(rows.every(r=>r.pixelsOverSix<=r.pixels/1000),'native packing tolerance exceeded');
