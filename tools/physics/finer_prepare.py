"""Prepare isolated finer-step experiments from the retained comparison fixture.

No production source is edited. Candidates remain in scratch until a quality
table has been reviewed and a rule change is explicitly chosen.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--base', type=Path, help='Optional existing retained fixture; otherwise use only repository sources')
p.add_argument('--source-ref', default='HEAD', help='Repository revision for standalone sources')
p.add_argument('--out', type=Path, required=True)
p.add_argument('--variant', choices=['baseline', 'threshold15', 'threshold20', 'relative', 'cap2048', 'cap4096', 'calm-flat', 'grow-slow', 'threshold15-cap2048', 'threshold15-cap4096'], default='baseline')
p.add_argument('--census', action='store_true')
a = p.parse_args()
root = Path(__file__).resolve().parents[2]
dest = a.out.resolve()
if (dest / 'experiment.json').exists():
    p.error('Choose a fresh output folder; existing experiments are immutable')
source_ref = subprocess.check_output(['git', 'rev-parse', a.source_ref], cwd=root, text=True).strip()
def at_ref(name):
    return subprocess.check_output(['git', 'show', source_ref + ':' + name], cwd=root).decode('utf-8')
if a.base:
    for name in ['ours', 'bones', 'duel']:
        shutil.copytree(a.base / name, dest / name, dirs_exist_ok=True)
    for name in ['workspace.blood', 'package.lock']:
        shutil.copyfile(a.base / name, dest / name)
    manifest = dest / 'duel/package.blood'
    source = manifest.read_text(encoding='utf-8')
    assert source.count('deps: [') == 1
    manifest.write_text(source.replace('deps: [', 'deps: [Dep { name: "sack" }, '), encoding='utf-8', newline='\n')
else:
    files = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', source_ref, '--', 'engine/phys3', 'engine/sack'], cwd=root, text=True).splitlines()
    for name in files:
        if not name.endswith('.blood') or name.endswith(('_tests.blood', '_bench.blood')):
            continue
        target = dest / 'ours' / Path(name).relative_to('engine')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(at_ref(name), encoding='utf-8', newline='\n')
    target = dest / 'duel'; target.mkdir(parents=True, exist_ok=True)
    harness = at_ref('tools/physics/duel.blood.in')
    prefix = harness.split('struct Theirs {')[0]
    ours_type = 'struct Ours {' + harness.split('struct Ours {', 1)[1].split('\n', 1)[0] + '\n'
    ours = 'fn ours(' + harness.split('fn ours(', 1)[1].split('fn say(', 1)[0]
    listing = 'fn list_for(' + harness.split('fn list_for(', 1)[1].split('fn play_theirs(', 1)[0]
    (target / 'duel.blood').write_text(prefix + ours_type + ours + listing, encoding='utf-8', newline='\n')
    (target / 'person.blood').write_text(at_ref('tools/physics/person.blood.in'), encoding='utf-8', newline='\n')
    (target / 'package.blood').write_text('''Package {
    name: "duel"
    entry: "duel.finer_quality.main"
    caps: [.Scheduler, .Stdio, .Env]
    ffi: Ffi {
        symbols: ["GetCurrentThread", "QueryThreadCycleTime"]
        windows: Link { libs: ["kernel32"] }
    }
    deps: [Dep { name: "sack" }, Dep { name: "phys3" }, Dep { name: "math", source: .Blood }]
}
''', encoding='utf-8', newline='\n')
    (dest / 'workspace.blood').write_text('Workspace { toolchain: "0.0.30", members: ["ours/*", "duel"] }\n', encoding='utf-8', newline='\n')
    (dest / 'package.lock').write_text(at_ref('package.lock'), encoding='utf-8', newline='\n')
for name in ['scenes.blood', 'check.blood', 'seeds.blood', 'speed.blood']:
    source = at_ref('examples/phys3_check/' + name)
    if name == 'check.blood':
        source = source.split('/// Prints the table.')[0]
    if name == 'seeds.blood':
        source = source.replace('priv ', 'pub ')
    (dest / 'duel' / ('quality_' + name)).write_text(source, encoding='utf-8', newline='\n')
for name in ['finer.blood', 'finer_quality.blood', 'finer_cost.blood', 'finer_count.blood']:
    template = root / 'tools/physics' / (name + '.in')
    if template.exists():
        shutil.copyfile(template, dest / 'duel' / name)

def edit(name, old, new, count=1):
    path = dest / 'ours/phys3' / name
    s = path.read_text(encoding='utf-8')
    assert s.count(old) == count, (name, old[:100], s.count(old), count)
    path.write_text(s.replace(old, new), encoding='utf-8', newline='\n')

# The selected 4.5/15 rule may be in the requested revision. Normalize the
# control to its documented 3/10 predecessor before applying a trial.
solver = dest / 'ours/phys3/solver.blood'
source = solver.read_text(encoding='utf-8')
if 'priv const TWICE: (f32, f32) = (0.0045, 0.0027)' in source:
    source = source.replace('(0.0045, 0.0027)', '(0.0030, 0.0018)').replace('(0.015, 0.009)', '(0.01, 0.006)')
    solver.write_text(source, encoding='utf-8', newline='\n')

if a.variant in ['threshold15', 'threshold20', 'relative', 'threshold15-cap2048', 'threshold15-cap4096']:
    threshold = 'threshold15' if a.variant.startswith('threshold15') else a.variant
    two, four = {'threshold15': ('0.0045, 0.0027', '0.015, 0.009'),
                 'threshold20': ('0.0060, 0.0036', '0.020, 0.012'),
                 'relative': ('0.010, 0.006', '0.030, 0.018')}[threshold]
    edit('solver.blood', '(0.0030, 0.0018)', '(' + two + ')')
    edit('solver.blood', '(0.01, 0.006)', '(' + four + ')')
if a.variant == 'relative':
    edit('solver.blood', 'priv struct BunchNotes {', 'priv struct BunchNotes {\n    priv smaller: [f32; 8] = [1.0; 8]')
    old = '            if surface.rolling > 0.0 {'
    edit('solver.blood', old, '''            work.notes[at].smaller[lane] = lower(s.bodies[p.body_a.to_u64()].thickness, s.bodies[p.body_b.to_u64()].thickness)
''' + old)
    edit('solver.blood', 'if !(load * all8(own) > all8(TWICE.1)).any()', 'if !(load * all8(own) / wide1(work.notes[k].smaller) > all8(TWICE.1)).any()')
    edit('solver.blood', 'finer_for(work.notes[k].load[lane] * own, finer)', 'finer_for(work.notes[k].load[lane] * own / work.notes[k].smaller[lane], finer)')
    edit('solver.blood', 'work.notes[k].load[lane] * own / TWICE.0', 'work.notes[k].load[lane] * own / (TWICE.0 * work.notes[k].smaller[lane])')
if 'cap' in a.variant:
    edit('blocks.blood', 'priv const MOST_APART: u64 = 1024', 'priv const MOST_APART: u64 = ' + a.variant.rsplit('cap', 1)[1])
if a.variant == 'calm-flat':
    edit('solver.blood', 'CALM * upper(work.notes[k].load[lane] * own / TWICE.0, 1.0)', 'CALM')
if a.variant == 'grow-slow':
    edit('solver.blood', 'priv const LOAD_GROWS: (f32, f32) = (1.2, 0.0001)', 'priv const LOAD_GROWS: (f32, f32) = (1.1, 0.00005)')

if a.census:
    edit('blocks.blood', 'priv struct Worker {', 'priv struct Worker {\n    priv load_hist: [u64; 32] = [0; 32]\n    priv load_asks: [u64; 8] = [0; 8]\n    priv load_passes: [u64; 4] = [0; 4]')
    edit('blocks.blood', 'priv struct Work {', 'priv struct Work {\n    priv load_census: [u64; 24] = [0; 24]')
    edit('step.blood', '    s.touches.clear()', '''    s.work.load_census = [0; 24]
    s.work.seam.load_hist = [0; 32]; s.work.seam.load_asks = [0; 8]; s.work.seam.load_passes = [0; 4]
    for w in mut s.work.workers { w.load_hist = [0; 32]; w.load_asks = [0; 8]; w.load_passes = [0; 4] }
    s.touches.clear()''')
    edit('blocks.blood', '    if work.aside.len() <= MOST_APART {', '''    work.load_census[5] = work.aside.len()
    if work.aside.len() > MOST_APART { work.load_census[7] = 1 }
    if work.aside.len() <= MOST_APART {''')
    edit('blocks.blood', '    work.left = work.substeps', '    load_census(s, mut work)\n    work.left = work.substeps')
    edit('solver.blood', '        work.notes[k].load = tight1(load)', '''        work.notes[k].load = tight1(load)
        let instantaneous = tight1(sink)
        for lane in 0..work.bunches[k].used.to_u64() {
            work.load_hist[load_bin(instantaneous[lane] * own)] += 1
            work.load_hist[16 + load_bin(work.notes[k].load[lane] * own)] += 1
        }''')
    edit('solver.blood', '            if times == 1 { continue }\n            let (a, b)', '''            if times == 1 { continue }
            work.load_asks[if times == 2 { 0 } else { 1 }] += 1
            let (a, b)''')
    edit('solver.blood', '            if times == 1 { continue }\n            work.strained.push', '''            let speed = size(front(work.motions[b].speed).sub(front(work.motions[a].speed)))
            if speed > CALM { work.load_asks[2] += 1 }
            if times == 1 { work.load_asks[3] += 1; continue }
            work.load_asks[if times == 2 { 4 } else { 5 }] += 1
            if speed > CALM { work.load_asks[6] += 1 }
            work.strained.push''')
    import re
    for path in [dest/'ours/phys3/blocks.blood',dest/'ours/phys3/step.blood']:
        source=path.read_text(encoding='utf-8')
        def passes(m):
            owner='work.seam' if 'work.seam.bunches' in m[0] else 'w'
            return m[0][:-1]+f', mut {owner}.load_passes)'
        source,n=re.subn(r'solve_bunches\([^\n]*\)',passes,source)
        assert n>0
        path.write_text(source,encoding='utf-8',newline='\n')
    edit('solver.blood','push_out: f32, lean: bool) {\n    // The compiler', '''push_out: f32, lean: bool, mut passes: [u64; 4]) {
    passes[2] += bunches.len()
    // The compiler''')
    edit('solver.blood','        let plain = bunches[i].balls', '''        passes[1] += bunches[i].used.to_u64()
        passes[3] += bunches[i].deep.to_u64() * 8
        for point in 0..bunches[i].deep.to_u64() { for lane in 0..bunches[i].used.to_u64() {
            if bunches[i].points[point].mass[lane] != 0.0 { passes[0] += 1 }
        } }
        let plain = bunches[i].balls''')
    shutil.copyfile(root / 'tools/physics/finer_census.blood.in', dest / 'ours/phys3/finer_census.blood')
else:
    # Benchmark and quality binaries share the interface but contain no counters.
    (dest / 'ours/phys3/finer_census.blood').write_text('namespace phys3\npub fn Space.finer_census(_s: Space) -> Vec<u64> { [] }\n', encoding='utf-8', newline='\n')

fingerprints = {path.relative_to(dest).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in dest.rglob('*.blood')}
(dest / 'experiment.json').write_text(json.dumps(dict(variant=a.variant, census=a.census,
    source=source_ref,
    inputs=fingerprints), indent=2) + '\n', encoding='utf-8', newline='\n')
print(dest)
