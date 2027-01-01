"""Compile fixture-only novel DXIL bodies. No cache is removed or disabled."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-fresh'
ENTRY = re.compile(r'\[shader\("(vertex|fragment|compute)"\)\]\s*(?:\[[^\]]+\]\s*)*(\w+)\s+(\w+)\s*\(([^)]*)\)\s*([^{};]*?)\{', re.S)


def alter(match, nonce):
    stage, result, name, params, semantics = match.groups()
    if stage == 'vertex':
        present = re.search(r'\buint\s+(\w+)\s*:\s*SV_InstanceID\b', params)
        variable = present[1] if present else '_first_use_instance'
        if not present:
            params += (', ' if params.strip() else '') + 'uint _first_use_instance : SV_InstanceID'
        guard = f'if ({variable} == {16777216 + nonce}u) return ({result})0;'
    elif stage == 'fragment':
        assert 'SV_PrimitiveID' not in params
        params += (', ' if params.strip() else '') + 'uint _first_use_primitive : SV_PrimitiveID'
        guard = f'if (_first_use_primitive == {16777216 + nonce}u) discard;'
    else:
        present = re.search(r'\buint3\s+(\w+)\s*:\s*SV_DispatchThreadID\b', params)
        assert present or 'SV_DispatchThreadID' not in params, (name, params)
        variable = present[1] if present else '_first_use_dispatch'
        if not present:
            params += (', ' if params.strip() else '') + 'uint3 _first_use_dispatch : SV_DispatchThreadID'
        guard = f'if ({variable}.x == {32000 + nonce}u && {variable}.y == {9000 + nonce}u) return;'
    original = match[0]
    start = original.index(result + ' ' + name) if result + ' ' + name in original else original.index(result)
    prefix = original[:start]
    return prefix + f'{result} {name}({params}) {semantics}{{\n    {guard}\n'


def main():
    scenario, nonce = sys.argv[1], int(sys.argv[2])
    assert 0 < nonce < 1000
    slang = os.environ.get('SLANGC')
    assert slang and Path(slang).is_file(), 'set SLANGC to the pinned compiler'
    wanted = set()
    if '--inventory' in sys.argv:
        path = Path(sys.argv[sys.argv.index('--inventory') + 1])
        data = json.loads(path.read_text(encoding='utf-8'))
        for row in data['inventory']:
            wanted.update(row['shaders'])
    else:
        data = json.loads((ROOT / 'docs/design/research/sdl-first-use.json').read_text(encoding='utf-8'))
        for row in data['programs']:
            if row['scenario'] == scenario:
                wanted.update(row['name'].split('/'))
    assert wanted, scenario
    folder = DEST / f'{scenario}-{nonce}'
    prior = None
    if '--extend' in sys.argv:
        assert not (folder / 'submitted-to-driver.txt').exists(), 'never change a submitted set'
        prior = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        wanted = set(sys.argv[sys.argv.index('--extend') + 1].split(','))
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / 'source'
    for base in [ROOT / 'engine', ROOT / 'tools/shaders/include']:
        for file in base.rglob('*'):
            if file.suffix in {'.slang', '.slangh'} and 'vendor' not in file.relative_to(ROOT).parts:
                target = source / file.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                text = file.read_text(encoding='utf-8')
                target.write_text(ENTRY.sub(lambda m: alter(m, nonce), text) if file.suffix == '.slang' else text, encoding='utf-8', newline='\n')
    jobs = []
    for generated in (ROOT / 'engine').glob('*/shaders.blood'):
        space = generated.parent.name
        constants = {m[1]: bytes.fromhex(m[2].replace('\\x', '')) for m in re.finditer(r'priv const (\w+)_dxil: \[u8; \d+\] = b"([^"]*)"', generated.read_text(encoding='utf-8')) if m[1] in wanted}
        for file in (generated.parent / 'shaders').glob('*.slang'):
            if file.name.endswith('_tests.slang'):
                continue
            for entry in ENTRY.finditer(file.read_text(encoding='utf-8')):
                stage, _, name, _, _ = entry.groups()
                if name in constants:
                    basefile = folder / f'{space}.{name}.base.dxil'
                    basefile.write_bytes(constants[name])
                    jobs.append({'key': f'{space}.{name}', 'name': name, 'stage': stage, 'source': str(source / file.relative_to(ROOT)), 'base': basefile.name, 'fresh': f'{space}.{name}.dxil'})
    assert wanted <= {job['name'] for job in jobs}, wanted - {job['name'] for job in jobs}

    def compile_job(job):
        args = [slang, job['source'], '-I', str(source / 'tools/shaders/include'), '-matrix-layout-column-major', '-O2', '-warnings-as-errors', 'all', '-target', 'dxil', '-profile', 'sm_6_0', '-fp-mode', 'precise', '-entry', job['name'], '-stage', job['stage'], '-o', str(folder / job['fresh'])]
        if os.environ.get('DXC_DIR'):
            args += ['-dxc-path', os.environ['DXC_DIR']]
        compiled = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
        if compiled.returncode:
            raise RuntimeError(job['key'] + '\n' + compiled.stderr)
        assembly = folder / (job['key'] + '.asm')
        assembly_args = args.copy()
        assembly_args[assembly_args.index('dxil')] = 'dxil-asm'
        assembly_args[assembly_args.index(str(folder / job['fresh']))] = str(assembly)
        disassembled = subprocess.run(assembly_args, cwd=ROOT, text=True, capture_output=True)
        if disassembled.returncode:
            raise RuntimeError(job['key'] + '\n' + disassembled.stderr)
        actual = assembly.read_text(encoding='utf-8')
        constants = [16777216 + nonce] if job['stage'] != 'compute' else [32000 + nonce, 9000 + nonce]
        for value in constants:
            assert re.search(r'icmp (?:eq|ne) i32 [^\n]*\b' + str(value) + r'\b', actual), (job['key'], value, 'guard was optimized away')
        job['guardRetainedInDxilAssembly'] = True
        original, fresh = (folder / job['base']).read_bytes(), (folder / job['fresh']).read_bytes()
        assert original != fresh, job['key']
        job['baseSha256'] = hashlib.sha256(original).hexdigest()
        job['freshSha256'] = hashlib.sha256(fresh).hexdigest()
        job.pop('source')
        return job

    with ThreadPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(compile_job, jobs))
    if prior:
        keys = {row['key'] for row in rows}
        rows = [row for row in prior['rows'] if row['key'] not in keys] + rows
    manifest = {'scenario': scenario, 'nonce': nonce, 'shaderCompiler': 'Slang2026.24.2', 'rows': rows}
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'PASS fresh {scenario} nonce={nonce}: {len(rows)} novel DXIL bodies')


if __name__ == '__main__':
    main()
