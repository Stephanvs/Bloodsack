#!/usr/bin/env python3
"""Private Windows native stage instrumentation; production source is never changed.

python tools/core/tile_stages.py prepare
python tools/core/tile_stages.py run ROUND  # through the shared graphics-turn wrapper

Each sample starts a new process and empty process-local Files/renderer caches.
Operating-system and driver caches stay in place. Thread CPU time and cycles
distinguish work from wall-time stalls; no claim is made from wall time alone.
"""
import json
import hashlib
import re
import sys
import time
import tile_delivery as d


def patch(path, old, new):
    file = d.PROJECT / path
    d.put(file, d.replace_once(file.read_text(encoding='utf-8'), old, new))


def prepare():
    d.prepare(False)
    for path in ['engine/worlds/tile_stream.blood', 'engine/worlds/tile_residency.blood',
                 'engine/sack/costs.blood', 'engine/platform/sdl.blood', 'engine/platform/package.blood']:
        (d.PROJECT/path).write_bytes((d.ROOT/path).read_bytes())
    patch('engine/sack/costs.blood', 'namespace sack', '''namespace sack

pub fn Schedule.probe(mut s: Schedule, name: str, ns: u64) {
    s.costs.push(Cost { system: name.clone(), stage: s.stage, ns, allocs: 0, bytes: 0 })
}
''')
    patch('engine/worlds/tile_stream.blood', 'pub struct TileStream {',
          'pub struct TileStream {\n    priv probe: [u64; 4] = [0; 4]')
    patch('engine/worlds/tile_follow.blood', '    s.followed = .Some(cx.time.frame)',
          '    let probe_start = std.perf.now_ns()\n    s.probe = [0; 4]\n    s.followed = .Some(cx.time.frame)')
    patch('engine/worlds/tile_follow.blood', '    s.look(cameras, how, cx.time.dt)',
          '    let probe_look = std.perf.now_ns()\n    s.look(cameras, how, cx.time.dt)\n    cx.run.probe("tile selection", std.perf.now_ns() - probe_look)')
    patch('engine/worlds/tile_follow.blood', '    cx.problems.pass_on("worlds", s.problems())\n}', '''    cx.problems.pass_on("worlds", s.problems())
    cx.run.probe("tile follow", std.perf.now_ns() - probe_start)
    cx.run.probe("tile decode", s.probe[0])
    cx.run.probe("tile halo", s.probe[1])
    cx.run.probe("tile chunks", s.probe[2])
    cx.run.probe("tile adoption", s.probe[3])
}''')
    path = 'engine/worlds/tile_residency.blood'
    patch(path, '    for r in s.slots { if r.page is .Some(other) && !page.agrees(other)',
          '    let probe_halo = std.perf.now_ns()\n    for r in s.slots { if r.page is .Some(other) && !page.agrees(other)')
    patch(path, '    match move std.mem.take(mut s.directory) {',
          '    s.probe[1] = std.perf.now_ns() - probe_halo\n    let probe_chunks = std.perf.now_ns()\n    match move std.mem.take(mut s.directory) {')
    patch(path, '    s.slots[slot].page = .Some(page.clone()); s.slots[slot].failed = ""',
          '    s.slots[slot].page = .Some(page.clone()); s.slots[slot].failed = ""\n    s.probe[2] = std.perf.now_ns() - probe_chunks')
    patch(path, '    let result: Result<(), BadTiles> = try {',
          '    let probe_adopt = std.perf.now_ns()\n    let result: Result<(), BadTiles> = try {')
    patch(path, '            let page = TilePage.read(raw, i, key)?',
          '            let probe_decode = std.perf.now_ns()\n            let page = TilePage.read(raw, i, key)?\n            s.probe[0] = std.perf.now_ns() - probe_decode')
    patch(path, '    s.record_room(); true', '    s.record_room(); s.probe[3] = std.perf.now_ns() - probe_adopt; true')
    patch('game/game.blood', 'fn draw(w: Walk, mut cx: sack.Ctx) { cx.scene.pixel_art = true; w.map.draw(mut cx) }',
          'fn draw(w: Walk, mut cx: sack.Ctx) { let start = std.perf.now_ns(); cx.scene.pixel_art = true; w.map.draw(mut cx); cx.run.probe("game draw", std.perf.now_ns() - start) }')
    patch('engine/platform/sdl.blood', 'pub shareable extern service Loader {', '''pub shareable extern service Loader {
    priv fn probe_times(handle: i64, mut created: u64, mut exited: u64, mut kernel: u64, mut user: u64) -> i32 = "GetThreadTimes";
    priv fn probe_cycles(handle: i64, mut cycles: u64) -> i32 = "QueryThreadCycleTime";
''')
    file = d.PROJECT / 'engine/platform/sdl.blood'
    d.put(file, file.read_text(encoding='utf-8')+'''
fn probe_cpu() -> u64 needs { Loader } {
    let a: u64 = 0; let b: u64 = 0; let k: u64 = 0; let u: u64 = 0
    let _ = Loader.probe_times(-2, mut a, mut b, mut k, mut u)
    (k + u) * 100
}
fn probe_cycles() -> u64 needs { Loader } {
    let cycles: u64 = 0; let _ = Loader.probe_cycles(-2, mut cycles); cycles
}
''')
    patch('engine/platform/package.blood', 'symbols: ["SDL_*",', 'symbols: ["GetThreadTimes", "QueryThreadCycleTime", "SDL_*",')
    path = 'engine/platform/desktop.blood'
    patch(path, 'priv struct Startup {', '''@derive(std.Json)
priv struct ProbeRow {
    pub frame: u64, pub x: f32, pub game_ns: u64, pub input_ns: u64, pub files: u64,
    pub before_draw_ns: u64, pub assets_ns: u64, pub prepare_ns: u64, pub paint_ns: u64, pub submit_ns: u64, pub after_draw_ns: u64,
    pub cpu_ns: u64, pub cycles: u64, pub total_ns: u64,
    pub follow_ns: u64, pub selection_ns: u64, pub adoption_ns: u64, pub decode_ns: u64, pub halo_ns: u64, pub chunks_ns: u64, pub game_draw_ns: u64,
    pub pipeline_misses: u64, pub images: u64
}
fn probe_cost(costs: Vec<sack.Cost>, name: str) -> u64 {
    let n: u64 = 0; for c in costs { if c.system == name { n += c.ns } }; n
}
priv struct Startup {''')
    patch(path, '    given_ns: u64', '''    probe_cpu: u64 = 0
    probe_cycles: u64 = 0
    probe_input: u64 = 0
    probe_files: u64 = 0
    probe_assets: u64 = 0
    probe_prepare: u64 = 0
    probe_paint: u64 = 0
    probe_submit: u64 = 0
    probe_rows: Vec<ProbeRow> = []
    given_ns: u64''')
    patch(path, '    unpack(mut s)?\n    out.files', '    let probe_read = s.platform.now_ns()\n    unpack(mut s)?\n    s.probe_input = s.platform.now_ns() - probe_read\n    s.probe_files = s.files.len()\n    out.files')
    patch(path, '    s.given_ns = s.platform.now_ns()',
          '    s.probe_cpu = probe_cpu()\n    s.probe_cycles = probe_cycles()\n    s.given_ns = s.platform.now_ns()')
    patch(path, 'priv fn show(mut s: Session, out: sack.FrameOut) needs { Plain, std.sys.Fs, std.sys.Stdio, std.sys.Threads } fails { Error, gpu.Error } {', '''priv fn show(mut s: Session, out: sack.FrameOut) needs { Plain, std.sys.Fs, std.sys.Stdio, std.sys.Threads } fails { Error, gpu.Error } {
    let probe_enter = s.platform.now_ns()
    s.probe_assets = 0; s.probe_prepare = 0; s.probe_paint = 0; s.probe_submit = 0''')
    patch(path, '    let costs = s.how.profile != "" && s.costs_shown',
          '    let probe_draw = s.platform.now_ns()\n    let costs = s.how.profile != "" && s.costs_shown')
    patch(path, '    let reading = s.renderer.take_reading()',
          '    let probe_drawn = s.platform.now_ns()\n    let reading = s.renderer.take_reading()')
    patch(path, '    if out.last { finish(mut s, out)? }', '''    let probe_done = s.platform.now_ns()
    let probe_row = ProbeRow { frame: s.frame, x: out.scene.camera.target.x, game_ns: probe_enter - s.given_ns, input_ns: s.probe_input, files: s.probe_files,
        before_draw_ns: probe_draw - probe_enter, assets_ns: s.probe_assets, prepare_ns: s.probe_prepare, paint_ns: s.probe_paint, submit_ns: s.probe_submit, after_draw_ns: probe_done - probe_drawn,
        cpu_ns: probe_cpu() - s.probe_cpu, cycles: probe_cycles() - s.probe_cycles, total_ns: probe_done - s.given_ns,
        follow_ns: probe_cost(out.costs, "tile follow"), selection_ns: probe_cost(out.costs, "tile selection"), adoption_ns: probe_cost(out.costs, "tile adoption"),
        decode_ns: probe_cost(out.costs, "tile decode"), halo_ns: probe_cost(out.costs, "tile halo"), chunks_ns: probe_cost(out.costs, "tile chunks"), game_draw_ns: probe_cost(out.costs, "game draw"),
        pipeline_misses: s.gpu.pipeline_misses(), images: if s.renderer.has_image("tiles.png") { 1 } else { 0 } }
    s.probe_rows.push(probe_row)
    if out.last { finish(mut s, out)? }''')
    # Include the work before pipeline preparation: arrivals, image/texture setup and inventories.
    patch(path, '    prepare_pictures(mut s, scene, spatial)?',
          '    s.probe_assets = s.platform.now_ns()\n    let probe_prepare = s.platform.now_ns()\n    prepare_pictures(mut s, scene, spatial)?\n    s.probe_prepare = s.platform.now_ns() - probe_prepare')
    patch(path, '    let drawn = try draw_with_captions(mut s, scene, mut c)',
          '    let probe_paint = s.platform.now_ns()\n    let drawn = try draw_with_captions(mut s, scene, mut c)\n    s.probe_paint = s.platform.now_ns() - probe_paint')
    patch(path, '    c.submit()?\n    let late',
          '    let probe_submit = s.platform.now_ns()\n    c.submit()?\n    s.probe_submit = s.platform.now_ns() - probe_submit\n    let late')
    # Convert the pre-prepare absolute stamp into an interval from draw entry.
    patch(path, '    let portions = s.how.prepare_pipelines',
          '    let probe_assets = s.platform.now_ns()\n    let portions = s.how.prepare_pipelines')
    patch(path, 's.probe_assets = s.platform.now_ns()\n', 's.probe_assets = s.platform.now_ns() - probe_assets\n')
    patch(path, '        std.sys.Stdio.write_out(line) catch',
          '        line.push("tile_stages=${std.json.encode(s.probe_rows)}\\n")\n        std.sys.Stdio.write_out(line) catch')
    d.run(['blood','build','mine.main','--dev','-o','build/tile-stages.exe'], d.PROJECT, 'stages-build')


