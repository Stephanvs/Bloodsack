"""Collect paired repair evidence without dropping samples or confounded windows."""
from pathlib import Path
import hashlib,json,sys
from frame_pairs import summarise_pairs,validate_quality,spread,FACTORIES,WORK

folder=Path(sys.argv[1]);out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True)
read=lambda path:json.loads(path.read_text(encoding='utf-8'))
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
prior_runs=[]
for scene in ['lamps','sea']:
    for turn in range(3):
        path=folder/f'paired-{scene}-r{turn}.json'
        prior_runs.append(read(path)|{'scene':scene,'turn':turn,'telemetry':read(path.with_suffix('.turn.json'))})
final_runs=[];runs=[]
for scene in ['lamps','sea']:
    path=folder/('paired-final-'+scene+'.json');raw=read(path)
    final_runs.append(raw|{'scene':scene,'telemetry':read(path.with_suffix('.turn.json'))})
    for pair in range(3):
        rows=[r for r in raw['rows'] if r['pair']==pair]
        runs.append(raw|{'scene':scene,'turn':pair,'rows':rows,'order':[r['variant'] for r in rows]})
rows=summarise_pairs(runs)
quality=validate_quality(read(folder/'quality-sea.json'))
assert quality['hashes']['candidate']==runs[0]['hashes']['candidate']
quality['telemetry']=read(folder/'quality-sea.turn.json')
quality_rows={choice:{'page_ms':spread([r['pageMs'] for r in quality['rows'] if r['choice']==choice]),'cpu_load':spread([r['cpuLoad'] for r in quality['rows'] if r['choice']==choice]),'per_frame':{key:spread([f.get(key,0) for r in quality['rows'] if r['choice']==choice for f in r['frameCounts']])|{'mean':sum(r['counts'].get(key,0) for r in quality['rows'] if r['choice']==choice)/180} for key in FACTORIES+WORK}} for choice in ['native','fast']}
proofs={name:read(folder/(name+'.json')) for name in ['picture-sea-baseline','cache-stress','cache-recovery']}
assert all(p['status']=='PASS' for p in proofs.values())
for name,p in proofs.items():
    if 'hashes' in p:assert p['hashes']['candidate']==runs[0]['hashes']['candidate']
    if name.startswith('picture-'):assert len({r['pixels'] for r in p['rows']})==1 and len({r['picture'] for r in p['rows']})==1
proofs['large-upload']=read(folder/'large-upload.json')
assert proofs['large-upload']['driver']==runs[0]['hashes']['candidate']
assert proofs['large-upload']['largeUpload']['destroyed'] and proofs['large-upload']['largeUpload']['pictureMatches']
assert proofs['picture-sea-baseline']['device']['request']['requiredFeatures']==[]
assert proofs['picture-sea-baseline']['device']['buffers']==8 and proofs['picture-sea-baseline']['device']['textures']==4
trace=proofs['cache-stress']['rows'][0]['trace']
assert all(r['arenaBytes']<=r['arenaLimit'] for r in trace)
assert len({r['arenaBytes'] for r in trace[-5:]})==1
assert proofs['cache-recovery']['rows'][0]['recovery']['retired']['arenaBytes']==0
prior={'runs':prior_runs,'summary':summarise_pairs(prior_runs),'quality':read(folder/'pre-cap/quality-sea.json'),'quality_telemetry':read(folder/'pre-cap/quality-sea.turn.json'),'proofs':{name:read(folder/('pre-cap/'+name+'.json')) for name in ['cache-stress','cache-recovery','picture-sea-baseline']},'pictures':{name:read(folder/(name+'.json')) for name in ['picture-lamps','picture-sea']}}
clock_probe={'turn':read(folder/'profile-sea.turn.json'),'windows':[]}
for size in ['1280x720','1920x1080']:
    p=read(folder/('profile-sea-'+size+'.json'))
    clock_probe['windows'].append({'size':size,'origin':p['picture']['origin'],**{k:p[k] for k in ['cpu','gpu']}})
result={
 'status':'PASS','base':'f2c9c47143e46d8dea604c6ed3bc72f6ca1e0a92cfcbcd93d1db7c3096337f87','driver_source_commit':'57709fb920f91fdeb0922b53644e5791c3bbe6ec9bc9e19c1372ee213cfd5b59',
 'method':{'pairs_per_scene_size':3,'card_turns_per_scene':1,'warm_per_variant_per_size':30,'frames_per_window':60,'order':['old/new','new/old','old/new'],'sea_size_order':['720p/1080p'],'lamps_restart':'authored End/Play again between pairs, outside measurement; same game instance and device','cpu':'CDP TaskDuration difference per 60 live frames, no GPU timestamp window or CPU profiler','counts':'exact native WebGPU calls, per-frame entries plus aggregate counters','load':'sampled independently for each window; no quiet-computer claim','quality':'three alternating native/fast pairs on one game and device; 60 warm and 60 measured frames each','range':'full range of three window means in one turn; no confidence interval','prior_version':'six earlier independent turns before the retained loading-arena cap; all samples and load confounds retained separately'},
 'payloads':{name:{f:sha(folder/'delivery'/name/f) for f in ['game.wasm','host.mjs','index.html']} for name in ['lamps','sea']},
 'summary':rows,'quality_summary':quality_rows,'runs':final_runs,'quality':quality,'proofs':proofs,'before_arena_cap':prior,'clock_probe':clock_probe,
 'attribution':{name:read(folder/(name+'.attribution.json')) for name in ['profile-lamps','profile-sea-1280x720','profile-sea-1920x1080']}}
