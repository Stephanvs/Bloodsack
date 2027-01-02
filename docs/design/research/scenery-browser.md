# Scenery on a core browser device

`scenery.Scenery` now plays an ordinary learned `fx.Stage` through the generated
browser host. The fixture is [web_scenery](../../../examples/web_scenery/README.md).
Its game code is shared with desktop: no browser-specific drawing or simulation.

The proof uses fresh muted Edge, actual key events, 480 × 270 pictures and
`--baseline`. Every device request has no optional features or raised limits.
The actual device exposes eight storage buffers, four writable textures and
32 colour bytes per sample. Enabled features contain only Edge's core marker.
This is an actual core device, without an ABI limit override.

The picture proof uses the host's manual, exact-picture path. A separate live
startup run exposed a preparation gap: Scenery opened card resources while a
declared pipeline was still pending. The layer now waits for its complete
retained family through the renderer's existing two-request scheduler. Browser
inventory stays Last until requested; native preparation stays Later. Pending
frames retain their orders and draw the ordinary scene. The focused regression
checks this wait, bounded requests and arrival without a pipeline cache miss.

## Pictures, preparation and recovery

After the inactive learned bank and full sky prepare, each effect plays for
30 fixed steps. The native Direct3D12 reference uses the same scene, key and
step count. The comparison limit was set before the run: at most one pixel in
a thousand beyond 6/255. All three comparisons are stricter in this run:

| Picture | Maximum channel difference | Pixels beyond 6/255 | Live particles |
|---|---:|---:|---:|
| Fire, sparks and card smoke | 1/255 | 0 | 221 |
| Volume smoke in Outdoors | 1/255 | 0 | 471 |
| Distant fire and card smoke | 1/255 | 0 | 102 |

![Core Edge fire and sparks](scenery-browser/fire-edge.png)
![Core Edge volume smoke](scenery-browser/volume-edge.png)
![Core Edge distant fire](scenery-browser/far-fire-edge.png)

The first effect creates no synchronous pipeline. Three redraws of the same
world consume no additional simulation orders and leave the snapshot unchanged.
Destroying the playing device also leaves the complete world and time unchanged
at the recovery boundary. Flying GPU particles are discarded, then continuing
streams refill during real fixed steps: after 30 steps the three recovered
counts are 166, 48 and 43. Zero-time preparation alone leaves them empty. This
proves recovery of streams, not continuity of individual flying particles.
All three runs have no GPU errors or reported game problems.

[Results and traces](scenery-browser/results.json), native pictures and recovered
pictures are in [scenery-browser/](scenery-browser/). CPU spans in those traces
are diagnostic samples from a screenshot/readback run; they are not a timing
benchmark. Last light's combined picture and performance proof remain separate.

## Integer budgets and arithmetic

Thirteen cases cover budgets 0, 1, 2, 7, 64 and 257 with one or nine
oversubscribed effects, then a 4,096-particle fire/sparks/volume bank. GPU dense
pool readbacks every five steps check the integer room, finite position,
velocity, age and life, positive life, unique `(slot,id)` pairs and unique trail
ownership. All 78 browser live counts match the native oracle exactly. The
predeclared count allowance was two particles or one percent, whichever is
larger. [The budget evidence](scenery-browser/budgets.json) includes every row.

WGSL visual state has a tolerance-based arithmetic contract. It does not
promise native `precise` float results. Particle identity, slots, birth
counters, noise lattice offsets and final allocations stay integer. Gameplay
uses the CPU stage when it needs particle facts; `Vfx.read` and `counts` are
test/tool readbacks. All [108 native shader payloads](scenery-browser/native.json)
remain byte-identical through the shader repairs.

## Repairs exercised by the proof

The retained Scenery row preserves the bank, pending orders and card state
across separate exports, with a fresh loan per picture. Shader discovery
traverses the selected layer's Vfx helpers. WGSL uses explicit packed-word
atomics, derivatives before varying exits and integer noise lattice offsets.
Weighted glow uses the same packed-target capability rule as Film. Real depth
uses the shared typed-depth names; R32Float collision history uses samplerless
loads, with separate colour and depth placeholders. The fixed eight-camera
collision uniform is fully bound even before a view exists.

Sprite-array mip generation and resized blits preserve every slice in the
browser host: three distinct colours across five mips and a smaller array
produce [18 checked subresources](scenery-browser/array-mips.json), all with
zero texel error. Native WebGPU still refuses these arrays; its separate
backend repair follows this browser proof. Native Direct3D12 supplies the
references above.

## Reproduce

```text
blood run sack_tool.main -- build examples/web_scenery --web
node tools/web/scenery-prove.mjs build/web/web_scenery proof native-pictures native-budgets.json --baseline
node tools/web/array-mips-prove.mjs array-mips.json
```

`web_scenery.pictures.main` writes the native pictures, and
`web_scenery.budgets.main` writes the count oracle with `--native`. Those
helpers use a hidden native window and open no audio device. Focused retained
state, registry, preparation, uniform and host regressions pass. Full
repository verification remains pending CI.
