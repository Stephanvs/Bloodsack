"""Write the first comparison from a complete, validated three-turn dataset."""
from pathlib import Path
import json,sys,hashlib
from frame_results import summarise,CASES,SIZES

folder=Path(sys.argv[1]);out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True)
result=summarise(folder)
labels={'starter':'3D starter, Play','mirror_low':'Large mirror room, Low','mirror_screen':'Large mirror room, Screen High','mirror_rays':'Large mirror room, ScreenAndRays High','lamps':'Starter, four High Dynamic lamps','ground':'Four-material terrain','sea':'Sea, two floating bodies','pool':'Pond, pour and crate (no glass pane)','starter-baseline':'Starter, baseline limits','sea-baseline':'Sea, baseline limits'}
result['method']={'turns':3,'warm_frames':60,'cpu_frames':60,'gpu_frames':60,'native_proxy_intervals':5,'draws_per_proxy_interval':16,'native_gpu_timestamps':False,'browser_gpu_timestamps':'additional timestamp-query feature only; asynchronous per-submission intervals summed by frame','page_cpu':'CDP TaskDuration difference per CPU-only 60-frame window','native_cpu':'game update, renderer recording and submit, excluding completion wait','range':'minimum and maximum of the three turn values','baseline_native':'the same native starter/sea rows are reused for baseline-device comparisons','query_control':'empty bracket and canvas-clear controls are retained separately'}
result['runs']=[]
sha=lambda text:hashlib.sha256(text.encode()).hexdigest()
result['native_payloads']={name:hashlib.sha256(path.read_bytes()).hexdigest() for name in CASES if '-baseline' not in name and (path:=folder.parent/f'native-{name}.exe').exists()}
control=folder.parent/'query-control.json'
if control.exists():result['timestamp_controls']=json.loads(control.read_text(encoding='utf-8'))
for name in CASES:
    for width,height in SIZES:
        for turn in range(3):
            b=json.loads((folder/f'{name}-r{turn}-{width}x{height}.json').read_text(encoding='utf-8'))
            key=name.replace('-baseline','');np=folder/f'{key}-native-r{turn}-{width}x{height}.json'
            n=json.loads(np.read_text(encoding='utf-8'));load=json.loads(np.with_suffix('.turn.json').read_text(encoding='utf-8'))
            result['runs'].append({'scene':name,'width':width,'height':height,'turn':turn,'source':b['source'],'payloads':b['hashes'],'device':b['ready'],'page_ms':b['taskMsPerFrame'],'script_ms':b['scriptMsPerFrame'],'layout_ms':b['layoutMsPerFrame'],'step_ms':[s['cpu'] for s in b['cpu']['samples']],'starts_ms':[s['at'] for s in b['cpu']['samples']],'gpu_ms':b['gpu']['gpu'],'submissions':b['gpu'].get('submissions',[1]*60),'gpu_skipped':b['gpu'].get('gpuSkipped',0),'page_cpu_load':b['cpuLoadPercent'],'programs':b['picture']['pipelines'],'browser_world_sha256':sha(json.dumps(b['picture']['world'],sort_keys=True,separators=(',',':'))),'native_cpu_ms':[s['cpu_ms'] for s in n['frames']],'native_submit_wait_ms':[s['submit_wait_ms'] for s in n['frames']],'native_repeated_draw_ms':n['repeated_draw_ms'],'native_cpu_load':load['measured_cpu_percent'],'native_world_sha256':sha(n['world'])})
records=[]
for key,value in result.items():
    encoded='[\n'+',\n'.join(json.dumps(row,separators=(',',':')) for row in value)+'\n]' if isinstance(value,list) else json.dumps(value,separators=(',',':'))
    records.append(json.dumps(key)+':'+encoded)
out.with_suffix('.json').write_text('{\n'+',\n'.join(records)+'\n}\n',encoding='utf-8')
def number(x):return f"{x['median']:.2f} [{x['min']:.2f}..{x['max']:.2f}]"
lines=['# Browser running-picture costs before performance repairs','','First look; three turns; milliseconds per frame, median [minimum..maximum]; no rankings from the Edge GPU column. [Samples and provenance]('+out.with_suffix('.json').name+') · [Method and limits](frame-cost-method.md) · [Interactive CPU chart]('+out.with_suffix('.html').name+')','','| Scene | Pixels | Edge page ms | D3D12 CPU ms | Edge GPU ms | D3D12 render proxy ms | CPU load Edge / native |','|---|---|---:|---:|---:|---:|---|']
lines[4:4]=['Screen High reports 3.68 ms of GPU elapsed time at 720p but 1.83 ms at 1080p, and terrain reports 2.25 versus 1.52 ms; these inversions need an explanation outside pixel count. Ordinary sea at 720p uses 3.53 ms of page work at 56..82% system load, versus baseline sea at 2.24 ms and 13..36%, so that difference cannot isolate the rendering limits.','']
for r in result['rows']:
    lines.append('| '+labels[r['scene']]+f" | {r['width']} x {r['height']} | "+number(r['page_ms'])+' | '+number(r['native_cpu_ms'])+' | '+(number(r['browser_gpu_ms']) if r['browser_gpu_ms'] else 'unavailable')+' | '+number(r['native_render_proxy_ms'])+f" | {r['browser_cpu_load']['min']:.0f}..{r['browser_cpu_load']['max']:.0f}% / {r['native_cpu_load']['min']:.0f}..{r['native_cpu_load']['max']:.0f}% |")
