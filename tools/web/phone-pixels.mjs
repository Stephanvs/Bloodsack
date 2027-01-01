import assert from 'node:assert/strict';

const linear=x=>{x/=255;return x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4;};
const luminance=rgb=>.2126*linear(rgb[0])+.7152*linear(rgb[1])+.0722*linear(rgb[2]);
const rgb=(image,x,y)=>Array.from(image.pixels.subarray((y*image.width+x)*4,(y*image.width+x)*4+3));

// Measure solid score ink against the surrounding background at the actual painted widget position.
// Eroding the ink mask excludes antialias edges; its 3-to-5-pixel halo excludes those edges too.
export function scoreContrast(image,{origin,width,score}){
  const left=Math.round(origin[0]),top=Math.round(origin[1]);
  const right=Math.min(image.width,Math.ceil(left+Math.min(width*.55,score.x*2+32)));
  const bottom=Math.min(image.height,Math.ceil(top+score.y*2+32));
  const w=right-left,h=bottom-top,mask=new Uint8Array(w*h),near=new Uint8Array(w*h),halo=new Uint8Array(w*h);
  assert(w>8&&h>8,'score reading has no measurable box');
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const c=rgb(image,left+x,top+y);
    if(Math.min(...c)>=225&&Math.max(...c)-Math.min(...c)<=15)mask[y*w+x]=1;
  }
  let ink=Infinity,inkPixels=0,background=0,backgroundPixels=0;
  for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++)if(mask[y*w+x]){
    if(mask[y*w+x-1]&&mask[y*w+x+1]&&mask[(y-1)*w+x]&&mask[(y+1)*w+x]){ink=Math.min(ink,luminance(rgb(image,left+x,top+y)));inkPixels++;}
    for(let dy=-5;dy<=5;dy++)for(let dx=-5;dx<=5;dx++){
      const xx=x+dx,yy=y+dy,d=dx*dx+dy*dy;if(xx<0||xx>=w||yy<0||yy>=h||d>25)continue;
      if(d<=4)near[yy*w+xx]=1;else halo[yy*w+xx]=1;
    }
  }
  for(let i=0;i<halo.length;i++)if(halo[i]&&!near[i]){background=Math.max(background,luminance(rgb(image,left+i%w,top+Math.floor(i/w))));backgroundPixels++;}
  assert(inkPixels>=20&&backgroundPixels>=20,'score has no solid white ink or measurable background halo');
  return {ratio:(ink+.05)/(background+.05),inkLuminance:ink,backgroundLuminance:background,inkPixels,backgroundPixels,region:[left,top,right,bottom]};
}

function transform(m,p){return [0,1,2,3].map(r=>m[r]*p[0]+m[4+r]*p[1]+m[8+r]*p[2]+m[12+r]*p[3]);}

// Locate sky and land bands from the submitted inverse projection, outside the horizon blend.
// The stripe lies beside the HUD and board; no camera pose or horizon row is assumed.
export function horizonBands(image,{origin,width,height,uniforms}){
  const fromClip=uniforms.slice(48,64),eye=uniforms.slice(80,83),x=Math.round(origin[0]+12);
  const nx=2*(x-origin[0])/width-1;
  const up=ny=>{const p=transform(fromClip,[nx,ny,1,1]),d=p.slice(0,3).map((v,i)=>v/p[3]-eye[i]);return d[1]/Math.hypot(...d);};
  function row(wanted){
    if(up(-1)>wanted||up(1)<wanted)return null;
    let lo=-1,hi=1;for(let i=0;i<40;i++){const mid=(lo+hi)/2;if(up(mid)<wanted)lo=mid;else hi=mid;}
    return Math.round(origin[1]+(1-(lo+hi)/2)*height/2);
  }
  function band(y){const sum=[0,0,0];let n=0;for(let dy=-2;dy<=2;dy++)for(let dx=-4;dx<=4;dx++){const c=rgb(image,x+dx,y+dy);for(let i=0;i<3;i++)sum[i]+=c[i];n++;}return sum.map(v=>v/n);}
  const skyRow=row(.03),landRow=row(-.09);if(skyRow===null||landRow===null)return null;
  const sky=band(skyRow),land=band(landRow);
  return {x,skyRow,landRow,sky,land,maxChannelStep:Math.max(...sky.map((v,i)=>Math.abs(v-land[i])))};
}
