"""Prove optional browser-ray selection and loading checks reject deliberate faults.

Run with the Blood toolchain environment. Restores every edited byte in finally.
The separate GPU control is rays-prove.mjs --break-rays.
"""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def changed(name, before, after):
    path = ROOT / name
    original = path.read_bytes()
    try:
        text = original.decode('utf-8')
        assert text.count(before) == 1, f'fault location changed: {name}'
        path.write_bytes(text.replace(before, after).encode('utf-8'))
        yield
    finally:
        path.write_bytes(original)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    layer = 'tools/sack/web_layers.blood'
    variants = [
        ('include rays in every 3D starter', layer, '.Scene => wants_rays', '.Scene => spatial',
         ['blood', 'test', 'tools/sack', '-k', 'browser scene rays are explicit'], 'assert failed'),
        ('include the unused adapter shader root', layer,
         'if c.name == "lens.SceneReflections" && !scene_rays { return false }',
         'if false { return false }',
         ['blood', 'test', 'tools/sack', '-k', 'browser scene rays are explicit'], 'assert failed'),
        ('give a stateless adapter a retained handle', layer,
         'if layer.keep.is_empty() { continue }', 'if false { continue }',
         ['blood', 'test', 'tools/sack', '-k', 'browser scene rays are explicit'], 'assert failed'),
        ('select rays from engine-owned source', layer,
         'fn web_scene_rays(folders: Vec<str>) -> bool needs { std.sys.Fs } fails { Stop } {\n    for folder in folders {\n        if folder.starts_with("engine/") { continue }',
         'fn web_scene_rays(folders: Vec<str>) -> bool needs { std.sys.Fs } fails { Stop } {\n    for folder in folders {\n        if false { continue }',
         ['blood', 'test', 'tools/sack', '-k', 'browser scene ray detection'], 'assert failed'),
        ('warn immediately after a long shader compilation', 'engine/web/host.mjs',
         'Math.max(this.pictureWaitSince,this.pictureCompileAt ?? this.pictureWaitSince)',
         'this.pictureWaitSince',
         ['node', '--test', '--test-name-pattern=ten idle seconds', 'tools/web/host.test.mjs'], 'ERR_ASSERTION'),
    ]
    results = []
    for label, name, before, after, command, marker in variants:
        # Preserve CRLF source while matching readable LF fault locations.
        source = (ROOT / name).read_bytes().decode('utf-8')
        if '\r\n' in source:
            before, after = before.replace('\n', '\r\n'), after.replace('\n', '\r\n')
        with changed(name, before, after):
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                    encoding='utf-8', timeout=180)
            output = result.stdout + result.stderr
            caught = result.returncode != 0 and marker in output
            results.append({'fault': label, 'caught': caught})
            if not caught:
                raise RuntimeError(output[-4000:])
        print(f'PASS caught {label}', flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({'checks': results, 'restored': True}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
