# Newcomer browser repairs

Repair base: `6c67d12c1052a9388473b0ef2e84ba1bf83828aa4b50ae67460c2bec1366b452`.
The original Night post project and delivery remain unchanged as witnesses.

## First picture

Each row has two fresh, muted Edge profiles, correct module and wasm MIME types,
an ordinary 30-second animation loop, and then a real Enter press. The shared
card scheduler was held. No private steps or redraws were used. OS and driver
caches were not cleared. Other workstation activity makes these observed times,
not isolated performance claims.

| Current engine case | First complete game picture, seconds | Failed pipelines before Enter |
|---|---|---|
| Unchanged 2D starter | 1.202 / 1.145 | 0 / 0 |
| Night post, tile map and plain sprites | 1.200 / 1.170 | 0 / 0 |
| Night post, lamps and plain sprites | 1.346 / 1.367 | 0 / 0 |
| Full Night post before repairs | none in 30 / none in 30 | 3 / 3 |
| Full Night post with both WGSL repairs | 1.291 / 1.423 | 0 / 0 |

Before repair Host.load ended at 1.112 / 0.958 seconds after navigation. The
first loading surface appeared at 1.200 / 1.028 seconds. The game's own Front
reached Title around three seconds, with its asset and pipeline loading counts
complete. At thirty seconds the host had 14 ready and three failed tickets;
nothing was still compiling. The failure was in presentation, not game loading.

Slang 2026.24.2 emitted overlapping `@location(0)` decorations on the internal
`Out_0` helper. Its real entry input had correct distinct locations. Removing
helper IO decorations exposed another wrapper error: `to_middle` called `dpdx`
inside the per-sprite lighting branch. The wrapper now computes that offset
before the branch on WGSL. The author's sprite hook was valid; desktop outputs
of the wrapper retain their original path.

Enter reset the world to a moment without a carried letter. That briefly
removed the refused effect and allowed a picture, at 30.466 / 30.393 seconds.
Later carrying frames failed again and retained that earlier picture. Delivering
the letter removed the effect again. Enter was changing the scene, not releasing
a loading wait.

The helper-IO regression failed against the original generator and passed after
the normalization change. Real browser compilation after that change alone
still failed on the lighting derivative. The two complete-picture runs above
passed only after that second repair.

The existing browser-free WGSL checker in engine/wgpu validates modules through
native wgpu and a Vulkan adapter, and compute layouts through real pipelines.
It is not a GPU-independent parser suitable as a mandatory dependency of every
static web build. Slang already rejects invalid authored syntax and types with
source locations. No new validator dependency or toolchain pin was introduced.
Full verification remains pending CI.
