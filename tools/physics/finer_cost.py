"""One-core cycle trials, with baseline bookends around each scene's variant set.

Run each --round through the shared timing runner. All starts are rebuilt; setup
is outside each executable's 60-step CPU intervals. No candidate is selected.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,default=Path('.scratch'))
p.add_argument('--round',type=int,choices=[0,1,2],required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--mask',type=int,default=65536)
p.add_argument('--variants',nargs='+',default=['threshold15','threshold20','relative','cap2048','cap4096','calm-flat','grow-slow','threshold15-cap2048','threshold15-cap4096'])
p.add_argument('--scenes',nargs='+',default=['heap1000','heap2000','rain5000','tower20'])
a=p.parse_args()
variants=a.variants
scenes=a.scenes
if a.round%2:
    variants.reverse(); scenes.reverse()
report=json.loads(a.out.read_text(encoding='utf-8')) if a.out.exists() else {'executables':{},'rows':[],
    'method':'One pinned logical processor; owner-thread cycles; 60-step blocks exclude setup/output; three rounds reverse scene/variant order; baseline before and after each scene set',
    'serial_mask':a.mask}
assert report['serial_mask']==a.mask
k=ctypes.windll.kernel32
k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
for variant in ['baseline']+variants:
    folder=(a.root/('phys3-finer-'+variant)).resolve()
    exe=folder/'cost.exe'; sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    previous=report['executables'].get(variant)
    if previous and previous['sha256']!=sha:
        raise RuntimeError(f'{variant} executable changed; use a fresh receipt')
    report['executables'][variant]={'sha256':sha,'experiment':json.loads((folder/'experiment.json').read_text(encoding='utf-8'))}
done={(r['round'],r['scene'],r['variant'],r['role']) for r in report['rows']}
for scene in scenes:
    for variant,role in [('baseline','before')]+[(v,'candidate') for v in variants]+[('baseline','after')]:
        if (a.round,scene,variant,role) in done:
            continue
        folder=(a.root/('phys3-finer-'+variant)).resolve()
        child=subprocess.Popen([str(folder/'cost.exe'),scene],cwd=folder,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',env=dict(os.environ,BLOOD_THREADS='1'))
        if not k.SetProcessAffinityMask(int(child._handle),a.mask):
            child.terminate(); child.communicate(); raise ctypes.WinError()
        try:
            output,_=child.communicate(timeout=120)
        except subprocess.TimeoutExpired:
            child.terminate(); child.communicate(); raise
        if child.returncode:
            raise RuntimeError(output[-4000:])
        row=json.loads(next(line for line in output.splitlines() if line.startswith('{')))
        assert row['scene']==scene and len(row['cycles'])*60==row['steps']
        row.update(round=a.round,variant=variant,role=role,cycles_per_step=sum(row['cycles'])/row['steps'])
        report['rows'].append(row)
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(f'round{a.round+1} {scene} {variant}/{role}: {row["cycles_per_step"]/1e6:.3f} Mcycles/step',flush=True)
