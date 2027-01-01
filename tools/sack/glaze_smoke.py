"""Native and browser newcomer regression: python tools/sack/glaze_smoke.py.

Needs the pinned Blood toolchain and Slang v2026.24.2 (SLANGC). It checks an ordinary
sack-new game, adds a generated glaze component, checks it and builds its native
platform.play_with entry, then builds its browser delivery. It opens no window or
GPU and downloads nothing.
"""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def run(compiler, cwd, *args):
    result = subprocess.run([compiler, '--db', str(cwd / '.blood/store'), *args], cwd=cwd,
                            capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise RuntimeError(' '.join(args) + '\n' + result.stdout + result.stderr)


def main():
    compiler = os.environ.get('BLOOD') or shutil.which('blood')
    if not compiler:
        raise SystemExit('blood is missing; set BLOOD to the pinned compiler')
    parent = (ROOT / 'build').resolve()
    if not parent.is_relative_to(ROOT):
        raise SystemExit('the smoke-test folder must stay inside this checkout')
    parent.mkdir(exist_ok=True)
    # Keep compiler stores after the process returns: Blood may finish cache writes in a helper.
    made = tempfile.mkdtemp(prefix='glaze_smoke_', dir=parent)
    project = Path(made)
    name = project.name
    run(compiler, ROOT, 'run', 'sack_tool.main', '--', 'new', str(project))
    run(compiler, project, 'check')
    run(compiler, project, 'run', 'sack_tool.main', '--', 'add', 'glazes')
    folder = project / 'game/glazes'
    folder.mkdir()
    shutil.copyfile(ROOT / 'examples/glaze_check/glazes/ember.sprite.slang', folder / 'ember.sprite.slang')
    run(compiler, project, 'run', 'sack_tool.main', '--', 'shaders')
    path = project / 'game/game.blood'
    source = path.read_text()
    source = source.replace('    pub star: Star = Star {}',
                            f'    pub star: Star = Star {{}}\n    pub ember: {name}_glazes.Ember = {name}_glazes.Ember {{ heat: 0.3, tint: math.Vec3.ONE, grain: STAR, bands: STAR }}')
    source = source.replace('    pub star: sack.Store<Star> = sack.Store.new()',
                            f'    pub star: sack.Store<Star> = sack.Store.new()\n    pub ember: sack.Store<{name}_glazes.Ember> = sack.Store.new()')
    source = source.replace('        sack.Unbound_for_draw_sprites',
                            '        glazes.bind(w.ember, mut cx.scene)\n        sack.Unbound_for_draw_sprites')
    source = source.replace('provide { platform.Native, screen.Screen }',
                            f'provide {{ platform.Native, {name}_glazes.Ready, screen.Screen }}')
    assert f'{name}_glazes.Ready' in source and 'glazes.bind(w.ember' in source
    path.write_text(source, newline='\n')
    run(compiler, project, 'check')
    # A check alone missed Blood 0.0.27's UseUninit for a function-valued provider argument.
    run(compiler, project, 'build', f'{name}.main', '-o', 'build/game.exe' if os.name == 'nt' else 'build/game')
    run(compiler, project, 'run', 'sack_tool.main', '--', 'build', '--web')
    # The command's success covers compilation of the generated browser entry.
    assert list((project / 'build/web').glob('*/game.wasm'))
    print('PASS: sack new, ordinary check, generated component check, native and browser game builds')


if __name__ == '__main__':
    main()