def run(round_word, tag='before', timeout=110):
    assert tag in ('before','after')
    label = 'stages-'+('after-' if tag == 'after' else '')+str(int(round_word))
    hand = d.TASK / (label+'.txt')
    d.put(hand, 'sack recording 1\nseed 1\nstep 120\ndown D\nstep 900\n')
    row, log = d.run([d.PROJECT/'build/tile-stages.exe','--measure','1020','--silent','--hand',hand,
                     '--assets',d.PROJECT/'assets'],d.PROJECT,label,timeout)
    rows = json.loads(re.search(r'^tile_stages=(.*)$',log,re.M)[1])
    walking = [r for r in rows if r['x']>0]
    maxima = {k:max(r[k] for r in walking) for k in walking[0] if k.endswith('_ns')}
    row.update(tag=tag, maxima=maxima, frames=walking, startup=[r for r in rows if r['x']==0],
               runtime_files={path:hashlib.sha256((d.ROOT/path).read_bytes()).hexdigest()
                              for path in ['engine/worlds/tile_pages.blood','engine/worlds/tile_residency.blood','engine/worlds/tile_format.blood']})
    d.put(d.TASK/(label+'.json'),json.dumps(row,indent=2)+'\n')
    print(json.dumps(dict(sample=label,maxima=maxima,slowest=sorted(walking,key=lambda r:r['total_ns'],reverse=True)[:5])),flush=True)


def run_all(tag='before'):
    deadline = time.perf_counter()+110
    for round_n in range(1,4):
        run(str(round_n), tag, max(1, deadline-time.perf_counter()))


if __name__ == '__main__':
    command,*args=sys.argv[1:]
    {'prepare':prepare,'run':run,'run-all':run_all}[command](*args)
