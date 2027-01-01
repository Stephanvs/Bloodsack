"""Summarize corrected accepted loading turns without relabelling earlier runs."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json

from loading_use_report import json_lines, metrics, read, span, startup

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-trimmed'


def main():
    build = read(DEST / 'build.json')
    assert build['build'] == 'optimized'
    assert hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest() == build['executableSha256']
    before = read(ROOT / 'docs/design/research/sdl-loading-before-trim.json')
    report = {'status': 'ISSUES', 'source': build['source'],
        'base': 'c6c7392a47dc86d223cd09a6b28b1805e3f972024b33fba6b280ddb015a34552',
        'branch': 'feature/swarm-1-bones-graphics-layer-under-our', 'build': build,
        'cpuBefore': read(DEST / 'cpu-before.json'),
        'method': 'Three <=115-second card.py turns, forward/reverse/forward case order. Each turn: fresh and same-body warm starter, fresh and same-body warm delayed effects, then original-program flat control. All vendor caches retained. Default quality/jitter, hidden 1280x720 real-time 60 Hz with dummy sound. Last is measured privately after final state/picture and subtracted from the last frame; production never compiles it in play. Latencies use the common host clock just after SDL initialization; independent fixture/window first-submission clocks are retained. The corrected model-family cache refreshes only on asset/level changes.',
        'files': {'creations': 'sdl-loading.csv', 'beforeTrim': 'sdl-loading-before-trim.json',
            'originalFresh': 'sdl-fresh-first-use.json', 'originalWarm': 'sdl-first-use.json',
            'shaderHashColumns': ['key', 'baseSha256', 'freshSha256']},
        'runs': [], 'controls': [], 'comparison': [], 'inventories': [], 'shaderSets': [], 'proofs': []}
    creations = []
    replaced = 0
    for case in ['starter3', 'fx3d']:
        for mode in ['fresh', 'warm']:
            for number in [1, 2, 3]:
                tag = f'{mode}-{number}-{case}'
                data = read(DEST / (tag + '.json'))
                assert not data['missing'] and all(c['okay'] for c in data['creations'])
                row = metrics(case, data, startup(DEST / (tag + '.log')), True)
                assert row['creationsAfterFirstGame'] == 0
                report['runs'].append({'scenario': case, 'mode': mode, 'round': number, **row})
                creations.extend({'scenario': case, 'mode': mode, 'round': number, **c} for c in data['creations'])
                if mode == 'fresh':
                    replaced += len(data['replaced'])
                    if number == 1:
                        report['inventories'].append({'scenario': case, 'orders': dict(Counter(w['order'] for w in data['inventory']))})
                    nonce = (700 if case == 'starter3' else 710) + number
                    shader = read(ROOT / f'.scratch/sdl-fresh/{case}-{nonce}/manifest.json')
                    assert all(r['guardRetainedInDxilAssembly'] and r['baseSha256'] != r['freshSha256'] for r in shader['rows'])
                    report['shaderSets'].append({'scenario': case, 'nonce': nonce, 'replacedKeys': data['replaced'],
                        'hashes': [[r[k] for k in ['key', 'baseSha256', 'freshSha256']] for r in shader['rows']]})
            current = [r for r in report['runs'] if r['scenario'] == case and r['mode'] == mode]
            previous = [r for r in before['runs'] if r['scenario'] == case and r['mode'] == mode]
            original = [r for r in before['oldRuns'] if r['comparison'] == case + '/' + mode]
            summary = {}
            for key, value in current[0].items():
                if key.endswith('Ms') and isinstance(value, (int, float)):
                    summary[key] = {label: span([r[key] for r in rows]) if rows[0].get(key) is not None else None
                        for label, rows in [('corrected', current), ('beforeTrim', previous), ('original', original)]}
            report['comparison'].append({'scenario': case, 'mode': mode, 'metrics': summary})
        proof = read(DEST / ('proof-result-' + case + '.json'))
        assert proof['stateBytesEqual'] and all(p['pixelsOver6'] == 0 for p in proof['pictures'])
        proof['pictures'] = [{**p, 'sha256': hashlib.sha256((DEST / p['picture']).read_bytes()).hexdigest()} for p in proof['pictures']]
        report['proofs'].append(proof)
    for number in [1, 2, 3]:
        data = read(DEST / f'control-{number}-flat.json')
        assert len(data['creations']) == 1 and not data['inventory'] and not any(p['loading'] for p in data['pictures'])
        report['controls'].append({'round': number, 'frames': len(data['pictures']),
            'creationMs': data['creations'][0]['ns'] / 1e6, 'firstSubmissionMs': data['first_present_ns'] / 1e6,
            'worstFrameMs': max(p['ns'] for p in data['pictures']) / 1e6})
        creations.append({'scenario': 'flat', 'mode': 'control', 'round': number, **data['creations'][0]})
    report['counts'] = {'processes': 15, 'frames': sum(r['frames'] for r in report['runs']) + sum(r['frames'] for r in report['controls']),
        'creationCalls': len(creations), 'compiledBodies': sum(len(s['hashes']) for s in report['shaderSets']),
        'substitutedBodies': replaced, 'picturePairs': sum(len(p['pictures']) for p in report['proofs']), 'statePairs': 2}
    target = ROOT / 'docs/design/research/sdl-loading'
    target.with_suffix('.json').write_text(json_lines(report), encoding='utf-8', newline='\n')
    with target.with_suffix('.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        keys = ['scenario', 'mode', 'kind', 'name', 'variant', 'optional', 'round', 'frame', 'phase', 'ns']
        writer.writerow(keys)
        for c in creations:
            writer.writerow([c[k] for k in keys])
    print(json.dumps(report['counts']))
    for row in report['comparison']:
        print(row['scenario'], row['mode'], json.dumps({key: {k: round(v['medianMs'], 4) if v else None for k, v in values.items()}
            for key, values in row['metrics'].items()}))


if __name__ == '__main__':
    main()
