"""Summarize paired browser/native hitch traces; retain evidence without guessing missing causes.

python tools/web/hitch-report.py INPUT OUTPUT --last-after 6 7 8 [--pack]
INPUT contains GAME-{web,native}-{before,after}-N trace folders.
Packing is CPU work: do it outside a GPU timing turn.
"""
from pathlib import Path
import argparse
import bisect
import collections
import gzip
import json
import shutil


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def lines(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf8', newline='\n') as stream:
        for value in values:
            stream.write(json.dumps(value, separators=(',', ':')) + '\n')


def browser(folder):
    data = load(folder / 'run.json')
    frames, events = data['frames'], data['events']
    chosen = [f for f in frames if f.get('afterPlay')]
    trace = load(folder / 'trace.json')['traceEvents']
    mark = next(e for e in trace if e.get('name') == 'hitch-clock')
    offset = mark['ts'] / 1000 - data['clock']
    # Main-thread top-level GC spans only. Nested V8 details must not be added twice.
    gc = [dict(event=e['name'], at=e['ts']/1000-offset, ms=e['dur']/1000)
          for e in trace if e.get('name') in ['MinorGC', 'MajorGC']
          and e.get('ph') == 'X' and 'dur' in e
          and e.get('pid') == mark['pid'] and e.get('tid') == mark['tid']]
    event_times = [e['at'] for e in sorted(events, key=lambda e: e['at'])]
    events = sorted(events, key=lambda e: e['at'])
    slow = []
    for row in chosen:
        # Ignore subtraction noise at exactly 25 ms in the browser's floating timer.
        if row['gapMs'] <= 25 + 1e-6:
            continue
        previous = frames[max(0, row['frame'] - 1)]
        start, end = row['at'] - row['gapMs'], row['at']
        local = events[max(0, bisect.bisect_left(event_times, start)-1):bisect.bisect_left(event_times, end)]
        local = [e for e in local if e.get('returned', e['at']) >= start]
        calls = previous.get('calls', {})
        elapsed_gc = [e for e in gc if e['at'] < end and e['at'] + e['ms'] > start]
        textures = [e for e in local if e['event'] == 'createTexture']
        pipelines = [e for e in local if 'Pipeline' in e['event']]
        audio = [e for e in local if e['event'] == 'audio-context']
        outside = [e for e in local if e['event'] == 'outside-call']
        groups = calls.get('renderer.groups', {}).get('count', 0)
        evidence = []
        if audio:
            cause = 'audio-device startup'
            evidence.append({'audioMs': max(e['returned']-e['at'] for e in audio)})
        elif folder.name.startswith('mole-web-before') and row['playMs'] == 0:
            cause = 'first Play transition; audio startup isolated in a separate visit'
            evidence.append({'attribution': 'Molelight CPU-profile visit measured a 77.8 ms AudioContext constructor; these earlier baseline visits lack that event timer'})
        elif groups > 1000:
            cause = 'effect-step catch-up'
            evidence.append({'bindingApplications': groups, 'entries': previous.get('entries', {})})
        elif len(textures) >= 10:
            cause = 'texture allocation burst'
            evidence.append({'texturesCreated': len(textures)})
        elif calls.get('host.checkpoint', {}).get('ms', 0) > 3 or any(e.get('name') == 'host.checkpoint' for e in outside):
            cause = 'continuation checkpoint'
        elif previous.get('settledMs', 0) > 15:
            cause = 'renderer preparation/flush wait'
        elif previous['cpuMs'] > 20:
            cause = 'frame CPU work; finer attribution unresolved'
        else:
            cause = 'unattributed scheduling/GPU gap'
        if pipelines:
            evidence.append({'pipelineRequests': [{k:e[k] for k in ['event','name','at','returned','finished'] if k in e} for e in pipelines]})
        if elapsed_gc:
            evidence.append({'mainThreadGC': elapsed_gc})
        growth = previous['memoryAfter'] - previous['memoryBefore']
        evidence.append({'texturesCreated':len(textures),'buffersCreated':sum(e['event']=='createBuffer' for e in local),
                         'uploadBytes':sum(v.get('bytes',0) for k,v in calls.items() if k.startswith('queue.write'))})
        if growth:
            evidence.append({'wasmMemoryGrowthBytes': growth, 'causality': 'not isolated'})
        slow.append(dict(frame=row['frame'], atMs=row['at'], playMs=row['playMs'], gapMs=row['gapMs'],
                         cause=cause, previousFrame=previous['frame'], previousCpuMs=previous['cpuMs'],
                         previousSettledMs=previous.get('settledMs', 0), previousCalls=calls,
                         previousPresentedAt=previous.get('presentedAt'), events=local, evidence=evidence))
    return dict(frames=chosen, events=events, gc=gc, slow=slow, state=data['state'],
                summary=dict(frames=len(chosen), worstFrameMs=max(f['gapMs'] for f in chosen), over25=len(slow),
                             endPage=data['endPage'], problems=data['problems'], gpuErrors=data['gpu'], source=data.get('source', {}),
                             world=data['state']['world']['resources'].get('trip'),
                             audioEvents=[e for e in events if e['event'].startswith('audio')],
                             maxMainThreadGcMs=max([e['ms'] for e in gc if e['at'] >= data['startedAt']] or [0])))


def native(folder, recording):
    frames = load(folder / 'end.json.frames.json')
    enter = 0
    for line in recording.read_text(encoding='utf8').splitlines():
        if line.startswith('step '):
            enter += int(line.split()[1])
        elif line == 'down Enter':
            break
    # The final --dump picture is diagnostic readback, not a paced gameplay frame.
    chosen = [f for f in frames if f['frame'] >= enter + 1][:-1]
    events = [json.loads(line) for line in (folder / 'events.log').read_text(encoding='utf8').splitlines() if line.startswith('{')]
    events.sort(key=lambda e:e['at_ns'])
    times = [e['at_ns'] for e in events]
    slow = []
    by_frame = {f['frame']: f for f in frames}
    for row in chosen:
        if row['elapsed_ns'] <= 25_000_000:
            continue
        previous = by_frame.get(row['frame']-1, row)
        start, end = previous['at_ns'], row['at_ns']
        local = events[max(0,bisect.bisect_left(times,start)-1):bisect.bisect_left(times,end)]
        local = [e for e in local if e['end_ns'] >= start]
        phases = {name:previous[name]/1e6 for name in ['update_ns','host_ns','io_ns','find_ns','prepare_ns','draw_ns','submit_ns','sound_ns','save_ns']}
        pipelines = [e for e in local if e['event'] == 'pipeline']
        textures = [e for e in local if e['event'] == 'texture']
        if phases['prepare_ns'] > 15:
            cause = 'pipeline preparation'
        elif len(textures) >= 10:
            cause = 'texture allocation and draw'
        elif phases['save_ns'] > 5:
            cause = 'save'
        elif phases['sound_ns'] > 5:
            cause = 'sound work'
        elif phases['io_ns'] > 5:
            cause = 'asset arrival'
        elif phases['draw_ns'] > 20:
            cause = 'draw CPU/driver work'
        elif phases['update_ns'] > 20:
            cause = 'game/engine update; finer attribution unresolved'
        elif phases['submit_ns'] > 15:
            cause = 'GPU submission'
        else:
            cause = 'unattributed scheduling/GPU gap'
        slow.append(dict(frame=row['frame'], tick=row['tick'], playMs=row['tick']*1000/60,
                         gapMs=row['elapsed_ns']/1e6, cause=cause, previousFrame=previous['frame'],
                         previousPhasesMs=phases, pipelineNames=[e['name'] for e in pipelines], events=local))
    data = load(folder / 'end.json')
    return dict(frames=chosen, events=events, gc=[], slow=slow,
                summary=dict(frames=len(chosen), worstFrameMs=max(f['elapsed_ns']/1e6 for f in chosen), over25=len(slow),
                             endPage=data['world']['resources']['front']['page'],
                             world=data['world']['resources'].get('trip')))


def pack(folder, target, result, backend):
    for label in ['frames','events','gc','slow']:
        lines(target/(label+'.jsonl'), result[label])
    for source in ['end.json','end.png','report.log']:
        if (folder/source).exists(): shutil.copyfile(folder/source,target/source)
    if backend=='web':
        (target/'end.json').write_text(json.dumps(result['state'],separators=(',',':')),encoding='utf8')
    for name in (['trace.json','run.cpuprofile'] if backend=='web' else []) + ['frames.jsonl','events.jsonl']:
        path=folder/name if name in ['trace.json','run.cpuprofile'] else target/name
        if not path.exists():continue
        with path.open('rb') as source, gzip.open(target/(name+'.gz'),'wb',compresslevel=5) as dest:
            shutil.copyfileobj(source,dest)
        if name.endswith('.jsonl'):path.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--last-after', nargs=3, type=int, default=[6,7,8])
    parser.add_argument('--last-native-after', nargs=3, type=int, default=[2,3,4])
    parser.add_argument('--mole-after', nargs=3, type=int, default=[4,5,6])
    parser.add_argument('--pack', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    summaries, all_slow = [], []
    for game in ['last','mole']:
        for backend in ['web','native']:
            for mode in ['before','after']:
                numbers = [1,2,3]
                if mode == 'after':
                    numbers = args.mole_after if game == 'mole' else args.last_after if backend == 'web' else args.last_native_after
                for run, number in enumerate(numbers,1):
                    name = f'{game}-{backend}-{mode}-{run}'
                    folder = args.input/f'{game}-{backend}-{mode}-{number}'
                    if not folder.exists() or not (folder/('run.json' if backend=='web' else 'end.json.frames.json')).exists():
                        print('pending', name)
                        continue
                    result = browser(folder) if backend == 'web' else native(folder,args.input/f'{game}-hand.txt')
                    summary = dict(visit=name, rawVisit=folder.name, game=game, backend=backend, mode=mode, run=run, **result['summary'])
                    summary['causes'] = dict(collections.Counter(r['cause'] for r in result['slow']))
                    summaries.append(summary)
                    all_slow.extend(dict(visit=name, **r) for r in result['slow'])
                    print(name, round(summary['worstFrameMs'],1), summary['over25'], summary['causes'])
                    if args.pack:
                        pack(folder,args.output/name,result,backend)
    lines(args.output/'summary.jsonl', summaries)
    lines(args.output/'slow-frames.jsonl', all_slow)
    if args.pack:
        diagnostics=[]
        for raw,name in [('last-web-after-2','diagnostic-layout-and-host'),
                         ('last-web-after-3','diagnostic-quiet-stage'),
                         ('mole-web-attribution','diagnostic-mole-audio'),
                         ('last-web-after-4','diagnostic-cold-atlas'),
                         ('last-web-after-5','diagnostic-split-bake')]:
            folder=args.input/raw
            if not (folder/'run.json').exists():continue
            result=browser(folder)
            diagnostics.append(dict(visit=name,rawVisit=raw,**result['summary']))
            pack(folder,args.output/name,result,'web')
        lines(args.output/'diagnostics.jsonl',diagnostics)


if __name__ == '__main__':
    main()
