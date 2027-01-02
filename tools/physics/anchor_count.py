"""Run the count-only shadow-anchor census, with at most two single-thread jobs."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--fixture',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args();fixture=a.fixture.resolve();exe=fixture/'count.exe'
report={'schema':['pairs_observed','geometric_queries','old_positive_geometric_queries','scoped_positive_geometric_queries','shadow_saved_queries','shadow_extra_queries','live_shadow_anchors','pose_bytes','pair_bytes','pair_with_pose_bytes','anchor_geometry_bytes','current_pairs','current_manifolds','positive_pairs','projected_inline_extra_bytes'],
 'method':'Count only on the unchanged selected-policy trajectory; independent shadow anchor survives skipped baseline refreshes, and expires during carries with an extra query charged. No hypothetical geometry is executed. All geometry counts mean initial narrow pair queries, as in the retained attribution report, excluding speculative rechecks/CCD.',
 'executable_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'experiment':json.loads((fixture/'experiment.json').read_text(encoding='utf-8')),'rows':[]}
def run(scene):
    output=subprocess.check_output([str(exe),scene],cwd=fixture,stderr=subprocess.STDOUT,text=True,encoding='utf-8',env=dict(os.environ,BLOOD_THREADS='1'),timeout=240)
    row=json.loads(next(l for l in output.splitlines() if l.startswith('{')))
    assert row['scene']==scene and len(row['rows'])==row['steps'] and all(len(r)==15 for r in row['rows'])
    row['summary']={}
    for window,rows in [('whole',row['rows']),('late60',row['rows'][-60:])]:
        totals=[sum(r[i] for r in rows) for i in range(6)]
        row['summary'][window]={'geometric_queries':totals[1],'positive_queries':totals[2],'scoped_positive_queries':totals[3],'saved_queries':totals[4],'extra_queries':totals[5],
         'net_saved':totals[4]-totals[5],'net_saved_fraction':(totals[4]-totals[5])/totals[1] if totals[1] else 0}
    row['summary']['peak_pairs']=max(r[11] for r in row['rows']);row['summary']['peak_manifolds']=max(r[12] for r in row['rows'])
    row['summary']['peak_projected_inline_extra_bytes']=max(r[14] for r in row['rows'])
    return row
with ThreadPoolExecutor(max_workers=2) as pool:
    for done in as_completed([pool.submit(run,scene) for scene in ['heap1000','heap2000','dolls160','rain5000','wall','tower20']]):
        row=done.result();report['rows'].append(row)
        print(row['scene'],row['summary'],row['digest'],flush=True)
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
h1000=next(r for r in report['rows'] if r['scene']=='heap1000')['summary']['whole']['net_saved_fraction']
h2000=next(r for r in report['rows'] if r['scene']=='heap2000')['summary']['late60']['net_saved_fraction']
report['gate']={'heap1000_whole':h1000,'heap2000_late60':h2000,'passes':h1000>=.10 and h2000>=.30}
a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
print('GATE',report['gate'],flush=True)
