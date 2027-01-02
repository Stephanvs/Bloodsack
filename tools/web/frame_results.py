"""Validate and summarise a repeated frame-cost dataset, without rerunning anything."""
from pathlib import Path
import json,statistics,sys

CASES=['starter','mirror_low','mirror_screen','mirror_rays','lamps','ground','sea','pool','starter-baseline','sea-baseline']
SIZES=[(1280,720),(1920,1080)]

def browser(value):
    assert value['status']=='PASS'
    assert not value.get('instrumented',False),'profiling changes costs; keep it outside the comparison'
    for phase in ['cpu','gpu']:
        row=value[phase]
        assert len(row['samples'])==60 and not row['failed'] and not row['stopped']
        assert not row['errors'] and not row['problems']
        assert all(s['basic'] and not s.get('guarded',False) for s in row['samples'])
    if 'timestamp-query' in value['ready']['features']:
        assert len(value['gpu']['gpu'])==60
        assert not value['gpu'].get('gpuSkipped',0)
        assert all(n>0 for n in value['gpu'].get('submissions',[1]*60))
    assert value['picture']['canvas']==[value['width'],value['height']]
    if value['baseline']:
        assert value['ready']['limits']=={'textures':4,'colourBytes':32,'buffers':8}
        assert set(value['ready']['requests'][0]['measured']['requiredFeatures'])<={'timestamp-query'}
    assert 0<=value['cpuLoadPercent']<=100

def native(value,expected=None):
    assert len(value['frames'])==60 and len(value['repeated_draw_ms'])==5
    assert not value['problems']
    if expected:assert (value['width'],value['height'])==expected

def spread(values):
    return {'median':statistics.median(values),'min':min(values),'max':max(values),'turns':values}

def summarise(folder,partial=False):
    rows=[];missing=[]
    for name in CASES:
        for width,height in SIZES:
            br=[];nr=[];loads=[]
            for turn in range(3):
                path=folder/f'{name}-r{turn}-{width}x{height}.json'
                key=name.replace('-baseline','')
                np=folder/f'{key}-native-r{turn}-{width}x{height}.json'
                lp=np.with_suffix('.turn.json')
                if not all(p.exists() for p in [path,np,lp]):missing.append(str(path.name));continue
                b=json.loads(path.read_text(encoding='utf-8'));n=json.loads(np.read_text(encoding='utf-8'));l=json.loads(lp.read_text(encoding='utf-8'))
                browser(b);native(n,(width,height));assert l['exit']==0 and 'measured_cpu_percent' in l
                br.append(b);nr.append(n);loads.append(l['measured_cpu_percent'])
            if not br:continue
            if not partial:assert len(br)==3,(name,width,height)
            rows.append({'scene':name,'width':width,'height':height,'turns':len(br),'page_ms':spread([b['taskMsPerFrame'] for b in br]),'step_ms':spread([statistics.median(s['cpu'] for s in b['cpu']['samples']) for b in br]),'browser_gpu_ms':spread([statistics.median(b['gpu']['gpu']) for b in br]) if all(b['gpu']['gpu'] for b in br) else None,'native_cpu_ms':spread([statistics.mean(s['cpu_ms'] for s in n['frames']) for n in nr]),'native_render_proxy_ms':spread([statistics.median(n['repeated_draw_ms']) for n in nr]),'browser_cpu_load':spread([b['cpuLoadPercent'] for b in br]),'native_cpu_load':spread(loads),'sources':sorted(set(b['source'] for b in br))})
    if not partial:assert not missing,missing
    return {'status':'PARTIAL' if missing else 'PASS','rows':rows,'missing':missing}

if __name__=='__main__':
    folder=Path(sys.argv[1]);result=summarise(folder,'--partial' in sys.argv)
    target=folder/'summary.json';target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result['status']+' '+str(len(result['rows']))+' rows, '+str(len(result['missing']))+' missing turns')
    for r in result['rows']:print(f"{r['scene']} {r['width']}x{r['height']} n={r['turns']} page={r['page_ms']['median']:.3f} native={r['native_cpu_ms']['median']:.3f} gpu={r['browser_gpu_ms']['median'] if r['browser_gpu_ms'] else None}")
