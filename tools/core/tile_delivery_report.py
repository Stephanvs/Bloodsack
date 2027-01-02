#!/usr/bin/env python3
"""Collect completed tile-delivery readings into a small reviewable JSON and HTML chart."""
import json
from pathlib import Path
import tile_delivery as d


def read(name):
    return json.loads((d.TASK/name).read_text(encoding='utf-8'))


def stages(name):
    row = read(name)
    frames = row.pop('frames')
    row.pop('startup')
    row['slowest'] = sorted(frames,key=lambda r:r['total_ns'],reverse=True)[:12]
    row['adoptions'] = [r for r in frames if r['adoption_ns']]
    return row


def main():
    native = [read(f'native-{n}-{speed}.json') for n in range(1,4) for speed in (12,100)]
    edge = [{k:v for k,v in read(f'edge-after-{n}-{speed}.json').items() if k not in ('steps','presented')}
            for n in range(1,4) for speed in (12,100)]
    starter = [read(f'starter-{n}-{mode}.json') for n in range(1,4) for mode in ('before','after')]
    data = dict(runtime_base='e1eef2db605295d86e4ec0f52824fd766fc47d0189c93073acb0ee4163986fbe',
                compiler='0.0.30',maker=read('author-flow.json'),inventory=read('inventory.json'),
                author_walk=read('author-walk.json'),native=native,edge=edge,starter=starter,
                starter_diagnostic=read('starter-diagnostic.json'),
                stages_before=[stages(f'stages-{n}.json') for n in range(1,4)],
                stages_after=[stages(f'stages-after-{n}.json') for n in range(1,4)],
                mutations=read('compact-mutations.json')+[read('mark-mutation.json')])
    folder=d.ROOT/'docs/design/research/tile-guide-delivery'
    folder.mkdir(exist_ok=True)
    d.put(folder/'readings.json',json.dumps(data,indent=2)+'\n')
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tile guide delivery readings</title>
<style>
body{margin:0;color:var(--foreground,#253046);font:14px/1.5 var(--font-sans,system-ui)}
p{margin:0 0 14px}h2{font-size:17px;margin:0 0 12px}.muted{color:var(--muted-foreground,#687389)}
.panel{background:var(--card,#f5f7fa);padding:16px;border-radius:var(--radius,10px);margin:14px 0}
.controls{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:16px}select{font:inherit;color:inherit;background:var(--secondary,#e9edf4);border:1px solid var(--border,#c5ceda);border-radius:6px;padding:5px}
.row{display:grid;grid-template-columns:112px minmax(0,1fr) 80px;gap:10px;align-items:center;margin:8px 0;font-size:12px}.track{height:16px;background:var(--secondary,#e8edf5);border-radius:3px}.bar{height:16px;border-radius:3px;min-width:2px}.number{text-align:right;font:12px var(--font-mono,monospace)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:20px}table{border-collapse:collapse;width:100%;font-size:12px}th,td{text-align:right;padding:6px 9px;border-bottom:1px solid var(--border,#c7d0de)}th:first-child,td:first-child{text-align:left}.scroll{overflow-x:auto}.strong{font-size:23px;font-weight:650}.stats{display:flex;gap:28px;flex-wrap:wrap}
</style>
<p>Real files from the guide: 1,024 pages in a 4,096 Ã— 4,096 world. Native and Edge readings use ordinary hosts with private measurement markers. All caches outside each new process were left in place.</p>
<div class="panel stats"><div><div class="strong">49.56 s</div><span class="muted">maker, including first compile</span></div><div><div class="strong">69.32 MB</div><span class="muted">file content, 71.34 MB allocated</span></div><div><div class="strong" id="loading"></div><span class="muted">later Loading tiles frames</span></div></div>
<div class="panel"><h2>Walking through the real files</h2><div class="controls"><label>Speed <select id="speed"><option value="12">12 m/s</option><option value="100">100 m/s</option></select></label><label>Reading <select id="metric"><option value="first">First complete picture, ms</option><option value="work">Longest host work, ms</option><option value="gap">Longest reported picture gap, ms</option></select></label></div><div class="grid"><div><b>Native initial reading</b><div id="native"></div></div><div><b>Edge with one-pass admission</b><div id="edge"></div></div></div><p class="muted">Native starts after SDL initialization; Edge starts at navigation. Work excludes display waiting; Edge work also excludes the separately recorded inspector call. Native gaps are between submissions; Edge gaps are between GPU-completion callbacks. Both sets precede the joined renderer-inventory repair.</p></div>
<div class="panel"><h2>Page adoption, before and after the one-pass repair</h2><div id="adoption"></div><p class="muted">Each bar is one walking page adoption. Three fresh-process routes per version; 12 adoptions each. Geometry marks and cells match ordinary edits in the independent oracle test.</p></div>
<div class="panel"><h2>First sack run of a fresh 2D game</h2><div id="starter"></div><p class="muted">Seconds through one hidden silent frame, including the compiler. Three never-built project pairs, same game namespace, shared compiler artifacts prepared for both variants. Pair order: before/after, after/before, before/after. Warm-ups are excluded.</p><p class="muted">Paired median +0.579 s; mean +2.466 s. A reverse-order diagnostic finished after in 49.8 s, while before exceeded its remaining 68.2 s allowance. That censored pair is excluded.</p></div>
<details><summary>Exact walking readings</summary><div class="scroll"><table><thead><tr><th>Host / round</th><th>m/s</th><th>First ms</th><th>Work ms</th><th>Gap ms</th><th>Loading</th></tr></thead><tbody id="table"></tbody></table></div></details>
<script>const D=DATA;
const colors=['var(--chart-1,#3486d1)','var(--chart-2,#28a78a)'];
function bars(id,rows,max){document.getElementById(id).innerHTML=rows.map(r=>`<div class="row"><span>${r.label}</span><div class="track"><div class="bar" style="width:${100*r.value/max}%;background:${colors[r.color||0]}"></div></div><span class="number">${r.value.toFixed(3)}</span></div>`).join('');}
const native=D.native.map(r=>({host:'Native',round:r.round,speed:r.speed,first:r.metrics.tile_first_ms,work:r.metrics.tile_worst_work_ms,gap:r.metrics.tile_worst_gap_ms,loading:r.metrics.tile_loading}));
const edge=D.edge.map(r=>({host:'Edge',round:r.round,speed:r.speed,first:r.firstCompleteMs,work:r.maxWorkMs,gap:r.maxPresentationGapMs,loading:r.loadingFrames}));
function draw(){const speed=Number(document.getElementById('speed').value),key=document.getElementById('metric').value,all=[...native,...edge].filter(r=>r.speed===speed),max=Math.max(...all.map(r=>r[key]))*1.05;for(const [id,rows]of[['native',native],['edge',edge]])bars(id,rows.filter(r=>r.speed===speed).map(r=>({label:`Round ${r.round}`,value:r[key],color:id==='edge'?1:0})),max);}
document.getElementById('speed').onchange=draw;document.getElementById('metric').onchange=draw;draw();
const ad=[...D.stages_before.flatMap((r,n)=>r.adoptions.map((f,i)=>({label:`Before ${n+1}.${i+1}`,value:f.adoption_ns/1e6,color:0}))),...D.stages_after.flatMap((r,n)=>r.adoptions.map((f,i)=>({label:`After ${n+1}.${i+1}`,value:f.adoption_ns/1e6,color:1})))];bars('adoption',ad,Math.max(...ad.map(r=>r.value))*1.05);
bars('starter',D.starter.map(r=>({label:`Pair ${r.round} ${r.mode}`,value:r.seconds,color:r.mode==='after'?1:0})),Math.max(...D.starter.map(r=>r.seconds))*1.05);
document.getElementById('loading').textContent=[...native,...edge].reduce((n,r)=>n+r.loading,0);
document.getElementById('table').innerHTML=[...native,...edge].map(r=>`<tr><td>${r.host} ${r.round}</td><td>${r.speed}</td><td>${r.first.toFixed(3)}</td><td>${r.work.toFixed(3)}</td><td>${r.gap.toFixed(3)}</td><td>${r.loading}</td></tr>`).join('');
</script></html>'''
    d.put(d.ROOT/'docs/design/research/tile-guide-delivery.html',html.replace('DATA',json.dumps(data,separators=(',',':'))))
    print('tile delivery: wrote readings and the self-contained comparison chart')


if __name__=='__main__':
    main()
