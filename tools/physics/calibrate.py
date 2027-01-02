"""Measure Windows cycle-query cost with counter_cost.blood.in on a chosen core.

Copy that template to FIXTURE/duel/counter_cost.blood, then build
duel.counter.main as counter-cost.exe. Use the serial_mask from the stage receipt.
"""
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
p.add_argument('--mask', type=int, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
if a.mask <= 0 or a.mask.bit_count() != 1:
    p.error('--mask must select exactly one logical processor')
fixture = a.fixture.resolve()
exe = fixture / 'counter-cost.exe'
k = ctypes.windll.kernel32
k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
child = subprocess.Popen([str(exe)], cwd=fixture, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                         env=dict(os.environ, BLOOD_THREADS='1'))
if not k.SetProcessAffinityMask(int(child._handle), a.mask):
    child.terminate()
    child.communicate()
    raise ctypes.WinError()
try:
    text, _ = child.communicate(timeout=30)
except subprocess.TimeoutExpired:
    child.terminate()
    child.communicate()
    raise
if child.returncode:
    raise RuntimeError(text[-4000:])
samples = json.loads(next(line for line in text.splitlines() if line.startswith('[')))
assert len(samples) == 32 and all(value > 0 for value in samples)
report = dict(serial_mask=a.mask, samples_cycles_per_query=samples,
              median=statistics.median(samples), minimum=min(samples), maximum=max(samples),
              executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
              method='32 blocks of 10000 Windows thread-cycle queries; includes loop/control overhead; one pinned core; not physics timing')
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
print(a.out)
