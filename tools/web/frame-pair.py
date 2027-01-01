"""One card turn with the two native dimensions. The caller owns the card.py invocation."""
from pathlib import Path
import subprocess,sys
prefix=sys.argv[1];executable=sys.argv[2]
for width,height in [(1280,720),(1920,1080)]:
    result=subprocess.run([sys.executable,str(Path(__file__).with_name('frame-turn.py')),prefix+'-'+str(width)+'x'+str(height),'--',executable,str(width),str(height)])
    if result.returncode:raise SystemExit(result.returncode)
