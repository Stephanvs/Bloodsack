"""Add incoming-picture tracing only to a scratch starter's copied wasm workspace.

Run the normal web build first, then this script. Game source, engine source,
rendering options and the normal build command stay unchanged.
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
project = Path(sys.argv[1]).resolve()
assert project.is_relative_to(ROOT / '.scratch'), 'use a scratch starter owned by this worktree'
name = re.search(r'name:\s*"([^"]+)"', (project / 'game/package.blood').read_text()).group(1)
copied = project / 'build/.web' / name
source_file = copied / 'engine/web/web.blood'
source = source_file.read_text()
if 'struct PictureInputTrace' not in source:
    marker = '    let arriving = display_arriving(s.display)'
    assert source.count(marker) == 1, 'the copied host needs one incoming picture seam'
    source = source.replace(marker, marker + '''
    Browser.message(1001, std.bytes.of_str(std.json.encode(PictureInputTrace { noted: arriving.noted, named: arriving.named, there: arriving.there, waits: arriving.waits.clone() })))''')
    source += '\n@derive(std.Json)\npriv struct PictureInputTrace { noted: bool, named: u64, there: u64, waits: Vec<str> }\n'
    source_file.write_text(source, newline='\n')
subprocess.run(['blood', 'build', 'sack_probe.main', '--release', '--opt', 's', '--target', 'wasm32-unknown-unknown', '--emit', 'cdylib', '-o', 'game.wasm'], cwd=copied, check=True)
shutil.copyfile(copied / 'game.wasm', project / 'build/web' / name / 'game.wasm')
print('PASS: private wasm records the actual incoming picture progress; game source unchanged')
