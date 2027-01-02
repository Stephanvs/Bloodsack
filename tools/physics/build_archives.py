"""Build archive streams in prepared fixtures, preserving their frozen solver sources."""
from pathlib import Path
import subprocess
import sys

template = Path(__file__).with_name('archive.blood.in').read_text(encoding='utf-8')
if len(sys.argv) < 2:
    raise SystemExit('Pass one or more prepared comparison fixture directories')
for argument in sys.argv[1:]:
    fixture = Path(argument).resolve()
    if not (fixture / 'metadata.json').is_file() and not (fixture / 'experiment.json').is_file():
        raise SystemExit(f'{fixture} is not a prepared comparison fixture')
    (fixture / 'duel/archive.blood').write_text(template, encoding='utf-8', newline='\n')
    subprocess.run(['blood', 'build', 'duel.archive.main', '--release', '-o', 'archive.exe'], cwd=fixture, check=True)
