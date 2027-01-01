"""Summarize accepted fresh-program turns, attribution and post-timing pictures."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import csv
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-fresh'
CASES = ['starter3', 'harbour', 'fx3d', 'fx2d', 'flat']
BUDGET = 1e9 / 60
SOURCE = '8f45bf88fdb50ecf5ac426b17872e2ef4aa755583a3b541f6ed01b781c890124'


def span(ns):
    return {'medianMs': median(ns) / 1e6, 'minMs': min(ns) / 1e6, 'maxMs': max(ns) / 1e6}


def category(name):
    if name == 'driver pipelines': return 'pipelines'
    if name == 'shader substitution': return 'fixture substitution'
    if name == 'driver textures and targets': return 'textures and targets'
    if name in {'driver buffers', 'driver samplers'}: return 'buffers and samplers'
    if name.startswith('driver upload'): return 'uploads'
    if name in {'driver explicit GPU wait', 'driver readback'}: return 'explicit GPU waits and readbacks'
    if name in {'driver submit', 'driver acquire window picture'}: return 'submits and surface acquisition'
    if name == 'probe/plan construction': return 'plan construction'
    if name == 'game update and UI': return 'game and menu construction'
    if name.startswith('screen ') or name.startswith('probe/screen'): return 'screen font loan and CPU assembly'
    if name in {'probe/model and image uploads', 'probe/asset arrivals', 'probe/request assets'}: return 'model and image CPU arrivals'
    if name == 'probe/plan order and resources': return 'plan ordering and resource bookkeeping'
    return 'other CPU and command recording'


def costs(data, frame):
    summed = defaultdict(int)
    for row in data['costs']:
        if row['frame'] == frame:
            summed[category(row['name'])] += row['exclusive_ns']
    actual = data['pictures'][frame - 1]['ns']
    summed['unscoped boundary'] = actual - sum(summed.values())
    # next_frame's asset collection is indexed before Records.begin. Its tiny
    # overlap is retained as a signed correction, rather than called GPU work.
    assert summed['unscoped boundary'] >= -100_000
    return dict(summed)


def main():
    build = json.loads((DEST / 'build.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((ROOT / 'tools/platform/fresh-use.blood.in').read_bytes()).hexdigest() == build['fixtureSha256']
    assert hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest() == build['executableSha256']
    report = {'status': 'PASS', 'source': SOURCE, 'base': 'bf1769116d55fbdf7fbbc5cd4cab01b4ce8d3131d690bfe8d2cb1ec89a4bc7e1',
              'build': build, 'cpuBefore': json.loads((DEST / 'cpu-before.json').read_text(encoding='utf-8-sig')),
              'method': 'Three fresh optimized processes per case; order forward/reverse/forward; one disjoint inactive-guard nonce per process. All vendor caches retained. Exact original DXIL bytes identify substitution. Timed runs at default quality/jitter, hidden real-time 60 Hz with dummy sound. Delayed first spatial-FX loan introduces its whole bank only with the first burst. Exclusive nested CPU scopes are in private package copies. Exact picture/state checks occur after timing with the same already-submitted programs and fixed input. Post-timing screenshot runs are excluded from accepted timings.',
              'budgetMs': BUDGET / 1e6, 'scenarios': {}, 'programs': [], 'pictures': [], 'shaderSets': []}
    groups = defaultdict(list)
    for case in CASES:
        rounds = []
        for number in [1, 2, 3]:
            data = json.loads((DEST / f'timed-{number}-{case}.json').read_text())
            assert not data['missing'] and all(row['okay'] for row in data['creations'])
            cs, ps = data['creations'], data['pictures']
            by_frame = defaultdict(list)
            for row in cs:
                by_frame[row['frame']].append(row)
                groups[(case, row['kind'], row['name'], row['variant'])].append({'round': number, **row})
            late = [{'frame': p['frame'], 'phase': p['phase'], 'ms': p['ns'] / 1e6,
                     'creationMs': sum(c['ns'] for c in by_frame[p['frame']]) / 1e6,
                     'programs': [c['name'] for c in by_frame[p['frame']]]} for p in ps if p['ns'] > BUDGET]
            frame_costs = {str(f): costs(data, f) for f in sorted({1} | {c['frame'] for c in cs if c['frame'] > 1})}
            rounds.append({'round': number, 'frames': len(ps), 'creations': len(cs), 'replacedBodies': len(data['replaced']),
                           'creationNs': sum(c['ns'] for c in cs), 'worstCreationNs': max(c['ns'] for c in cs),
                           'worstFrameNs': max(p['ns'] for p in ps), 'firstFrameNs': ps[0]['ns'],
                           'firstRemainderNs': ps[0]['ns'] - sum(c['ns'] for c in by_frame[1]),
                           'late': late, 'costs': frame_costs, 'phases': sorted({p['phase'] for p in ps})})
            nonce = 500 + CASES.index(case) * 10 + number
            manifest = json.loads((DEST / f'{case}-{nonce}/manifest.json').read_text())
            assert all(row['guardRetainedInDxilAssembly'] and row['baseSha256'] != row['freshSha256'] for row in manifest['rows'])
            report['shaderSets'].append({'scenario': case, 'nonce': nonce, 'replacedKeys': data['replaced'], 'rows': manifest['rows']})
        categories = sorted({key for row in rounds for key in row['costs']['1']})
        report['scenarios'][case] = {'creationTotal': span([r['creationNs'] for r in rounds]),
            'worstCreation': span([r['worstCreationNs'] for r in rounds]), 'worstFrame': span([r['worstFrameNs'] for r in rounds]),
            'firstRemainder': span([r['firstRemainderNs'] for r in rounds]),
            'firstCosts': {key: span([r['costs']['1'].get(key, 0) for r in rounds]) for key in categories}, 'rounds': rounds}
        baseline = sorted(DEST.glob(f'exact-1-{case}-base.json*.png'))
        assert baseline
        for number in [1, 2, 3]:
            assert len(list(DEST.glob(f'exact-{number}-{case}.json*.png'))) == len(baseline)
            for original in baseline:
                fresh = DEST / original.name.replace(f'exact-1-{case}-base', f'exact-{number}-{case}')
                a, b = original.read_bytes(), fresh.read_bytes()
                assert a == b, (original, fresh)
                width, height = struct.unpack_from('>II', a, 16)
                report['pictures'].append({'scenario': case, 'round': number, 'name': fresh.name, 'width': width, 'height': height,
                                           'sha256': hashlib.sha256(b).hexdigest(), 'maxChannel': 0, 'pixelsOver6': 0})
            assert (DEST / f'exact-1-{case}-base.json.state.json').read_bytes() == (DEST / f'exact-{number}-{case}.json.state.json').read_bytes()
    for key, rows in sorted(groups.items()):
        assert len(rows) == 3
        case, kind, name, variant = key
        report['programs'].append({'scenario': case, 'kind': kind, 'name': name, 'variant': variant, 'samples': rows,
                                   **span([r['ns'] for r in rows])})
    hashes = [row['freshSha256'] for s in report['shaderSets'] for row in s['rows']]
    bases = {row['baseSha256'] for s in report['shaderSets'] for row in s['rows']}
    assert not bases.intersection(hashes)
    report['counts'] = {'processes': 15, 'frames': sum(r['frames'] for s in report['scenarios'].values() for r in s['rounds']),
                        'creationCalls': sum(r['creations'] for s in report['scenarios'].values() for r in s['rounds']),
                        'programSpecifications': len(groups), 'compiledBodies': len(hashes),
                        'substitutedBodies': sum(len(s['replacedKeys']) for s in report['shaderSets']),
                        'picturePairs': len(report['pictures']), 'statePairs': 15}
    target = ROOT / 'docs/design/research/sdl-fresh-first-use'
    target.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    with target.with_suffix('.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['scenario', 'kind', 'name', 'variant', 'round', 'frame', 'phase', 'ns', 'median_ms', 'min_ms', 'max_ms'])
        for row in report['programs']:
            for sample in row['samples']:
                writer.writerow([row[k] for k in ['scenario', 'kind', 'name', 'variant']] + [sample[k] for k in ['round', 'frame', 'phase', 'ns']] + [row[k] for k in ['medianMs', 'minMs', 'maxMs']])
    print(json.dumps(report['counts']))
    for case, row in report['scenarios'].items():
        print(case, 'creation', row['creationTotal'], 'worst frame', row['worstFrame'], 'first remainder', row['firstRemainder'])
        print('first costs', {k: round(v['medianMs'], 4) for k, v in row['firstCosts'].items()})


if __name__ == '__main__':
    main()
