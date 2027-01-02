"""Run the agreed quality matrix, at most two single-threaded jobs at once.

Resumes an existing receipt only when the executable fingerprints still match.
No timing result from this runner is a performance measurement.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--root', type=Path, default=Path('.scratch'))
p.add_argument('--variants', nargs='+', default=['baseline','threshold15','threshold20','relative','cap2048','cap4096','calm-flat','grow-slow','threshold15-cap2048','threshold15-cap4096'])
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
report = json.loads(a.out.read_text(encoding='utf-8')) if a.out.exists() else {'executables': {}, 'rows': []}
jobs = []
cases = [('tower', seed, case) for case in range(5) for seed in range(1,25)]
cases += [('bowl', seed, 0) for seed in range(1,37)]
cases += [('light', seed, case) for case in range(2) for seed in range(1,9)]
cases += [(kind, 0, 0) for kind in ['minute', 'ridge', 'heap', 'ragdolls']]
done = {(r['variant'],r['kind'],r['seed'],r['case']) for r in report['rows']}
for variant in a.variants:
    fixture = (a.root / ('phys3-finer-' + variant)).resolve()
    exe = fixture / 'quality.exe'
    sha = hashlib.sha256(exe.read_bytes()).hexdigest()
    previous = report['executables'].get(variant)
    if previous and previous['sha256'] != sha:
        raise RuntimeError(f'{variant} executable changed; use a fresh output receipt')
    report['executables'][variant] = {'sha256': sha, 'experiment': json.loads((fixture / 'experiment.json').read_text(encoding='utf-8'))}
    jobs += [(variant,fixture,exe,kind,seed,case) for kind,seed,case in cases if (variant,kind,seed,case) not in done]

def run(job):
    variant,fixture,exe,kind,seed,case = job
    child = subprocess.Popen([str(exe),kind,str(seed),str(case)], cwd=fixture,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8',
        env=dict(os.environ,BLOOD_THREADS='1',SDL_AUDIO_DRIVER='dummy'))
    try:
        output,_ = child.communicate(timeout=300)
    except subprocess.TimeoutExpired:
        child.terminate(); child.communicate(); raise
    if child.returncode:
        raise RuntimeError(f'{variant} {kind}/{seed}/{case}: {output[-4000:]}')
    row = json.loads(next(line for line in output.splitlines() if line.startswith('{')))
    assert (row['kind'],row['seed'],row['case']) == (kind,seed,case), (job,row)
    row['variant'] = variant
    return row

a.out.parent.mkdir(parents=True,exist_ok=True)
print(f'{len(jobs)} quality cases; at most 2 single-threaded jobs, no performance timing',flush=True)
with ThreadPoolExecutor(max_workers=2) as pool:
    futures = [pool.submit(run,job) for job in jobs]
    for i,future in enumerate(as_completed(futures),1):
        row=future.result()
        report['rows'].append(row)
        a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        if i%10==0 or row['kind'] in ['minute','ridge','heap','ragdolls']:
            print(f'{i}/{len(jobs)} complete; {row["variant"]} {row["kind"]} seed{row["seed"]} case{row["case"]}',flush=True)
print('PASS requested quality observations collected',flush=True)
