"""Add the explicitly requested late-motion observation, without rerunning other quality rows."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,default=Path('.scratch'))
p.add_argument('--quality',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--variants',nargs='+',default=['baseline','threshold15','threshold20','relative','cap2048','cap4096','calm-flat','grow-slow','threshold15-cap2048','threshold15-cap4096'])
a=p.parse_args()
quality=json.loads(a.quality.read_text(encoding='utf-8'))
report=json.loads(a.out.read_text(encoding='utf-8')) if a.out.exists() else {'method':'Same five default-config towers,5 seconds settling then60 seconds; late window is final10 seconds. Original full-sway and digest must match.','rows':[]}
for variant in a.variants:
    if any(r['variant']==variant for r in report['rows']):
        continue
    folder=(a.root/('phys3-finer-'+variant)).resolve()
    shutil.copyfile(Path(__file__).with_name('finer_sway.blood.in'),folder/'duel/finer_sway.blood')
    with (folder/'sway.build.log').open('w',encoding='utf-8',newline='\n') as log:
        result=subprocess.run(['blood','build','duel.finer_sway.main','--release','-o','sway.exe'],cwd=folder,stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError((folder/'sway.build.log').read_text(encoding='utf-8')[-4000:])
    child=subprocess.Popen([str(folder/'sway.exe')],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',env=dict(os.environ,BLOOD_THREADS='1'))
    try:
        output,_=child.communicate(timeout=120)
    except subprocess.TimeoutExpired:
        child.terminate(); child.communicate(); raise
    if child.returncode:
        raise RuntimeError(output[-4000:])
    row=json.loads(next(line for line in output.splitlines() if line.startswith('{')))
    original=next(r for r in quality['rows'] if r['variant']==variant and r['kind']=='minute')
    assert row['digest']==original['digest'] and row['full_sway_mm']==original['sway_mm'] and row['final_sway_mm']==original['final_sway_mm'],variant
    row.update(variant=variant,executable_sha256=hashlib.sha256((folder/'sway.exe').read_bytes()).hexdigest())
    report['rows'].append(row)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(variant,row['last_ten_seconds_sway_mm'],row['last_ten_seconds_peak_speed_mm_s'],flush=True)