records=[]
for key,value in result.items():
    encoded='[\n'+',\n'.join(json.dumps(row,separators=(',',':')) for row in value)+'\n]' if isinstance(value,list) else json.dumps(value,separators=(',',':'))
    records.append(json.dumps(key)+':'+encoded)
out.with_suffix('.json').write_text('{\n'+',\n'.join(records)+'\n}\n',encoding='utf-8')

chart={'rows':rows,'quality':quality_rows}
document='''<!doctype html><meta charset="utf-8"><style>
body{margin:0;font:14px var(--font-sans);color:var(--foreground)}select{font:inherit;color:inherit;background:var(--secondary);border:1px solid var(--border);border-radius:var(--radius);padding:6px}.controls{display:flex;gap:12px;align-items:center;margin-bottom:16px}.legend{display:flex;gap:20px;margin:12px 0;color:var(--muted-foreground)}.key{display:inline-block;width:10px;height:10px;margin-right:5px}svg{width:100%;height:380px}.note{font-size:12px;color:var(--muted-foreground);line-height:1.6}
</style><div class="controls"><label>Measure <select id="measure" onchange="draw()"><option value="page">Page work, ms/frame</option><option value="bindGroups">Bind groups created/frame</option><option value="views">Views created/frame</option><option value="buffers">Buffers created/frame</option><option value="writeBuffer">Queued writes/frame</option><option value="writeBytes">Queued bytes/frame</option></select></label></div><div class="legend"><span><i class="key" style="background:var(--chart-1)"></i>Before</span><span><i class="key" style="background:var(--chart-2)"></i>Repaired</span></div><div id="plot"></div><p class="note">Page bars: median of three paired 60-frame window means in one turn per scene; whiskers: full range. Creation/write bars: mean per frame; whiskers: every-frame range. The report retains the earlier uncapped version separately, including its CPU-load confound. Dashed line: 4 ms goal. No GPU ranking. Hover for values.</p><script>
const data=DATA;
function draw(){const key=document.querySelector('#measure').value,rows=data.rows,w=750,left=205,right=35,row=100,top=28,value=(r,v)=>key==='page'?r.variants[v].page_ms:r.variants[v].per_frame[key],max=Math.max(.01,...rows.flatMap(r=>['old','new'].map(v=>value(r,v).max)))*1.12,scale=(w-left-right)/max;let s=`<svg viewBox="0 0 ${w} 380" role="img" aria-label="Paired frame work before and after the browser repair">`;for(let i=0;i<5;i++){const x=max*i/4;s+=`<line x1="${left+x*scale}" x2="${left+x*scale}" y1="16" y2="320" stroke="var(--border)"/><text x="${left+x*scale}" y="347" text-anchor="middle" fill="var(--muted-foreground)">${x.toLocaleString(undefined,{maximumFractionDigits:2})}</text>`;}if(key==='page')s+=`<line x1="${left+4*scale}" x2="${left+4*scale}" y1="16" y2="320" stroke="var(--warning)" stroke-dasharray="5 5"/>`;rows.forEach((r,i)=>{const y=top+i*row,label=(r.scene==='lamps'?'Four Dynamic lamps':'Sea')+' '+r.height+'p';s+=`<text x="${left-12}" y="${y+25}" text-anchor="end" fill="var(--foreground)">${label}</text>`;['old','new'].forEach((v,j)=>{const d=value(r,v),n=key==='page'?d.median:d.mean,yy=y+j*25;s+=`<rect x="${left}" y="${yy}" height="18" width="${Math.max(.5,n*scale)}" fill="var(--chart-${j+1})"><title>${label} ${v}: ${n.toFixed(3)}, range ${d.min.toFixed(3)}..${d.max.toFixed(3)}</title></rect><line x1="${left+d.min*scale}" x2="${left+d.max*scale}" y1="${yy+9}" y2="${yy+9}" stroke="var(--foreground)"/>`;});});document.querySelector('#plot').innerHTML=s+'</svg>';}
draw();</script>'''.replace('DATA',json.dumps(chart,separators=(',',':')))
out.with_suffix('.html').write_text(document,encoding='utf-8')
print('PASS collected all paired samples, quality work, clocks, pictures and recovery')
