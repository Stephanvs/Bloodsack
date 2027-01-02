"""Prepare a count-only anchored-budget census. No production source is edited."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--source-ref',default='HEAD')
a=p.parse_args()
tools=Path(__file__).resolve().parent;dest=a.out.resolve()
subprocess.run(['python',str(tools/'finer_prepare.py'),'--source-ref',a.source_ref,'--out',str(dest),'--variant','threshold15'],check=True)
def edit(name,old,new):
    path=dest/name;s=path.read_text(encoding='utf-8');assert s.count(old)==1,(name,old[:80],s.count(old))
    path.write_text(s.replace(old,new),encoding='utf-8',newline='\n')
edit('ours/phys3/space.blood','pub struct Space {','pub struct Space {\n    priv anchor_cache: Map<u64, Pose> = Map.new()')
edit('ours/phys3/blocks.blood','priv struct Worker {','priv struct Worker {\n    priv anchor_notes: Vec<AnchorNote> = []\n    priv anchor_geometric: u64 = 0')
edit('ours/phys3/contacts.blood','        let place = s.colliders[b].frame.of_in(s.colliders[a].frame)\n        if s.colliders[a].solid.kind.is_ground()', '        w.anchor_geometric += 1\n        let place = s.colliders[b].frame.of_in(s.colliders[a].frame)\n        if s.colliders[a].solid.kind.is_ground()')
edit('ours/phys3/contacts.blood','            let looked = Looked { count: p.count, room: rooms[k], ..none }','            let queried = w.anchor_geometric\n            let looked = Looked { count: p.count, room: rooms[k], ..none }')
edit('ours/phys3/contacts.blood','                w.found.push(Looked { gone: true, ..none })','                w.anchor_notes.push(AnchorNote { key: pair_key(p.a, p.b), pose: Pose {}, drop: true })\n                w.found.push(Looked { gone: true, ..none })')
edit('ours/phys3/contacts.blood','            w.found.push(looked)','            w.anchor_notes.push(anchor_note(s, p, rooms[k], looked, w.anchor_geometric != queried))\n            w.found.push(looked)')
shutil.copyfile(tools/'anchor_observe.blood.in',dest/'ours/phys3/anchor_observe.blood')
shutil.copyfile(tools/'anchor_count.blood.in',dest/'duel/anchor_count.blood')
# Reuse the already retained crowd setup; it produces exactly the same physical start.
cost=(tools/'finer_cost.blood.in').read_text(encoding='utf-8')
# The same small crowd setup requires no external engine dependency.
marker='    if scene == "rain5000"'
crowd='    if scene == "dolls160" {\n        let o = duel.ours([duel.floor()]); let r = duel.Rng { s: 99 }\n        for i in 0..160u64 {\n            let q = math.Quat.from_xyzw(r.span(-1.0, 1.0), r.span(-1.0, 1.0), r.span(-1.0, 1.0), r.span(-1.0, 1.0)).normalize_or_identity()\n            let _ = duel.add_ragdoll(mut o.s, duel.v(r.span(-1.2, 1.2), 1.0 + i.to_f32() * 0.75, r.span(-1.2, 1.2)), q)\n        }\n        return std.mem.replace(mut o.s, phys3.Space.new())\n    }\n'
(dest/'duel/finer_cost.blood').write_text(cost.replace(marker,crowd+marker),encoding='utf-8',newline='\n')
archive=(tools/'archive.blood.in').read_text(encoding='utf-8').replace('            let bytes = t.s.to_bytes()','            let _ = t.s.anchor_work()\n            let bytes = t.s.to_bytes()')
(dest/'duel/archive.blood').write_text(archive,encoding='utf-8',newline='\n')
metadata=json.loads((dest/'experiment.json').read_text(encoding='utf-8'))
metadata.update(experiment='anchored budget, observer only',inputs={p.relative_to(dest).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*.blood')})
(dest/'experiment.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8',newline='\n')
for entry,exe in [('duel.anchor_count.main','count.exe'),('duel.archive.main','archive.exe')]:
    with (dest/(exe+'.log')).open('w',encoding='utf-8',newline='\n') as log:
        result=subprocess.run(['blood','build',entry,'--release','-o',exe],cwd=dest,stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:raise RuntimeError((dest/(exe+'.log')).read_text(encoding='utf-8')[-6000:])
    print('built observer',exe,flush=True)
