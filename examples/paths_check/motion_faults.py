"""Prove the reconstruction checks reject deliberate faults. Restores every edited byte in finally.

Run from the workspace with the normal Blood/Slang toolchain environment. No timing claims.
Only files owned by this experiment are changed; generated shaders are saved and restored too.
"""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def changed(edits, saved=()):
    originals = {name: (ROOT / name).read_bytes() for name in set(edits) | set(saved)}
    try:
        for name, replacements in edits.items():
            text = originals[name].decode()
            for before, after in replacements:
                if text.count(before) != 1:
                    raise ValueError(f'fault location changed: {name}')
                text = text.replace(before, after)
            (ROOT / name).write_bytes(text.encode())
        yield
    finally:
        for name, data in originals.items():
            (ROOT / name).write_bytes(data)


def run(args):
    p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=120,
                       env=dict(os.environ, BLOODSACK_GPU='vulkan', SDL_AUDIO_DRIVER='dummy'))
    return p.returncode, p.stdout + p.stderr


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--native', action='store_true')
    p.add_argument('--native-only', action='store_true')
    p.add_argument('--spatial-only', action='store_true')
    p.add_argument('--lamp-only', action='store_true')
    p.add_argument('--clip-only', action='store_true')
    p.add_argument('--detail-only', action='store_true')
    p.add_argument('--adaptive-only', action='store_true')
    p.add_argument('--compact-only', action='store_true')
    args = p.parse_args()
    results = []
    tests = [
        ('missing inventory', 'engine/paths/preparation.blood', ', temporal_cs()', '', 'moving filter'),
        ('leaked histories', 'engine/paths/moving.blood',
         'if m.kit is .Some(k) && k.device == g.id() { for t in k.textures() { g.release_texture(t) } }',
         '// Deliberate fault: forget every texture without releasing it.', 'moving filter'),
        ('early convergence', 'engine/paths/tracer.blood',
         's.finished && s.place.index >= s.player.least ||', 's.finished ||', 'optional minimum'),
        ('reused identities', 'engine/paths/moving.blood',
         'if a[i * n + at] != b[i * n + at] { return false }',
         'if a[i * n + at] != b[i * n + at] {}', 'topology does'),
    ]
    for label, name, before, after, test in ([] if any((args.native_only, args.spatial_only, args.lamp_only, args.clip_only, args.detail_only, args.adaptive_only, args.compact_only)) else tests):
        with changed({name: [(before, after)]}):
            code, output = run(['blood', 'test', 'engine/paths', '-k', test])
            caught = code != 0 and 'assert failed' in output and 'refused=0' in output
            results.append({'fault': label, 'caught': caught})
            print(f'{"PASS" if caught else "FAIL"} caught {label}', flush=True)
            if not caught:
                raise RuntimeError(output[-2500:])
    if args.native or args.native_only:
        native = 'engine/paths/shaders/temporal.slang'
        edits = [
            ('stats.w != paint.a ||', 'false ||'),
            ('if (abs(geom.z - expected) > max(0.015, expected * 0.015)) continue;', ''),
            ('clamp(old_y, max(0, low - 2 * sigma), high + 2 * sigma)', 'old_y'),
            ('uv + current_motion.SampleLevel(uv, 0).xy + moving.previous_jitter - frame.lens.zw', 'uv'),
        ]
        with changed({native: edits}, ['engine/paths/shaders.blood', 'engine/wgpu/web_paths.blood']):
            for command in (['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/paths'],
                            ['blood', 'build', 'paths_check.sanity.main', '-o', '.scratch/paths-filter/fault-sanity.exe']):
                code, output = run(command)
                if code:
                    raise RuntimeError(output[-2500:])
            code, output = run([str((ROOT / '.scratch/paths-filter/fault-sanity.exe').resolve())])
            for label in ('other thing', 'hidden', 'lamp off', 'motion', 'previous jitter', 'current jitter'):
                caught = code != 0 and f'FAIL {label} ' in output
                results.append({'fault': 'native ' + label, 'caught': caught})
                print(f'{"PASS" if caught else "FAIL"} caught native {label}', flush=True)
            if not all(r['caught'] for r in results):
                raise RuntimeError(output[-2500:])
    if args.spatial_only:
        spatial = 'engine/paths/shaders/spatial.slang'
        plane = 'float wz = exp(-plane / max(0.002, footprint * moving.step * length(float2(offset))));'
        variants = [
            ('raw depth on a slope', [(plane, 'float wz = exp(-abs(other_geom.z - geom.z) / max(0.005, geom.z * 0.005 * moving.step * length(float2(offset))));')], ('oblique plane',)),
            ('missing spatial edges', [(plane, 'float wz = 1;'),
              ('unpack_word(statistics.SampleLevel(at, 0).a) != uint(identity) || ', '')], ('surface edge', 'depth edge')),
            ('asymmetric spatial normalization', [('w / max(degree, other_degree)', 'w / degree')], ('spatial energy',)),
        ]
        for label, edits, failed_cases in variants:
            with changed({spatial: edits}, ['engine/paths/shaders.blood', 'engine/wgpu/web_paths.blood']):
                for command in (['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/paths'],
                                ['blood', 'build', 'paths_check.sanity.main', '-o', '.scratch/paths-filter/fault-spatial.exe']):
                    code, output = run(command)
                    if code:
                        raise RuntimeError(output[-2500:])
                code, output = run([str((ROOT / '.scratch/paths-filter/fault-spatial.exe').resolve())])
                for case in failed_cases:
                    caught = code != 0 and f'FAIL {case} ' in output
                    results.append({'fault': label + ': ' + case, 'caught': caught})
                    print(f'{"PASS" if caught else "FAIL"} caught {label}: {case}', flush=True)
                if not all(r['caught'] for r in results):
                    raise RuntimeError(output[-2500:])
    if args.lamp_only:
        with changed({'engine/paths/lamp_tree.blood': [('n.link = 0x8000_0000 | order[part.first]', 'n.link = 0x8000_0000 | 0')]}):
            code, output = run(['blood', 'test', 'engine/paths', '-k', 'lamp proposal'])
            caught = code != 0 and 'assert failed' in output and 'refused=0' in output
            results.append({'fault': 'duplicate all lamp leaves', 'caught': caught})
            if not caught:
                raise RuntimeError(output[-2500:])
        with changed({'engine/paths/shaders/lamp_tree.slangh': [('return value / probability', 'return value')]},
                     ['engine/paths/shaders.blood', 'engine/wgpu/web_paths.blood']):
            for command in (['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/paths'],
                            ['blood', 'build', 'paths_check.main', '-o', '.scratch/paths-filter/lamp-fault.exe']):
                code, output = run(command)
                if code:
                    raise RuntimeError(output[-2500:])
            code, output = run([str((ROOT / '.scratch/paths-filter/lamp-fault.exe').resolve()), 'lamp-tree-check'])
            caught = code != 0 and '1024 unequal lamps differ' in output
            results.append({'fault': 'omit division by selection probability', 'caught': caught})
            if not caught:
                raise RuntimeError(output[-2500:])
        print('PASS caught duplicated leaves and missing probability correction', flush=True)
    if args.clip_only:
        with changed({'engine/paths/shaders/temporal.slang': [('moving.step != 0 && reactive > 0', 'moving.step != 0')]},
                     ['engine/paths/shaders.blood', 'engine/wgpu/web_paths.blood']):
            for command in (['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/paths'],
                            ['blood', 'build', 'paths_check.sanity.main', '-o', '.scratch/paths-filter/fault-clip.exe']):
                code, output = run(command)
                if code:
                    raise RuntimeError(output[-2500:])
            code, output = run([str((ROOT / '.scratch/paths-filter/fault-clip.exe').resolve())])
            caught = code != 0 and 'FAIL quiet dark sample ' in output
            results.append({'fault': 'clip a quiet dark sample without a changed-light probe', 'caught': caught})
            if not caught:
                raise RuntimeError(output[-2500:])
        print('PASS caught clipping without a changed-light probe', flush=True)
    if args.detail_only:
        import motion_detail
        binary = ROOT / '.scratch/paths-filter/fault-detail.exe'
        variants = [
            ('missing fine finish', 'ceiling', 'engine/paths/moving.blood',
             'for i in 0..6u32 {', 'for i in 0..4u32 {', False),
            ('curved replay without allowance', 'ball', 'engine/paths/shaders/probes.slang',
             'difference - 0.01 - allowance', 'difference - 0.01', True),
        ]
        for label, kind, name, before, after, shader in variants:
            with changed({name: [(before, after)]}, ['engine/paths/shaders.blood', 'engine/wgpu/web_paths.blood']):
                commands = [['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/paths']] if shader else []
                commands += [['blood', 'build', 'paths_check.main', '-o', str(binary)]]
                for command in commands:
                    code, output = run(command)
                    if code:
                        raise RuntimeError(output[-2500:])
                result = motion_detail.control(binary, kind, ROOT / '.scratch/paths-filter/detail-fault' / kind)
                caught = not result['pass']
                results.append({'fault': label, 'caught': caught, 'measurement': result})
                print(f'{"PASS" if caught else "FAIL"} caught {label}', flush=True)
                if not caught:
                    raise RuntimeError(str(result))
    if args.adaptive_only:
        import motion_detail
        variants = [
            ('young history stays narrow', 'engine/paths/shaders/spatial.slang',
             'bool wide = moving.valid != 0 &&', 'bool wide = false &&', 'sanity'),
            ('replay forgets the second path', 'engine/paths/shaders/probes.slang',
             'if (raw_count(old_light.a) == 2)', 'if (false)', 'frozen'),
        ]
        for label, name, before, after, kind in variants:
            with changed({name: [(before, after)]}, ['engine/paths/shaders.blood', 'engine/wgpu/web_paths.blood']):
                binary = ROOT / '.scratch/paths-filter/fault-adaptive.exe'
                entry = 'paths_check.sanity.main' if kind == 'sanity' else 'paths_check.main'
                for command in (['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/paths'],
                                ['blood', 'build', entry, '-o', str(binary)]):
                    code, output = run(command)
                    if code:
                        raise RuntimeError(output[-2500:])
                if kind == 'sanity':
                    code, output = run([str(binary)])
                    caught = code != 0 and 'FAIL young history is wider ' in output
                    result = None
                else:
                    result = motion_detail.control(binary, kind, ROOT / '.scratch/paths-filter/adaptive-fault/frozen')
                    caught = not result['pass']
                results.append({'fault': label, 'caught': caught, 'measurement': result})
                print(f'{"PASS" if caught else "FAIL"} caught {label}', flush=True)
                if not caught:
                    raise RuntimeError(output[-2500:] if result is None else str(result))
    if args.compact_only:
        with changed({'engine/paths/moving.blood': [
                ('for _ in 0..9u32 { t.push(made.texture(mut g, width, height, .Rgba16Float)?) }',
                 'for _ in 0..9u32 { t.push(made.texture(mut g, width, height, .Rgba32Float)?) }')]}):
            code, output = run(['blood', 'test', 'engine/paths', '-k', 'compact moving resources'])
            caught = code != 0 and 'assert failed' in output and 'refused=0' in output
            results.append({'fault': 'inflate private half textures to full floats', 'caught': caught})
            if not caught:
                raise RuntimeError(output[-2500:])
            print('PASS caught inflated private textures', flush=True)
        name = 'engine/paths/shaders/compact.slangh'
        original = (ROOT / name).read_bytes().decode()
        start = original.index('float nearest_half(float value)')
        finish = original.index('}', start) + 1
        variants = [
            ('store linear HDR in half',
             'float4 pack_signal(float4 value) { return nearest_half(log2(1 + max(value, 0))); }',
             'float4 pack_signal(float4 value) { return value; }', 'finite half HDR and variance'),
            ('round half identities numerically',
             'float pack_word(uint word) { return f16tof32(word + 0x400); }',
             'float pack_word(uint word) { return float(word); }', 'largest identity'),
            ('truncate half logarithms', original[start:finish],
             'float nearest_half(float value) { return value; }', 'finite half HDR and variance'),
        ]
        for label, before, after, failed in variants:
            with changed({name: [(before, after)]}, ['engine/paths/shaders.blood', 'engine/wgpu/web_paths.blood']):
                binary = ROOT / '.scratch/paths-filter/fault-compact.exe'
                for command in (['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/paths'],
                                ['blood', 'build', 'paths_check.sanity.main', '-o', str(binary)]):
                    code, output = run(command)
                    if code:
                        raise RuntimeError(output[-2500:])
                code, output = run([str(binary)])
                caught = code != 0 and f'FAIL {failed}' in output
                results.append({'fault': label, 'caught': caught})
                print(f'{"PASS" if caught else "FAIL"} caught {label}', flush=True)
                if not caught:
                    raise RuntimeError(output[-2500:])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({'checks': results, 'restored': True}, indent=2) + '\n')


if __name__ == '__main__':
    main()
