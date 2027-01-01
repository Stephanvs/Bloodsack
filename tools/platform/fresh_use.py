"""Build the private fresh-program/CPU-attribution fixture, without running it."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / '.scratch/sdl-fresh'


def scope(text, function, label):
    # Only the owned copy is instrumented. A defer closes scopes on failure too.
    pattern = re.compile(r'((?:priv |pub )?fn ' + re.escape(function) + r'(?:<[^\n]*?>)?\([^\n]*?\)[^\n]* \{)')
    text, count = pattern.subn(lambda m: m[0] + '\n    gpu.Driver.group(0, "probe/' + label + '")\n    defer gpu.Driver.end_group(0)', text)
    assert count == 1, (function, count)
    return text


def instrument(loading=False, usage=False):
    changes = {
        'platform': {
            'desktop.blood': [('unpack', 'asset arrivals'), ('find_all', 'request assets'), ('draw_picture', 'draw picture'), ('sound', 'sound'), ('save_picture', 'save picture')],
        },
        'render': {
            'arrive.blood': [('Renderer.take_in', 'model and image uploads')],
            'renderer.blood': [('Renderer.begin', 'renderer begin'), ('Renderer.fit', 'plan order and resources'), ('Renderer.deal', 'cards gather and send'), ('Renderer.finish', 'renderer finish')],
        },
        'screen': {'screen.blood': [('State.draw', 'screen draw'), ('State.send', 'screen resources and upload')]},
    }
    for package, files in changes.items():
        dest = DEST / 'instrumented' / package
        dest.mkdir(parents=True, exist_ok=True)
        for file in (ROOT / 'engine' / package).glob('*.blood'):
            if file.name.endswith('_tests.blood'):
                continue
            text = file.read_text(encoding='utf-8')
            if usage and package == 'render' and file.name == 'renderer.blood':
                before = 'f.name = f.own.order.passes[i].name.clone()'
                assert text.count(before) == 1
                text = text.replace(before, before + '\n    gpu.Driver.group(0, "probe/pass ${f.name}")\n    defer gpu.Driver.end_group(0)')
            for function, label in files.get(file.name, []):
                text = scope(text, function, label)
            if package == 'render' and file.name == 'renderer.blood':
                for before, after in [
                    ('let plan = r.list<D>(scene, i, all.len())?', 'gpu.Driver.group(0, "probe/plan construction")\n        let plan = r.list<D>(scene, i, all.len())?\n        gpu.Driver.end_group(0)'),
                    ('r.frame.world.gather(mut g, mut c, scene, mut views, plans.any({ p => p.has(ADDED_LAMPS) }))?', 'gpu.Driver.group(0, "probe/world gather and upload")\n        r.frame.world.gather(mut g, mut c, scene, mut views, plans.any({ p => p.has(ADDED_LAMPS) }))?\n        gpu.Driver.end_group(0)'),
                    ('let blocky = r.pixel_art || scene.pixel_art', 'gpu.Driver.group(0, "probe/flat layout and upload")\n    defer gpu.Driver.end_group(0)\n    let blocky = r.pixel_art || scene.pixel_art'),
                ]:
                    assert text.count(before) == 1, before
                    text = text.replace(before, after)
            if package == 'platform' and file.name == 'desktop.blood':
                before = 'let drawn = try draw_with_captions(mut s, scene, mut c)'
                assert text.count(before) == 1
                text = text.replace(before, 'gpu.Driver.group(0, "probe/renderer and passes")\n    ' + before + '\n    gpu.Driver.end_group(0)')
                if loading:
                    before = 'let window = Window.open(p, FIRST_TITLE, 1280, 720, hidden: how.hidden)?'
                    assert text.count(before) == 1
                    text = text.replace(before, before + '\n    gpu.Driver.label(0, .Pipeline, 0, "window")')
                    before = 'let inventory = s.renderer.preparation_for(scene)'
                    assert text.count(before) == 1
                    text = text.replace(before, before + '''
        s.probe_inventory = .Some(inventory.clone())
        let rows: Vec<ProbeWant> = []
        for want in inventory.wants { match want {
            .Drawing { name, spec, order } => rows.push(ProbeWant { name: name.clone(), kind: "graphics", variant: probe_variant(spec), shaders: [spec.vertex.name.clone(), spec.fragment.name.clone()], order: probe_order(order) })
            .Computing { name, shader, order } => rows.push(ProbeWant { name: name.clone(), kind: "compute", variant: "", shaders: [shader.name.clone()], order: probe_order(order) })
        } }
        gpu.Driver.label(0, .Pipeline, 0, "inventory:${std.json.encode(rows)}")''')
                    text = text.replace('priv linear struct Session {', 'priv linear struct Session {\n    probe_inventory: Option<render.Preparation> = .None\n    probe_loading_ui: bool = false\n    probe_loading_saved: u32 = 0')
                    before = 'if out.last { finish(mut s, out)? }'
                    assert text.count(before) == 1
                    text = text.replace(before, '''if out.last {
        finish(mut s, out)?
        if s.probe_inventory is .Some(inventory) {
            gpu.Driver.label(0, .Pipeline, 0, "optional-start")
            // Measurement only, after the game's final picture and state. Production never runs Last here.
            inventory.make(mut s.gpu)?
            gpu.Driver.label(0, .Pipeline, 0, "optional-end")
        }
    }''')
                    before = re.search(r'priv fn draw_loading_picture\([^\n]+\{', text)[0]
                    text = text.replace(before, before + '\n    gpu.Driver.label(0, .Pipeline, 0, "loading")')
                    before = '        if !own {'
                    assert text.count(before) == 1
                    text = text.replace(before, '''        s.probe_loading_ui = own
        if own { gpu.Driver.label(0, .Pipeline, 0, "loading-ui") }
''' + before)
                    before = '    drawn?\n    // The loading UI'
                    assert text.count(before) == 1
                    text = text.replace(before, '''    drawn?
    if s.how.png != "" {
        let bit: u32 = if s.probe_loading_ui { 2 } else { 1 }
        if s.probe_loading_saved & bit == 0 {
            let suffix = if s.probe_loading_ui { "loading-ui" } else { "host" }
            save_picture(mut s, "${s.how.png}.$suffix.png") catch { Error { what, why } => fail gpu.Error { what, why }, _ => ? }
            s.probe_loading_saved |= bit
        }
    }
    // The loading UI''')
                    # The comparison replays precisely recorded inputs, skipping the initial
                    # loading prefix. Keep default jitter and the one basic-light transition.
                    text = text.replace('s.renderer.exact = is_exact(s.how)', 's.renderer.exact = is_exact(s.how) && s.how.replay == ""')
                    before = 'if is_exact(s.how) { return }'
                    assert text.count(before) == 1
                    text = text.replace(before, '''if is_exact(s.how) {
        if s.how.replay != "" && s.pipelines.space < 0 {
            let inventory = s.renderer.preparation_for(scene)
            for job in inventory.jobs_through(s.gpu, .Later) { let _ = s.gpu.prepare_job(job) }
            s.pipelines.space = if scene.has_space() { 1 } else { 0 }
        }
        return
    }''')
                    text += '''
@derive(std.Json)
struct ProbeWant { name: str, kind: str, variant: str, shaders: Vec<str>, order: str }
fn probe_order(order: render.LoadOrder) -> str { if order == .First { "First" } else if order == .Later { "Later" } else { "Last" } }
fn probe_variant(spec: gpu.GraphicsSpec) -> str {
    let formats = std.text.join(["${o.format}/${o.blend}" for o in spec.outputs], ",")
    let depth = if spec.depth is .Some(d) { "${d.format}/${d.pass}/${d.write}" } else { "none" }
    "samples=${spec.samples}, cull=${spec.cull}, mirrored=${spec.mirrored}, depth=$depth, outputs=$formats"
}
'''
            (dest / file.name).write_text(text, encoding='utf-8', newline='\n')
        if package == 'platform':
            lib = dest / 'vendor/sdl3/lib'
            lib.mkdir(parents=True, exist_ok=True)
            for file in (ROOT / 'engine/platform/vendor/sdl3/lib').glob('*.lib'):
                shutil.copyfile(file, lib / file.name)


def main():
    global DEST
    pass_only = '--passes' in sys.argv
    usage = '--usage' in sys.argv or pass_only
    loading = '--loading' in sys.argv or usage
    if loading:
        DEST = ROOT / ('.scratch/sdl-ui' if '--ui' in sys.argv else '.scratch/sdl-passes' if pass_only else '.scratch/sdl-usage' if usage else '.scratch/sdl-trimmed' if '--trimmed' in sys.argv else '.scratch/sdl-loading')
    relative = DEST.relative_to(ROOT).as_posix()
    project = ROOT / '.scratch/wgpu/web3d_async1'
    name = re.search(r'name:\s*"([^"]+)"', (project / 'game/package.blood').read_text(encoding='utf-8'))[1]
    instrument(loading, usage)
    probe = DEST / 'probe'
    probe.mkdir(exist_ok=True)
    fixture = ROOT / ('tools/platform/loading-use.blood.in' if loading else 'tools/platform/fresh-use.blood.in')
    text = fixture.read_text(encoding='utf-8').replace('STARTER', name)
    if usage and not pass_only:
        text = text.replace('tape: str, optional_ns: u64 }', 'tape: str, optional_ns: u64, used: Vec<u64> }', 1)
        text = text.replace('optional_total: u64 = 0 }', 'optional_total: u64 = 0, handles: Vec<(u64,u64)> = [], used: Vec<u64> = [] }')
        text = text.replace('fn text() -> str;', 'fn text() -> str;\n    fn made(raw: u64);\n    fn used(raw: u64);')
        text = text.replace('    fn text() -> str {', '''    fn made(raw: u64) { held.with_mutex { mut s => s.handles.push((raw, s.creations.len() - 1)) } }
    fn used(raw: u64) { held.with_mutex { mut s => for pair in s.handles { if pair.0 == raw { if !s.used.contains(pair.1) { s.used.push(pair.1) }; break } } } }
    fn text() -> str {''')
        text = text.replace('optional_ns: s.optional_total })', 'optional_ns: s.optional_total, used: s.used.clone() })')
        text = text.replace('        made?\n', '        if made is .Ok(raw) { Records.made(raw) }\n        made?\n')
        text = text.replace('layer TimedDriver: gpu.Driver needs { gpu.Driver, Records } {', '''layer TimedDriver: gpu.Driver needs { gpu.Driver, Records } {
    fn bind(p: u64, x: gpu.Pipeline) { Records.used(x.id()); gpu.Driver.bind(p, x) }
    fn bind_compute(p: u64, x: gpu.ComputePipeline) { Records.used(x.id()); gpu.Driver.bind_compute(p, x) }''')
    if pass_only:
        text = text.replace('layer TimedDriver: gpu.Driver needs { gpu.Driver, Records } {', '''layer TimedDriver: gpu.Driver needs { gpu.Driver, Records } {
    fn begin_render(c: u64, colors: [gpu.ColorTarget], depth: Option<gpu.DepthTarget>) -> u64 { Records.start("driver start render pass"); defer Records.stop(); gpu.Driver.begin_render(c, colors, depth) }
    fn begin_compute(c: u64, textures: [gpu.TextureWrite], buffers: [gpu.Buffer]) -> u64 { Records.start("driver start compute pass"); defer Records.stop(); gpu.Driver.begin_compute(c, textures, buffers) }
    fn bind(p: u64, x: gpu.Pipeline) { Records.start("driver bind program"); defer Records.stop(); gpu.Driver.bind(p, x) }
    fn bind_compute(p: u64, x: gpu.ComputePipeline) { Records.start("driver bind compute program"); defer Records.stop(); gpu.Driver.bind_compute(p, x) }
    fn bind_buffers(p: u64, stage: gpu.Stage, xs: [gpu.Buffer]) { Records.start("driver bind buffers"); defer Records.stop(); gpu.Driver.bind_buffers(p, stage, xs) }
    fn bind_textures(p: u64, stage: gpu.Stage, xs: [gpu.Sampled]) { Records.start("driver bind textures"); defer Records.stop(); gpu.Driver.bind_textures(p, stage, xs) }
    fn uniform_f32(c: u64, stage: gpu.Stage, slot: u32, data: [f32]) { Records.start("driver uniform floats"); defer Records.stop(); gpu.Driver.uniform_f32(c, stage, slot, data) }
    fn uniform_u32(c: u64, stage: gpu.Stage, slot: u32, data: [u32]) { Records.start("driver uniform words"); defer Records.stop(); gpu.Driver.uniform_u32(c, stage, slot, data) }
    fn draw(p: u64, vertices: u32, how: gpu.Draw) { Records.start("driver record draw"); defer Records.stop(); gpu.Driver.draw(p, vertices, how) }
    fn dispatch(p: u64, x: u32, y: u32, z: u32) { Records.start("driver record dispatch"); defer Records.stop(); gpu.Driver.dispatch(p, x, y, z) }
    fn end_render(p: u64) { Records.start("driver end render pass"); defer Records.stop(); gpu.Driver.end_render(p) }
    fn end_compute(p: u64) { Records.start("driver end compute pass"); defer Records.stop(); gpu.Driver.end_compute(p) }''')
    # Keep the demand-only control independent of the current production default.
    text = text.replace('hidden: true, real_time:', ('prepare_pipelines: true, hidden: true, real_time:' if loading else 'prepare_pipelines: false, hidden: true, real_time:'))
    (probe / 'probe.blood').write_text(text, encoding='utf-8', newline='\n')
    deps = [name, 'harbour', 'sack', 'gpu', 'render', 'light', 'lens', 'fx', 'scenery', 'screen', 'swarm', 'first_light', 'air']
    packages = ', '.join('Dep { name: "' + p + '"' + (', allow_ffi: true, caps: [.Fs,.Stdio,.Env,.Scheduler]' if p in {name, 'harbour', 'first_light'} else '') + ' }' for p in deps)
    (probe / 'package.blood').write_text('Package { name: "sdl_fresh_use", entry: "sdl_first_use.main", caps: [.Fs,.Stdio,.Env,.Scheduler], deps: [' + packages + ', Dep { name: "platform", allow_ffi: true, caps: [.Fs,.Stdio,.Scheduler] }, Dep { name: "math", source: .Blood }] }\n', encoding='utf-8')
    workspace = ROOT / 'workspace.blood'
    original = workspace.read_bytes()
    members = [p.parent.relative_to(ROOT).as_posix() for p in sorted((ROOT / 'engine').glob('*/package.blood')) if p.parent.name not in {'render', 'screen', 'platform'}]
    members += [relative + '/instrumented/' + p for p in ['render', 'screen', 'platform']]
    members += ['examples/*', 'tools/*', '.scratch/sdl-firstuse/starter', relative + '/probe']
    replacement = 'members: [' + ', '.join(json.dumps(p) for p in members) + ']'
    try:
        workspace.write_text(re.sub(r'members:\s*\[[^]]*\]', replacement, original.decode('utf-8')), encoding='utf-8', newline='\n')
        subprocess.run(['blood', 'build', 'sdl_first_use.main', *(['--dev'] if '--dev' in sys.argv else []), '-o', relative + '/probe.exe'], cwd=ROOT, check=True)
    finally:
        workspace.write_bytes(original)
    metadata = {
        'source': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'build': 'development' if '--dev' in sys.argv else 'optimized',
        'fixtureSha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
        'executableSha256': hashlib.sha256((DEST / 'probe.exe').read_bytes()).hexdigest(),
        'instrumentation': 'private package copies; production source unmodified',
    }
    (DEST / 'build.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
