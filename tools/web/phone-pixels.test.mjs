import test from 'node:test';
import assert from 'node:assert/strict';
import {scoreContrast} from './phone-pixels.mjs';

function label(background){
  const width=120,height=60,pixels=Buffer.alloc(width*height*4);
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    const white=(x>=15&&x<22||x>=30&&x<37||x>=45&&x<52)&&y>=15&&y<35;
    pixels.set([...(white?[242,242,242]:background),255],(y*width+x)*4);
  }
  return {width,height,pixels};
}
test('score contrast measures real solid glyphs and their local background, rejecting lavender',()=>{
  const where={origin:[0,0],width:120,score:{x:40,y:25}};
  assert(scoreContrast(label([20,25,48]),where).ratio>=4.5);
  assert(scoreContrast(label([175,181,205]),where).ratio<4.5);
  assert.throws(()=>scoreContrast(label([242,242,242]),where));
});
