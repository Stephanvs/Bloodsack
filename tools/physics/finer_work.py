"""Count actual solver work for the six coordinator-approved policies and four starts."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--base',type=Path)
p.add_argument('--source-ref',default='HEAD')
p.add_argument('--root',type=Path,default=Path('.scratch'))
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
tools=Path(__file__).resolve().parent
variants=['baseline','threshold15','cap2048','cap4096','threshold15-cap2048','threshold15-cap4096']
scenes=['heap1000','heap2000','rain5000','tower20']
report={'method':'Exact instrumented execution counts, not timing. Same starts and step counts as finer_cost. Effective substeps are body-substep integrations / body-steps. Normal-point passes include biased and relaxed solves, excluding warm/bounce/joints.',
    'row_schema':['bodies','global_multiplier','global_substeps','bodies_2x','bodies_4x','body_integrations','normal_point_passes','manifold_passes','batch_passes','padded_normal_point_passes'],
    'executables':{},'rows':[]}
jobs=[]
for variant in variants:
    dest=(a.root/('phys3-finer-count-'+variant)).resolve()
    if not (dest/'experiment.json').exists():
        command=['python',str(tools/'finer_prepare.py'),'--source-ref',a.source_ref,'--out',str(dest),'--variant',variant,'--census']
        if a.base:
            command += ['--base',str(a.base)]
        subprocess.run(command,check=True)
    exe=dest/'count.exe'
    if not exe.exists():
        with (dest/'count.build.log').open('w',encoding='utf-8',newline='\n') as log:
            result=subprocess.run(['blood','build','duel.finer_count.main','--release','-o','count.exe'],cwd=dest,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError((dest/'count.build.log').read_text(encoding='utf-8')[-5000:])
    report['executables'][variant]={'sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'experiment':json.loads((dest/'experiment.json').read_text(encoding='utf-8'))}
    jobs += [(variant,dest,exe,scene) for scene in scenes]
    print('count carrier built',variant,flush=True)

def run(job):
    variant,dest,exe,scene=job
    child=subprocess.Popen([str(exe),scene],cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',env=dict(os.environ,BLOOD_THREADS='1'))
    try:
        output,_=child.communicate(timeout=180)
    except subprocess.TimeoutExpired:
        child.terminate(); child.communicate(); raise
    if child.returncode:
        raise RuntimeError(output[-4000:])
    row=json.loads(next(line for line in output.splitlines() if line.startswith('{')))
    assert row['scene']==scene and len(row['rows'])==row['steps']
    assert all(len(v)==10 for v in row['rows'])
    body_steps=sum(v[0] for v in row['rows'])
    row.update(variant=variant,summary=dict(
        effective_substeps=sum(v[5] for v in row['rows'])/body_steps,
        normal_point_passes_per_step=statistics.mean(v[6] for v in row['rows']),
        manifold_passes_per_step=statistics.mean(v[7] for v in row['rows']),
        padded_point_passes_per_step=statistics.mean(v[9] for v in row['rows']),
        body_steps_2x=sum(v[3] for v in row['rows']),body_steps_4x=sum(v[4] for v in row['rows']),
    ))
    return row

a.out.parent.mkdir(parents=True,exist_ok=True)
with ThreadPoolExecutor(max_workers=2) as pool:
    for future in as_completed([pool.submit(run,job) for job in jobs]):
        row=future.result(); report['rows'].append(row)
        a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(row['variant'],row['scene'],row['summary'],flush=True)
