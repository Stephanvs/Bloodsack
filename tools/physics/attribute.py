"""Instrument a prepared, local physics fixture; never edits engine sources.

Run once on a freshly prepared fixture. Stage callbacks only observe CPU counters.
--counts adds diagnostic work counters; do not use that executable for timing.
"""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('fixture', type=Path)
p.add_argument('--counts', action='store_true')
p.add_argument('--detail', action='store_true')
a = p.parse_args()
root = a.fixture.resolve()
if a.counts and a.detail:
    p.error('--counts and --detail require separate fresh fixtures')

def edit(name, old, new, count=1):
    path = root / name
    s = path.read_text(encoding='utf-8')
    assert s.count(old) == count, (name, old[:100], s.count(old), count)
    path.write_text(s.replace(old, new), encoding='utf-8', newline='\n')

# All bindings below are Windows thread-safe, stateless query APIs. In particular
# the pseudo-thread handle denotes the caller; no handle is transferred to a task.
edit('duel/paired.blood', '/// Benchmark-only counters. No clock or host service enters either solver.', '/// Diagnostic counters in isolated copies; never apply these edits to production.')
edit('duel/paired.blood', 'priv extern service CpuCounters', 'priv shareable extern service CpuCounters')
edit('duel/paired.blood', 'stages_ns: Vec<u64> = Vec.filled(6, 0),', 'stages_ns: Vec<u64> = Vec.filled(6, 0), stages_cycles: Vec<u64> = Vec.filled(6, 0),')
edit('duel/paired.blood', 'let start = std.perf.now_ns(); let lap = start; let phase: u64 = 0', '''let start = std.perf.now_ns(); let lap = start; let phase: u64 = 0
                    let cycle_lap: u64 = 0
                    assert CpuCounters.thread_cycles(CpuCounters.thread(), mut cycle_lap) != 0''')
edit('duel/paired.blood', 'let now = std.perf.now_ns(); our.stages_ns[phase] += now - lap; lap = now; phase += 1', '''let now = std.perf.now_ns()
                            let cycle_now: u64 = 0
                            assert CpuCounters.thread_cycles(CpuCounters.thread(), mut cycle_now) != 0
                            our.stages_ns[phase] += now - lap
                            our.stages_cycles[phase] += cycle_now - cycle_lap
                            cycle_lap = cycle_now; lap = now; phase += 1''', 2)
edit('duel/paired.blood', '''                    b.w.step()
                    bones.times_ns''', '''                    b.w.step()
                    let stages = b.w.cost_cycles()
                    for phase in 0..6u64 { bones.stages_cycles[phase] += stages[phase] }
                    bones.times_ns''')
edit('duel/paired.blood', 'std.tasks.Tasks, CpuCounters } {', 'std.tasks.Tasks, CpuCounters, phys.CostCpu } {')
edit('duel/duel.blood', 'fn play_theirs(scene: str, n: u64, steps: u64) needs { std.sys.Stdio, std.tasks.Tasks, std.sys.Env }', 'fn play_theirs(scene: str, n: u64, steps: u64) needs { std.sys.Stdio, std.tasks.Tasks, std.sys.Env, phys.CostCpu }')
edit('duel/duel.blood', 'std.tasks.PoolTasks, CpuCounters }', 'std.tasks.PoolTasks, CpuCounters, phys.CostCpu }')
edit('bones/phys/package.blood', '    caps: [.Scheduler]', '''    caps: [.Scheduler]
    ffi: Ffi {
        symbols: ["GetCurrentThread", "QueryThreadCycleTime"]
        windows: Link { libs: ["kernel32"] }
    }''')
edit('bones/phys/world.blood', 'pub struct World {', '''pub struct World {
    cost_lap: u64 = 0
    cost_stages: [u64; 6] = [0; 6]''')
(root / 'bones/phys/cost.blood').write_text('''namespace phys
pub shareable extern service CostCpu {
    fn thread() -> u64 = "GetCurrentThread";
    fn thread_cycles(thread: u64, mut cycles: u64) -> i32 = "QueryThreadCycleTime";
}
fn World.cost_mark(mut w: World, stage: u64) needs { CostCpu } {
    let now: u64 = 0
    assert CostCpu.thread_cycles(CostCpu.thread(), mut now) != 0
    w.cost_stages[stage] += now - w.cost_lap
    w.cost_lap = now
}
pub fn World.cost_cycles(w: World) -> [u64; 6] { w.cost_stages }
''', encoding='utf-8', newline='\n')

