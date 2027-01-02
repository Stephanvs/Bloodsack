"""Prepare the bit-exact final-stage contact-report experiment from a repository revision.

Four independent fixtures: uninstrumented control/candidate for bytes and cycles,
and counter-only copies for exact skipped work. No production source is edited.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,required=True)
p.add_argument('--source-ref',default='HEAD')
a=p.parse_args()
tools=Path(__file__).resolve().parent
for name in ['baseline','candidate','baseline-count','candidate-count']:
    dest=(a.root/name).resolve()
    if dest.exists():
        raise SystemExit(f'Use a fresh output directory: {dest}')
    subprocess.run(['python',str(tools/'finer_prepare.py'),'--source-ref',a.source_ref,'--out',str(dest),'--variant','threshold15'],check=True)
    path=dest/'ours/phys3/step.blood'; source=path.read_text(encoding='utf-8')
    shortcut='            // An existing touch with a push stays touching. Neither a Began nor an Ended event\n            // can follow, so the gaps and fastest point have no reader on this path.\n            if p.touching && m.pushed { pushed = true; break }\n'
    source=source.replace(shortcut,'')
    # The original loop only uses least/fast to decide touching and report Began.
    # Previous touching plus any current push fixes both decisions already.
    marker='            for q in 0..m.count.to_u64() { least = lower(least, m.points[q].gap) }'
    assert source.count(marker)==1
    if name.startswith('candidate'):
        source=source.replace(marker,'            // An existing touch with a push stays touching. Neither a Began nor an Ended event\n            // can follow, so the gaps and fastest point have no reader on this path.\n            if p.touching && m.pushed { pushed = true; break }\n'+marker)
    if name.endswith('-count'):
        source=source.replace('priv fn report(mut s: Space) {','priv fn report(mut s: Space) {\n    s.report_work = [0; 6]')
        source=source.replace('        let pushed = false','        s.report_work[0] += 1\n        s.report_work[1] += p.count.to_u64()\n        for k in p.first..p.first + p.count { s.report_work[2] += s.shelves[shelf_of(k)][place_on(k)].count.to_u64() }\n        let pushed = false')
        source=source.replace(marker,'            s.report_work[3] += 1; s.report_work[4] += m.count.to_u64()\n'+marker)
        source=source.replace('if p.touching && m.pushed { pushed = true; break }','if p.touching && m.pushed { s.report_work[5] += 1; pushed = true; break }')
        space=dest/'ours/phys3/space.blood';text=space.read_text(encoding='utf-8').replace('pub struct Space {','pub struct Space {\n    priv report_work: [u64; 6] = [0; 6]')
        text+='\nnamespace phys3\npub fn Space.report_work(s: Space) -> Vec<u64> { s.report_work.to_vec() }\n'
        space.write_text(text,encoding='utf-8',newline='\n')
        shutil.copyfile(tools/'last_count.blood.in',dest/'duel/last_count.blood')
    path.write_text(source,encoding='utf-8',newline='\n')
    # Add the retained crowd to the same setup shared by count and cost carriers.
    path=dest/'duel/finer_cost.blood';source=path.read_text(encoding='utf-8')
    source=source.replace('    if scene == "rain5000"', '    if scene == "dolls160" {\n        let o = duel.ours([duel.floor()]); let r = duel.Rng { s: 99 }\n        for i in 0..160u64 {\n            let q = math.Quat.from_xyzw(r.span(-1.0, 1.0), r.span(-1.0, 1.0), r.span(-1.0, 1.0), r.span(-1.0, 1.0)).normalize_or_identity()\n            let _ = duel.add_ragdoll(mut o.s, duel.v(r.span(-1.2, 1.2), 1.0 + i.to_f32() * 0.75, r.span(-1.2, 1.2)), q)\n        }\n        return std.mem.replace(mut o.s, phys3.Space.new())\n    }\n    if scene == "rain5000"')
    path.write_text(source,encoding='utf-8',newline='\n')
    metadata=json.loads((dest/'experiment.json').read_text(encoding='utf-8'))
    metadata.update(last_stage=name,inputs={p.relative_to(dest).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*.blood')})
    (dest/'experiment.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8',newline='\n')
    entry='duel.last_count.main' if name.endswith('-count') else 'duel.finer_cost.main'
    exe='count.exe' if name.endswith('-count') else 'cost.exe'
    with (dest/'build.log').open('w',encoding='utf-8',newline='\n') as log:
        result=subprocess.run(['blood','build',entry,'--release','-o',exe],cwd=dest,stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError((dest/'build.log').read_text(encoding='utf-8')[-6000:])
    print('built',name,flush=True)
