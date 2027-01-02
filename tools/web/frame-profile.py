"""Summarise optional CPU attribution without presenting profiled costs as normal timings."""
from pathlib import Path
from collections import defaultdict
import json,sys

source=Path(sys.argv[1]);value=json.loads(source.read_text(encoding='utf-8'))
profile=json.loads(source.with_suffix('.cpuprofile').read_text(encoding='utf-8'))
nodes={n['id']:n for n in profile['nodes']};parent={}
for n in nodes.values():
    for child in n.get('children',[]):parent[child]=n['id']
self_ms=defaultdict(float);inclusive_ms=defaultdict(float);categories=defaultdict(float)
for sample,delta in zip(profile['samples'],profile['timeDeltas']):
    ms=delta/1000;self_ms[sample]+=ms
    call=nodes[sample]['callFrame'];name=call['functionName'];url=call.get('url','')
    category='idle' if name in ['(idle)','(root)'] else 'gc' if name=='(garbage collector)' else 'wasm' if 'wasm' in url or name.startswith('$') else 'javascript'
    categories[category]+=ms
    while True:
        inclusive_ms[sample]+=ms
        if sample not in parent:break
        sample=parent[sample]
def rows(cost):
    return [{'function':nodes[i]['callFrame']['functionName'],'ms':round(ms,3)} for i,ms in sorted(cost.items(),key=lambda x:-x[1])[:40]]
result={'status':value['status'],'instrumented':True,'frames':len(value['cpu']['samples']),'page_ms':value['taskMsPerFrame'],'cpu_load':value['cpuLoadPercent'],'categories_ms':dict(categories),'self':rows(self_ms),'inclusive':rows(inclusive_ms),'commands_per_frame':{op:n/60 for op,n in value['attribution']['commands'].items()},'calls':{name:{'calls_per_frame':row['calls']/60,'ms_per_frame':row['ms']/60,'bytes_per_frame':row['bytes']/60} for name,row in value['attribution']['calls'].items()}}
target=source.with_suffix('.attribution.json');target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
