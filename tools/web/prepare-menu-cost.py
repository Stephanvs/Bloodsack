"""Add a CPU-only stable-menu probe to an unchanged 2D sack-new project."""
import argparse
from pathlib import Path
import re

parser = argparse.ArgumentParser()
parser.add_argument('project', type=Path)
parser.add_argument('--live', action='store_true', help='measure automatic live glyph preparation')
args = parser.parse_args()
project = args.project.resolve()
name = re.search(r'name:\s*"([a-z][a-z0-9_]*)"', (project / 'game/package.blood').read_text())[1]
folder = project / 'tools/menu_cost'
folder.mkdir(parents=True, exist_ok=True)
source = Path(__file__).with_name('menu-cost.blood.in').read_text()
(folder / 'main.blood').write_text(source.replace('GAME.', name + '.').replace('LIVE', 'live_picture: true' if args.live else ''))
(folder / 'package.blood').write_text('''Package {
 name: "menu_cost"
 entry: "menu_cost.main"
 caps: [.Fs,.Stdio,.Env,.Clock,.Scheduler]
 deps: [Dep { name: "%s", allow_ffi: true, caps: [.Fs,.Stdio,.Env,.Scheduler] },Dep { name: "sack" },Dep { name: "headless",caps: [.Fs,.Stdio,.Env,.Scheduler] },Dep { name: "gui" },Dep { name: "screen" },Dep { name: "render" },Dep { name: "gpu" }]
}
''' % name)
print('prepared menu_cost.main; game source unchanged; GPU and audio devices stay closed')