# Frozen Bones uses one non-steady solve_part for these starts. Impulse writeback
# belongs to Solve in both engines; final poses/tree placement belong to Move.
f = 'bones/phys/solve.blood'
edit(f, 'needs { std.tasks.Tasks } {', 'needs { std.tasks.Tasks, CostCpu } {', 3)
edit(f, '    w.events.clear()', '''    w.cost_stages = [0; 6]
    assert CostCpu.thread_cycles(CostCpu.thread(), mut w.cost_lap) != 0
    w.events.clear()''')
edit(f, '    w.narrow()\n    w.solve(awake)\n    w.tick += 1', '    w.cost_mark(0)\n    w.narrow()\n    w.cost_mark(1)\n    w.solve(awake)\n    w.tick += 1\n    w.cost_mark(5)')
edit(f, '    s.run(mut x, joints, w.joints, edges, sub, h)', '    w.cost_mark(2)\n    s.run(mut x, joints, w.joints, edges, sub, h)')
edit(f, '    w.joints_back(mut s, mut joints, h)', '    w.joints_back(mut s, mut joints, h)\n    w.cost_mark(3)')
edit(f, '    w.s = s\n}', '    w.s = s\n    w.cost_mark(4)\n}')

if a.detail:
    import re
    edit('duel/package.blood', 'Dep { name: "phys", caps: [.Scheduler] }', 'Dep { name: "phys", caps: [.Scheduler], allow_ffi: true }')
    edit('duel/package.blood', 'Dep { name: "phys3" }', 'Dep { name: "phys3", allow_ffi: true }')
    # Omit the pure-package capability ceiling in these diagnostic copies.
    edit('bones/phys/package.blood', '    caps: [.Scheduler]\n', '')
    tick = '''
priv fn cost_tick() -> u64 needs { CostCpu } {
    let now: u64 = 0
    assert CostCpu.thread_cycles(CostCpu.thread(), mut now) != 0
    now
}
'''
    edit('ours/phys3/package.blood', 'Package {', '''Package {
    ffi: Ffi {
        symbols: ["GetCurrentThread", "QueryThreadCycleTime"]
        windows: Link { libs: ["kernel32"] }
    }''')
    edit('ours/phys3/package.blood', '    caps: []\n', '')
    (root / 'ours/phys3/cost.blood').write_text('''namespace phys3
pub shareable extern service CostCpu {
    fn thread() -> u64 = "GetCurrentThread";
    fn thread_cycles(thread: u64, mut cycles: u64) -> i32 = "QueryThreadCycleTime";
}
''' + tick + '''
pub fn Space.cost_detail(s: Space) -> Vec<u64> {
    let c = s.work.cost_detail
    for w in s.work.workers { for i in 0..32u64 { c[i] += w.cost_detail[i] } }
    for i in 0..32u64 { c[i] += s.work.seam.cost_detail[i] }
    let out: Vec<u64> = []
    for x in c { out.push(x) }
    out
}
''', encoding='utf-8', newline='\n')
    with (root / 'bones/phys/cost.blood').open('a', encoding='utf-8', newline='\n') as out:
        out.write(tick + '''
pub fn World.cost_detail(w: World) -> Vec<u64> {
    let out: Vec<u64> = []
    for x in w.cost_detail { out.push(x) }
    out
}
''')
    edit('ours/phys3/blocks.blood', 'priv struct Worker {', 'priv struct Worker {\n    priv cost_detail: [u64; 32] = [0; 32]')
    edit('ours/phys3/blocks.blood', 'priv struct Work {', 'priv struct Work {\n    priv cost_detail: [u64; 32] = [0; 32]')
    edit('ours/phys3/step.blood', '    s.touches.clear()', '''    s.work.cost_detail = [0; 32]
    s.work.seam.cost_detail = [0; 32]
    for w in mut s.work.workers { w.cost_detail = [0; 32] }
    s.touches.clear()''')
    edit('duel/paired.blood', 'blocks: Vec<StepBlock> = []', 'detail: Vec<Vec<u64>> = [], blocks: Vec<StepBlock> = []')
    edit('duel/paired.blood', 'our.times_ns.push(std.perf.now_ns() - start)', 'our.times_ns.push(std.perf.now_ns() - start)\n                    our.detail.push(o.s.cost_detail())')
    edit('duel/paired.blood', 'bones.times_ns.push(std.perf.now_ns() - start)', 'bones.times_ns.push(std.perf.now_ns() - start)\n                    bones.detail.push(b.w.cost_detail())')

    # Attach a scope timer to functions with mutable worker-owned diagnostics.
    # These intervals are disjoint, except that tree solving is called by
    # turn_limbs (whose wrapper is intentionally not timed).
    def scope_timer(file, name, owner, bucket):
        path = root / file
        s = path.read_text(encoding='utf-8')
        pattern = rf'(priv fn {name}\([^\n]*\)[^\n]*\{{)'
        replacement = rf'\1\n    let cost_from = cost_tick()\n    defer {{ {owner}.cost_detail[{bucket}] += cost_tick() - cost_from; {owner}.cost_detail[{bucket + 16}] += 1 }}'
        s, n = re.subn(pattern, replacement, s)
        assert n == 1, (file, name, n)
        path.write_text(s, encoding='utf-8', newline='\n')
    for path in [root / 'ours/phys3/blocks.blood', root / 'ours/phys3/step.blood']:
        s = path.read_text(encoding='utf-8')
        def add_detail(m):
            owner = 'work.seam' if 'work.seam.bunches' in m[0] else 'w'
            return m[0][:-1] + f', mut {owner}.cost_detail)'
        s, n = re.subn(r'solve_bunches\([^\n]*\)', add_detail, s)
        assert n > 0
        path.write_text(s, encoding='utf-8', newline='\n')
    edit('ours/phys3/solver.blood', 'push_out: f32, lean: bool) {\n    // The compiler', '''push_out: f32, lean: bool, mut detail: [u64; 32]) {
    let cost_from = cost_tick()
    defer { detail[1] += cost_tick() - cost_from; detail[17] += 1 }
    // The compiler''')
    for file, name, owner, bucket in [
        ('solver.blood', 'make_bunches', 'work', 0),
        ('solver.blood', 'strike', 'work', 2),
        ('solver.blood', 'solve_rolls', 'work', 3),
        ('joint_lanes.blood', 'solve_soft_joints', 'work', 4),
        ('limbs.blood', 'solve_limbs', 'work', 5),
        ('limbs.blood', 'mend_limbs', 'work', 6),
        ('blocks.blood', 'speed_up', 'w', 7),
        ('blocks.blood', 'go_on', 'w', 8),
        ('blocks.blood', 'pull', 'work', 9),
        ('blocks.blood', 'pull_all', 'work', 9),
        ('blocks.blood', 'push_all', 'work', 9),
        ('blocks.blood', 'push_back', 'work', 9),
        ('blocks.blood', 'push_places', 'work', 9),
        ('step.blood', 'land_trees', 'work', 12),
    ]:
        scope_timer('ours/phys3/' + file, name, owner, bucket)
    edit('ours/phys3/step.blood', '        let eight = land_eight(s, w, k, n, dt)', '''        let cost_from = cost_tick()
        let eight = land_eight(s, w, k, n, dt)
        w.cost_detail[10] += cost_tick() - cost_from; w.cost_detail[26] += 1''')
    edit('ours/phys3/step.blood', '        let share = first_wall(s, l.body, from, to, true)', '''        let cost_from = cost_tick()
        let share = first_wall(s, l.body, from, to, true)
        w.cost_detail[11] += cost_tick() - cost_from; w.cost_detail[27] += 1''')
    edit('ours/phys3/step.blood', '    place_shapes(s, s.bodies[i], l, dt, mut w.placings)', '''    let cost_from = cost_tick()
    place_shapes(s, s.bodies[i], l, dt, mut w.placings)
    w.cost_detail[13] += cost_tick() - cost_from; w.cost_detail[29] += 1''')
    edit('bones/phys/world.blood', '    cost_lap: u64 = 0', '    cost_detail: [u64; 32] = [0; 32]\n    cost_lap: u64 = 0')
    edit('bones/phys/solve.blood', '    w.cost_stages = [0; 6]', '    w.cost_detail = [0; 32]\n    w.cost_stages = [0; 6]')
    edit('bones/phys/solve.blood', 'struct Cells {', 'struct Cells {\n    cost_detail: Vec<Atomic<u64>> = []')
    edit('bones/phys/solve.blood', 'let x = Cells { st, imp:', 'let x = Cells { cost_detail: Vec.zeroed_atomic_u64(32), st, imp:')
    edit('bones/phys/solve.blood', '    s.run(mut x, joints, w.joints, edges, sub, h)', '''    s.run(mut x, joints, w.joints, edges, sub, h)
    for i in 0..32u64 { w.cost_detail[i] += x.cost_detail[i].load(.Relaxed) }''')
    edit('bones/phys/passes.blood', '        let g = s.stages[i]\n        let units', '        let g = s.stages[i]\n        let cost_from = cost_tick()\n        let units')
    edit('bones/phys/passes.blood', '''        }
    }
}
fn Solver.unit''', '''        }
        let bucket: u64 = match g.op {
            .Speed => 7, .Move => 8, .Warm | .Bounce => 2,
            .Contacts | .Loose => 1, .WarmJoints | .Joints | .LooseJoints => 4
        }
        let _ = x.cost_detail[bucket].fetch_add(cost_tick() - cost_from, .Relaxed)
        let _ = x.cost_detail[bucket + 16].fetch_add(1, .Relaxed)
    }
}
fn Solver.unit''')

