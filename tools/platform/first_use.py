"""Build a private first-use fixture against the current engine; no timed run is started."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-firstuse'


def record_build(project, development=False):
    metadata = {
        'source': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'build': 'development' if development else 'optimized',
        'fixtureSha256': hashlib.sha256((ROOT / 'tools/platform/first-use.blood.in').read_bytes()).hexdigest(),
        'executableSha256': hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest(),
        'gameSourceSha256': {file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in sorted((project / 'game').glob('*.blood'))},
    }
    (DEST / 'build.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')


def main():
    requested = next((arg for arg in sys.argv[1:] if not arg.startswith('--')), '.scratch/wgpu/web3d_async1')
    project = (ROOT / requested).resolve()
    assert project.is_relative_to(ROOT / '.scratch'), 'use an owned scratch starter'
    source = project / 'game'
    name = re.search(r'name:\s*"([^"]+)"', (source / 'package.blood').read_text(encoding='utf-8'))[1]
    game = DEST / 'starter'
    game.mkdir(parents=True, exist_ok=True)
    for file in source.glob('*.blood'):
        (game / file.name).write_bytes(file.read_bytes())
    probe = DEST / 'probe'
    probe.mkdir(exist_ok=True)
    text = (ROOT / 'tools/platform/first-use.blood.in').read_text(encoding='utf-8').replace('STARTER', name)
    text = text.replace('hidden: true, real_time:', 'prepare_pipelines: false, hidden: true, real_time:')
    (probe / 'probe.blood').write_text(text, encoding='utf-8', newline='\n')
    dependencies = [name, 'harbour', 'sack', 'gpu', 'render', 'light', 'lens', 'fx', 'scenery', 'screen', 'swarm', 'first_light']
    deps = ', '.join('Dep { name: "' + package + '"' + (', allow_ffi: true, caps: [.Fs,.Stdio,.Env,.Scheduler]' if package in {name, 'harbour', 'first_light'} else '') + ' }' for package in dependencies)
    (probe / 'package.blood').write_text('Package { name: "sdl_first_use", entry: "sdl_first_use.main", caps: [.Fs,.Stdio,.Env,.Scheduler], deps: [' + deps + ', Dep { name: "platform", allow_ffi: true, caps: [.Fs,.Stdio,.Scheduler] }, Dep { name: "math", source: .Blood }] }\n', encoding='utf-8')
    workspace = ROOT / 'workspace.blood'
    original = workspace.read_bytes()
    try:
        workspace.write_bytes(original.replace(b'members: [', b'members: [".scratch/sdl-firstuse/starter", ".scratch/sdl-firstuse/probe", ', 1))
        subprocess.run(['blood', 'build', 'sdl_first_use.main', *(['--dev'] if '--dev' in sys.argv else []), '-o', '.scratch/sdl-firstuse/probe.exe'], cwd=ROOT, check=True)
    finally:
        workspace.write_bytes(original)
    record_build(project, '--dev' in sys.argv)


if __name__ == '__main__':
    main()
