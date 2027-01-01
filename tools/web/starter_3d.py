"""Make a fresh 3D starter, native reference and ordinary browser build.

python tools/web/starter_3d.py .scratch/web3d_starter
The folder must not exist. Source the project's pinned toolchain environment first.
No window or audio device opens. Edge proof and GPU timing are separate steps.
"""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / '.scratch/web3d_starter').resolve()
    if folder.exists():
        raise SystemExit('Choose a new folder; an existing project is never replaced')
    env = dict(os.environ, BLOODSACK=str(ROOT))

    def run(*args, cwd=folder):
        subprocess.run(['blood', *args], cwd=cwd, env=env, check=True)

    run('run', 'sack_tool.main', '--', 'new', str(folder), '--3d', cwd=ROOT)
    # Keep a size guard on the untouched starter, before this comparison fixture adds Dynamic.
    run('run', 'sack_tool.main', '--', 'build', '--web', '--out', 'build/plain-starter')
    subprocess.run(['node', str(ROOT / 'tools/web/starter-size.mjs'), str(folder / 'build/plain-starter')], cwd=ROOT, env=env, check=True)
    run('run', 'sack_tool.main', '--', 'add', 'light')
    game = folder / 'game/game.blood'
    source = game.read_text(encoding='utf-8')
    before = 'platform.Native, screen.Screen'
    assert source.count(before) == 1, 'The starter provider line changed'
    game.write_bytes(source.replace(before, 'platform.Native, light.Dynamic(light.Options { tier: .Low }), screen.Screen').encode())
    run('check')
    reference = folder / '.scratch/reference'
    reference.mkdir(parents=True)
    for template, name in [('starter-reference.blood.in', 'reference.blood'), ('starter-reference.package.blood.in', 'package.blood')]:
        source = (ROOT / 'tools/web' / template).read_text(encoding='utf-8')
        (reference / name).write_bytes(source.replace('GAME_PACKAGE', folder.name).encode())
    workspace = folder / 'workspace.blood'
    original = workspace.read_bytes()
    assert original.count(b'members: [') == 1
    try:
        # A reference executable is a temporary workspace member, not another game dependency.
        workspace.write_bytes(original.replace(b'members: [', b'members: [".scratch/reference", ', 1))
        run('run', 'starter_reference.main')
    finally:
        workspace.write_bytes(original)
    run('run', 'sack_tool.main', '--', 'build', '--web')
    print('Native frames:', folder / '.scratch/native')
    print('Browser delivery:', folder / 'build/web' / folder.name)
    print('Compare with tools/web/starter-prove.mjs under the GPU scheduler for timing.')


if __name__ == '__main__':
    main()
