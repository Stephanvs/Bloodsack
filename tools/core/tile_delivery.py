#!/usr/bin/env python3
"""Real-file tile guide proof. Run from an environment with the pinned Blood compiler.

  python tools/core/tile_delivery.py author SACK
  python tools/core/tile_delivery.py prepare
  python tools/core/tile_delivery.py inventory
  python tools/core/tile_delivery.py native ROUND SPEED
  python tools/core/tile_delivery.py native-all
  python tools/core/tile_delivery.py starter-prepare SACK
  python tools/core/tile_delivery.py starter SACK ROUND MODE
  python tools/core/tile_delivery.py starter-pair SACK ROUND
  python tools/core/tile_delivery.py mutations
  python tools/core/tile_delivery.py author-walk SACK

The author phase makes a fresh project under .scratch/tile-followup/mine, following
the guide verbatim. Prepare adds measurement code only to that private project,
then builds its ordinary native entry. Native samples need the shared GPU lock.
Build the browser delivery there with `SACK build --web`, then run
`node tools/web/tile-delivery.mjs DELIVERY REPORT ROUND SPEED` under the same lock.
No cache is cleared. Every native run is hidden and silent; Edge is muted.
"""
import base64
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / '.scratch/tile-followup'
PROJECT = TASK / 'mine'
BEFORE = 'acf514a0'


def put(path, text):
    path.write_text(text, encoding='utf-8', newline='\n')


