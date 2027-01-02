"""Build the retained same-scene comparison from local reference packages; no downloads.

python tools/physics/prepare.py --reference PATH_TO_RETAINED_BONES_PACKAGES
The folder must contain phys, geo, par, kept and sorting. Sources stay in .scratch.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--reference', type=Path, required=True)
parser.add_argument('--out', type=Path, default=ROOT / '.scratch/phys3-comparison')
args = parser.parse_args()
dest = args.out.resolve()
fingerprints = {}
inputs = [(ROOT / 'engine/phys3', dest / 'ours/phys3'), (ROOT / 'engine/sack', dest / 'ours/sack')]
inputs += [(args.reference / name, dest / 'bones' / name) for name in ['phys', 'geo', 'par', 'kept', 'sorting']]
for source_root, output in inputs:
    if not (source_root / 'package.blood').is_file():
        parser.error(f'{source_root} has no package.blood')
    sources = [path for path in source_root.rglob('*.blood') if not path.name.endswith(('_tests.blood', '_bench.blood'))]
    expected = {output / path.relative_to(source_root) for path in sources}
    extra = set(output.rglob('*.blood')) - expected if output.exists() else set()
    if extra:
        parser.error(f'{output} has stale sources; choose a fresh output folder')
    for source in sources:
        target = output / source.relative_to(source_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        fingerprints[target.relative_to(dest).as_posix()] = hashlib.sha256(source.read_bytes()).hexdigest()
for name in ['duel.blood', 'person.blood', 'paired.blood', 'package.blood']:
    target = dest / 'duel' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text((HERE / (name + '.in')).read_text(encoding='utf-8'), encoding='utf-8', newline='\n')
    fingerprints[target.relative_to(dest).as_posix()] = hashlib.sha256(target.read_bytes()).hexdigest()
pin = re.search(r'toolchain: "(.*?)"', (ROOT / 'workspace.blood').read_text(encoding='utf-8')).group(1)
(dest / 'workspace.blood').write_text(f'Workspace {{ toolchain: "{pin}", members: ["ours/*", "bones/*", "duel"] }}\n', encoding='utf-8', newline='\n')
shutil.copyfile(ROOT / 'package.lock', dest / 'package.lock')
changed = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no', '--', 'engine/phys3', 'engine/sack'], cwd=ROOT, text=True).strip()
metadata = {'source': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'source_dirty': bool(changed), 'compiler': pin}
(dest / 'metadata.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8', newline='\n')
(dest / 'input-fingerprints.json').write_text(json.dumps(fingerprints, indent=2) + '\n', encoding='utf-8', newline='\n')
subprocess.run(['blood', 'build', 'duel.main', '--release', '-o', 'comparison-blocks.exe'], cwd=dest, check=True)
print(dest)
