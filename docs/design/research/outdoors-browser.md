# Outdoors in the browser

`air.Outdoors` now draws the full atmosphere, clouds and volumetric fog through
native WebGPU and the ordinary generated browser host. The game must provide
it explicitly. The plain recipe selects no air provider, retained handle,
dependency or shader root.

The fixture is [web_air](../../../examples/web_air/README.md). Keys 1, 2 and 3
select noon, dusk and night. It uses `platform.Plain` and literal
`air.Options { tier: .Low }`, without a film or dynamic-light layer changing
the reference picture.

## State and preparation

One `.Provided` row in the existing browser layer table owns the keep/drop
calls, provider, dependency, ordering and shader-root selection. The same
literal options reach the retained handle and every provide scope. Closed,
wrong-type and mismatched handles fail by name. GPU air, cloud history and
per-view state survive separate frame exports. A new device discards the old
family readiness and GPU state.

The browser keeps Standard's plain sky and environment while preparing. The
retained family checks every program and admits at most two pending requests
through the renderer's existing late-job scheduler. Its inventory stays Last
until those requests promote it. Native preparation retains its earlier Later
order and synchronous path. Smoke belongs to the complete browser family too,
so a first burst cannot unexpectedly compile its lighting programs in play.

CPU atmosphere tables also advance a row at a time while the plain picture
plays. Air allocation reuses those tables instead of constructing an unused
default atmosphere. The first full sky cuts temporal history independently
for each view. Captured fog uniforms have `old_eye.w = 0` on arrival and 1 on
subsequent steady pictures.
Once visible, later haze changes retain the full sky while replacement CPU
tables advance, using the existing native weather behaviour.

An initial timing experiment exposed about 200 ms of synchronous CPU table
construction at arrival. Incremental tables and reuse removed it. Starting
all air programs together still caused cold browser scheduling gaps of about
160–175 ms. The two-request bound removes that burst. Equal-sized,
equal-format blits now use an exact texture copy rather than lazily creating
an internal drawing pipeline for owned textures; canvas borrowing, resizing and format conversion keep their
existing drawing path.

## Real depth bindings

WebGPU validation reproduced three distinct fog mismatches:

| Program | Binding | Actual texture |
|---|---:|---|
| `fog_light_cs` | 2 | near sun-shadow depth array |
| `fog_light_cs` | 10 | solid scene depth |
| `fog_listed_cs` | 10 | Dynamic's lamp-shadow depth atlas |

These are depth textures, not filterable float textures. Fog now uses the
shared typed-depth loads on WGSL, including the shared `lamp_seen` helper.
Native targets retain the same sampling expressions. All 159 native shader
constants in air, light and lens are byte-identical to the joined base.
The transitive light-check shader consumer was regenerated as well, and the
shader-stamp check passes.

The low-level air path has correctly typed, cleared depth placeholders when
there is no shadow map or wall depth. `Air.finish` supplies its real scene
depth to fog. `Passes.fog` now takes a depth-buffer argument after its shadow
array; its example caller and generated API list were updated.

## Pictures and constrained devices

The first full 480 × 270 picture at each hour was captured after its GPU
presentation, before another temporal frame. Native WebGPU and Edge each
match Direct3D12 within 1/255 at noon, dusk and night, with zero pixels beyond
the unchanged 6/255 comparison limit. Waiting only for validation could save
a later temporal frame; the browser proof explicitly waits for presentation.
The combined Dynamic/Outdoors regression also binds and draws listed fog.

![Noon, dusk and night: native, Edge full sky, plain fallback](outdoors-browser/comparison.png)

Rows are noon, dusk and night. Columns are native, Edge and the named plain-sky
fallback. The individual unscaled PNGs and machine-readable evidence are in
[outdoors-browser/](outdoors-browser/).

