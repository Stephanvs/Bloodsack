"""Check startup with the system Vulkan loader absent, only on disposable CI hosts.

The library is restored in a finally block. Both branches must reach main, and
the Vulkan request must produce its friendly error and a normal exit. SDL's
Linux GPU backend also needs a loader, so this does not promise graphics there.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def classify(runs):
    expected = [('no-gpu', 'STARTED without opening graphics'), ('native', 'FRIENDLY missing Vulkan loader')]
    if [run['mode'] for run in runs] != [mode for mode, _ in expected]:
        raise ValueError('both startup modes must run in order')
    if all(run['exit'] == 0 and text in run['output'] for run, (_, text) in zip(runs, expected)):
        return 'passed'
    raise ValueError('startup without a Vulkan loader failed the regression gate')


def check(folder, out):
    if sys.platform != 'linux' or os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('this test changes a system library on a disposable GitHub Linux runner only')
    out.mkdir(parents=True, exist_ok=True)
    exe = out / 'native-startup'
    subprocess.run(['blood', 'build', 'ci_native_start.main', '-o', str(exe)], cwd=folder, check=True)
    dynamic = subprocess.check_output(['readelf', '--dynamic', str(exe)], text=True)
    if any('NEEDED' in line and 'libvulkan' in line for line in dynamic.splitlines()):
        raise ValueError('the program still imports a Vulkan loader before main')
    listed = subprocess.check_output(['ldconfig', '-p'], text=True)
    names = [line.split('=>')[-1].strip() for line in listed.splitlines() if 'libvulkan.so.1 ' in line and 'x86-64' in line]
    if len(names) != 1:
        raise ValueError('expected one 64-bit system Vulkan loader')
    loader = Path(names[0])
    if not loader.is_absolute() or not str(loader).startswith(('/lib/', '/usr/lib/')):
        raise ValueError('unexpected Vulkan loader location')
    backup = out / 'libvulkan.so.1.saved'
    if backup.exists() or backup.is_symlink():
        raise ValueError('loader backup already exists')
    runs = []
    subprocess.run(['sudo', 'mv', '--', str(loader), str(backup)], check=True)
    try:
        for mode in ['no-gpu', 'native']:
            run = subprocess.run([str(exe), mode], cwd=folder, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
            runs.append({'mode': mode, 'exit': run.returncode, 'output': run.stdout})
    finally:
        subprocess.run(['sudo', 'mv', '--', str(backup), str(loader)], check=True)
    report = {'runs': runs, 'status': 'failed', 'strict': True}
    try:
        report['status'] = classify(runs)
    finally:
        (out / 'missing-loader.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('PASS: ' + report['status'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    check(args.folder.resolve(), args.out.resolve())
