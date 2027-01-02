"""Collect exact report-scan counts in isolated counter carriers, at most two jobs."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
report={'schema':['eligible_pairs','possible_manifolds','possible_points','scanned_manifolds','scanned_points','short_circuit_pairs'],'executables':{},'rows':[]}
jobs=[]
for variant in ['baseline','candidate']:
    folder=(a.root/(variant+'-count')).resolve();exe=folder/'count.exe'
    report['executables'][variant]={'sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'experiment':json.loads((folder/'experiment.json').read_text(encoding='utf-8'))}
    jobs += [(variant,exe,scene) for scene in ['heap1000','heap2000','dolls160','rain5000','tower20']]
def run(job):
    variant,exe,scene=job
    output=subprocess.check_output([str(exe),scene],cwd=exe.parent,stderr=subprocess.STDOUT,text=True,encoding='utf-8',env=dict(os.environ,BLOOD_THREADS='1'),timeout=180)
    row=json.loads(next(l for l in output.splitlines() if l.startswith('{')))
    assert row['scene']==scene and len(row['rows'])==row['steps'] and all(len(r)==6 for r in row['rows'])
    row['variant']=variant
    row['totals']=[sum(r[i] for r in row['rows']) for i in range(6)]
    return row
with ThreadPoolExecutor(max_workers=2) as pool:
    for result in as_completed([pool.submit(run,job) for job in jobs]):
        row=result.result();report['rows'].append(row)
        print(row['variant'],row['scene'],row['totals'],row['digest'],flush=True)
for scene in ['heap1000','heap2000','dolls160','rain5000','tower20']:
    before,after=[next(r for r in report['rows'] if r['variant']==v and r['scene']==scene) for v in ['baseline','candidate']]
    assert before['digest']==after['digest'],scene
    assert all(x[:3]==y[:3] for x,y in zip(before['rows'],after['rows'])),scene
    assert before['totals'][1:3]==before['totals'][3:5],scene
    assert after['totals'][3]<=after['totals'][1] and after['totals'][4]<=after['totals'][2],scene
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
print('PASS counts and final digests agree',flush=True)