def run(words, cwd, label, timeout=300, allow_failure=False):
    began = time.perf_counter()
    options = {} if os.name == 'nt' else dict(start_new_session=True)
    with subprocess.Popen([str(x) for x in words], cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding='utf-8', **options) as process:
        try:
            output, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            # Only the process tree that this call started. A compiler or private
            # browser must not outlive a capped sample after its parent is stopped.
            if os.name == 'nt' and process.poll() is None:
                subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW,timeout=10)
            elif os.name != 'nt':
                try:
                    os.killpg(process.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if process.poll() is None:
                process.kill()
            output, _ = process.communicate(timeout=10)
            put(TASK/(label+'.log'),output)
            put(TASK/(label+'-timeout.json'),json.dumps(dict(step=label,timeout_seconds=timeout,
                                                          seconds=time.perf_counter()-began),indent=2)+'\n')
            raise
        code = process.returncode
    put(TASK / (label + '.log'), output)
    row = dict(step=label, seconds=time.perf_counter()-began, code=code)
    print(json.dumps(row), flush=True)
    if code and not allow_failure:
        raise SystemExit(output)
    return row, output


def author(sack):
    sack = Path(sack).resolve()
    TASK.mkdir(parents=True, exist_ok=True)
    assert not PROJECT.exists(), 'author needs a new, unused project directory'
    rows = [run([sack, 'new', PROJECT], ROOT, 'new')[0],
            run([sack, 'add', 'worlds'], PROJECT, 'add')[0]]
    guide = (ROOT / 'docs/guide/tile-streams.md').read_text(encoding='utf-8')
    program = re.search(r'<!-- program: tile_stream -->\n```blood\n(.*?)```', guide, re.S)[1]
    main = re.search(r'<!-- window: tile_stream -->\n```blood\n(.*?)```', guide, re.S)[1]
    body, tests = program.replace('namespace guide.mine', 'namespace mine').split('\ntest ', 1)
    put(PROJECT / 'game/game.blood', body+'\n'+main)
    put(PROJECT / 'game/game_tests.blood', 'namespace mine\n\ntest '+tests)
    atlas = re.search(r"b64decode\('([^']+)'\)", guide)[1]
    (PROJECT / 'assets/tiles.png').write_bytes(base64.b64decode(atlas))
    rows.append(run([sack, 'tiles', '--function', 'mine.source', '--out', 'assets/mine'], PROJECT, 'maker')[0])
    files = [p for p in (PROJECT / 'assets/mine').rglob('*') if p.is_file()]
    rows.append(dict(step='files', page_files=sum(p.suffix == '.tile-page' for p in files),
                     bytes=sum(p.stat().st_size for p in files)))
    put(TASK / 'author-flow.json', json.dumps(dict(steps=rows), indent=2)+'\n')


def replace_once(text, old, new):
    assert text.count(old) == 1, old[:120]
    return text.replace(old, new)


def inventory():
    files = [p for p in (PROJECT / 'assets/mine').rglob('*') if p.is_file()]
    if os.name == 'nt':
        import ctypes as c
        from ctypes import wintypes as w
        class Standard(c.Structure):
            _fields_ = [('allocation', c.c_longlong), ('length', c.c_longlong),
                        ('links', w.DWORD), ('deleted', c.c_ubyte), ('directory', c.c_ubyte)]
        api = c.WinDLL('kernel32', use_last_error=True)
        api.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
        api.CreateFileW.restype = w.HANDLE
        api.GetFileInformationByHandleEx.argtypes = [w.HANDLE,c.c_int,c.c_void_p,w.DWORD]
        api.CloseHandle.argtypes = [w.HANDLE]
        def allocation(path):
            handle = api.CreateFileW(str(path), 0x80, 7, None, 3, 0, None)
            assert handle != w.HANDLE(-1).value, c.get_last_error()
            try:
                info = Standard()
                assert api.GetFileInformationByHandleEx(handle, 1, c.byref(info), c.sizeof(info)), c.get_last_error()
                return info.allocation
            finally:
                api.CloseHandle(handle)
    else:
        def allocation(path):
            return path.stat().st_blocks * 512
    result = dict(files=len(files), pages=sum(p.suffix == '.tile-page' for p in files),
                  file_bytes=sum(p.stat().st_size for p in files), allocated_bytes=sum(allocation(p) for p in files))
    put(TASK / 'inventory.json', json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)


def prepare(build=True):
    # Reset only the files this proof changes, from the exact source used by sack new.
    for path in ['engine/worlds/tile_stream.blood', 'engine/worlds/tile_residency.blood', 'engine/worlds/tile_pages.blood',
                 'engine/worlds/tile_format.blood', 'engine/sack/costs.blood', 'engine/platform/sdl.blood', 'engine/platform/package.blood']:
        (PROJECT/path).write_bytes((ROOT/path).read_bytes())
    guide = (ROOT / 'docs/guide/tile-streams.md').read_text(encoding='utf-8')
    program = re.search(r'<!-- program: tile_stream -->\n```blood\n(.*?)```', guide, re.S)[1]
    main = re.search(r'<!-- window: tile_stream -->\n```blood\n(.*?)```', guide, re.S)[1]
    game = program.replace('namespace guide.mine', 'namespace mine').split('\ntest ', 1)[0]+'\n'+main
    game = game.replace('12.0 * cx.time.dt', '(if cx.input.held(.Shift) { 100.0 } else { 12.0 }) * cx.time.dt')
    put(PROJECT / 'game/game.blood', game)
    path = Path('engine/platform/desktop.blood')
    text = (ROOT / path).read_text(encoding='utf-8')
    text = replace_once(text, 'priv struct Startup { began_ns:',
        'priv struct Startup { tile_first_ns: u64 = 0, tile_last_ns: u64 = 0, tile_loading: u64 = 0, tile_work_ns: u64 = 0, tile_gap_ns: u64 = 0, tile_frames: u64 = 0, began_ns:')
    text = replace_once(text, '        if s.startup.first_ns == 0 && drawn.is_ok()', '''        let tile_loading = scene.shows("Loading tiles")
        if s.startup.tile_first_ns != 0 {
            if tile_loading { s.startup.tile_loading += 1 }
            if scene.camera.target.x > 0.0 {
                s.startup.tile_frames += 1
                s.startup.tile_work_ns = std.num.max(s.startup.tile_work_ns, now - s.given_ns)
                s.startup.tile_gap_ns = std.num.max(s.startup.tile_gap_ns, now - s.startup.tile_last_ns)
            }
        } else if drawn.is_ok() && !tile_loading && !scene.draws2.is_empty() && s.renderer.has_image("tiles.png") {
            s.gpu.wait()
            now = s.platform.now_ns()
            s.startup.tile_first_ns = now - s.startup.began_ns
        }
        if s.startup.tile_first_ns != 0 { s.startup.tile_last_ns = now }
        if s.startup.first_ns == 0 && drawn.is_ok()''')
    text = replace_once(text, '        std.sys.Stdio.write_out(line) catch', '''        line.push("tile_first_ms=${short(s.startup.tile_first_ns.to_f64() / 1e6)} tile_worst_work_ms=${short(s.startup.tile_work_ns.to_f64() / 1e6)} tile_worst_gap_ms=${short(s.startup.tile_gap_ns.to_f64() / 1e6)} tile_loading=${s.startup.tile_loading} tile_frames=${s.startup.tile_frames}\\n")
        std.sys.Stdio.write_out(line) catch''')
    put(PROJECT / path, text)
    path = Path('engine/worlds/tile_saved.blood')
    text = (ROOT / path).read_text(encoding='utf-8')
    text = replace_once(text, ',\\"waiting\\":${x.waiting()}}', ',\\"waiting\\":${x.waiting()},\\"probe_complete\\":${x.probe_complete()}}')
    # The guide has one unshaken camera. follow records its next draw position.
    text += '''
fn TileStream.probe_complete(s: TileStream) -> bool {
    if s.cameras.is_empty() { return false }
    let c = s.cameras[0]
    let cx = sack.Ctx {}
    cx.scene.camera = sack.Camera2 { pos: c.next_pos, target: c.target, view: c.view, zoom: c.next_zoom, smoothing: c.smoothing }
    s.picture_ready(cx, TileStyle { place: s.style_place, scale: s.style_scale, layer: s.style_layer })
}
'''
    put(PROJECT / path, text)
    path = Path('engine/worlds/tile_follow.blood')
    text = (ROOT / path).read_text(encoding='utf-8')
    assert text.endswith('\n}\n')
    # Check the browser marker against the actual scene label in every draw.
    put(PROJECT / path, text[:-2]+'    assert cx.scene.shows("Loading tiles") == !s.probe_complete()\n}\n')
    if build:
        run(['blood', 'build', 'mine.main', '--dev', '-o', 'build/tile-delivery.exe'], PROJECT, 'native-build')
        shutil.copy2(PROJECT / 'engine/platform/vendor/sdl3/bin/SDL3.dll', PROJECT / 'build/SDL3.dll')


def native(round_word, speed_word, timeout=110, tag='before'):
    round_n, speed = int(round_word), int(speed_word)
    assert speed in (12, 100)
    assert tag in ('before','after')
    label = f'native-{"after-" if tag == "after" else ""}{round_n}-{speed}'
    hand = TASK / (label+'.txt')
    put(hand, 'sack recording 1\nseed 1\nstep 120\n'+
        ('down Shift\n' if speed == 100 else '')+'down D\nstep 900\n')
    state = TASK / (label+'-state.json')
    row, log = run([PROJECT / 'build/tile-delivery.exe', '--measure', '1020', '--silent',
                    '--hand', hand, '--assets', PROJECT / 'assets', '--dump', state], PROJECT, label, timeout)
    row.update(round=round_n, speed=speed, metrics={k: float(v) for k,v in re.findall(r'(\w+)=([\d.]+)', log)})
    snapshot = json.loads(state.read_text(encoding='utf-8'))
    row['world'] = snapshot['world']
    assert row['metrics']['tile_first_ms'] > 0, 'no complete tile picture'
    assert snapshot['world']['resources']['at'][0] > (150 if speed == 12 else 1250), 'route did not cross a page'
    put(TASK / (label+'.json'), json.dumps(row, indent=2)+'\n')
    print(json.dumps(row), flush=True)


def native_all(tag='before'):
    deadline = time.perf_counter()+110
    for round_n in range(1, 4):
        for speed in ((12, 100) if round_n % 2 else (100, 12)):
            native(str(round_n), str(speed), max(1, deadline-time.perf_counter()), tag)


def edge_pair(round_word):
    round_n = int(round_word)
    deadline = time.perf_counter()+105
    for speed in ((12,100) if round_n % 2 else (100,12)):
        label = f'edge-after-{round_n}-{speed}'
        run(['node', ROOT/'tools/web/tile-delivery.mjs', PROJECT/'build/web/mine',
             TASK/(label+'.json'), round_n, speed], ROOT, label, max(1, deadline-time.perf_counter()))


def author_walk(sack):
    sack = Path(sack).resolve()
    hand = TASK/'author-walk.txt'
    d = 'sack recording 1\nseed 1\nstep 120\ndown D\nstep 900\n'
    put(hand,d)
    row, log = run([sack,'run','--measure','1020','--silent','--hand',hand,
                    '--dump',TASK/'author-walk-state.json'],PROJECT,'author-walk',110)
    row['metrics'] = {k:float(v) for k,v in re.findall(r'(\w+)=([\d.]+)',log)}
    row['at'] = json.loads((TASK/'author-walk-state.json').read_text())['world']['resources']['at']
    assert row['at'][0]>150 and row['metrics']['tile_first_ms']>0
    put(TASK/'author-walk.json',json.dumps(row,indent=2)+'\n')


def starter_prepare(sack, pair_word=None):
    sack = Path(sack).resolve()
    # Same sack runner: run.blood is unchanged between these sources. The compiler
    # sees the exact old tool sources and old package closure in the before case.
    baseline = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', BEFORE,
                                        'tools/sack'], cwd=ROOT, text=True).splitlines()
    baseline = [p for p in baseline if not p.endswith(('_tests.blood', '_bench.blood'))]
    for pair in (range(4) if pair_word is None else [int(pair_word)]):
        for mode in ('before', 'after'):
            project = TASK / f'starter-{pair}-{mode}' / 'fresh'
            project.parent.mkdir(exist_ok=True)
            assert not project.exists(), project
            run([sack, 'new', project], ROOT, f'starter-new-{pair}-{mode}')
            if mode == 'before':
                owned = (project / 'engine/worlds').resolve()
                assert owned.is_relative_to(TASK.resolve())
                shutil.rmtree(owned)
                for file in (project / 'tools/sack').rglob('*'):
                    if file.is_file() and file.relative_to(project).as_posix() not in baseline:
                        file.unlink()
                for path in [*baseline, 'engine/sack/devices.blood']:
                    data = subprocess.check_output(['git', 'show', f'{BEFORE}:{path}'], cwd=ROOT)
                    (project / path).write_bytes(data)
    print('starter: prepared '+('one warm-up pair and three fresh pairs' if pair_word is None else f'diagnostic pair {pair_word}'), flush=True)


