# liquid

A part in a game, with components for a closed pool, a continuous pour and a floating body. CPU volumes and buoyancy are repeatable. GPU waves and streams are pictures only. Both DXIL and SPIR-V come from `tools/shaders`.

```blood
// In a world with `ids`, `transform`, `phys: phys3.Part` and `liquid: liquid.Part`:
let pool = w.ids.spawn()
w.transform.add(pool, sack.Transform3 {})
w.liquid.pool.add(pool, liquid.Pool { depth: 0.8 })
let crate = w.ids.spawn()
w.transform.add(crate, sack.Transform3.at(math.Vec3.new(0.0, 1.4, 0.0)))
w.phys.body.add(crate, phys3.Body { mass: .Some(171.5) })
w.phys.collider.add(crate, phys3.Collider.of(phys3.Shape.box(math.Vec3.splat(0.7))))
w.liquid.floating.add(crate, liquid.Float { size: math.Vec3.splat(0.7), mass: 171.5 })
let mouth = w.ids.spawn()
w.transform.add(mouth, sack.Transform3.at(math.Vec3.new(0.8, 2.4, 0.4)))
w.liquid.pour.add(mouth, liquid.Pour { into: pool, rate: 0.025 })
```

The whole program is [`examples/liquid_check/pond.blood`](../../examples/liquid_check/pond.blood). `step_pond` takes the bodies in with `phys3.begin_step`, copies each body's current mass, velocity and spin into its `Float`, calls `liquid.step`, hands `Part.pushes` to `space.add_force_at`, then calls `phys3.end_step`. Continuous forces matter: one impulse per tick biases the velocity when gravity uses several substeps.

For the picture, provide `liquid.Show` after `platform.Native`, then use `platform.play_with<Pond>(name) { w => liquid.show(w.liquid, w.transform) }`. The example's command-line program draws without a window. A layer that is not provided fails at compile time; a layer without a loan says what to write. A loan without pools has the exact standard passes and picture.

`Part.height` and `Part.volume` are safe for rules such as swimming and drowning. They use a horizontal calm CPU surface. Snapshots retain the water and every portion in flight. GPU waves never decide gameplay, and `Card` exposes no raw state download. Near a `Float` footprint, visual waves stay within 2 cm of the calm height. The body pushes a visual wake into the surrounding water; the card never pushes back. No clock, thread or delayed result enters a fixed step.

The model has one height per cell above a flat floor and closed rectangular walls. It cannot overturn, fill caves, stack layers or mix materials. A pool stays in place, upright and unscaled; overlapping pools are refused, including stacked layers. `problems()` names these mistakes, missing transforms, bad units and exhausted limits. To resize a pool, remove it for one step. Depth is read only when a pool is made. Water, honey, mud and lava approximate their feel: viscosity slows flow, yield stress retains mounds, and a thick pour has a continuous surface. Lava glows but does not calculate heat, damage or a temperature-dependent crust.

There are at most 16 pools, 8 pours, 1024 portions in flight and 512 by 512 visual cells per pool. Up to 16 floating bodies have protected visual footprints. The default pool has 40 by 40 cells. A box's lift uses eight sample prisms; it is exact for an upright fully or half immersed box away from pool edges, approximate for tilted boxes and at the edge. Bodies do not displace the calm surface. Gravity is upright, 9.81 metres per second squared. The CPU snapshot contract promises the same bits for the same program and processor kind.

The surface receives the frame's sun, shadow maps, lamps and sky. Opaque mud and lava cast shadows; clear liquids do not. Fog is composed through the frame's air volume. Glass and pools are interleaved by centre distance, with refraction copied after farther glass; intersecting transparent surfaces have the same ordering limitation as glass models. The normal lens passes smooth their edges. Large waves can leave temporal trails because the underlying opaque geometry supplies motion. Pours and waves restart from the current calm volume after a rewind, a new device or more than 600 unshown steps. This changes only the picture.

