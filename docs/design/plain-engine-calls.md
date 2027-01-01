# Plain engine calls

Engine-owned systems have written, inline functions taking `mut cx` first.
Stores and resources remain explicit. Step time, the camera and the scene come
from the context. Private `raw_*` implementations retain their earlier comments
and parameter lists, so the existing twin emitter still records the same reads,
writes, spawns and sent events. Its engine variant removes `raw_` from the
recorded function path. In particular, `sack.move2` records `sack.motion`, and
`sack.move3` records `sack.motion3`. The same key reaches profiling and inspector
selection. Author derives keep their current behavior; a separate
[proposal](author-system-names.md) discusses their names.

The facade signatures are source declarations, so ordinary wrong-store and
missing-`mut` diagnostics identify those functions and their parameters. No
world-field discovery or second metadata expansion is added. `sack check`
recognizes the engine variant and follows its plain calls when looking for
forgotten systems.

## Starter compile measurement

The native 3D starter was made with `sack new --3d` on Blood 0.0.30 at
`6795f6ddee27ac27c6422d38140d771da899365757cb58018db4b9e766416c7b`.
The baseline fixture kept the original generated calls. The after fixture
changed its copied `engine/sack` and replaced only its two calls with `move3`
and `draw_meshes`. Other copied packages and game code stayed identical. The measured core
sources match the core part of
`debb219e13ea12d8fdbc6905127fd484e24ae44332e6e5176b11f84f0b313ff9`.

Each side ran `blood build plain_calls_starter.main --dev -o build/NAME.exe`
once as an unmeasured warmup, then three warm samples. Only the output name
changed between samples. The same compiler and cache were used. No executable
was run and no other job from this worker ran during the measurement. Other
workers could use the workstation, so these samples establish no speedup.

The warm medians were 1.618662 seconds before and 1.469419 seconds after, ratio
0.907799. The agreed gate was to stop before the optional packages if the warm
median grew by more than 3 percent; this core change passed that gate. The
[raw samples](plain-calls-compile.json) record the configuration and baseline.

The after measurement covers the core Ctx facade mechanism, before extending
it to optional packages. It is not a cold-build or runtime performance claim.
