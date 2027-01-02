"""Collect paired repair evidence without dropping samples or confounded windows."""
from pathlib import Path
import hashlib,json,sys
from frame_pairs import summarise_pairs,validate_quality,spread,FACTORIES,WORK

folder=Path(sys.argv[1]);out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True)
read=lambda path:json.loads(path.read_text(encoding='utf-8'))
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
runs=[]
for scene in ['lamps','sea']:
    for turn in range(3):
        path=folder/f'paired-{scene}-r{turn}.json'
        runs.append(read(path)|{'scene':scene,'turn':turn,'telemetry':read(path.with_suffix('.turn.json'))})
rows=summarise_pairs(runs)
quality=validate_quality(read(folder/'quality-sea.json'))
assert quality['hashes']['candidate']==runs[0]['hashes']['candidate']
quality['telemetry']=read(folder/'quality-sea.turn.json')
quality_rows={choice:{'page_ms':spread([r['pageMs'] for r in quality['rows'] if r['choice']==choice]),'cpu_load':spread([r['cpuLoad'] for r in quality['rows'] if r['choice']==choice]),'per_frame':{key:spread([f.get(key,0) for r in quality['rows'] if r['choice']==choice for f in r['frameCounts']])|{'mean':sum(r['counts'].get(key,0) for r in quality['rows'] if r['choice']==choice)/180} for key in FACTORIES+WORK}} for choice in ['native','fast']}
proofs={name:read(folder/(name+'.json')) for name in ['picture-lamps','picture-sea','picture-sea-baseline','cache-stress','cache-recovery']}
assert all(p['status']=='PASS' for p in proofs.values())
for name,p in proofs.items():
    if 'hashes' in p:assert p['hashes']['candidate']==runs[0]['hashes']['candidate']
    if name.startswith('picture-'):assert len({r['pixels'] for r in p['rows']})==1 and len({r['picture'] for r in p['rows']})==1
clock_probe={'turn':read(folder/'profile-sea.turn.json'),'windows':[]}
for size in ['1280x720','1920x1080']:
    p=read(folder/('profile-sea-'+size+'.json'))
    clock_probe['windows'].append({'size':size,'origin':p['picture']['origin'],**{k:p[k] for k in ['cpu','gpu']}})
result={'status':'PASS','base':'cf244dc5fa5b8a14e01a26d5a36d784af1bb633939f44f667f33a28c5682e6ba','driver_source_commit':'93f024513a4bf0afb789bbd1b1ae7fc9b858925bf1710333a00e87d6fdf17c20','method':{'pairs':3,'warm_per_variant':30,'frames_per_window':60,'order':['old/new','new/old','old/new'],'sea_size_order':['720p/1080p','1080p/720p','720p/1080p'],'cpu':'CDP TaskDuration difference per 60 live frames, no GPU timestamp window or CPU profiler','counts':'exact native WebGPU calls, per-frame entries plus aggregate counters','load':'sampled independently for each window; no quiet-computer claim','quality':'three alternating native/fast pairs on one game and device; 60 warm and 60 measured frames each','range':'full range of turn means; no confidence interval','warning':'lamp turn 1 load changes markedly within its pair; retain it, do not treat it as matched-load speedup evidence'},'payloads':{name:{f:sha(folder/'delivery'/name/f) for f in ['game.wasm','host.mjs','index.html']} for name in ['lamps','sea']},'summary':rows,'quality_summary':quality_rows,'runs':runs,'quality':quality,'proofs':proofs,'clock_probe':clock_probe,'attribution':{name:read(folder/(name+'.attribution.json')) for name in ['profile-lamps','profile-sea-1280x720','profile-sea-1920x1080']}}
records=[]
for key,value in result.items():
    encoded='[\n'+',\n'.join(json.dumps(row,separators=(',',':')) for row in value)+'\n]' if isinstance(value,list) else json.dumps(value,separators=(',',':'))
    records.append(json.dumps(key)+':'+encoded)
