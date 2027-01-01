"""Run native lamp-body regressions. Build lamp_body_check.main first; no window or audio is opened."""
from pathlib import Path
import argparse
import json
import struct
import subprocess


def patches(prefix):
    row = json.loads(Path(str(prefix) + '.json').read_text())
    pixels = list(struct.iter_unpack('<4e', Path(str(prefix) + '.hdr').read_bytes()))
    width, height = row['width'], row['height']
    assert len(pixels) == width * height
    result = {}
    for label, place in [('near', (1, 0, 0)), ('far', (10, 0, 0)), ('diagonal', (1, 0, 1))]:
        vector = [*place, 1]
        matrix = row['matrix']
        clip = [sum(matrix[c * 4 + r] * vector[c] for c in range(4)) for r in range(4)]
        x = round((clip[0] / clip[3] * .5 + .5) * width - .5)
        y = round((.5 - clip[1] / clip[3] * .5) * height - .5)
        rgb = [sum(pixels[yy * width + xx][k] for yy in range(y - 2, y + 3)
                   for xx in range(x - 2, x + 3)) / 25 / row['expose'] for k in range(3)]
        result[label] = sum(a * b for a, b in zip(rgb, (.2126, .7152, .0722)))
    return {**row, **result, 'ratio': result['near'] / max(result['far'], 1e-10)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('program', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    program, folder = args.program.resolve(), args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    results = []

    def run(mode, surface, body='open', on='on'):
        prefix = folder / f'{mode}-{surface}-{body}-{on}'
        with Path(str(prefix) + '.log').open('w') as log:
            subprocess.run([str(program), mode, surface, on, body, '1.15', 'clear', str(prefix)],
                           cwd=folder, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=120)
        row = patches(prefix)
        if mode == 'truth':
            assert row['samples'] == 256 and row['shown'] == 1, row
        results.append(row)
        print(f'{mode:6} {surface:7} {body:7} {on:3}: near={row["near"]:.5f} '
              f'far={row["far"]:.5f} ratio={row["ratio"]:.2f}', flush=True)
        return row

    for surface in ('box', 'terrain'):
        truth = run('truth', surface)
        dark = run('truth', surface, on='off')
        assert truth['near'] > 2 * dark['near']
        for tier in ('medium', 'high'):
            ember = run(tier, surface, 'ember')
            assert not ember['problems'] and ember['ratio'] >= 2, ember
            assert abs(ember['near'] / truth['near'] - 1) < .02, ember
        traced = run('truth', surface, 'ember')
        assert abs(traced['near'] / truth['near'] - 1) < .02, traced

    for mode in ('high', 'truth'):
        lantern = run(mode, 'terrain', 'lantern')
        assert not lantern['problems']
        assert lantern['near'] > 2 * lantern['diagonal'], lantern
        nearby = run(mode, 'terrain', 'near')
        assert not nearby['problems']
        assert nearby['near'] < 1, nearby
        large = run(mode, 'terrain', 'large')
        assert large['ratio'] < 1.2 and len(large['problems']) == 1, large
        assert 'shuts in its light' in large['problems'][0], large
    (folder / 'results.json').write_text(json.dumps(results, indent=2))
    print('PASS: source bodies, open lantern shadows, nearby glowing casters and large-solid diagnostics')


if __name__ == '__main__':
    main()
