"""Summarize accepted SDL loading turns and preserved demand-only controls."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import csv
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-loading'
BUDGET = 1e9 / 60


def span(values):
    return {'medianMs': median(values), 'minMs': min(values), 'maxMs': max(values)}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def startup(path):
    return {name: float(value) for name, value in re.findall(r'(startup_[a-z_]+)=([0-9.]+)', path.read_text())}


def elapsed(pictures, index, first_ms):
    return first_ms + sum(p['gap_ns'] for p in pictures[1:index + 1]) / 1e6


def metrics(case, data, log, prepared):
    ps = data['pictures']
    first = next(i for i, p in enumerate(ps) if not p.get('loading', False))
    ready = next(i for i, p in enumerate(ps) if p['phase'] == 'Page.Title') if case == 'starter3' else first
    play = [p for p in ps if p['phase'] == 'Page.Play'] if case == 'starter3' else [p for p in ps if p['phase'] != 'effects opening']
    first_picture = log['startup_loading_ms'] if prepared else log['startup_first_ms']
    cs = data['creations']
    ordinary = [c for c in cs if not c.get('optional', False)]
    optional = [c for c in cs if c.get('optional', False)]
    late = [p for p in ps if p['ns'] > BUDGET and not p.get('loading', False)]
    return {'frames': len(ps), 'firstPictureMs': first_picture,
        'firstPictureKind': 'host progress' if prepared else 'complete game picture',
        'firstGamePictureMs': elapsed(ps, first, first_picture),
        'playPossibleMs': elapsed(ps, ready, first_picture),
        'longestLoadingGapMs': max(p['gap_ns'] for p in ps if p.get('loading', False)) / 1e6 if prepared else None,
        'lastLoadingToGameMs': ps[first]['gap_ns'] / 1e6 if prepared else None,
        'worstPlayFrameMs': max(p['ns'] for p in play) / 1e6,
        'worstAfterFirstGameMs': max(p['ns'] for p in ps[first + 1:]) / 1e6,
        'selectedCalls': len(ordinary), 'selectedCreationMs': sum(c['ns'] for c in ordinary) / 1e6,
        'optionalCalls': len(optional), 'optionalCreationMs': sum(c['ns'] for c in optional) / 1e6,
        'largestSelectedCallMs': max(c['ns'] for c in ordinary) / 1e6,
        'creationsAfterFirstGame': sum(c['frame'] > ps[first]['frame'] for c in ordinary),
        'loadingFrames': sum(p.get('loading', False) for p in ps),
        'late': [{'frame': p['frame'], 'phase': p['phase'], 'ms': p['ns'] / 1e6,
                  'creationMs': sum(c['ns'] for c in ordinary if c['frame'] == p['frame']) / 1e6} for p in late],
        'fixtureFirstSubmissionMs': data.get('first_present_ns', 0) / 1e6 if prepared else None,
        'windowFirstSubmissionMs': data.get('first_since_window_ns', 0) / 1e6 if prepared else None}


def compact_report(report):
    result = {k: report[k] for k in ['status', 'source', 'base', 'branch', 'build', 'cpuBefore', 'method', 'counts']}
    result['files'] = {'creations': 'sdl-loading-before-trim.csv', 'inventoryAudit': 'sdl-loading-inventory.csv',
        'oldFresh': 'sdl-fresh-first-use.json', 'oldWarm': 'sdl-first-use.json',
        'shaderHashColumns': ['key', 'baseSha256', 'freshSha256']}
    result['runs'] = report['runs']
    result['controls'] = report['controls']
    result['oldRuns'] = [{'comparison': name, **r} for name, group in report['comparison'].items() for r in group['oldRuns']]
    result['comparison'] = [{'case': name, 'metrics': row['metrics']} for name, row in report['comparison'].items()]
    result['inventories'] = [{'scenario': name, 'orders': row['orders']} for name, row in report['inventories'].items()]
    result['shaderSets'] = [{'scenario': s['scenario'], 'nonce': s['nonce'], 'replacedKeys': s['replacedKeys'],
        'hashes': [[r[k] for k in ['key', 'baseSha256', 'freshSha256']] for r in s['rows']]} for s in report['shaderSets']]
    result['proofs'] = []
    for proof in report['proofs']:
        row = dict(proof)
        row['pictures'] = [{**p, 'sha256': hashlib.sha256((DEST / p['picture']).read_bytes()).hexdigest()} for p in proof['pictures']]
        result['proofs'].append(row)
    result['starterInventoryGroups'] = []
    for group in ['bound in the run', 'kept for later use', 'left out']:
        rows = [r for r in report['starterInventoryAudit'] if r['group'] == group]
        result['starterInventoryGroups'].append({'group': group, 'specifications': len(rows),
            'freshMs': [sum(r['freshMs'][i] for r in rows) for i in range(3)],
            'warmMs': [sum(r['warmMs'][i] for r in rows) for i in range(3)]})
    return json_lines(result)


def json_lines(result):
    # Each process occupies one line; detailed creations/specifications occur only in the CSVs.
    lines = ['{']
    for n, (key, value) in enumerate(result.items()):
        comma = ',' if n + 1 < len(result) else ''
        if isinstance(value, list):
            lines.append('  ' + json.dumps(key) + ': [')
            lines.extend('    ' + json.dumps(row, separators=(',', ':')) + (',' if i + 1 < len(value) else '') for i, row in enumerate(value))
            lines.append('  ]' + comma)
        else:
            lines.append('  ' + json.dumps(key) + ': ' + json.dumps(value, separators=(',', ':')) + comma)
    return '\n'.join(lines + ['}', ''])


def main():
    build = read(DEST / 'build.json')
    assert build['build'] == 'optimized'
    assert hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest() == build['executableSha256']
    assert hashlib.sha256((ROOT / 'tools/platform/loading-use.blood.in').read_bytes()).hexdigest() == build['fixtureSha256']
    report = {'status': 'ISSUES', 'source': build['source'],
        'base': '4228be41fda95226cb3c209e15460ab4a664cf3555391be678cdd4cf64638941',
        'branch': 'feature/swarm-1-bones-graphics-layer-under-our', 'build': build,
        'cpuBefore': read(DEST / 'cpu-before.json'),
        'method': 'Three bounded card.py turns in forward/reverse/forward case order. Each turn: fresh starter and same-body warm repeat, fresh delayed FX and same-body warm repeat, then original-program flat control. All vendor caches retained. Hidden 1280x720 real-time 60 Hz with dummy sound, default quality/jitter. Last is measured privately only after final game picture/state, and its duration is subtracted from the last frame. Production never compiles Last during play. Startup comparison clock begins after SDL initialization; fixture and window clocks are separately retained for new runs. Play possible means first Title picture for starter, first ordinary picture for page-free FX; scripted Enter is excluded. Worst play excludes loading, title and end pages. Old warm FX eagerly opened its bank and is not a matched delayed-loan comparison.',
        'runs': [], 'comparison': {}, 'inventories': {}, 'programs': [], 'shaderSets': [], 'proofs': [], 'controls': []}
    groups = defaultdict(list)
    for case in ['starter3', 'fx3d']:
        for mode in ['fresh', 'warm']:
            for number in [1, 2, 3]:
                tag = f'{mode}-{number}-{case}'
                data = read(DEST / (tag + '.json'))
                assert not data['missing'] and all(c['okay'] for c in data['creations'])
                row = metrics(case, data, startup(DEST / (tag + '.log')), True)
                assert row['creationsAfterFirstGame'] == 0
                report['runs'].append({'scenario': case, 'mode': mode, 'round': number, **row})
                for c in data['creations']:
                    groups[(case, mode, c['kind'], c['name'], c['variant'], c['optional'])].append({'round': number, **c})
                if mode == 'fresh':
                    report['inventories'][case] = {'orders': dict(Counter(w['order'] for w in data['inventory'])), 'wants': data['inventory']}
                    nonce = (600 if case == 'starter3' else 610) + number
                    manifest = read(ROOT / f'.scratch/sdl-fresh/{case}-{nonce}/manifest.json')
                    assert all(r['guardRetainedInDxilAssembly'] and r['baseSha256'] != r['freshSha256'] for r in manifest['rows'])
                    report['shaderSets'].append({'scenario': case, 'nonce': nonce, 'replacedKeys': data['replaced'], 'rows': manifest['rows']})
            old = []
            for number in [1, 2, 3]:
                folder = ROOT / ('.scratch/sdl-fresh' if mode == 'fresh' else '.scratch/sdl-firstuse')
                tag = f'{"timed" if mode == "fresh" else "round"}-{number}-{case}'
                old.append({'round': number, **metrics(case, read(folder / (tag + '.json')), startup(folder / (tag + '.log')), False)})
            current = [r for r in report['runs'] if r['scenario'] == case and r['mode'] == mode]
            summary = {}
            for key, value in current[0].items():
                if key.endswith('Ms') and isinstance(value, (int, float)):
                    summary[key] = {'current': span([r[key] for r in current]),
                                    'old': span([r[key] for r in old]) if old[0].get(key) is not None else None}
            report['comparison'][case + '/' + mode] = {'metrics': summary, 'oldRuns': old}
        proof = read(DEST / ('proof-result-' + case + '.json'))
        assert proof['stateBytesEqual'] and all(p['pixelsOver6'] == 0 for p in proof['pictures'])
        report['proofs'].append(proof)
    for number in [1, 2, 3]:
        data = read(DEST / f'control-{number}-flat.json')
        assert len(data['creations']) == 1 and not data['inventory'] and not any(p['loading'] for p in data['pictures'])
        report['controls'].append({'round': number, 'frames': len(data['pictures']),
            'creationMs': data['creations'][0]['ns'] / 1e6, 'firstSubmissionMs': data['first_present_ns'] / 1e6,
            'worstFrameMs': max(p['ns'] for p in data['pictures']) / 1e6})
    for key, rows in sorted(groups.items()):
        assert len(rows) == 3
        case, mode, kind, name, variant, optional = key
        report['programs'].append({'scenario': case, 'mode': mode, 'kind': kind, 'name': name,
            'variant': variant, 'optional': optional, 'samples': rows, **span([r['ns'] / 1e6 for r in rows])})
    audit = read(ROOT / '.scratch/sdl-usage/starter3.json')
    clusters = {'clear_cs', 'reset_cs', 'views_cs', 'walk_cs', 'pick_cs', 'settle_cs', 'roots_cs',
                'pyramid_first_cs', 'pyramid_next_cs', 'sort_cs', 'sort_clear_cs', 'adopt_cs', 'shown_cs'}
    report['starterInventoryAudit'] = []
    for i, c in enumerate(audit['creations']):
        if c['optional']:
            continue
        if i in audit['used']:
            group, why = 'bound in the run', 'A render or compute pass bound this complete specification.'
        elif c['name'] in {'cover_vs/show_fs', 'cover_vs/show_layers_fs'}:
            group, why = 'left out', 'Diagnostic view is not selected.'
        elif c['name'] in clusters or 'cluster_vs/' in c['name']:
            group, why = 'left out', 'No loaded model has a clustered form.'
        elif 'glass_fs' in c['name'] or 'veil_fs' in c['name']:
            group, why = 'left out', 'No loaded model is faded or glass.'
        elif 'bent_shadow_vs/' in c['name'] or '/cut_shadow_fs' in c['name']:
            group, why = 'left out', 'No loaded model bends or has a cut-out.'
        else:
            group, why = 'kept for later use', 'This can appear without another model loading, or keeps the active lighting transition ready.'
        samples = {}
        for mode in ['fresh', 'warm']:
            key = ('starter3', mode, c['kind'], c['name'], c['variant'], False)
            samples[mode] = [r['ns'] / 1e6 for r in groups[key]]
        report['starterInventoryAudit'].append({'kind': c['kind'], 'name': c['name'], 'variant': c['variant'],
            'group': group, 'why': why, 'freshMs': samples['fresh'], 'warmMs': samples['warm']})
    report['counts'] = {'processes': 15, 'frames': sum(r['frames'] for r in report['runs']) + sum(r['frames'] for r in report['controls']),
        'creationCalls': sum(r['selectedCalls'] + r['optionalCalls'] for r in report['runs']) + 3,
        'compiledBodies': sum(len(s['rows']) for s in report['shaderSets']),
        'substitutedBodies': sum(len(s['replacedKeys']) for s in report['shaderSets']),
        'picturePairs': sum(len(p['pictures']) for p in report['proofs']), 'statePairs': 2}
    target = ROOT / 'docs/design/research/sdl-loading-before-trim'
    target.with_suffix('.json').write_text(compact_report(report), encoding='utf-8', newline='\n')
    with target.with_suffix('.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['scenario', 'mode', 'kind', 'name', 'variant', 'optional', 'round', 'frame', 'phase', 'ns'])
        for p in report['programs']:
            for r in p['samples']:
                writer.writerow([p[k] for k in ['scenario', 'mode', 'kind', 'name', 'variant', 'optional']] + [r[k] for k in ['round', 'frame', 'phase', 'ns']])
    with target.with_name('sdl-loading-inventory.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['kind', 'name', 'variant', 'group', 'why', 'fresh_1_ms', 'fresh_2_ms', 'fresh_3_ms', 'warm_1_ms', 'warm_2_ms', 'warm_3_ms'])
        for row in report['starterInventoryAudit']:
            writer.writerow([row[k] for k in ['kind', 'name', 'variant', 'group', 'why']] + row['freshMs'] + row['warmMs'])
    print(json.dumps(report['counts']))
    for name, row in report['comparison'].items():
        print(name, json.dumps({k: {'current': round(v['current']['medianMs'], 4),
            'old': round(v['old']['medianMs'], 4) if v['old'] else None} for k, v in row['metrics'].items()}))


if __name__ == '__main__':
    main()
