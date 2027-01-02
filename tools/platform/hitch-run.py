"""Run one hidden, muted, real-time desktop recording without exact replay mode."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('executable',type=Path)
parser.add_argument('recording',type=Path)
parser.add_argument('output',type=Path)
parser.add_argument('--assets',type=Path)
args=parser.parse_args()
exe,record,out=args.executable.resolve(),args.recording.resolve(),args.output.resolve()
out.mkdir(parents=True,exist_ok=True)
count=sum(int(line.split()[1]) for line in record.read_text().splitlines() if line.startswith('step '))+120
command=[str(exe),'--measure',str(count),'--hand',str(record),'--dump',str(out/'end.json'),'--saves',str(out/'saves.json')]
if args.assets:command+=['--assets',str(args.assets.resolve())]
with (out/'report.log').open('w',encoding='utf8') as stdout,(out/'events.log').open('w',encoding='utf8') as stderr:
    code=subprocess.run(command,stdout=stdout,stderr=stderr,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
if code:raise SystemExit(code)
enter=0
for line in record.read_text().splitlines():
    if line.startswith('step '):enter+=int(line.split()[1])
    elif line=='down Enter':break
rows=json.loads((out/'end.json.frames.json').read_text())
played=[row for row in rows if row['frame']>=enter+1][:-1]
end=json.loads((out/'end.json').read_text())
summary={'frames':len(played),'worstFrameMs':max(r['elapsed_ns']/1e6 for r in played),
         'over25':sum(r['elapsed_ns']>25_000_000 for r in played),
         'endPage':end['world']['resources']['front']['page'],'command':command,'sources':{}}
for path in [exe,record]:
    with path.open('rb') as stream:summary['sources'][path.name]=hashlib.file_digest(stream,'sha256').hexdigest()
(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
print(json.dumps(summary))
