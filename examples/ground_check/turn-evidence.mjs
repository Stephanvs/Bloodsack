// PREFIX OUTPUT_FOLDER: read the 24 ordinary-AA captures from rough_replay's `turn` mode.
// Rotation alone gives an exact image homography, so no terrain depth approximation is needed.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join} from 'node:path';
import {deflateSync} from 'node:zlib';
import {decodePNG} from '../../tools/web/edge.mjs';

const [prefix,folder]=process.argv.slice(2);
assert(prefix&&folder,'usage: node examples/ground_check/turn-evidence.mjs PREFIX OUTPUT_FOLDER');
mkdirSync(folder,{recursive:true});
const frames=JSON.parse(readFileSync(`${prefix}-frames.json`));
assert.equal(frames.length,24);
const pictures=frames.map((frame,i)=>{
  assert.equal(frame.gathers,true);
  assert.equal(frame.seen,frames[0].seen+i);
  return decodePNG(readFileSync(`${prefix}-${i}.png`));
});
const {width,height}=pictures[0],roi={x:944,y:12,width:320,height:144};
assert(pictures.every(p=>p.width===1280&&p.height===720));
// A negative control for the temporal assertions, written only to a separate evidence folder.
if(process.argv.includes('--flicker-control'))pictures.forEach((p,i)=>{
  for(let y=0;y<height;y++)for(let x=0;x<width;x++)for(let c=0;c<3;c++){
    const at=(y*width+x)*4+c;p.pixels[at]=Math.max(1,Math.min(254,p.pixels[at]+(i%2?12:-12)));
  }
});
const mul=(m,v)=>[0,1,2,3].map(r=>v.reduce((sum,n,c)=>sum+m[c*4+r]*n,0));
const luma=(p,x,y)=>{const at=(y*p.width+x)*4;return .2126*p.pixels[at]+.7152*p.pixels[at+1]+.0722*p.pixels[at+2];};
const spatial=pictures.map(p=>{
  let sum=0,square=0;
  for(let y=roi.y;y<roi.y+roi.height;y++)for(let x=roi.x;x<roi.x+roi.width;x++){const n=luma(p,x,y);sum+=n;square+=n*n;}
  const count=roi.width*roi.height,mean=sum/count;
  return {mean,standard_deviation:Math.sqrt(Math.max(square/count-mean*mean,0))};
});
assert(spatial.every(p=>p.mean<245&&p.mean>10&&p.standard_deviation>2),'the wall must contain visible unsaturated texture in every frame');
function sample(p,x,y){
  const left=Math.floor(x),top=Math.floor(y),u=x-left,v=y-top;
  assert(left>=0&&top>=0&&left+1<p.width&&top+1<p.height);
  return (luma(p,left,top)*(1-u)+luma(p,left+1,top)*u)*(1-v)+(luma(p,left,top+1)*(1-u)+luma(p,left+1,top+1)*u)*v;
}
const deviations=[],steps=[];
let square=0,absolute=0,count=0,maxChange=0;
for(let y=roi.y;y<roi.y+roi.height;y++)for(let x=roi.x;x<roi.x+roi.width;x++){
  const ray=mul(frames[12].inverse,[(x+.5)/width*2-1,1-(y+.5)/height*2,0,1]);
  const values=frames.map((f,i)=>{
    const q=mul(f.clip,ray);
    return sample(pictures[i],(q[0]/q[3]+1)*width/2-.5,(1-q[1]/q[3])*height/2-.5);
  });
  const mean=values.reduce((a,b)=>a+b)/values.length;
  deviations.push(Math.sqrt(values.reduce((sum,n)=>sum+(n-mean)**2,0)/values.length));
  for(let i=1;i<values.length;i++){
    const d=Math.abs(values[i]-values[i-1]);steps.push(d);absolute+=d;square+=d*d;count++;maxChange=Math.max(maxChange,d);
  }
}
const percentile=(v,p)=>{v.sort((a,b)=>a-b);return v[Math.floor((v.length-1)*p)];};
const result={frames:24,picture:[width,height],roi,antialiasing:'Temporal Native',scale:1,settled_frames:480,yaw_step_radians:.0007,
  spatial,
  registration:'rotation homography, bilinear sRGB luminance, reference frame 12',
  temporal_stddev_median_byte:percentile(deviations,.5),temporal_stddev_p95_byte:percentile(deviations,.95),
  successive_mean_byte:absolute/count,successive_rms_byte:Math.sqrt(square/count),successive_p95_byte:percentile(steps,.95),successive_max_byte:maxChange,
  limits:{successive_mean_byte:2,temporal_stddev_p95_byte:3},
  camera_frames:frames};