if a.counts:
    # Counts are observations, not timings. Worker-owned arrays avoid shared
    # mutation. All diagnostic state stays outside snapshots.
    edit('duel/paired.blood', 'blocks: Vec<StepBlock> = []', 'counts: Vec<Vec<u64>> = [], blocks: Vec<StepBlock> = []')
    edit('duel/paired.blood', 'our.times_ns.push(std.perf.now_ns() - start)', 'our.times_ns.push(std.perf.now_ns() - start)\n                    our.counts.push(o.s.cost_counts())')
    edit('duel/paired.blood', 'bones.times_ns.push(std.perf.now_ns() - start)', 'bones.times_ns.push(std.perf.now_ns() - start)\n                    bones.counts.push(b.w.cost_counts())')
    edit('ours/phys3/blocks.blood', 'priv struct Worker {', 'priv struct Worker {\n    priv cost: [u64; 64] = [0; 64]')
    edit('ours/phys3/blocks.blood', 'priv struct Work {', 'priv struct Work {\n    priv cost: [u64; 64] = [0; 64]')
    edit('ours/phys3/step.blood', '    s.touches.clear()', '''    s.work.cost = [0; 64]
    s.work.seam.cost = [0; 64]
    for w in mut s.work.workers { w.cost = [0; 64] }
    s.touches.clear()''')
    f = 'ours/phys3/contacts.blood'
    edit(f, '            let p = s.pairs[start + k]\n            let first', '            let p = s.pairs[start + k]\n            w.cost[1] += 1\n            let first')
    edit(f, '            if parted[k] {', '            if parted[k] {\n                w.cost[2] += 1')
    edit(f, '                looked = look_at(s, mut w, p, none, dt, keep)', '''                w.cost[5] += 1
                if p.count > 0 {
                    w.cost[6] += 1
                    let (a, b) = (s.work.trips[p.body_a.to_u64()], s.work.trips[p.body_b.to_u64()])
                    let translation = size(b.moved.sub(a.moved))
                    let rotation = a.sway + b.sway
                    let bound = translation + rotation
                    if bound <= 0.003 { w.cost[7] += 1 }
                    if bound <= 0.01 { w.cost[8] += 1 }
                    if bound <= 0.05 { w.cost[9] += 1 }
                    if translation <= 0.003 { w.cost[45] += 1 }
                    w.cost[47] += (bound * 1000000.0).to_u64()
                    w.cost[48] += (translation * 1000000.0).to_u64()
                    w.cost[49] += (rotation * 1000000.0).to_u64()
                }
                let was = w.manifolds.len()
                looked = look_at(s, mut w, p, none, dt, keep)
                w.cost[11] += w.manifolds.len() - was
                for m in was..w.manifolds.len() { w.cost[12] += w.manifolds[m].count.to_u64() }''')
    edit(f, '                // Hardly anything happened here.', '                w.cost[3] += 1\n                w.cost[10] += p.count.to_u64()\n                // Hardly anything happened here.')
    edit(f, '            if sleepers && looked.count > 0 {', '            if rooms[k] > 0.0 && p.count == 0 { w.cost[4] += 1 }\n            if sleepers && looked.count > 0 {')
    edit(f, '        let place = s.colliders[b].frame.of_in(s.colliders[a].frame)\n        if s.colliders[a].solid.kind.is_ground()', '        w.cost[58] += 1\n        let place = s.colliders[b].frame.of_in(s.colliders[a].frame)\n        if s.colliders[a].solid.kind.is_ground()', 1)
    edit(f, '    // Most pairs touch. And a joint bends', '    w.cost[36] += 1\n    // Most pairs touch. And a joint bends')
    edit(f, '        w.ahead.clear()', '        w.cost[37] += 1\n        w.ahead.clear()')
    edit(f, '        put_in_order(mut near, start)', '        w.cost[39] += near.len() - start\n        put_in_order(mut near, start)')
    # Every actual invocation is counted, including seam passes, extra joint/
    # contact turns, and locally finer Whole jobs.
    for path in [root / 'ours/phys3/blocks.blood', root / 'ours/phys3/step.blood']:
        s = path.read_text(encoding='utf-8')
        import re
        def add_cost(m):
            owner = 'work.seam' if 'work.seam.bunches' in m[0] else 'w'
            return m[0][:-1] + f', mut {owner}.cost)'
        s, n = re.subn(r'solve_bunches\([^\n]*\)', add_cost, s)
        assert n > 0
        path.write_text(s, encoding='utf-8', newline='\n')
    edit('ours/phys3/solver.blood', 'push_out: f32, lean: bool) {\n    // The compiler', 'push_out: f32, lean: bool, mut cost: [u64; 64]) {\n    cost[19] += bunches.len()\n    // The compiler')
    edit('ours/phys3/solver.blood', '        let plain = bunches[i].balls', '''        cost[20] += bunches[i].used.to_u64()
        cost[22] += bunches[i].deep.to_u64() * 8
        for point in 0..bunches[i].deep.to_u64() { for lane in 0..bunches[i].used.to_u64() {
            if bunches[i].points[point].mass[lane] != 0.0 { cost[21] += 1 }
        } }
        let plain = bunches[i].balls''')
    edit('ours/phys3/solver.blood', 'priv fn strike(mut work: Worker, h: f32, from: f32, falls: f32, push_out: f32) {', '''priv fn strike(mut work: Worker, h: f32, from: f32, falls: f32, push_out: f32) {
    work.cost[23] += work.bunches.len()''')
    edit('ours/phys3/blocks.blood', 'priv fn go_on(mut w: Worker, h: f32) {', 'priv fn go_on(mut w: Worker, h: f32) {\n    w.cost[24] += w.motions.len() - 1')
    edit('ours/phys3/step.blood', '    let l = free\n    let i', '    w.cost[25] += 1\n    let l = free\n    let i')
    edit('ours/phys3/step.blood', '        let share = first_wall(s, l.body', '        w.cost[34] += 1\n        let share = first_wall(s, l.body')
    edit('ours/phys3/step.blood', '            share = lower(share, first_wall(s, body, start, end, true))', '            work.cost[35] += 1\n            share = lower(share, first_wall(s, body, start, end, true))')
    edit('ours/phys3/joint_lanes.blood', '    for k in 0..lanes.len() {\n        if !work.soft_placed', '''    for k in 0..lanes.len() {
        if warm { work.cost[28] += lanes[k].used }
        if !warm { if lean { work.cost[29] += lanes[k].used } else { work.cost[30] += lanes[k].used } }
        if !work.soft_placed''')
    edit('ours/phys3/limbs.blood', 'priv fn solve_limbs(mut s: Space, mut t: Trees, mut work: Worker, h: f32, first: bool) {', '''priv fn solve_limbs(mut s: Space, mut t: Trees, mut work: Worker, h: f32, first: bool) {
    if !t.limbs.is_empty() { work.cost[32] += 1; work.cost[33] += t.limbs.len() }''')
    edit('ours/phys3/limbs.blood', '        let l = t.limbs[i]\n        let (line, turned) = change_of', '        let l = t.limbs[i]\n        work.cost[50] += t.works[i].rows.count\n        let (line, turned) = change_of')
    (root / 'ours/phys3/cost.blood').write_text('''namespace phys3
pub fn Space.cost_counts(s: Space) -> Vec<u64> {
    let c = s.work.cost
    for w in s.work.workers { for i in 0..64u64 { c[i] += w.cost[i] } }
    for i in 0..64u64 { c[i] += s.work.seam.cost[i] }
    c[0] = s.asked; c[18] = s.work.substeps; c[46] = s.work.finer.to_u64()
    c[31] = s.work.trees.limbs.len(); c[38] = s.touches.len()
    c[41] = std.mem.size_of<Bunch>(); c[42] = std.mem.size_of<Manifold>()
    c[43] = std.mem.size_of<Moving>(); c[44] = std.mem.size_of<JointLanes>()
    c[57] = s.pairs.len()
    for p in s.pairs { for q in p.first..p.first + p.count {
        let m = s.shelves[shelf_of(q)][place_on(q)]
        c[13] += 1; c[14] += m.count.to_u64()
    } }
    for b in 0..s.work.blocks { cost_worker(s.work.workers[b], mut c) }
    cost_worker(s.work.seam, mut c)
    let out: Vec<u64> = []
    for x in c { out.push(x) }
    out
}
priv fn cost_worker(w: Worker, mut c: [u64; 64]) {
    c[15] += w.bunches.len(); c[40] += w.bunches.len() * std.mem.size_of<Bunch>()
    for k in 0..w.bunches.len() {
        c[16] += w.bunches[k].used.to_u64(); c[17] += w.bunches[k].deep.to_u64() * 8
    }
    c[27] += w.soft_joints.len()
    for j in w.soft_joints { c[26] += j.used }
}
''', encoding='utf-8', newline='\n')

    # Bones counters are owned by one narrow chunk or accumulated outside crew.
    edit('bones/phys/world.blood', '    cost_lap: u64 = 0', '    cost: [u64; 64] = [0; 64]\n    cost_lap: u64 = 0')
    edit('bones/phys/solve.blood', '    w.cost_stages = [0; 6]', '    w.cost = [0; 64]\n    w.cost_stages = [0; 6]')
    edit('bones/phys/narrow.blood', 'struct Narrow {', 'struct Narrow {\n    prof: [u64; 64] = [0; 64]')
    edit('bones/phys/narrow.blood', '    o.m.clear()', '    o.prof = [0; 64]\n    o.m.clear()')
    f = 'bones/phys/narrow.blood'
    edit(f, '    let (ka, kb) = (w.pairs[i] >> 32, w.pairs[i] & 0xffffffff)', '    o.prof[1] += 1\n    let (ka, kb) = (w.pairs[i] >> 32, w.pairs[i] & 0xffffffff)')
    edit(f, '    if far && (moving || trigger) { return false }', '    if far && (moving || trigger) { o.prof[2] += 1; return false }')
    edit(f, '        let (touch, at) = (false, o.m.len())', '        o.prof[3] += 1; o.prof[10] += l.hi - l.lo\n        let (touch, at) = (false, o.m.len())')
    edit(f, '    let margin = if trigger', '    o.prof[5] += 1\n    if l.lo < l.hi { o.prof[6] += 1 }\n    let margin = if trigger')
    edit(f, '            o.way.push(l.way)', '            o.prof[59] += 1\n            o.way.push(l.way)')
    edit(f, '    w.collide(a, b,', '    o.prof[58] += 1\n    w.collide(a, b,')
    edit(f, '    for c in o.cands {\n        o.stand.push(e)', '    for c in o.cands {\n        o.prof[11] += 1; o.prof[12] += c.count.to_u64()\n        o.stand.push(e)')
    f = 'bones/phys/solve.blood'
    edit(f, '    w.cost_mark(2)\n    s.run', '''    w.cost[18] += sub.to_u64()
    w.cost[24] += awake.len() * sub.to_u64()
    w.cost[25] += awake.len()
    w.cost[15] += s.lanes.len(); w.cost[16] += refs.len()
    w.cost[26] += joints.live.len(); w.cost[27] += joints.units
    w.cost[28] += joints.live.len() * sub.to_u64()
    w.cost[29] += joints.live.len() * sub.to_u64()
    w.cost[30] += joints.live.len() * sub.to_u64()
    w.cost[19] += s.lanes.len() * sub.to_u64() * 2
    w.cost[20] += refs.len() * sub.to_u64() * 2
    w.cost[23] += s.lanes.len() * sub.to_u64()
    for q in s.lanes { w.cost[17] += q.points.to_u64() * 4 }
    w.cost[22] += w.cost[17] * sub.to_u64() * 2
    for r in refs { w.cost[21] += w.manifold(r).count.to_u64() * sub.to_u64() * 2 }
    w.cost_mark(2)
    s.run''')
    edit('bones/phys/broad.blood', '    for f in found {\n        lead.append_copy', '    w.cost[56] += seekers.len()\n    for f in found {\n        w.cost[0] += f.out.len() + f.back.len()\n        lead.append_copy')
    # Count CCD launches without adding mutable state to the shared World.
    edit('bones/phys/solve.blood', 'stray: bool }', 'stray: bool, ccd: u64 = 0 }')
    edit('bones/phys/solve.blood', 'if d > 0.5 * w.pool.shapes[sh].inner { l.x', 'if d > 0.5 * w.pool.shapes[sh].inner { l.ccd = 1; l.x')
    edit('bones/phys/solve.blood', '        let i = awake[k].to_u64()\n        if !hands', '        let i = awake[k].to_u64()\n        w.cost[34] += land[k].ccd\n        if !hands')
    with (root / 'bones/phys/cost.blood').open('a', encoding='utf-8', newline='\n') as out:
        out.write('''
pub fn World.cost_counts(w: World) -> Vec<u64> {
    let c = w.cost
    for q in w.now {
        for i in 0..64u64 { c[i] += q.prof[i] }
        for m in q.m { c[13] += 1; c[14] += m.count.to_u64() }
    }
    c[38] = w.events.len(); c[41] = BLOCK * 4 + WORDS * 8 + std.mem.size_of<Lanes>()
    c[40] = c[15] * c[41]; c[42] = std.mem.size_of<Manifold>()
    c[43] = STATE * 8; c[44] = G_BLOCK * 4 + J_BLOCK * 8 + std.mem.size_of<JointLanes>()
    c[57] = w.pairs.len()
    let out: Vec<u64> = []
    for x in c { out.push(x) }
    out
}
''')

