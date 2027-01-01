# Default SDL first-use probe

This measurement fixture runs the ordinary SDL/Direct3D 12 desktop host with
preparation disabled. It adds a driver wrapper that times each actual graphics
or compute creation, retaining program names and fixed-state variants. Graphics
measurements include SDL shader creation, input construction, root signatures
and PSO creation. It records frame work after pacing and through presentation;
the raw submitted-frame intervals include pacing too. The wrapper writes only
after the run, keeping console and file IO outside creation timing.
Engine cache comparison and shader-specification copying above the driver,
game updates, resource allocation, uploads and drawing waits remain in full
frame work but outside the creation-call timer.

Create an owned 3D starter in this checkout's scratch directory, then build:

```
blood run sack_tool.main -- new .scratch/first-use-starter --3d
python tools/platform/first_use.py .scratch/first-use-starter
```

The creator temporarily adds its copied starter and probe to the root workspace,
builds the optimized native executable, and restores the workspace exactly.
`--dev` is available only for functional investigation. The original starter
game source stays unchanged. `build.json` records its hashes, the fixture and
executable hashes, source revision and build mode.

After arranging CPU quiet and recording a five-second CPU baseline, run each
turn through the shared graphics-card scheduler:

```
python SWARM/card.py 1 -- python tools/platform/first_use_runs.py 1
python SWARM/card.py 1 -- python tools/platform/first_use_runs.py 2
python SWARM/card.py 1 -- python tools/platform/first_use_runs.py 3
python tools/platform/first_use_report.py
```

`SWARM` is the scheduler supplied by the coordinator. Each turn stays below two
minutes, using five fresh processes: the 3D starter, Harbour, thirteen spatial
library effects through scenery, three flat library effects through CPU drawing,
and ordinary 2D Swarm. Even rounds reverse their order. The scenes use normal
library budgets and at most one new effect every 36 simulation steps; births of
the previous effect end. No stress scene or intentionally full card is used.

The hidden host uses its normal 1280 by 720 opening size, dummy sound and real
time at 60 Hz. The game loop, title/loading pages and asset loading stay active.
The starter and Harbour press Enter through their actual title and then move;
the trace names their phase. Driver disk caches stay intact and are warm. Each
process creates fresh engine/device/pipeline objects. A fresh process does not
mean a cleared driver cache. Functional-run timing is discarded and excluded
from the three-round report.

This probe measures owner-thread blocking and hidden submissions. It does not
measure compositor display time or physical input latency. Its combined binary
contains all fixture worlds, so whole-process startup is not the size or launch
cost of a separately packed ordinary 2D game. No production host or backend
policy is changed by the probe.
For the retained-cache baseline and its raw program samples, see
`docs/design/research/sdl-first-use.md`. The follow-up with private fresh DXIL
bodies and CPU attribution is `docs/design/research/sdl-fresh-first-use.md`.
It uses separate tooling and output, preserving the original fixture/results.

Build the original fixture first to prepare its owned starter copy, then run
`python tools/platform/fresh_use.py`. Set `SLANGC` and `DXC_DIR` to the pinned
Slang compiler and an existing DXC directory. For each number 1, 2 and 3, run
`python tools/platform/fresh_use_runs.py NUMBER --compile`; this opens no GPU.
`--selftest` checks original-byte matching without opening the GPU.

Reserve each new set for its single timing process: run
`python tools/platform/fresh_use_runs.py NUMBER` only in an authorized quiet
interval through `card.py`. A submission marker refuses accidental reuse as a
fresh sample. After timing, `--pictures` reuses those bodies for fixed-input
verification; `1 --pictures --base` captures the base-shader reference.
`python tools/platform/fresh_use_report.py` writes the JSON and CSV and refuses
any changed picture or final state. Picture runs are never timing samples.
