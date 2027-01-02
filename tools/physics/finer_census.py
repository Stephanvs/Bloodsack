"""Run observation-only finer-step counts; these are not timing measurements."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--fixture', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--mask', type=int, default=65536)
a = p.parse_args()
fixture = a.fixture.resolve()
exe = fixture / 'census.exe'
k = ctypes.windll.kernel32
k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
report = dict(experiment=json.loads((fixture / 'experiment.json').read_text(encoding='utf-8')),
              executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
              method='Observation-only; retained mixed heap, sleeping disabled, 240 steps; no timing claim',
              histogram_upper_mm=[0, .25, .5, 1, 1.8, 3, 4.5, 6, 10, 15, 20, 30, 50, 100, 300, None],
              rows=[])
for count in [1000, 2000]:
    child = subprocess.Popen([str(exe), str(count), '240'], cwd=fixture,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8',
        env=dict(os.environ, BLOOD_THREADS='1'))
    if not k.SetProcessAffinityMask(int(child._handle), a.mask):
        child.terminate(); child.communicate(); raise ctypes.WinError()
    try:
        output, _ = child.communicate(timeout=120)
    except subprocess.TimeoutExpired:
        child.terminate(); child.communicate(); raise
    if child.returncode:
        raise RuntimeError(output[-4000:])
    row = json.loads(next(line for line in output.splitlines() if line.startswith('{')))
    assert len(row['rows']) == 240 and all(len(v) in [64,68] for v in row['rows'])
    row['summary'] = dict(
        steps_any_2x=sum(v[10] > 0 for v in row['rows']),
        steps_any_4x=sum(v[11] > 0 for v in row['rows']),
        body_steps_2x=sum(v[10] for v in row['rows']),
        body_steps_4x=sum(v[11] for v in row['rows']),
        cap_overflow_steps=sum(v[7] for v in row['rows']),
        all_space_2x_steps=sum(v[8] == 2 for v in row['rows']),
        all_space_4x_steps=sum(v[8] == 4 for v in row['rows']),
        mean_effective_substeps=statistics.mean(v[12]/count for v in row['rows']),
        raw_depth_histogram=[sum(v[24+i] for v in row['rows']) for i in range(16)],
        smoothed_depth_histogram=[sum(v[40+i] for v in row['rows']) for i in range(16)],
        request_totals=[sum(v[56+i] for v in row['rows']) for i in range(8)],
    )
    report['rows'].append(row)
    print(count, row['summary'], flush=True)
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
