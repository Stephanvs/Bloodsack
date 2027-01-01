"""Summarize accepted first-use rounds; never reads discarded functional timings."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import json

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-firstuse'
BUDGET = 1_000_000_000 / 60


def span(values):
    return {'medianMs': median(values) / 1e6, 'minMs': min(values) / 1e6, 'maxMs': max(values) / 1e6}


def main():
    programs = defaultdict(list)
    cases = defaultdict(list)
    for path in sorted(DEST.glob('round-*-*.json')):
        parts = path.stem.split('-', 2)
        number, scenario = int(parts[1]), parts[2]
        data = json.loads(path.read_text(encoding='utf-8'))
        assert data['pictures'] and data['creations'] and all(row['okay'] for row in data['creations'])
        unique = set()
        for row in data['creations']:
            key = (scenario, row['kind'], row['name'], row['variant'])
            if key not in unique:
                unique.add(key)
                programs[key].append({'round': number, **row})
        frames = data['pictures']
        late = [row for row in frames if row['ns'] > BUDGET]
        calls_by_frame = defaultdict(list)
        for row in data['creations']:
            calls_by_frame[row['frame']].append(row)
        cases[scenario].append({'round': number, 'frames': len(frames), 'creations': len(data['creations']), 'uniqueSpecifications': len(unique), 'creationNs': sum(row['ns'] for row in data['creations']), 'worstCreationNs': max(row['ns'] for row in data['creations']), 'worstFrameNs': max(row['ns'] for row in frames), 'lateFrames': len(late), 'lateFramesWithCreation': sum(bool(calls_by_frame[row['frame']]) for row in late), 'playingFrames': sum(row['phase'] == 'Page.Play' for row in frames), 'phases': sorted({row['phase'] for row in frames}), 'late': [{'frame': row['frame'], 'phase': row['phase'], 'ms': row['ns'] / 1e6, 'creationMs': sum(call['ns'] for call in calls_by_frame[row['frame']]) / 1e6, 'programs': [call['name'] for call in calls_by_frame[row['frame']]]} for row in late]})
    build = json.loads((DEST / 'build.json').read_text(encoding='utf-8'))
    report = {'status': 'PASS', 'build': build, 'method': 'Three fresh optimized processes per scenario, default SDL Direct3D12, retained warm vendor driver disk cache. No preparation. Hidden real-time host at 60 Hz with dummy sound; complete game loop and existing game worlds. Driver creation includes input construction, SDL shader objects and graphics/compute PSO creation. Frame work excludes the host pacing wait; submitted-frame intervals are retained separately in raw samples. Functional runs excluded.', 'budgetMs': BUDGET / 1e6, 'scenarios': {}, 'programs': []}
    for scenario, rows in sorted(cases.items()):
        assert len(rows) == 3, (scenario, len(rows))
        report['scenarios'][scenario] = {'creationTotal': span([row['creationNs'] for row in rows]), 'worstCreation': span([row['worstCreationNs'] for row in rows]), 'worstFrame': span([row['worstFrameNs'] for row in rows]), 'rounds': rows}
    assert len(cases) == 5
    for key, rows in sorted(programs.items()):
        scenario, kind, name, variant = key
        report['programs'].append({'scenario': scenario, 'kind': kind, 'name': name, 'variant': variant, 'samples': len(rows), **span([row['ns'] for row in rows]), 'frames': [row['frame'] for row in rows], 'phases': sorted({row['phase'] for row in rows})})
    (DEST / 'summary.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for scenario, row in report['scenarios'].items():
        print(scenario, json.dumps({key: value for key, value in row.items() if key != 'rounds'}))
    slow = [row for row in report['programs'] if row['maxMs'] > BUDGET / 1e6]
    for row in sorted(slow, key=lambda row: -row['medianMs']):
        print(row['scenario'], row['name'], json.dumps({key: row[key] for key in ['medianMs', 'minMs', 'maxMs', 'samples']}))


if __name__ == '__main__':
    main()