writeFileSync(join(folder,'turn.json'),JSON.stringify(result,null,2)+'\n');

const crc=b=>{let c=0xffffffff;for(const value of b){c^=value;for(let i=0;i<8;i++)c=(c>>>1)^((c&1)?0xedb88320:0);}return(c^0xffffffff)>>>0;};
function chunk(name,data){const kind=Buffer.from(name),out=Buffer.alloc(data.length+12);out.writeUInt32BE(data.length);kind.copy(out,4);data.copy(out,8);out.writeUInt32BE(crc(Buffer.concat([kind,data])),out.length-4);return out;}
function header(w,h){const b=Buffer.alloc(13);b.writeUInt32BE(w);b.writeUInt32BE(h,4);b[8]=8;b[9]=6;return b;}
function compressed(p){const stride=p.width*4,rows=Buffer.alloc((stride+1)*p.height);for(let y=0;y<p.height;y++)p.pixels.copy(rows,y*(stride+1)+1,y*stride,(y+1)*stride);return deflateSync(rows,{level:9});}
function crop(p){const out={width:roi.width,height:roi.height,pixels:Buffer.alloc(roi.width*roi.height*4)};for(let y=0;y<roi.height;y++)p.pixels.copy(out.pixels,y*roi.width*4,((y+roi.y)*width+roi.x)*4,((y+roi.y)*width+roi.x+roi.width)*4);return out;}
const crops=pictures.map(crop),signature=Buffer.from([137,80,78,71,13,10,26,10]);
const control=Buffer.alloc(8);control.writeUInt32BE(24);
const apng=[signature,chunk('IHDR',header(roi.width,roi.height)),chunk('acTL',control)];
let sequence=0;
for(let i=0;i<crops.length;i++){
  const fc=Buffer.alloc(26);fc.writeUInt32BE(sequence++);fc.writeUInt32BE(roi.width,4);fc.writeUInt32BE(roi.height,8);fc.writeUInt16BE(1,20);fc.writeUInt16BE(12,22);
  apng.push(chunk('fcTL',fc));
  const data=compressed(crops[i]);
  if(i===0)apng.push(chunk('IDAT',data));
  else{const fd=Buffer.alloc(data.length+4);fd.writeUInt32BE(sequence++);data.copy(fd,4);apng.push(chunk('fdAT',fd));}
}
apng.push(chunk('IEND',Buffer.alloc(0)));writeFileSync(join(folder,'turn-wall.png'),Buffer.concat(apng));
const sheet={width:1280,height:roi.height*6,pixels:Buffer.alloc(1280*roi.height*6*4)};
for(let i=0;i<crops.length;i++)for(let y=0;y<roi.height;y++)crops[i].pixels.copy(sheet.pixels,((Math.floor(i/4)*roi.height+y)*1280+(i%4)*roi.width)*4,y*roi.width*4,(y+1)*roi.width*4);
writeFileSync(join(folder,'turn-24.png'),Buffer.concat([signature,chunk('IHDR',header(sheet.width,sheet.height)),chunk('IDAT',compressed(sheet)),chunk('IEND',Buffer.alloc(0))]));
console.log(JSON.stringify({...result,camera_frames:undefined}));
assert(result.successive_mean_byte<result.limits.successive_mean_byte,'registered wall flicker exceeds two sRGB bytes');
assert(result.temporal_stddev_p95_byte<result.limits.temporal_stddev_p95_byte,'registered temporal deviation exceeds three sRGB bytes');
