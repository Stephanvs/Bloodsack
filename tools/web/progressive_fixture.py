"""Instrument an existing owned scratch starter for a deterministic progressive-picture replay.

python tools/web/progressive_fixture.py SCRATCH_STARTER
Its game source stays unchanged. The copied web package emits only incoming
readiness and accepted pipeline-cache entries; the default rendering settings stay.
The normal source workspace and its normal browser delivery are not modified.
"""
from pathlib import Path
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    folder = Path(sys.argv[1]).resolve()
    assert folder.is_relative_to(ROOT / '.scratch'), 'use a scratch starter owned by this worktree'
    name = re.search(r'name:\s*"([^"]+)"', (folder / 'game/package.blood').read_text(encoding='utf-8')).group(1)
    # Keep the starter's game and vendored binaries, but use this checkout's engine and browser delivery sources.
    for base in ['engine', 'tools/sack', 'tools/web']:
        for source in (ROOT / base).rglob('*'):
            target = folder / source.relative_to(ROOT)
            if source.is_file() and source.suffix in {'.blood', '.in', '.mjs', '.html', '.json', '.c', '.h', '.slang', '.slangh'} and 'vendor' not in source.relative_to(ROOT).parts:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
    draw = folder / 'engine/web/draw.blood'
    source = draw.read_text(encoding='utf-8')
    source = source.replace('    jobs: Vec<gpu.PipelineJob> = []', '    trace_jobs: Vec<gpu.PipelineJob> = []\n    trace_names: Vec<str> = []\n    jobs: Vec<gpu.PipelineJob> = []', 1)
    source = source.replace('            let inventory = p.renderer.preparation_for(scene)', '''            let inventory = p.renderer.preparation_for(scene)
            p.trace_jobs.clear()
            p.trace_names.clear()
            for want in inventory.wants { match want {
                .Drawing { name, spec, .. } => { p.trace_names.push(name.clone()); p.trace_jobs.push(p.card.pipeline_job(.Drawing(spec.clone()))) }
                .Computing { name, shader, .. } => { p.trace_names.push(name.clone()); p.trace_jobs.push(p.card.pipeline_job(.Computing(shader.clone()))) }
            } }''', 1)
    source = source.replace('    Browser.message(7,marker)', '''    Browser.message(7,marker)
    Browser.message(60014, std.bytes.of_str(std.json.encode(PreparedTrace { names: p.trace_names.clone(), ready: [job.is_ready(p.card) for job in p.trace_jobs], full: p.renderer.plan().contains("light direct"), drawn: drawn && done.is_ok() })))''', 1)
    source += '\n@derive(std.Json)\npriv struct PreparedTrace { names: Vec<str>, ready: Vec<bool>, full: bool, drawn: bool }\n'
    draw.write_text(source, encoding='utf-8', newline='\n')
    web = folder / 'engine/web/web.blood'
    source = web.read_text(encoding='utf-8').replace('    let arriving = display_arriving(s.display)', '''    let arriving = display_arriving(s.display)
    Browser.message(60013, std.bytes.of_str(std.json.encode(ArrivalTrace { noted: arriving.noted, named: arriving.named, there: arriving.there, waits: arriving.waits.clone(), resized: if s.resized is .Some(v) { [v.x, v.y] } else { [] }, scale: s.density })))''', 1)
    source += '\n@derive(std.Json)\npriv struct ArrivalTrace { noted: bool, named: u64, there: u64, waits: Vec<str>, resized: Vec<f32>, scale: f32 }\n'
    web.write_text(source, encoding='utf-8', newline='\n')
    reference = folder / '.scratch/progressive-reference'
    reference.mkdir(exist_ok=True)
    source = (ROOT / 'tools/web/progressive-reference.blood.in').read_text(encoding='utf-8').replace('GAME_PACKAGE', name)
    (reference / 'reference.blood').write_text(source, encoding='utf-8', newline='\n')
    manifest = (ROOT / 'tools/web/starter-reference.package.blood.in').read_text(encoding='utf-8').replace('GAME_PACKAGE', name).replace('starter_reference', 'progressive_reference')
    (reference / 'package.blood').write_text(manifest, encoding='utf-8', newline='\n')
    workspace = folder / 'workspace.blood'
    original = workspace.read_bytes()
    try:
        workspace.write_bytes(original.replace(b'members: [', b'members: [".scratch/progressive-reference", ', 1))
        subprocess.run(['blood', 'build', 'progressive_reference.main', '--dev', '-o', '.scratch/progressive-reference.exe'], cwd=folder, check=True)
    finally:
        workspace.write_bytes(original)
    if '--native-only' not in sys.argv:
        subprocess.run(['blood', 'run', 'sack_tool.main', '--', 'build', '--web'], cwd=folder, env=os.environ.copy(), check=True)


if __name__ == '__main__':
    main()
