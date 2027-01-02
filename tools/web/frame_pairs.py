"""Validate complete paired CPU windows; keep every source sample in the report."""
from collections import defaultdict
from statistics import median

FACTORIES=['bindGroups','emptyBindGroups','buffers','bufferBytes','writeBuffer','writeBytes','mappedRanges','unmaps','views']
WORK=['renderPasses','computePasses','draw','drawIndexed','drawVertices','drawIndexedVertices','drawIndirect','drawIndexedIndirect','dispatches','workgroups','submissions']

def spread(values):
    return {'median':median(values),'min':min(values),'max':max(values)}

def validate_run(run):
    assert run['status']=='PASS'
    assert len(run['rows']) in (2,4)
    sizes=defaultdict(list)
    for row in run['rows']:
        assert row['variant'] in ('old','new')
        assert row['canvas']==[row['width'],row['height']]
        assert not row['failed'] and not row['stopped']
        assert row['errors']==[] and row['problems']==[]
        assert len(row['samples'])==60 and len(row['frameCounts'])==60
        assert all(s['basic'] and not s['guarded'] and s['cpu']>=0 for s in row['samples'])
        assert row['pageMs']>=0 and 0<=row['cpuLoad']<=100
        assert all(a['at']<b['at'] for a,b in zip(row['samples'],row['samples'][1:]))
        for key in FACTORIES+WORK:
            assert sum(f.get(key,0) for f in row['frameCounts'])==row['counts'].get(key,0),key
        sizes[row['width'],row['height']].append(row['variant'])
    assert all(sorted(v)==['new','old'] for v in sizes.values())
    assert run['order']==[r['variant'] for r in run['rows']]
    return run

def validate_quality(run):
    assert run['status']=='PASS'
    assert [(r['pair'],r['choice']) for r in run['rows']]==[(0,'native'),(0,'fast'),(1,'fast'),(1,'native'),(2,'native'),(2,'fast')]
    for r in run['rows']:
        assert r['canvas']==[1920,1080] and len(r['samples'])==60 and len(r['frameCounts'])==60
        assert not r['errors'] and not r['problems'] and not r['failed'] and not r['stopped']
        assert all(s['basic'] and not s['guarded'] for s in r['samples'])
        expected='960x540' if r['choice']=='fast' else '1920x1080'
        assert r['counts']['solidPixels:'+expected]==60
        for key in FACTORIES+WORK:assert sum(f.get(key,0) for f in r['frameCounts'])==r['counts'].get(key,0)
    return run

def summarise_pairs(runs):
    assert len(runs)==6
    signatures={k:{r['hashes'][k] for r in runs} for k in ['before','candidate']}
    assert all(len(v)==1 for v in signatures.values()),'mixed driver revisions'
    by_case=defaultdict(list);payloads=defaultdict(set)
    for run in runs:
        validate_run(run)
        name=run['scene'];assert name in ('lamps','sea')
        payloads[name].add(run['hashes']['wasm'])
        for row in run['rows']:by_case[name,row['width'],row['height']].append((run['turn'],row))
    assert all(len(v)==1 for v in payloads.values()),'mixed fixture revisions'
    assert set(by_case)=={('lamps',1920,1080),('sea',1280,720),('sea',1920,1080)}
    out=[]
    for (name,width,height),rows in sorted(by_case.items()):
        assert sorted((turn,row['variant']) for turn,row in rows)==[(i,v) for i in range(3) for v in ['new','old']]
        variants={}
        for variant in ['old','new']:
            windows=[row for _,row in rows if row['variant']==variant]
            variants[variant]={'page_ms':spread([r['pageMs'] for r in windows]),'cpu_load':spread([r['cpuLoad'] for r in windows]),'per_frame':{key:spread([f.get(key,0) for r in windows for f in r['frameCounts']])|{'mean':sum(r['counts'].get(key,0) for r in windows)/180} for key in FACTORIES+WORK}}
        delta=[]
        for turn in range(3):
            pair={r['variant']:r for t,r in rows if t==turn}
            delta.append(pair['new']['pageMs']-pair['old']['pageMs'])
        out.append({'scene':name,'width':width,'height':height,'variants':variants,'paired_delta_ms':spread(delta)})
    return out
