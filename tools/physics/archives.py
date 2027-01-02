"""Compare complete saved physics states after each step; retain no archive files.

Build duel.archive.main as archive.exe in each prepared comparison fixture first.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base', type=Path, required=True)
parser.add_argument('--candidate', type=Path, required=True)
parser.add_argument('--widths', default='1,2,3,all')
parser.add_argument('--steps', type=int, default=240)
parser.add_argument('--cases', default='heap:2000,dolls:160')
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
if not 1 <= args.steps <= 2400:
    parser.error('--steps must be between 1 and 2400')
widths = [os.cpu_count() or 1 if value == 'all' else int(value) for value in args.widths.split(',')]
cases = [(scene, int(count)) for scene, count in (part.split(':', 1) for part in args.cases.split(','))]
if not cases or any(scene not in ['heap', 'dolls'] or count < 1 for scene, count in cases):
    parser.error('--cases must contain positive heap:COUNT or dolls:COUNT pairs')
if not widths or min(widths) < 1:
    parser.error('--widths must contain positive integers or all')
executables = [(args.base / 'archive.exe').resolve(), (args.candidate / 'archive.exe').resolve()]
report = {'steps': args.steps, 'comparison': 'every byte of Space.to_bytes after every step, frozen serial versus candidate width',
          'exe_sha256': [hashlib.sha256(path.read_bytes()).hexdigest() for path in executables], 'rows': []}

def read_exact(stream, size):
    chunks = []
    while size:
        data = stream.read(size)
        if not data:
            raise RuntimeError('Archive stream ended early')
        chunks.append(data)
        size -= len(data)
    return b''.join(chunks)

for scene, count in cases:
    for width in widths:
        started = time.perf_counter()
        children = [subprocess.Popen([str(exe), scene, str(count), str(args.steps)], cwd=exe.parent,
                                     env=dict(os.environ, BLOOD_THREADS=str(threads)), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for exe, threads in zip(executables, [1, width])]
        try:
            sizes = [struct.unpack('<Q', read_exact(child.stdout, 8))[0] for child in children]
            assert sizes == [args.steps, args.steps], sizes
            total = 0
            for step in range(args.steps):
                sizes = [struct.unpack('<Q', read_exact(child.stdout, 8))[0] for child in children]
                assert sizes[0] == sizes[1], (scene, width, step, 'length', sizes)
                before, after = [read_exact(child.stdout, size) for child, size in zip(children, sizes)]
                if before != after:
                    first = next(i for i, (a, b) in enumerate(zip(before, after)) if a != b)
                    raise AssertionError((scene, width, step, 'archive byte', first, before[first], after[first]))
                total += sizes[0]
            for child in children:
                assert child.stdout.read() == b''
                assert child.wait(timeout=30) == 0, child.stderr.read().decode(errors='replace')[-2000:]
            report['rows'].append({'scene': scene, 'count': count, 'candidate_threads': width,
                                   'steps': args.steps, 'bytes_compared': total, 'seconds': time.perf_counter() - started, 'equal': True})
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
            print(f'PASS {scene}{count} threads{width}: {args.steps} complete archives byte-identical; {total} bytes compared', flush=True)
        finally:
            for child in children:
                if child.poll() is None:
                    child.terminate()
                    child.wait()