def cpu_pair(name):
    return '/'.join(f"{r['page_ms']['median']:.2f}" for r in result['rows'] if r['scene']==name)
ratios=[r['page_ms']['median']/r['native_cpu_ms']['median'] for r in result['rows'] if r['scene'] in ['starter','mirror_low','pool']]
lines+=['',f"At 720p/1080p, the starter ({cpu_pair('starter')} ms of page work) and Low mirror room ({cpu_pair('mirror_low')} ms) are cheap compared with the heavier scenes.",f"Four High Dynamic lamps are dear ({cpu_pair('lamps')} ms), while ScreenAndRays High costs {cpu_pair('mirror_rays')} ms in the room whose large mirror fills much of its picture.",f"The starter, Low mirror room and pool cost {min(ratios):.1f} to {max(ratios):.1f} times their matching native CPU work; the table keeps browser GPU timestamps separate from the native rendering completion proxy, and the wide load ranges limit smaller comparisons.",'']
out.with_suffix('.md').write_text('\n'.join(lines),encoding='utf-8')
chart={'rows':result['rows'],'labels':labels}
document='''<!doctype html><meta charset="utf-8"><style>
body{margin:0;font:14px var(--font-sans);color:var(--foreground)}button{color:inherit;background:var(--secondary);border:1px solid var(--border);border-radius:var(--radius);padding:6px 12px;cursor:pointer}button.active{border-color:var(--primary)}.controls{display:flex;gap:8px;align-items:center;margin-bottom:12px}.legend{display:flex;gap:18px;margin:12px 0;color:var(--muted-foreground)}.key{display:inline-block;width:10px;height:10px;margin-right:5px}.plot{height:620px;width:100%}svg{width:100%;height:620px}.note{font-size:12px;color:var(--muted-foreground);line-height:1.5}
</style><div class="controls"><button onclick="draw(1280)" id="b1280">1280 x 720</button><button onclick="draw(1920)" id="b1920">1920 x 1080</button><span>CPU milliseconds per frame</span></div><div class="legend"><span><i class="key" style="background:var(--chart-1)"></i>Edge page</span><span><i class="key" style="background:var(--chart-2)"></i>D3D12 update and recording</span></div><div class="plot" id="plot"></div><p class="note">Medians of three turn means; whiskers show the full turn range. Edge uses page-thread TaskDuration; native uses game update, recording and submit, without the GPU wait. The dashed mark is the 4 ms sea page-thread goal.</p><script>
const data=DATA;
function draw(width){for(const x of [1280,1920])document.querySelector('#b'+x).classList.toggle('active',x===width);const rows=data.rows.filter(r=>r.width===width),w=700,left=218,right=30,top=30,row=53,max=Math.max(8,...rows.map(r=>Math.max(r.page_ms.max,r.native_cpu_ms.max)))*1.05,scale=(w-left-right)/max;let s=`<svg viewBox="0 0 ${w} 620" role="img" aria-label="Page and native recording costs, ${width} pixels wide">`;for(let x=0;x<=max;x+=2)s+=`<line x1="${left+x*scale}" x2="${left+x*scale}" y1="20" y2="565" stroke="var(--border)"/><text x="${left+x*scale}" y="590" fill="var(--muted-foreground)" text-anchor="middle">${x}</text>`;s+=`<line x1="${left+4*scale}" x2="${left+4*scale}" y1="20" y2="565" stroke="var(--warning)" stroke-dasharray="5 5"/>`;rows.forEach((r,i)=>{const y=top+i*row;s+=`<text x="${left-10}" y="${y+13}" fill="var(--foreground)" text-anchor="end" font-size="11">${data.labels[r.scene]}</text>`;for(const [key,dy,col]of [['page_ms',0,1],['native_cpu_ms',17,2]]){const d=r[key];s+=`<rect x="${left}" y="${y+dy}" width="${d.median*scale}" height="12" fill="var(--chart-${col})"><title>${data.labels[r.scene]}: ${d.median.toFixed(2)} ms, ${d.min.toFixed(2)} to ${d.max.toFixed(2)}</title></rect><line x1="${left+d.min*scale}" x2="${left+d.max*scale}" y1="${y+dy+6}" y2="${y+dy+6}" stroke="var(--foreground)"/>`;}});document.querySelector('#plot').innerHTML=s+'</svg>';}
draw(1920);
</script>'''.replace('DATA',json.dumps(chart))
out.with_suffix('.html').write_text(document,encoding='utf-8')
print('PASS wrote '+str(out)+' comparison, data and interactive chart')
