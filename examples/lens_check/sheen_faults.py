"""Deliberately break reflection invariants and run the real controls. Restores every byte.

Run with the usual Blood and Slang toolchain environment. Each command selects one
or two faults, with no timing claims. Generated native and WGSL payloads are restored.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'examples' / 'paths_check'))
from motion_faults import changed, run

MIRROR = 'engine/lens/shaders/mirror_history.slangh'
FAULTS = {
    'scene-codec': ('engine/lens/shaders/reflection.slangh', ' | 0x40000000u));', '));', 'scene witness codec'),
    'scene-geometry': ('engine/lens/shaders/mirror_scene.slang', 'saturate(scene_validate(h, primary, pixel)) * 63', 'saturate(scene_validate(h, primary, pixel)) * 63 * mine.control.w', 'actual scene witness'),
    'scene-local': (MIRROR, 'reactive = max(reactive, scene_reactive);', '', 'scene source changed'),
    'low-conservation': ('engine/lens/shaders/mirror_low.slang', ' * 20) / 9;', ' * 20) / 2;', 'low total light'),
    'low-identity': ('engine/lens/shaders/mirror_low.slang', ' || TEXEL(ambient, fq, frame.size.zw).a != identity', '', 'low identity'),
    'ownership': ('engine/lens/shaders/reflect.slang', 'float share = mine.strength.y > 0 ? 1 - smoothstep(0.3, 0.5, g.z) : 1;', 'float share = 1;', 'reflection ownership'),
    'replacement': ('engine/lens/shaders/reflect.slang', ' - there * seen.a', '', 'reflection ownership'),
    'packing': ('engine/lens/shaders/reflection.slangh', 'saturate(value.x) * 524287', 'saturate(value.x) * 32767', 'packed witness'),
    'identity': (MIRROR, 'm.w != identity', 'false', 'identity'),
    'depth': (MIRROR, 'if (abs(exp2(g.z) - 1 - expected) > max(0.015, expected * 0.015)) continue;', '', 'depth'),
    'jitter': (MIRROR, ' + mine.history.yz - frame.lens.zw', '', 'previous jitter'),
    'local-light': (MIRROR, 'alpha = max(alpha, reactive);', '', 'lamp off'),
    'half': ('engine/lens/shaders/reflection.slangh',
             'return sign(v) * asfloat((bits + 0xfffu + ((bits >> 13) & 1u)) & 0xffffe000u);', 'return v;', 'half rounding'),
    'conservation': ('engine/lens/shaders/mirror_smooth.slang',
                     'max(degree, mirror_at(degrees, q, size).r)', 'degree', 'total light'),
}
TESTS = {
    'hidden-fixture': ('examples/lens_check/sheen_scenes.blood', 's.eye.target.sub(s.eye.pos)', 's.eye.pos.sub(s.eye.target)', 'hidden reflection sources'),
    'borrowed-field': ('engine/render/world.blood', '    w.bounced_light = .None', '', "a view never receives"),
    'kept-rays': ('engine/rays/tracing.blood', 'let kept = render.layer_handle("rays.Tracing")', 'let kept = 0u64', 'a kept ray scene'),
    'camera': ('engine/lens/camera.blood', 'previous_jitter: v.shot.jitter', 'previous_jitter: math.Vec2.ZERO', 'reflection reprojection'),
    'inventory': ('engine/lens/preparation.blood', '    p.compute("lens_history", mirror_cs(), reflection)', '', 'reflection programs'),
}


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--fault', choices=tuple(FAULTS) + tuple(TESTS), nargs='+', required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    results = []
    for fault in a.fault:
        name, before, after, expected = (FAULTS | TESTS)[fault]
        with changed({name: [(before, after)]}, saved=['engine/lens/shaders.blood', 'engine/wgpu/web_lens.blood', 'examples/lens_check/shaders.blood', 'engine/wgpu/web_lens_check.blood']):
            if fault in TESTS:
                code, output = run(['blood', 'test', 'engine/rays' if fault == 'kept-rays' else 'engine/render' if fault == 'borrowed-field' else 'examples/lens_check' if fault == 'hidden-fixture' else 'engine/lens', '-k', expected])
                caught = code != 0 and ('assert failed' in output or 'assertion_failed' in output) and 'refused=0' in output
            else:
                code, output = run(['blood', 'run', 'tools/shaders/shaders.blood', '--', 'engine/lens', 'examples/lens_check'])
                if code:
                    raise RuntimeError(output)
                binary = a.out / f'{fault}.exe'
                code, output = run(['blood', 'build', 'lens_check.sheen_sanity.main', '-o', str(binary)])
                if code:
                    raise RuntimeError(output)
                code, output = run([str(binary.resolve())])
                caught = code != 0 and f'FAIL {expected}' in output
            (a.out / f'{fault}.log').write_text(output)
            results.append({'fault': fault, 'caught': caught})
            print(f'{"PASS" if caught else "FAIL"} caught {fault}', flush=True)
    (a.out / ('-'.join(a.fault) + '.json')).write_text(json.dumps(results, indent=2) + '\n')
    if not all(r['caught'] for r in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
