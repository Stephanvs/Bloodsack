"""Optional Metal source build: python3 tools/shaders/metal.py [PACKAGE...] [--write].

By default, write reviewable Blood files into .scratch/metal, leaving package sources alone.
--write also updates the existing generated shader files before a macOS build. No DXIL or SPIR-V
compiler is needed. Rerun after ordinary shader generation; do not commit the generated Metal data.
SLANGC names Slang v2026.24.2. Emitting source on Windows does not validate it on a Mac.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ENTRY = re.compile(r'\[shader\("(vertex|fragment|compute)"\)\](?:\s*\[[^\]]*\])*\s*[\w<>:]+\s+(\w+)\s*\(')
BINDING = re.compile(r'(\w+)\s*\[\[(buffer|texture|sampler)\((\d+)\)\]\]')
FIELDS = ('samplers', 'textures', 'buffers', 'write_textures', 'write_buffers', 'uniforms')
BEGIN = '// BEGIN generated Metal\n'


def quoted(text):
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"').replace('$', '$$').replace('\r', '\\r').replace('\n', '\\n').replace('\t', '\\t') + '"'


def remap(code, facts, stage, counts):
    """SDL Metal buffers are uniforms, read-only storage, writable storage, each in slot order."""
    parameters = facts.get('parameters', [])
    def binding(match):
        made, kind, _ = match.groups()
        candidates = [p for p in parameters if made == p['name'] or made.startswith(p['name'] + '_')
                      or (p['name'].rstrip('_') and made.startswith(p['name'].rstrip('_') + '_'))]
        if not candidates:
            raise ValueError(f'unknown Metal resource {made}')
        p = max(candidates, key=lambda p: len(p['name']))
        layout = p.get('binding')
        if layout is None:
            # Slang reflects a structured-buffer pointer as constantBuffer; its shaderResource /
            # unorderedAccess entry with count=0 is a placeholder, not the original register.
            expected = 'samplerState' if kind == 'sampler' else 'constantBuffer' if kind == 'buffer' else 'shaderResource'
            layout = next((b for b in p.get('bindings', []) if b.get('kind') == expected), None)
        if layout is None:
            raise ValueError(f'{made} has no supported Metal resource binding')
        slot = layout['index']
        write = stage == 'compute' and layout.get('space', 0) == 1
        if kind == 'buffer' and p['type']['kind'] != 'constantBuffer':
            before = counts['write_textures'] if write else counts['samplers'] + counts['textures']
            if slot < before:
                raise ValueError(f'{made} is before its textures')
            slot += counts['uniforms'] - before + (counts['buffers'] if write else 0)
        elif kind == 'texture' and write:
            slot += counts['samplers'] + counts['textures']
        return f'{made} [[{kind}({slot})]]'
    result = BINDING.sub(binding, code)
    return '\n'.join(line for line in result.splitlines() if not line.lstrip().startswith('#line '))


def inject(source, entries):
    # Replace only this tool's own prior output. Other targets, including WGSL, are left byte-for-byte.
    source = source.split(BEGIN)[0]
    source = re.sub(r'^        msl(?:_why)?: if std\.os\.macos\(\).*\n', '', source, flags=re.M)
    constants = []
    for name, code, why in entries:
        pattern = re.compile(r'(pub fn ' + re.escape(name) + r'\(\) -> gpu\.Shader \{\n    gpu\.Shader \{\n)')
        fields = f'        msl: if std.os.macos() {{ {name}_metal }} else {{ "" }}\n'
        fields += f'        msl_why: if std.os.macos() {{ {name}_metal_why }} else {{ "" }}\n'
        source, n = pattern.subn(lambda m: m[1] + fields, source)
        if n != 1:
            raise ValueError(f'{name}: expected one generated shader function; regenerate ordinary shaders first')
        constants += [f'priv const {name}_metal: str = {quoted(code)}\n', f'priv const {name}_metal_why: str = {quoted(why)}\n']
    return source + BEGIN + ''.join(constants)


def shader_file(originals, name, tested):
    found = []
    for filename, text in originals.items():
        if filename.endswith('_tests.blood') != tested:
            continue
        function = re.search(r'pub fn ' + re.escape(name) + r'\(\) -> gpu\.Shader \{(.*?)\n\}', text, re.S)
        if function:
            found.append((filename, function))
    if len(found) != 1:
        raise ValueError(f'{name}: expected one ordinary shader; run the normal shader generator first')
    return found[0]


def build(folder, out, slangc, write=False):
    folder = Path(folder)
    raw_bytes, refused = 0, []
    originals = {path.name: path.read_text(encoding='utf-8')
                 for path in sorted((ROOT / folder).glob('shaders*.blood'))
                 if re.fullmatch(r'shaders(?:_[0-9]+)?(?:_tests)?\.blood', path.name)}
    grouped = {name: [] for name in originals}
    for path in sorted((ROOT / folder / 'shaders').glob('*.slang')):
        for stage, name in ENTRY.findall(path.read_text(encoding='utf-8')):
            target, function = shader_file(originals, name, path.name.endswith('_tests.slang'))
            counts = {key: int((re.search(r'\b' + key + r': (\d+)', function[1]) or ['', '0'])[1]) for key in FIELDS}
            destination = out / folder / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            command = [slangc, path.relative_to(ROOT).as_posix(), '-I', 'tools/shaders/include', '-matrix-layout-column-major',
                       '-O2', '-fp-mode', 'precise', '-target', 'metal', '-entry', name, '-stage', stage,
                       '-o', str(destination.with_suffix('.metal')), '-reflection-json', str(destination.with_suffix('.json'))]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60)
            code, why = '', ''
            if result.returncode:
                why = (result.stderr or result.stdout).strip().replace(str(ROOT), '.')
            else:
                try:
                    code = remap(destination.with_suffix('.metal').read_text(encoding='utf-8'),
                                 json.loads(destination.with_suffix('.json').read_text(encoding='utf-8')), stage, counts)
                except ValueError as error:
                    why = str(error)
            raw_bytes += len(code.encode())
            if why:
                refused.append(name)
            grouped[target].append((name, code, why))
    for filename, entries in grouped.items():
        if not entries:
            continue
        text = inject(originals[filename], entries)
        destination = out / folder / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding='utf-8', newline='\n')
        if write:
            (ROOT / folder / filename).write_text(text, encoding='utf-8', newline='\n')
    return {'package': folder.as_posix(), 'entries': sum(len(entries) for entries in grouped.values()), 'metal_bytes': raw_bytes, 'refused': refused}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packages', nargs='*')
    parser.add_argument('--out', type=Path, default=ROOT / '.scratch/metal')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    packages = args.packages or [p.parent.relative_to(ROOT).as_posix() for group in ('engine', 'examples', 'tools') for p in (ROOT / group).glob('*/shaders')]
    slangc = os.environ.get('SLANGC', str(ROOT / 'tools/shaders/slang' / ('slangc.exe' if os.name == 'nt' else 'slangc')))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda p: build(p, args.out.resolve(), slangc, args.write), packages))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'results.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    for result in results:
        print(json.dumps(result))
    print(f"Metal source: {sum(r['metal_bytes'] for r in results) / 1e6:.3f} MB; committed generated data: 0 MB; Apple Metal compilation and rendering are separate checks")


if __name__ == '__main__':
    main()