def starter(sack, round_word, mode, timeout=118):
    sack = Path(sack).resolve()
    round_n = int(round_word)
    assert 0 <= round_n <= 4
    assert mode in ('before', 'after')
    project = TASK / f'starter-{round_n}-{mode}' / 'fresh'
    assert not (project / 'build').exists(), 'each sample needs a never-built project'
    row, _ = run([sack, 'run', '--offscreen', '--silent', '--frames', '1'], project,
                  f'starter-{round_n}-{mode}', timeout)
    row.update(round=round_n, mode=mode, source=BEFORE if mode == 'before' else 'e1eef2db')
    put(TASK / f'starter-{round_n}-{mode}.json', json.dumps(row, indent=2)+'\n')


def starter_pair(sack, round_word):
    round_n = int(round_word)
    assert 1 <= round_n <= 4
    deadline = time.perf_counter()+118
    for mode in (('before','after') if round_n % 2 else ('after','before')):
        starter(sack,round_word,mode,max(1,deadline-time.perf_counter()))


def mutations():
    cases = [
        ('decoded checksum', 'if std.hash.xxh64(data.view_of()[64..], 0) != std.bytes.load_u64_le(raw, 40)',
         'if false', 'uniform file forms'),
        ('halo does not make an empty core present', 'pub fn TilePage.empty_core(p: TilePage) -> bool {',
         'pub fn TilePage.empty_core(p: TilePage) -> bool {\n    if std.bytes.load_u32_le(p.data, 64 + 65 * 130 * 4) != 0 { return false }',
         'an absent empty core'),
        ('nonuniform core stays raw', 'if !core { return p.data.clone() }',
         'if false { return p.data.clone() }', 'uniform file forms'),
    ]
    path = ROOT / 'engine/worlds/tile_format.blood'
    original = path.read_bytes()
    results = []
    for name, old, new, pick in cases:
        try:
            put(path, replace_once(original.decode(), old, new))
            row, log = run_failure(['blood', 'test', 'engine/worlds/tile_compact_tests.blood',
                                   '-k', pick, '--engine', 'native'], 'mutation-'+str(len(results)))
            assert row['code'] != 0 and 'failed=1' in log and 'refused=0' in log, log
            results.append(dict(mutation=name, caught_at_runtime=True))
        finally:
            path.write_bytes(original)
            assert path.read_bytes() == original
    put(TASK / 'compact-mutations.json', json.dumps(results, indent=2)+'\n')


def run_failure(words, label):
    return run(words,ROOT,label,180,allow_failure=True)


def mark_mutation():
    path = ROOT/'engine/worlds/tile_pages.blood'
    original = path.read_bytes()
    try:
        put(path, replace_once(original.decode(), 'if x == 0 && y == 31 { c.rim_marks[7]',
                              'if false { c.rim_marks[7]'))
        row, log = run_failure(['blood','test','engine/worlds/tile_pages_tests.blood',
                               '-k','validated page chunks','--engine','native'],'mark-mutation')
        assert row['code'] != 0 and 'failed=1' in log and 'refused=0' in log, log
        put(TASK/'mark-mutation.json',json.dumps(dict(mutation='validated chunk corner mark',caught_at_runtime=True),indent=2)+'\n')
    finally:
        path.write_bytes(original)
        assert path.read_bytes() == original


if __name__ == '__main__':
    command, *args = sys.argv[1:]
    {'author': author, 'prepare': prepare, 'inventory': inventory, 'native': native, 'native-all': native_all, 'edge-pair': edge_pair,
     'starter-prepare': starter_prepare, 'starter': starter, 'starter-pair': starter_pair, 'mutations': mutations, 'mark-mutation': mark_mutation, 'author-walk': author_walk}[command](*args)
