"""Measure dynamic light without editing the engine. Requires Blood and fetched desktop libraries.

python docs/design/light-profile.py prepare .scratch/native-light-profile
python docs/design/light-profile.py measure .scratch/native-light-profile --out .scratch/light-profile-results
python docs/design/light-profile.py summarize .scratch/native-light-profile .scratch/light-profile-results --out results.json

Hold the host's exclusive GPU timing lock around measure. A turn lasts at most 105 seconds.
Only prepare builds; measure uses that binary. All windows remain offscreen and audio is disabled.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
CASES = [('street', 'still'), ('hall-glass', 'still'), ('street', 'moving'), ('hall-glass', 'moving')]
RAY_GROUPS = ('field ray kernel', 'light bounce draw', 'light bounce share', 'light shade rays')
GAIN = 1 - 1 / 2.42

PROFILE = r'''
namespace light_check

@derive(std.Json)
priv struct CpuRow { name: str, ms: f64 }
@derive(std.Json)
priv struct GpuRow { name: str, depth: u32, ms: f32 }
@derive(std.Json)
priv struct ProfileFrame { frame: u32, cpu: Vec<CpuRow>, gpu: Vec<GpuRow> }
@derive(std.Json)
priv struct ProfileRun { scene: str, moving: bool, driver: str, device: str, width: u32 = 1920, height: u32 = 1080, warmup: u32 = 32, instances: u64, lamps: u64, moved: u64, bent: u64, frames: Vec<ProfileFrame> = [] }

priv service CpuNumbers { fn take() -> Vec<CpuRow>; }
priv fn hold_cpu_rows() -> std.sync.Shared<std.sync.Mutex<Vec<CpuRow>>> { std.sync.Shared.new_mutex([]) }
priv fn drop_cpu_rows(move h: std.sync.Shared<std.sync.Mutex<Vec<CpuRow>>>) { std.sync.Shared.release_mutex(move h) }
priv layer Timed: render.Passes, CpuNumbers needs { render.Passes, gpu.Driver } {
    let held: std.sync.Shared<std.sync.Mutex<Vec<CpuRow>>> = hold_cpu_rows();
    defer drop_cpu_rows(move held);
    fn list(mut plan: render.Plan) { render.Passes.list(mut plan) }
    fn run(mut g: gpu.Gpu, mut c: gpu.Commands, mut f: render.Frame) fails { gpu.Error } {
        let start = g.now_ns()
        render.Passes.run(mut g, mut c, mut f)?
        let elapsed = g.now_ns() - start
        if f.name.starts_with("light ") { std.sync.Shared.with_mutex(held) { mut rows => rows.push(CpuRow { name: f.name.clone(), ms: elapsed.to_f64() / 1000000.0 }) } }
    }
    fn take() -> Vec<CpuRow> { std.sync.Shared.with_mutex(held) { mut rows => std.mem.take(mut rows) } }
}

priv fn profile_scene(name: str, dynamic: bool) -> Adopted {
    let a = adopt(if name == "street" { street(1000) } else { hall() })
    if name != "street" {
        a.models.push(platform.NamedModel { path: "profile-pane", model: render.Model.box(math.Vec3.new(4.0, 2.4, 0.01), render.Material { color: sack.Color.rgb(0.8, 0.9, 1.0), roughness: 0.1, cover: .Glass { clear: 0.9 } }) })
        let eye = a.scene.eye
        let ahead = eye.target.sub(eye.pos).normalize_or_zero()
        let turn = facing(ahead, ahead.cross(math.Vec3.Y).normalize_or_zero())
        for i in 0..3u64 { a.scene.model(sack.Model { path: "profile-pane" }, sack.Transform3 { pos: eye.pos.add(ahead.scale(0.5 + i.to_f32() * 0.1)), rotation: turn }, key: 9000 + i) }
    }
    if dynamic {
        a.models.push(platform.NamedModel { path: "profile-arm", model: arm(40, 20) })
        a.scene.model(sack.Model { path: "profile-arm" }, sack.Transform3 { pos: math.Vec3.new(1.0, 0.0, 0.0), scale: 0.6 }, key: 9999)
        a.scene.bend(arm_pose(0.1))
    }
    a
}

pub fn main() -> u8 needs { std.sys.Fs, std.sys.Stdio, std.sys.Env } {
    try {
        let args = std.os.args()
        let name = args[0].clone()
        let moving = args[1] == "moving"
        let frames = (std.num.parse_u64(args[2]) ?? 12).to_u32()
        let run = provide { platform.Plain, vulkan.Backend, ProfileCalls, light.Dynamic(light.Options { rests: false }), Timed } { profile_light(name, moving, frames)? }
        std.sys.Stdio.write_out(std.json.encode(run))?
        0
    } catch { platform.Error { what, why } | gpu.Error { what, why } => { let _ = try std.sys.Stdio.write_out("could not $what: $why\n"); 1 }, _ => 2 }
}

priv fn profile_light(name: str, moving: bool, frames: u32) -> ProfileRun needs { platform.Plain, render.Passes, CpuNumbers } fails { gpu.Error, platform.Error } {
    let b = Bench.open(.Vulkan)?
    defer b.shut()
    let caps = b.gpu.caps()
    if caps.driver != platform.NATIVE_VULKAN || !caps.timestamps { fail gpu.Error { what: "profile light", why: "native Vulkan GPU clocks required" } }
    let a = profile_scene(name, moving)
    b.load(a)?
    b.renderer.exact = true
    b.gpu.time_groups(true)
    let result = ProfileRun { scene: name.clone(), moving, driver: caps.driver, device: caps.card, instances: a.scene.draws3.len(), lamps: a.scene.lights.len(), moved: if moving { 12 } else { 0 }, bent: if moving { 1 } else { 0 } }
    let to = b.gpu.texture(gpu.TextureSpec { width: 1920, height: 1080, uses: gpu.TextureUse { sampled: true, target: true } })?
    for i in 0..result.warmup + frames {
        let scene = a.scene.clone()
        if moving {
            // Twelve ordinary objects move 1 cm on alternate frames; one 1,600-triangle arm bends.
            let offset = if i % 2 == 0 { 0.01f32 } else { -0.01 }
            for k in 6..18u64 { scene.draws3[k].pos.x += offset }
            scene.joints = arm_pose(if i % 2 == 0 { 0.15 } else { 0.1 })
        }
        let _ = CpuNumbers.take()
        b.renderer.time += 1.0 / 60.0
        let c = b.gpu.commands()?
        let drawn = try b.renderer.draw(mut b.gpu, mut c, scene, to)
        let sent = try c.submit()
        drawn?
        sent?
        b.gpu.wait()
        if i >= result.warmup { result.frames.push(ProfileFrame { frame: i, cpu: CpuNumbers.take(), gpu: [GpuRow { name: x.name.clone(), depth: x.depth, ms: x.ms } for x in b.gpu.group_times()] }) }
    }
    let problems = b.renderer.problems()
    if !problems.is_empty() { fail gpu.Error { what: "profile light", why: problems[0].clone() } }
    if !b.platform.complaints().is_empty() { fail gpu.Error { what: "profile light", why: b.platform.complaints()[0].clone() } }
    result
}


'''

CALLS = r'''
/// Adds a nested timestamp around the existing field ray kernel, forwarding every driver call.
namespace light_check

priv struct ProfileCounts { shaders: Set<u64> = Set.new(), passes: Set<u64> = Set.new(), commands: Map<u64, u64> = Map.new() }
priv fn hold_profile_counts() -> std.sync.Shared<std.sync.Mutex<ProfileCounts>> { std.sync.Shared.new_mutex(ProfileCounts {}) }
priv fn drop_profile_counts(move held: std.sync.Shared<std.sync.Mutex<ProfileCounts>>) { std.sync.Shared.release_mutex(move held) }
priv layer ProfileCalls: gpu.Driver needs { gpu.Driver } {
    let held: std.sync.Shared<std.sync.Mutex<ProfileCounts>> = hold_profile_counts();
    defer drop_profile_counts(move held);
    fn caps(device: u64) -> gpu.Caps { gpu.Driver.caps(device) }
    fn supports(device: u64, format: gpu.Format, uses: gpu.TextureUse) -> bool { gpu.Driver.supports(device, format, uses) }
    fn takes_samples(device: u64, format: gpu.Format, samples: u32) -> bool { gpu.Driver.takes_samples(device, format, samples) }
    fn now_ns() -> u64 { gpu.Driver.now_ns() }
    fn wait(device: u64) { gpu.Driver.wait(device) }
    fn close(device: u64) { gpu.Driver.close(device) }
    fn lost(device: u64) -> bool { gpu.Driver.lost(device) }
    fn make_buffer(device: u64, bytes: u32, uses: gpu.BufferUse) -> u64 fails { gpu.Error } { gpu.Driver.make_buffer(device, bytes, uses)? }
    fn make_texture(device: u64, spec: gpu.TextureSpec) -> u64 fails { gpu.Error } { gpu.Driver.make_texture(device, spec)? }
    fn make_sampler(device: u64, spec: gpu.SamplerSpec) -> u64 fails { gpu.Error } { gpu.Driver.make_sampler(device, spec)? }
    fn make_pipeline(device: u64, spec: gpu.GraphicsSpec) -> u64 fails { gpu.Error } { gpu.Driver.make_pipeline(device, spec)? }
    fn make_compute(device: u64, shader: gpu.Shader) -> u64 fails { gpu.Error } {
        let id = gpu.Driver.make_compute(device, shader)?
        if shader.name.contains("field_rays") { std.sync.Shared.with_mutex(held) { mut s => let _ = s.shaders.insert(id) } }
        id
    }
    fn make_staging(device: u64, bytes: u32) -> u64 fails { gpu.Error } { gpu.Driver.make_staging(device, bytes)? }
    fn make_ray_shape(device: u64, spec: gpu.RayShapeSpec) -> u64 fails { gpu.Error } {
        gpu.Driver.make_ray_shape(device, spec)?
    }
    fn make_ray_scene(device: u64, most: u32) -> u64 fails { gpu.Error } { gpu.Driver.make_ray_scene(device, most)? }
    fn label(device: u64, kind: gpu.Kind, id: u64, name: str) { gpu.Driver.label(device, kind, id, name) }
    fn drop(device: u64, kind: gpu.Kind, id: u64) { gpu.Driver.drop(device, kind, id) }
    fn map(device: u64, staging: u64) -> u64 fails { gpu.Error } { gpu.Driver.map(device, staging)? }
    fn put_bytes(at: u64, data: [u8]) { gpu.Driver.put_bytes(at, data) }
    fn put_f32(at: u64, data: [f32]) { gpu.Driver.put_f32(at, data) }
    fn put_u32(at: u64, data: [u32]) { gpu.Driver.put_u32(at, data) }
    fn unmap(device: u64, staging: u64) { gpu.Driver.unmap(device, staging) }
    fn read_buffer(device: u64, b: gpu.Buffer, offset: u32, bytes: u32) -> Vec<u8> fails { gpu.Error } { gpu.Driver.read_buffer(device, b, offset, bytes)? }
    fn read_texture(device: u64, t: gpu.Texture, mip: u32, layer: u32) -> Vec<u8> fails { gpu.Error } { gpu.Driver.read_texture(device, t, mip, layer)? }
    fn start_read(device: u64, b: gpu.Buffer, offset: u32, bytes: u32) -> gpu.Reading fails { gpu.Error } { gpu.Driver.start_read(device, b, offset, bytes)? }
    fn is_read(device: u64, r: gpu.Reading) -> bool { gpu.Driver.is_read(device, r) }
    fn finish_read(device: u64, r: gpu.Reading, bytes: u32) -> Vec<u8> fails { gpu.Error } { gpu.Driver.finish_read(device, r, bytes)? }
    fn begin(device: u64) -> u64 fails { gpu.Error } { gpu.Driver.begin(device)? }
    fn submit(device: u64, c: u64, wait: bool) fails { gpu.Error } { gpu.Driver.submit(device, c, wait)? }
    fn lend_picture(c: u64, surface: u64) -> Option<gpu.Lent> fails { gpu.Error } { gpu.Driver.lend_picture(c, surface)? }
    fn copy_in(c: u64, staging: u64, buffers: [gpu.BufferCopy], textures: [gpu.TextureCopy]) { gpu.Driver.copy_in(c, staging, buffers, textures) }
    fn copy_buffer(c: u64, from_: gpu.Buffer, from_at: u32, to: gpu.Buffer, to_at: u32, bytes: u32) { gpu.Driver.copy_buffer(c, from_, from_at, to, to_at, bytes) }
    fn make_mips(c: u64, t: gpu.Texture) { gpu.Driver.make_mips(c, t) }
    fn blit(c: u64, from_: gpu.Texture, to: gpu.Texture) { gpu.Driver.blit(c, from_, to) }
    fn uniform_f32(c: u64, stage: gpu.Stage, slot: u32, data: [f32]) { gpu.Driver.uniform_f32(c, stage, slot, data) }
    fn uniform_u32(c: u64, stage: gpu.Stage, slot: u32, data: [u32]) { gpu.Driver.uniform_u32(c, stage, slot, data) }
    fn time_groups(device: u64, on: bool) { gpu.Driver.time_groups(device, on) }
    fn group_times(device: u64) -> Vec<gpu.GroupTime> { gpu.Driver.group_times(device) }
    fn group(c: u64, name: str) { gpu.Driver.group(c, name) }
    fn end_group(c: u64) { gpu.Driver.end_group(c) }
    fn begin_render(c: u64, colors: [gpu.ColorTarget], depth: Option<gpu.DepthTarget>) -> u64 { gpu.Driver.begin_render(c, colors, depth) }
    fn bind(p: u64, x: gpu.Pipeline) { gpu.Driver.bind(p, x) }
    fn viewport(p: u64, x: f32, y: f32, w: f32, h: f32) { gpu.Driver.viewport(p, x, y, w, h) }
    fn scissor(p: u64, x: i32, y: i32, w: i32, h: i32) { gpu.Driver.scissor(p, x, y, w, h) }
    fn bind_vertices(p: u64, xs: [gpu.Buffer]) { gpu.Driver.bind_vertices(p, xs) }
    fn bind_indices(p: u64, b: gpu.Buffer, wide: bool) { gpu.Driver.bind_indices(p, b, wide) }
    fn bind_textures(p: u64, stage: gpu.Stage, xs: [gpu.Sampled]) { gpu.Driver.bind_textures(p, stage, xs) }
    fn bind_storage_textures(p: u64, stage: gpu.Stage, xs: [gpu.Texture]) { gpu.Driver.bind_storage_textures(p, stage, xs) }
    fn bind_buffers(p: u64, stage: gpu.Stage, xs: [gpu.Buffer]) { gpu.Driver.bind_buffers(p, stage, xs) }
    fn draw(p: u64, vertices: u32, how: gpu.Draw) { gpu.Driver.draw(p, vertices, how) }
    fn draw_indexed(p: u64, indices: u32, how: gpu.DrawIndexed) { gpu.Driver.draw_indexed(p, indices, how) }
    fn draw_indirect(p: u64, args: gpu.Buffer, indexed: bool, count: u32, offset: u32) { gpu.Driver.draw_indirect(p, args, indexed, count, offset) }
    fn end_render(p: u64) { gpu.Driver.end_render(p) }
    fn begin_compute(c: u64, textures: [gpu.TextureWrite], buffers: [gpu.Buffer]) -> u64 {
        let p = gpu.Driver.begin_compute(c, textures, buffers)
        std.sync.Shared.with_mutex(held) { mut s => let _ = s.commands.insert(p, c) }
        p
    }
    fn bind_compute(p: u64, x: gpu.ComputePipeline) {
        gpu.Driver.bind_compute(p, x)
        std.sync.Shared.with_mutex(held) { mut s => if s.shaders.contains(x.id()) {
            if s.commands.lookup(p) is .Some(c) { gpu.Driver.group(c, "field ray kernel"); let _ = s.passes.insert(p) }
        } }
    }
    fn dispatch(p: u64, x: u32, y: u32, z: u32) { gpu.Driver.dispatch(p, x, y, z) }
    fn dispatch_indirect(p: u64, args: gpu.Buffer, offset: u32) { gpu.Driver.dispatch_indirect(p, args, offset) }
    fn end_compute(p: u64) {
        gpu.Driver.end_compute(p)
        std.sync.Shared.with_mutex(held) { mut s =>
            if s.commands.remove(p) is .Some(c) { if s.passes.remove(p) { gpu.Driver.end_group(c) } }
        }
    }
    fn build_rays(c: u64, x: gpu.RayShape, corners: gpu.Buffer, first: u32, bend: bool) { gpu.Driver.build_rays(c, x, corners, first, bend) }
    fn place_rays(c: u64, scene: gpu.Buffer, things: [gpu.RayThing]) { gpu.Driver.place_rays(c, scene, things) }
}
'''

def binary(folder):
    return folder / 'build' / ('light-profile.exe' if os.name == 'nt' else 'light-profile')


def engine_hash(folder, names):
    combined = hashlib.sha256()
    for name in sorted(n for n in names if n.startswith('engine/')):
        combined.update(name.encode() + b'\0' + hashlib.sha256((folder / name).read_bytes()).digest())
    return combined.hexdigest()


def prepare(folder):
    if folder.exists():
        raise ValueError('prepare needs a new folder')
    subprocess.run(['git', 'diff', '--exit-code', 'HEAD', '--', 'engine', 'examples/light_check', 'examples/rays_check/yard.blood'], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    names = [n for n in names if n and not n.startswith(('website/', 'art/'))]
    for name in names:
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    for name in ['engine/platform/vendor/sdl3', 'engine/vulkan/vendor']:
        if (ROOT / name).exists():
            shutil.copytree(ROOT / name, folder / name, dirs_exist_ok=True)
    package = folder / 'examples/light_check/package.blood'
    dep = '        Dep { name: "vulkan", allow_ffi: true, caps: [.Fs, .Stdio, .Scheduler] }'
    package.write_text(package.read_text().replace('        Dep { name: "light" }', '        Dep { name: "light" }\n' + dep))
    main = folder / 'examples/light_check/main.blood'
    main.write_text(main.read_text().replace('pub fn main()', 'pub fn unused_main()'))
    (folder / 'examples/light_check/profile.blood').write_text(PROFILE)
    (folder / 'examples/light_check/profile_calls.blood').write_text(CALLS)
    yard = (ROOT / 'examples/rays_check/yard.blood').read_text()
    arm = yard[yard.index('/// Joints of `arm`.'):yard.index('/// A tree made of cards')]
    (folder / 'examples/light_check/profile_arm.blood').write_text('namespace light_check\n' + arm.replace('color(0.8, 0.45, 0.35)', 'sack.Color.rgb(0.8, 0.45, 0.35)'))
    fingerprint = engine_hash(ROOT, names)
    if engine_hash(folder, names) != fingerprint:
        raise ValueError('engine copy differs from the engine under test')
    binary(folder).parent.mkdir(exist_ok=True)
    subprocess.run(['blood', 'build', 'light_check.main', '-o', str(binary(folder))], cwd=folder, check=True)
    if engine_hash(folder, names) != fingerprint:
        raise ValueError('building changed an engine source')
    source = {'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'engine_sha256': fingerprint, 'engine_files': sum(n.startswith('engine/') for n in names),
              'overlay': 'light_check entry, CPU pass wrapper and nested field-kernel GPU clock; engine files unchanged'}
    (folder / 'profile-source.json').write_text(json.dumps(source, indent=2) + '\n')
    print('PASS prepared unchanged engine ' + source['commit'], flush=True)


def invoke(folder, scene, motion, frames, deadline):
    run = subprocess.run([str(binary(folder)), scene, motion, str(frames)], cwd=folder,
                         env=dict(os.environ, SDL_AUDIO_DRIVER='dummy', BLOODSACK_GPU='vulkan'),
                         text=True, capture_output=True, timeout=max(1, min(55, deadline - time.monotonic())))
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    data = json.loads(run.stdout)
    if data['driver'] != 'native vulkan' or len(data['frames']) != frames:
        raise ValueError('wrong driver or measured frame count')
    for frame in data['frames']:
        if not any(g['name'] == 'field ray kernel' for g in frame['gpu']):
            raise ValueError('missing field ray kernel clock')
    return data


def measure(folder, out, rounds, frames):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.glob('*.json')):
        raise ValueError('measure needs an output folder without earlier samples')
    deadline = time.monotonic() + 105
    for i in range(rounds):
        for scene, motion in (CASES if i % 2 == 0 else list(reversed(CASES))):
            data = invoke(folder, scene, motion, frames, deadline)
            (out / f'{i}-{scene}-{motion}.json').write_text(json.dumps(data, indent=2) + '\n')
            print(f'PASS {i} {scene} {motion}: {len(data["frames"])} full-frame samples', flush=True)


def grouped(frame, kind):
    result = {}
    for x in frame[kind]:
        if x['name'].startswith('light ') or x['name'] in ('field ray kernel', '(all)'):
            result[x['name']] = result.get(x['name'], 0) + x['ms']
    return result


def summarize(folder, source, out):
    result = {'source': json.loads((folder / 'profile-source.json').read_text()),
              'method': {'size': [1920, 1080], 'warmup_per_process': 32, 'rests': False, 'jitter': False,
                         'statistic': 'median of all measured full frames per condition',
                         'order': 'street still, hall-glass still, street moving, hall-glass moving; reversed on odd repetitions',
                         'ray_groups': list(RAY_GROUPS), 'path_speedup_assumption': 2.42, 'gpu_saving_factor': GAIN,
                         'cpu_group': 'light things', 'cpu_cost_scope': 'Studies.go_on, instance trees and tables, staging writes and uploads; excludes initial arrival and shared-scene cost'},
              'cases': {}}
    devices = set()
    for scene, motion in CASES:
        key = f'{scene}-{motion}'
        files = sorted(source.glob(f'*-{key}.json'), key=lambda p: int(p.name.split('-')[0]))
        if not files:
            raise ValueError('no samples for ' + key)
        sessions = []
        for path in files:
            run = json.loads(path.read_text())
            devices.add(run['device'])
            sessions.append({'round': int(path.name.split('-')[0]),
                             'frames': [{'frame': f['frame'], 'gpu_ms': grouped(f, 'gpu'), 'cpu_ms': grouped(f, 'cpu')} for f in run['frames']]})
        frames = [f for s in sessions for f in s['frames']]
        gpu = {n: statistics.median(f['gpu_ms'][n] for f in frames) for n in frames[0]['gpu_ms']}
        cpu = {n: statistics.median(f['cpu_ms'][n] for f in frames) for n in frames[0]['cpu_ms']}
        ray = [sum(f['gpu_ms'][n] for n in RAY_GROUPS) for f in frames]
        ray_sessions = [statistics.median(sum(f['gpu_ms'][n] for n in RAY_GROUPS) for f in s['frames']) for s in sessions]
        cpu_sessions = [statistics.median(f['cpu_ms']['light things'] for f in s['frames']) for s in sessions]
        result['cases'][key] = {'instances': run['instances'], 'lamps': run['lamps'], 'moved': run['moved'], 'bent': run['bent'],
                               'processes': len(sessions), 'samples': len(frames), 'gpu_median_ms': gpu, 'cpu_median_ms': cpu,
                               'ray_bearing_median_ms': statistics.median(ray),
                               'gpu_saving_bound_ms': statistics.median(ray) * GAIN,
                               'private_cpu_bound_ms': cpu['light things'],
                               'ray_frame_range_ms': [min(ray), max(ray)], 'ray_session_medians_ms': ray_sessions,
                               'cpu_session_medians_ms': cpu_sessions, 'sessions': sessions}
    if len(devices) != 1:
        raise ValueError('all samples must use the same GPU')
    result['device'] = devices.pop()
    result['status'] = 'plan and wait' if any(c['gpu_saving_bound_ms'] >= .8 or c['private_cpu_bound_ms'] >= .5 for c in result['cases'].values()) else 'stop: below migration threshold'
    out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: {n: c[n] for n in ['ray_bearing_median_ms', 'gpu_saving_bound_ms', 'private_cpu_bound_ms']} for k, c in result['cases'].items()}, indent=2))
    print(result['status'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare')
    p.add_argument('folder', type=Path)
    p = commands.add_parser('measure')
    p.add_argument('folder', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--rounds', type=int, default=5)
    p.add_argument('--frames', type=int, default=12)
    p = commands.add_parser('summarize')
    p.add_argument('folder', type=Path)
    p.add_argument('samples', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(args.folder.resolve())
    elif args.command == 'measure':
        if args.rounds <= 0 or args.frames <= 0:
            parser.error('rounds and frames must be positive')
        measure(args.folder.resolve(), args.out.resolve(), args.rounds, args.frames)
    else:
        summarize(args.folder.resolve(), args.samples.resolve(), args.out.resolve())