Full air fits two writable textures but its listed-fog family needs six
storage buffers per shader stage. Preparation and planning now carry the
device's real buffer budget. Below those limits, Outdoors requests no air
programs, retains the ordinary sky and names its plain-sky fallback. Clouds
and volumetric fog are off; the picture is not black.

The restricted browser proof requests no optional features, four storage
textures and the default 32-byte colour budget. Core WebGPU clamps a request
for four storage buffers to eight. The proof therefore reports four through
the ABI and rejects every pipeline exceeding four buffers or writable
textures. This tests the constrained engine path on a real WebGPU renderer;
it is not a claim that the physical device exposes four buffers. Edge's
experimental compatibility adapter exposes a separate existing SRGB canvas
view-format refusal, so compatibility-adapter support is not established.

## Timing and payload

| Median time from navigation | Plain control | Outdoors |
|---|---:|---:|
| First game picture, cold visit | 1.914 s | 1.970 s |
| First game picture, warm visit | 0.353 s | 0.437 s |
| First full atmosphere, cold visit | — | 5.884 s |
| First full atmosphere, warm visit | — | 1.789 s |

The worst paired first-picture increase is 712 ms. Across all six Outdoors
visits, the longest game-turn gap is 83.4 ms, maximum CPU turn is 10.3 ms and
the longest canvas-presentation interval is 121.4 ms. No pipeline is created
synchronously after play begins.

Timing records identify their measured WASM exactly. The final guard for
later haze transitions was added afterwards and checked by its retained-state
regression and WebAssembly compilation; the fixed-weather timing scenarios
retain the same preparation and drawing work.

The final WASM is 3,438,255 bytes, versus 3,321,758 for the same-yard plain
control: 116,497 optional bytes, or 3.51%.

Final measurements and per-run values are in
[results.json](outdoors-browser/results.json) and
[timing.json](outdoors-browser/timing.json). Each mode uses a fresh muted Edge
profile, then a same-profile warm HTTP-cache visit. Mode order alternates
across three rounds under the shared graphics timing lock. Driver and system
caches were not cleared. There are no screenshots or other proof draws during
timing. First-game time is the canvas-submit GPU-completion marker, not the
loading picture. Game-turn and canvas-presentation intervals are reported
separately. Full atmosphere arrives after the family and CPU tables are ready;
the plain sky continues playing meanwhile.

The plain same-yard control excludes the air provider and WGSL payload. It is
not byte-identical to the earlier core: real capability propagation adds
189 WASM bytes, and the common exact-copy path adds 728 host JavaScript bytes.
These are recorded rather than described as an unchanged starter. Outdoors'
optional payload is measured separately against that control.

## Verification

- Air retention, stale/options refusal, pending-family/history handover and
  constrained-device regressions pass; the native inventory passes in both
  layer orders (six tests together).
- Browser layer recipes pass 17 tests, including explicit selection and
  literal-options refusal. The fixture's saved hour controls pass.
- Native WebGPU passes both the three-hour comparison and the listed-fog
  depth-atlas regression.
- The browser copy/presentation suite passes 18 tests. Browser inventory,
  pass ownership, generated API and shader stamps pass their dedicated checks.
- The ordinary `sack build examples/web_air --web` succeeds on the final source.

Reproduce the GPU and browser checks with:

```text
blood test examples/wgpu_check/outdoors_tests.blood --show-output
blood run sack_tool.main -- build examples/web_air --web
node tools/web/outdoors-prove.mjs build/web/web_air proof --native .scratch/wgpu-outdoors
node tools/web/outdoors-prove.mjs build/web/web_air proof-small --small
```

`tools/web/outdoors-startup.mjs` measures paired live startup and play gaps;
its header documents the delivery/control/report arguments. Timing requires
the shared card scheduler. The same-yard control was made from the generated
source by removing its air retained-provider calls, air WGSL dispatcher and
fog request, keeping the rest of the yard and host identical.

Full repository verification remains pending CI; it was not run locally.