out.with_suffix('.json').write_text('{\n'+',\n'.join(records)+'\n}\n',encoding='utf-8')

chart={'rows':rows,'quality':quality_rows}
document='''<!doctype html><meta charset="utf-8"><style>
body{margin:0;font:14px var(--font-sans);color:var(--foreground)}select{font:inherit;color:inherit;background:var(--secondary);border:1px solid var(--border);border-radius:var(--radius);padding:6px}.controls{display:flex;gap:12px;align-items:center;margin-bottom:16px}.legend{display:flex;gap:20px;margin:12px 0;color:var(--muted-foreground)}.key{display:inline-block;width:10px;height:10px;margin-right:5px}svg{width:100%;height:380px}.note{font-size:12px;color:var(--muted-foreground);line-height:1.6}
</style><div class="controls"><label>Measure <select id="measure" onchange="draw()"><option value="page">Page work, ms/frame</option><option value="bindGroups">Bind groups created/frame</option><option value="views">Views created/frame</option><option value="buffers">Buffers created/frame</option><option value="writeBuffer">Queued writes/frame</option><option value="writeBytes">Queued bytes/frame</option></select></label></div><div class="legend"><span><i class="key" style="background:var(--chart-1)"></i>Before</span><span><i class="key" style="background:var(--chart-2)"></i>Repaired</span></div><div id="plot"></div><p class="note">Page bars: median of three turn means; whiskers: full range. One lamp pair has a large CPU-load change and remains in the range. Creation/write bars: mean per frame; whiskers: every-frame range. No GPU ranking. Hover for values.</p><script>
const data=DATA;
function draw(){const key=document.querySelector('#measure').value,rows=data.rows,w=750,left=205,right=35,row=100,top=28,value=(r,v)=>key==='page'?r.variants[v].page_ms:r.variants[v].per_frame[key],max=Math.max(.01,...rows.flatMap(r=>['old','new'].map(v=>value(r,v).max)))*1.12,scale=(w-left-right)/max;let s=`<svg viewBox="0 0 ${w} 380" role="img" aria-label="Paired frame work before and after the browser repair">`;for(let i=0;i<5;i++){const x=max*i/4;s+=`<line x1="${left+x*scale}" x2="${left+x*scale}" y1="16" y2="320" stroke="var(--border)"/><text x="${left+x*scale}" y="347" text-anchor="middle" fill="var(--muted-foreground)">${x.toLocaleString(undefined,{maximumFractionDigits:2})}</text>`;}if(key==='page')s+=`<line x1="${left+4*scale}" x2="${left+4*scale}" y1="16" y2="320" stroke="var(--warning)" stroke-dasharray="5 5"/>`;rows.forEach((r,i)=>{const y=top+i*row,label=(r.scene==='lamps'?'Four Dynamic lamps':'Sea')+' '+r.height+'p';s+=`<text x="${left-12}" y="${y+25}" text-anchor="end" fill="var(--foreground)">${label}</text>`;['old','new'].forEach((v,j)=>{const d=value(r,v),n=key==='page'?d.median:d.mean,yy=y+j*25;s+=`<rect x="${left}" y="${yy}" height="18" width="${Math.max(.5,n*scale)}" fill="var(--chart-${j+1})"><title>${label} ${v}: ${n.toFixed(3)}, range ${d.min.toFixed(3)}..${d.max.toFixed(3)}</title></rect><line x1="${left+d.min*scale}" x2="${left+d.max*scale}" y1="${yy+9}" y2="${yy+9}" stroke="var(--foreground)"/>`;});});document.querySelector('#plot').innerHTML=s+'</svg>';}
draw();</script>'''.replace('DATA',json.dumps(chart,separators=(',',':')))
out.with_suffix('.html').write_text(document,encoding='utf-8')
print('PASS collected all paired samples, quality work, clocks, pictures and recovery')