The tests cover volume conservation through a dam break into dry cells, exact rest, free fall, viscous spreading, invalid inputs, analytic lift and snapshot continuation. Deliberately losing volume, adding flow to a flat field and removing positional gravity each fail their known-answer test. GPU command bindings are checked in `gpu.Sim`; a compiler refusal proves raw card state is private. The example's real `phys3` crate settles at its analytic half-immersion height.

```sh
blood run --release liquid_check.main -- quality
blood run --release liquid_check.main -- quality vulkan
blood run --release liquid_check.main -- scene pool.png
blood run --release liquid_check.main -- scene honey.png honey vulkan
blood run --release liquid_check.main -- compare pool.png pool-vulkan.png
blood run --release liquid_check.main -- empty
blood run --release liquid_check.main -- speed
```

`vulkan` selects the engine's own backend. `compare` uses the repository tolerance: at most one pixel in 1000 differs by more than 6/255. The example's picture is [here](../../examples/liquid_check/pictures/pool.png).

Measured on Windows with an RTX 3090 at code revision `9b77000dcd97b17ab2fba04008374fb49b1dda6c5be426e593f13d7a75711c9c`. Each backend checked 768 cells after 120 steps in four cases. The maximum difference from the CPU reference was 6.855e-7 metres on Direct3D 12 and 6.557e-7 metres on owned Vulkan; relative volume error was 3.266e-7 on both. Rest stayed exact, and the one-second free-fall error was 1.164e-6 metres. All four presets agreed across backends: each 960 by 640 image had zero of 614,400 pixels beyond 6/255, with a largest channel difference of 2/255. An empty liquid layer kept the same pass list and all 38,400 pixels on each backend.

Costs in milliseconds, median and range of three samples, under the shared GPU scheduler. The scene has one pool, pour and crate, 40 by 40 cells, four simulation substeps and a 960 by 640 picture:

| Work | Direct3D 12 | Owned Vulkan |
|---|---:|---:|
| CPU fixed step, including phys3 | 0.0083 (0.0076..0.0102) | 0.0072 (0.0071..0.0077) |
| Record one liquid step | 0.0576 (0.0559..0.0674) | 0.0442 (0.0431..0.0461) |
| Submit and wait for one liquid step | 0.0310 (0.0299..0.0313) | 0.0263 (0.0243..0.0446) |
| Submit and wait per rendered frame | 0.8989 (0.8928..0.9038) | 1.2667 (0.8372..1.5035) |

There are 60 warm rendered frames. Each simulation sample is the median of five empty-list/64-step pairs, with pair order alternating, after 20 warm steps. Recording and submission intervals have the matching empty-list interval subtracted, then are divided by 64. Each CPU sample warms a cloned pond for 720 further fixed steps and measures 240, including steady-state eviction of visual history. Each render sample records the whole frame eight times in one list and subtracts an empty submission. It adds no new simulation orders; the simulation cost is listed separately. Submission-and-wait intervals are wall-clock measurements, not GPU timestamps. Vulkan frame costs varied substantially in these samples; the range is retained. The renderer's recording time is outside its frame interval.

The focused CPU suite passed 160 tests across `gpu`, `liquid`, `render` and the example, followed by two frame-contract tests after uniform cleanup and two snapshot/history tests after the final history change. The deliberate conservation, rest, gravity and history-allocation faults were caught. The private-card-state and world-entity compiler refusals passed. Full repository verification remains pending in CI. Native Direct3D 12 and owned Vulkan were exercised; generated WGSL is not a claim of tested liquid rendering in a browser.

The solver uses the virtual-pipe height-field model with a shared-face outgoing limiter. No source was copied from Bones. Its full 3D APIC solver was read as design context.

Bones' full 3D solver is worth considering as a second visual solver for a game that needs sheets that overturn, liquid in caves or detailed solid boundaries. It would add particle-to-grid transfer, a pressure solve, signed distances and a new surface extractor, with much more state and a higher cost than a pool. It should keep this package's CPU authority and one-way body forces. Porting delayed GPU forces into gameplay would abandon repeatability; a game that needs authoritative 3D fluid would also need a deterministic CPU model, not just that port.
