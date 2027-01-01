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

## Refused optional programs

The first-picture regression failed against the original renderer and passed
with plain-sprite fallback. Fallback moves the already uploaded sprite's first
sixteen lanes to ordinary records without changing batch order, images, blend
or camera parts. Later frames take the ordinary path immediately. Waiting
pipelines and lost devices remain retryable. Live reload still builds every
blend replacement before swapping any handle, keeping the previous effect on
failure.

The render package's existing 153 tests passed; the added record-preservation
test then passed after correcting its command-list cleanup. All five glazes
tests passed, including three successive complete frames after a refusal.
The browser regression, `tools/web/glaze-prove.mjs DELIVERY REPORT.json`, failed
on the original delivery with no complete picture after ten seconds. With the
repair, both a normal and a deliberately refused effect presented and continued
stepping. The refused program appeared once in Host.problems and once in the
console, with `glaze_fs:446:1: unexpected token`. The proof itself refused that
delivery with the same diagnostic despite the drawable fallback picture.

## Browser bootstrap

The original page's static import ran before its error handler. Both new unit
regressions failed there: a rejected module left no visible message and a
stalled module installed no timeout. The page now installs its controls and
watchdog before dynamically importing Host. Five real fresh-profile browser
cases passed: missing host, wrong MIME, invalid module syntax, missing transitive
module and stalled response. Refusals show an actionable panel; the stalled
response names the modules after five seconds. The guide gives explicit module
and wasm MIME types and a Python static-server command that sets them.

## Reading tests and creation help

`body_at` stopped at an unindented line inside a multiline string. The new
regression failed at line four of that fixture before repair. It now finds the
body's closing brace through the shared `bones` and `closed_at` helpers, keeping
normal, triple, raw and character text masked across lines. Capability and
failure rows before a function body are skipped. Blood's line comments retain
their existing syntax; unsupported block-comment text remains visible to
callers that must refuse it. All 144 sack_tool tests passed on Windows; one
additional Linux-only case was skipped.

Both `sack new --help` and `-h` previously tried to create a game and failed in
an empty filesystem. Both now print the 2D/3D switches and final-folder naming
rule without reading an engine checkout or writing files. Their regression is
included in the passing 144-test package run, and the guide states the same rule.

## Icon and final validation

The favicon regression failed on the original page. Its embedded SVG now passes
the regression, and the five fresh browser failure profiles requested no
`favicon.ico`. No extra delivery file is needed. A final-review regression also
showed that startup retry reused the failed import. Retry now reloads the
document before modules are available; the actual missing-module browser case
starts successfully after the server is corrected and Try again is pressed.

The repaired timing row used the source in
`eb3fa693f923def50a14a0d8fc0974ae4545434fa91824ef822cf55ad13fba63`.
Those measurements preceded the fallback and diagnostic changes. The final
rebuilt delivery was then checked in two fresh profiles, with a normal effect
and a deliberately refused effect. Both drew complete pictures and kept
stepping; the refused effect produced exactly one named compiler warning and
the proof reported the same warning.

Focused results:

- sack_tool: 144 passed; one additional Linux-only case skipped.
- render: 153 existing tests passed, then the added record-preservation case passed.
- glazes: all five tests passed, including refused first-picture fallback.
- web: all ten native tests passed after fetching its declared pinned dependency.
- JavaScript: all 50 tests passed, followed by the additional startup-retry regression.
- Actual browser bootstrap: five failure cases, successful retry after restoring
  a missing module, and zero separate favicon requests.
- The required `python tools/core/prove.py SACK inspector in_3d` passed: the
  inspector copy compiled, inspector and live-effect tests passed, and a fresh
  3D game passed checking, profiling and screenshot creation.
- All six recorded original-project hashes remained unchanged.

Full verification remains pending CI. These browser observations use Windows
Edge; they do not establish timings or rendering on other browsers or systems.
