# Frame plans and bundle order

Bloodsack relied on an order that bundles did not promise. With Blood 0.0.30,
`platform.Native` could list Standard before Clustered. Standard then made its
own surfaces before seeing the clustered depth, and the final plan had two
makers of `surface`. Seven native dense tests failed for that reason.

This repair completes surface ownership and pass replacements after every
layer has listed. A game's `provide { platform.Native, air.Outdoors(...) }`
stays as it is. No downward service edge was added.

## Compiler evidence

The installed `blood guide effects` of both 0.0.27 and 0.0.30 says:

> One `provide` sorts deps and drops stateful layers LIFO. Wrapping layers
> (`layer S.Wrap: S needs { S }`) stack left-to-right above the base in any base position
> (`provide { S.Live, S.Auth, S.Log }`: `S.Log` innermost).

It also says:

> Single-service layers are bare (`S = L` disambiguates); `layer B = { A, C }` groups layers; `provide { std.sys.Host }` is roots-only, lazy.

That last line uses the earlier spelling of a composite. Neither installed
guide documents an order for overlapping providers inside a `bundle`. The
explicit `provide` rule is not a bundle-member rule. Flattening or reversing
the bundle is therefore not a repair.

Two small programs and both compiler outputs are retained:

- [Nested renderer example](bundle-order/layers.blood), with [27 output](bundle-order/layers-27.json) and [30 output](bundle-order/layers-30.json).
- [Independently named flat example](bundle-order/flat.blood), with [27 output](bundle-order/flat-27.json) and [30 output](bundle-order/flat-30.json).

In the nested example, explicit `{ Base, Standard, Clustered }` and
`{ Engine, Clustered }` call Clustered first on both releases. `{ Plain }`
and `{ Native }` call it first on 27 and Standard first on 30. Both the nested
`any` query and a plain loop agree about whether depth exists. Mutation and
closure capture are not being lost.

The flat example rules out nesting as the cause. On both releases, bundles
`{ Base, Z, A }` and `{ Base, A, Z }` both call `Z, A, base`. The corresponding
explicit provide lists call `A, Z, base` and `Z, A, base`. Bundle text order
was already insufficient on 27.

To reproduce, copy either program into a small workspace with its compiler
pin set to the chosen release, a package with `caps: [.Stdio]`, and no external
dependencies. Run `blood run layer_probe.main` or `blood run flat_probe.main`.

## What completion does

Standard lists its defaults after forwarding. Explicit drops are remembered,
so Film and Outdoors may remove a default even when Standard lists later.
This also handles a terrain-only scene that becomes spatial inside Ground;
Pictures removes its provisional flat clear in that case.

Standard's `given` and `opaque` remain droppable by name. `Plan.order` chooses
which owns the surfaces from the finished plan and splits opaque attachments
using the final device budget. Ground uses `Make.or_write`: an earlier maker
owns a matching texture, and the other pass writes it. At the same stage an
ordinary maker takes precedence; cooperative makers use their pass names to
break ties. Different specifications and ordinary duplicate makers remain
errors.

Dynamic sets `Plan.direct_light` when it lists the pass that supplies direct
light. Standard consumes that final flag while drawing its own solids. Dynamic
does not intercept `opaque` or `given`.

`Plan.replace(old, name, PassSpec)` queues a replacement at the source pass's
position. It works before or after the source lists. An absent source draws
nothing and is noted once in `Renderer.problems`; competing replacements name
both replacement passes and their source. A replacement must have its own name.
SceneReflections and liquid use this for their mirror and transparent passes.
The clustered out-of-memory fallback calls `Frame.draw_shadows` directly rather
than changing the frame name and forwarding to a possibly outer Standard.

[The source guard](../pass_owners.py) checks every production engine Blood file
and generated host template. It audits 17 layers with `Frame.run`, following
local listing and drawing helpers, literal and constant dispatch, prefixes,
conditional pass names and the glaze catalog name. Restoring any of the three
old interceptors is rejected. Caption host templates add preparation and a
separate painter, and do not intercept a frame pass. The guard has four tests
and runs in the CI verification script.

## Regression and native evidence

The real Clustered, Ground, Dynamic, SceneReflections and liquid layers are
exercised in both explicit orders and with bundled cores. The tests compare
pass declarations and their dependencies. Independent preparation and the
separate shadow targets are compared canonically; surface and later drawing
stay in execution order. Dynamic's driver witness also checks the actual solid
draw receives no direct lamps or sun when the separate pass supplies them.

The original Standard listing fails its order regression. Removing the final
direct-light flag fails the draw witness. Disabling queued replacements fails
the reflection regression. Terrain-only drawing fails before the late spatial
promotion repair.

Final local checks passed: 448 tests across render, light, lens, vgeo, ground
and liquid; 43 focused order and replacement tests; and all ten `levels_check`
tests on SDL Direct3D12 and Vulkan. An earlier 155-test run also covered air.
The requested `first_use` core run completed nine cases, and all nine
`whole_check` scenes stayed within their unchanged limits. The first-use run
is one diagnostic run, not a timing comparison. Full verification remains
pending CI.

Native pictures use SDL Direct3D12 with an explicit backend assertion and no
window or sound device. The baseline is Blood 0.0.27 at `153413e3`; the repair
is based on `c4fb08b9` and compiled with 0.0.30. The same fixture source and
fixed simulated times were used on both. Four light scenes, two gallery
scenes and four Last light phases use 24 frames at 320 by 180. First-use glass,
captions, menu and water use their existing 91-frame fixture at 640 by 360.

All 14 completed plans agree after the stated independent scheduling and pass
rename normalization. All four first-use pictures are byte-identical across
releases. The other ten have small differences: at most 7 of 255 in one
channel; at most 760 changed channels in a 230,400-byte picture.

To distinguish the repair from the release, the repaired source was also
compiled with 0.0.27. **All ten control pictures are byte-identical to the
original 27 baseline.** Their differences on 30 therefore come from the
compiler or its libraries. After the final spatial-promotion correction, all
14 repaired-30 pictures remained byte-identical to the earlier repaired-30
outputs. [The data](bundle-order.json) records every image digest, difference,
plan comparison, source digest and control result.

Baseline on the left, repair in the middle, absolute difference multiplied by
32 on the right. Drift is above and Last light in rain below. The native
pictures are placed at their original size.

![Two native comparisons, baseline, repaired and amplified difference](bundle-order.png)