if a.detail:
    # Blood keeps host capabilities explicit. Propagate the diagnostic service
    # through the local call graph rather than hiding a provider in a helper.
    def propagate(package, seeds=None, services=('CostCpu',)):
        files = list(package.glob('*.blood'))
        pattern = re.compile(r'(?m)^(?:(?:@[^\n]+? )?(?:pub |priv )?)fn ([\w.]+)\([^{}]*\)(?: -> [^{}]+?)?(?: needs \{[^{}]*\})?(?: fails \{[^{}]*\})?\s*\{')
        functions = []
        sources = {path: path.read_text(encoding='utf-8') for path in files}
        for path, source in sources.items():
            matches = list(pattern.finditer(source))
            for i, match in enumerate(matches):
                body = source[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(source)]
                calls = set(re.findall(r'\b([A-Za-z_][A-Za-z0-9_]*)\s*(?:\(|\{)', body))
                functions.append((path, match, calls))
        marked = set(seeds or {'cost_tick'})
        while True:
            more = {m[1].split('.')[-1] for _, m, calls in functions if calls & marked}
            if more <= marked:
                break
            marked |= more
        for path in files:
            s = sources[path]
            for pth, m, _ in reversed(functions):
                if pth != path or m[1].split('.')[-1] not in marked:
                    continue
                if m[1] == 'main':
                    continue
                signature = m[0][:-1].rstrip()
                missing = [service for service in services if service not in signature]
                if not missing:
                    continue
                if ' needs {' in signature:
                    signature = signature.replace(' needs {', ' needs { ' + ', '.join(missing) + ',', 1)
                elif ' fails {' in signature:
                    signature = signature.replace(' fails {', ' needs { ' + ', '.join(missing) + ' } fails {', 1)
                else:
                    signature += ' needs { ' + ', '.join(missing) + ' }'
                s = s[:m.start()] + signature + ' {' + s[m.end():]
            path.write_text(s, encoding='utf-8', newline='\n')
        return marked
    ours_services = propagate(root / 'ours/phys3')
    bones_services = propagate(root / 'bones/phys')
    propagate(root / 'duel', ours_services | bones_services, ('phys.CostCpu', 'phys3.CostCpu'))
    edit('duel/duel.blood', 'CpuCounters, phys.CostCpu }', 'CpuCounters, phys.CostCpu, phys3.CostCpu }')

hashes = {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
          for path in root.rglob('*.blood')}
(root / 'diagnostic-fingerprints.json').write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8', newline='\n')
(root / 'diagnostic-mode.json').write_text(json.dumps({
    'kind': 'counts' if a.counts else 'detail' if a.detail else 'stages',
    'timing_warning': 'Count-run timing includes counting and inspection overhead; detailed intervals include query overhead. Stage-only cycles are the primary attribution.',
}) + '\n', encoding='utf-8', newline='\n')
print(root)
