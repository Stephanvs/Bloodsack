import {readFileSync,writeFileSync} from 'node:fs';
import {decodePNG} from '../../tools/web/edge.mjs';
// Full lossless PNG captures are required. JPEG report previews are never measured.
const base=(process.argv[2]||'.scratch/mirrors/hidden').replace(/[\\/]?$/, '/');
const linear=v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;};
function metric(scene,mode,n){const p=decodePNG(readFileSync(base+scene+'/'+mode+'/'+n+'.png'));let sum=0,npx=0,green=0,gx=0,gxx=0,gy=0,gyy=0,gcount=0;
 let theta=.063-n*.003,cx=scene==='edge'?640+772*(-5*Math.sin(theta))/(5*Math.cos(theta)*.995+.05):640;
 for(let y=0;y<720;y++)for(let x=0;x<1280;x++){
  let inside=scene==='street'?y>=240:(x-cx)**2+(y-357)**2<170**2;
  if(!inside)continue;const i=(y*1280+x)*4,r=linear(p.pixels[i]),g=linear(p.pixels[i+1]),b=linear(p.pixels[i+2]);
  sum+=.2126*r+.7152*g+.0722*b;npx++;let excess=Math.max(0,g-Math.max(r,b));if(excess>.005){green+=excess;gx+=(x-cx)*excess;gxx+=(x-cx)**2*excess;gy+=y*excess;gyy+=y*y*excess;gcount++;}
 }
 return {mean:sum/npx,green:green/npx,green_pixels:gcount,green_width:green?Math.sqrt(Math.max(0,gxx/green-(gx/green)**2)):0,green_height:green?Math.sqrt(Math.max(0,gyy/green-(gy/green)**2)):0};}
const rows=[];
for(const scene of ['street','ball','walker'])for(const mode of ['screen','scene','truth'])rows.push({scene,mode,frame:35,...metric(scene,mode,35)});
for(let n=53;n<=58;n++)for(const mode of ['screen','scene','truth'])rows.push({scene:'edge',mode,frame:n,...metric('edge',mode,n)});
writeFileSync(base+'metrics.json',JSON.stringify(rows,null,2)+'\n');for(const r of rows)console.log(r.scene,r.mode,r.frame,JSON.stringify(r));
