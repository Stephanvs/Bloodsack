"""Build the ten retained finer-step policies without a third-party engine dependency."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--base',type=Path)
p.add_argument('--source-ref',default='HEAD')
p.add_argument('--root',type=Path,default=Path('.scratch'))
p.add_argument('--variants',nargs='+',default=['baseline','threshold15','threshold20','relative','cap2048','cap4096','calm-flat','grow-slow','threshold15-cap2048','threshold15-cap4096'])
a=p.parse_args()
tools=Path(__file__).resolve().parent
for variant in a.variants:
    dest=(a.root/('phys3-finer-'+variant)).resolve()
    if not (dest/'experiment.json').exists():
        command=['python',str(tools/'finer_prepare.py'),'--source-ref',a.source_ref,'--out',str(dest),'--variant',variant]
        if a.base:
            command += ['--base',str(a.base)]
        subprocess.run(command,check=True)
    metadata=json.loads((dest/'experiment.json').read_text(encoding='utf-8'))
    assert metadata['variant']==variant and not metadata['census']
    # A newly added, unreachable entry does not change the existing quality
    # executable. Preserve that binary and its receipt; build the cost entry once.
    shutil.copyfile(tools/'finer_cost.blood.in',dest/'duel/finer_cost.blood')
    metadata['inputs']={p.relative_to(dest).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*.blood')}
    (dest/'experiment.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8',newline='\n')
    for entry,exe in [('duel.finer_quality.main','quality.exe'),('duel.finer_cost.main','cost.exe')]:
        if (dest/exe).exists():
            continue
        log=dest/(exe+'.build.log')
        with log.open('w',encoding='utf-8',newline='\n') as out:
            result=subprocess.run(['blood','build',entry,'--release','-o',exe],cwd=dest,stdout=out,stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f'{variant} {entry}: {log.read_text(encoding="utf-8")[-6000:]}')
        print('built',variant,exe,flush=True)
