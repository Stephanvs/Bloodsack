"""Measure paired physics blocks on Windows; setup/quality are outside CPU intervals."""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import os
import statistics
import struct
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument('--smoke', action='store_true')
parser.add_argument('--fixture', type=Path)
parser.add_argument('--executable', default='comparison-blocks.exe')
parser.add_argument('--rounds', type=int, default=3)
parser.add_argument('--mode', choices=['one', 'all', 'both'], default='both')
parser.add_argument('--out', type=Path, default=Path('.scratch/phys3-block-baseline.json'))
args = parser.parse_args()
if not 1 <= args.rounds <= 9:
    parser.error('--rounds must be between 1 and 9')
args.out.parent.mkdir(parents=True, exist_ok=True)
root = Path(__file__).resolve().parents[2]
fixture = (args.fixture or root / '.scratch/phys3-comparison').resolve()
exe = fixture / args.executable
metadata = json.loads((fixture / 'metadata.json').read_text(encoding='utf-8'))
def physical_masks():
    kernel=ctypes.windll.kernel32
    current=kernel.GetCurrentProcess
    current.restype=ctypes.c_void_p
    affinity=kernel.GetProcessAffinityMask
    affinity.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    process,system=ctypes.c_size_t(),ctypes.c_size_t()
    if not affinity(current(),ctypes.byref(process),ctypes.byref(system)):
        raise ctypes.WinError()
    logical=kernel.GetLogicalProcessorInformationEx
    logical.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
    size=ctypes.c_ulong()
    logical(0,None,ctypes.byref(size))
    if not size.value:
        raise ctypes.WinError()
    data=ctypes.create_string_buffer(size.value)
    if not logical(0,data,ctypes.byref(size)):
        raise ctypes.WinError()
    cores=[]
    offset=0
    while offset<size.value:
        relation,length=struct.unpack_from('<II',data.raw,offset)
        assert relation==0 and length>=48
        groups=struct.unpack_from('<H',data.raw,offset+30)[0]
        for g in range(groups):
            mask,group=struct.unpack_from('<QH',data.raw,offset+32+16*g)
            mask &= process.value
            if group==0 and mask:
                cores.append(mask & -mask)
        offset += length
    if not cores:
        raise RuntimeError('No physical core is available in this process affinity group')
    chosen=cores[-8:]
    return chosen[0],sum(chosen)
one_mask, _ = physical_masks()
kernel = ctypes.windll.kernel32
kernel.GetCurrentProcess.restype = ctypes.c_void_p
kernel.GetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
kernel.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
all_mask, system_mask = ctypes.c_size_t(), ctypes.c_size_t()
assert kernel.GetProcessAffinityMask(kernel.GetCurrentProcess(), ctypes.byref(all_mask), ctypes.byref(system_mask))
width = all_mask.value.bit_count()
widths = [1] if args.mode == 'one' else [width] if args.mode == 'all' else [1, width]
cases = [('heap', 2000, 1)] if args.smoke else [(scene, count, threads) for threads in widths for scene, count in [('heap', 2000), ('dolls', 160)]]
started = time.perf_counter()
deadline = started + 450
report = dict(source=metadata['source'], source_dirty=metadata.get('source_dirty', False), compiler=metadata['compiler'],
              executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
              method='240 steps at 1/60; both worlds retained, alternating 60-step blocks; block/round order reversed; CPU counter intervals exclude setup and quality',
              digest_scope='body pose/velocity/spin only; complete archive comparisons are separate',
              serial_mask=one_mask, parallel_mask=all_mask.value, rounds=1 if args.smoke else args.rounds, rows=[])
fingerprints = json.loads((exe.parent / 'input-fingerprints.json').read_text(encoding='utf-8'))
fingerprints = {key.replace('\\', '/'): value for key, value in fingerprints.items()}
report['input_trees_sha256'] = {}
diagnostic = fixture / 'diagnostic-fingerprints.json'
if diagnostic.exists():
    report['diagnostic_inputs'] = json.loads(diagnostic.read_text(encoding='utf-8'))
diagnostic_mode = fixture / 'diagnostic-mode.json'
if diagnostic_mode.exists():
    report['diagnostic_mode'] = json.loads(diagnostic_mode.read_text(encoding='utf-8'))
    if args.mode != 'one':
        parser.error('Diagnostic thread-cycle attribution requires --mode one')
for group in ['ours', 'bones']:
    entries = {key: value for key, value in fingerprints.items() if key.startswith(group + '/')}
    if not entries:
        raise RuntimeError(f'The prepared {group} source fingerprint is empty')
    report['input_trees_sha256'][group] = hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
for round_no in range(report['rounds']):
    for scene, count, threads in (cases if round_no % 2 == 0 else list(reversed(cases))):
        child = subprocess.Popen([str(exe), 'paired', scene, str(count), str(round_no)], cwd=exe.parent,
                                 env=dict(os.environ, BLOOD_THREADS=str(threads)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
        if not kernel.SetProcessAffinityMask(int(child._handle), one_mask if threads == 1 else all_mask.value):
            child.terminate(); child.communicate(); raise ctypes.WinError()
        try:
            text, _ = child.communicate(timeout=max(1, min(90, deadline - time.perf_counter())))
        except subprocess.TimeoutExpired:
            child.terminate()
            child.communicate()
            raise RuntimeError('The comparison reached its bounded timing deadline')
        if child.returncode:
            raise RuntimeError(text[-4000:])
        rows = [json.loads(line) for line in text.splitlines() if line.startswith('{')]
        assert len(rows) == 2, text[-4000:]
        for row in rows:
            assert row['threads'] == threads and len(row['times_ns']) == 240
            row['median_ms'] = statistics.median(row['times_ns']) / 1e6
            row['mean_ms'] = statistics.mean(row['times_ns']) / 1e6
            row['cycles_per_step'] = sum(block['cpu']['process_cycles'] for block in row['blocks']) / 240
            row['owner_cycles_per_step'] = sum(block['cpu']['owner_cycles'] for block in row['blocks']) / 240
            row['cpu_ms_per_step'] = sum(block['cpu']['process_ns'] for block in row['blocks']) / 240e6
            row['owner_cpu_ms_per_step'] = sum(block['cpu']['owner_ns'] for block in row['blocks']) / 240e6
            row['stages_ms'] = [value / 240e6 for value in row['stages_ns']]
            row['positions_sha256'] = hashlib.sha256(json.dumps(row.pop('final_positions'), separators=(',', ':')).encode()).hexdigest()
            report['rows'].append(row)
            print(f"round{round_no + 1} {row['engine']} {scene}{count} threads{threads}: median {row['median_ms']:.3f}ms, cycles {row['cycles_per_step'] / 1e6:.3f}M, CPU {row['cpu_ms_per_step']:.3f}ms, lost{row['lost']}", flush=True)
        args.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
for scene in {case[0] for case in cases}:
    for who in ['ours', 'bones']:
        rows = [row for row in report['rows'] if row['scene'] == scene and row['engine'] == who]
        if who == 'ours':
            assert len({row['positions_sha256'] for row in rows}) == 1, (scene, who, 'different final positions')
            assert len({row['digest'] for row in rows}) == 1, (scene, 'different body digests')
        else:
            for threads in {row['threads'] for row in rows}:
                assert len({row['positions_sha256'] for row in rows if row['threads'] == threads}) == 1, (scene, who, threads, 'different repeat positions')
report['elapsed_seconds'] = time.perf_counter() - started
args.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
print(f"PASS phys3 body digests/poses match across rounds/widths; reference repeats match within width; elapsed {report['elapsed_seconds']:.1f}s", flush=True)
