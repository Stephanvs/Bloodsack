"""Live source-edit proof: python tools/sack/glaze_watch_smoke.py SACK [BACKEND].

Runs one hidden, silent room continuously. Edits the hologram hook and an include,
plants a compiler error and changes the component schema. The same running game's
periodic GPU pictures prove swaps, last-good retention and recovery. Restores all
authored files in finally. Needs the pinned Blood and Slang, no image dependency.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/platform'))
from games import png


def main():
    sack = str(Path(sys.argv[1]).resolve())
    backend = sys.argv[2] if len(sys.argv) > 2 else 'direct3d12'
    folder = Path(tempfile.mkdtemp(prefix='glaze-watch-', dir=ROOT / '.scratch'))
    manifest = ROOT / 'examples/glaze_check/package.blood'
    source = ROOT / 'examples/glaze_check/glazes/hologram.sprite.slang'
    helper = source.with_name('_watch_colour.slangh')
    assert not helper.exists()
    saved = {p: p.read_bytes() for p in (manifest, source)}
    original = source.read_text()
    live = ROOT / 'build/.glazes/glaze_check/Hologram.live'
    process = None
    stream = (folder / 'run.log').open('w', encoding='utf-8')

    def log():
        return (folder / 'run.log').read_text(encoding='utf-8', errors='replace')

    def wait_for(test, why, timeout=30):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            if test():
                return
            if process.poll() is not None:
                raise AssertionError('game ended before ' + why + '\n' + log())
            time.sleep(.1)
        raise AssertionError('timed out: ' + why + '\n' + log())

    def code():
        return json.loads(live.read_text())

    def snapshot(label):
        before = set(folder.glob('room-*s.png'))
        wait_for(lambda: bool(set(folder.glob('room-*s.png')) - before), label)
        path = sorted(set(folder.glob('room-*s.png')) - before)[-1]
        result = png(path)
        shutil.copyfile(path, folder / (label + '.png'))
        print(label + ': captured', flush=True)
        return result

    def changed(text, label, same_id=True):
        old = code()
        count = log().count('Hologram.live` has changed and is shown')
        source.write_text(text, encoding='utf-8', newline='\n')
        wait_for(lambda: code()['revision'] != old['revision'], label + ' compile')
        if same_id:
            assert code()['id'] == old['id'], 'body edit changed the component identity'
            wait_for(lambda: log().count('Hologram.live` has changed and is shown') > count, label + ' delivery')
        return old

    def different(a, b):
        assert a[:2] == b[:2] == (1280, 720)
        w, h, first = a
        second = b[2]
        right = sum(max(abs(first[i+c]-second[i+c]) for c in range(3)) > 12
                    for y in range(h) for x in range(850,w) for i in [(y*w+x)*3])
        left = max(abs(first[i]-second[i]) for y in range(h) for i in range(y*w*3,(y*w+800)*3))
        assert right > 10000 and left <= 1, (right, left)

    try:
        manifest.write_text(manifest.read_text().replace('entry: "glaze_check.main"', 'entry: "glaze_check.showcase.main"'), encoding='utf-8', newline='\n')
        process = subprocess.Popen([sack, 'run', 'examples/glaze_check', '--watch', '--frames', '7200', '--png', str(folder / 'room.png'), '--png-every', '0.5', '--gpu', backend, '--debug'], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        wait_for(lambda: 'watching sprite shader sources' in log(), 'native start', timeout=180)
        baseline = snapshot('original')
        red_source = original.replace('float3(0.02, 0.65, 1.0)', 'float3(1.0, 0.05, 0.02)')
        changed(red_source, 'red hook')
        red = snapshot('body-edit')
        different(baseline, red)
        good = live.read_bytes()
        source.write_text(red_source.replace('s.colour *=', 'missing_symbol *=') , encoding='utf-8', newline='\n')
        wait_for(lambda: 'sprite shaders stay at their last good form' in log(), 'compiler refusal')
        assert live.read_bytes() == good
        broken = snapshot('compile-error-kept')
        assert red == broken
        helper.write_text('float3 watch_colour() { return float3(1.0, 0.05, 0.02); }\n', encoding='utf-8')
        included = original.replace('#include "sack/glaze.slangh"', '#include "sack/glaze.slangh"\n#include "_watch_colour.slangh"').replace('float3(0.02, 0.65, 1.0)', 'watch_colour()')
        changed(included, 'include added')
        prior = code()
        count = log().count('Hologram.live` has changed and is shown')
        helper.write_text('float3 watch_colour() { return float3(0.02, 1.0, 0.1); }\n', encoding='utf-8')
        wait_for(lambda: code()['revision'] != prior['revision'], 'included source compile')
        wait_for(lambda: log().count('Hologram.live` has changed and is shown') > count, 'included source delivery')
        green = snapshot('include-edit')
        different(red, green)
        changed(included.replace('float strength;', 'float strength; float extra;'), 'schema edit', same_id=False)
        wait_for(lambda: 'changes the component fields' in log(), 'schema refusal')
        assert snapshot('schema-error-kept') == green
        changed(original, 'restore original', same_id=False)
        wait_for(lambda: code()['id'] == prior['id'] and log().count('Hologram.live` has changed and is shown') > count + 1, 'recovery')
        assert snapshot('restored') == baseline
        assert process.poll() is None
        print(f'PASS {backend}: one running game; body edit, compile failure retention, include edit, schema refusal and recovery; pictures {folder}', flush=True)
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        stream.close()
        for path, data in saved.items():
            path.write_bytes(data)
        helper.unlink(missing_ok=True)
        result = subprocess.run([sack, 'shaders', 'examples/glaze_check'], cwd=ROOT, capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, result.stdout + result.stderr


if __name__ == '__main__':
    main()
