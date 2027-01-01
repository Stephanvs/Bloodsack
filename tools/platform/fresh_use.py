"""Build the private fresh-program/CPU-attribution fixture, without running it."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-fresh'


def scope(text, function, label):
    # Only the owned copy is instrumented. A defer closes scopes on failure too.
    pattern = re.compile(r'((?:priv |pub )?fn ' + re.escape(function) + r'(?:<[^\n]*?>)?\([^\n]*?\)[^\n]* \{)')
    text, count = pattern.subn(lambda m: m[0] + '\n    gpu.Driver.group(0, "probe/' + label + '")\n    defer gpu.Driver.end_group(0)', text)
    assert count == 1, (function, count)
    return text


def instrument():
    changes = {
        'platform': {
            'desktop.blood': [('unpack', 'asset arrivals'), ('find_all', 'request assets'), ('draw_picture', 'draw picture'), ('sound', 'sound'), ('save_picture', 'save picture')],
        },
        'render': {
            'arrive.blood': [('Renderer.take_in', 'model and image uploads')],
            'renderer.blood': [('Renderer.begin', 'renderer begin'), ('Renderer.fit', 'plan order and resources'), ('Renderer.deal', 'cards gather and send'), ('Renderer.finish', 'renderer finish')],
        },
        'screen': {'screen.blood': [('State.draw', 'screen draw'), ('State.send', 'screen resources and upload')]},
    }
    for package, files in changes.items():
        dest = DEST / 'instrumented' / package
        dest.mkdir(parents=True, exist_ok=True)
        for file in (ROOT / 'engine' / package).glob('*.blood'):
            if file.name.endswith('_tests.blood'):
                continue
            text = file.read_text(encoding='utf-8')
            for function, label in files.get(file.name, []):
                text = scope(text, function, label)
            if package == 'render' and file.name == 'renderer.blood':
                for before, after in [
                    ('let plan = r.list<D>(scene, i, all.len())?', 'gpu.Driver.group(0, "probe/plan construction")\n        let plan = r.list<D>(scene, i, all.len())?\n        gpu.Driver.end_group(0)'),
                    ('r.frame.world.gather(mut g, mut c, scene, mut views, plans.any({ p => p.has(ADDED_LAMPS) }))?', 'gpu.Driver.group(0, "probe/world gather and upload")\n        r.frame.world.gather(mut g, mut c, scene, mut views, plans.any({ p => p.has(ADDED_LAMPS) }))?\n        gpu.Driver.end_group(0)'),
                    ('let blocky = r.pixel_art || scene.pixel_art', 'gpu.Driver.group(0, "probe/flat layout and upload")\n    defer gpu.Driver.end_group(0)\n    let blocky = r.pixel_art || scene.pixel_art'),
                ]:
                    assert text.count(before) == 1, before
                    text = text.replace(before, after)
            if package == 'platform' and file.name == 'desktop.blood':
                before = 'let drawn = try draw_with_captions(mut s, scene, mut c)'
                assert text.count(before) == 1
                text = text.replace(before, 'gpu.Driver.group(0, "probe/renderer and passes")\n    ' + before + '\n    gpu.Driver.end_group(0)')
            (dest / file.name).write_text(text, encoding='utf-8', newline='\n')
        if package == 'platform':
            lib = dest / 'vendor/sdl3/lib'
            lib.mkdir(parents=True, exist_ok=True)
            for file in (ROOT / 'engine/platform/vendor/sdl3/lib').glob('*.lib'):
                shutil.copyfile(file, lib / file.name)


def main():
    project = ROOT / '.scratch/wgpu/web3d_async1'
    name = re.search(r'name:\s*"([^"]+)"', (project / 'game/package.blood').read_text(encoding='utf-8'))[1]
    instrument()
    probe = DEST / 'probe'
    probe.mkdir(exist_ok=True)
    fixture = ROOT / 'tools/platform/fresh-use.blood.in'
    (probe / 'probe.blood').write_text(fixture.read_text(encoding='utf-8').replace('STARTER', name), encoding='utf-8', newline='\n')
    deps = [name, 'harbour', 'sack', 'gpu', 'render', 'light', 'lens', 'fx', 'scenery', 'screen', 'swarm', 'first_light']
    packages = ', '.join('Dep { name: "' + p + '"' + (', allow_ffi: true, caps: [.Fs,.Stdio,.Env,.Scheduler]' if p in {name, 'harbour', 'first_light'} else '') + ' }' for p in deps)
    (probe / 'package.blood').write_text('Package { name: "sdl_fresh_use", entry: "sdl_first_use.main", caps: [.Fs,.Stdio,.Env,.Scheduler], deps: [' + packages + ', Dep { name: "platform", allow_ffi: true, caps: [.Fs,.Stdio,.Scheduler] }, Dep { name: "math", source: .Blood }] }\n', encoding='utf-8')
    workspace = ROOT / 'workspace.blood'
    original = workspace.read_bytes()
    members = [p.parent.relative_to(ROOT).as_posix() for p in sorted((ROOT / 'engine').glob('*/package.blood')) if p.parent.name not in {'render', 'screen', 'platform'}]
    members += ['.scratch/sdl-fresh/instrumented/' + p for p in ['render', 'screen', 'platform']]
    members += ['examples/*', 'tools/*', '.scratch/sdl-firstuse/starter', '.scratch/sdl-fresh/probe']
    replacement = 'members: [' + ', '.join(json.dumps(p) for p in members) + ']'
    try:
        workspace.write_text(re.sub(r'members:\s*\[[^]]*\]', replacement, original.decode('utf-8')), encoding='utf-8', newline='\n')
        subprocess.run(['blood', 'build', 'sdl_first_use.main', *(['--dev'] if '--dev' in sys.argv else []), '-o', '.scratch/sdl-fresh/probe.exe'], cwd=ROOT, check=True)
    finally:
        workspace.write_bytes(original)
    metadata = {
        'source': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'build': 'development' if '--dev' in sys.argv else 'optimized',
        'fixtureSha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
        'executableSha256': hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest(),
        'instrumentation': 'private package copies; production source unmodified',
    }
    (DEST / 'build.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
