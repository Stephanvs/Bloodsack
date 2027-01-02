# liquid

A part in a game, with components for a closed pool, a continuous pour and a floating body. CPU volumes and buoyancy are repeatable. GPU waves and streams are pictures only. DXIL, SPIR-V and WGSL come from `tools/shaders`.

For open water, save a plain `liquid.Sea { level: 0.0, wind: 6.0 }` in the world and lend `liquid.show_sea(w.sea)` under `liquid.Show`. It needs no pool or solver. The picture's game time comes from the gathered scene; it interpolates with the picture and stands still when paused. `w.sea.height(at, cx.time)` and `slope` answer on the CPU, using that same gravity-wave function at fixed steps. Its minimum wavelength is 2.5 m. Smaller ripples are filtered gradient-noise normals, with broad gust and calm patches, and do not enter gameplay heights. Unresolved slopes widen the highlight rather than making distant water a mirror.

The saved seed fixes irregular wavelengths, directions, slow groups along and across each train, and gentle crest bends. Time and view-origin phases are reduced in f64 before upload, including ten-hour runs and 20 km origins. A snapped nested grid carries nearby height and an analytic infinite mean plane fills beyond it, so there is no distant plate edge. Pools and sea share sun, sky, absorption, scattering, refraction and air haze. A bounded screen search reflects visible opaque things in clear water and keeps the sky on a miss. It cannot reflect things outside the picture. The sea adds a narrow wave-driven foam line and wets visible ground and rigid or bending models near its waterline. Wetness comes from the opaque depth copy, without a second equal-depth surface.

Default coastal absorption hides a bed about 8 metres below the mean waterline. `Sea.clearness: 4.0` scales its absorption distance for tropical water and needs about 32 metres with the default matter. Custom matter changes that depth rule. Clearness is finite and in 0.1..100; it changes no gameplay wave or pool default. Use the same `Float` for a sea crate or a boat approximated by a closed box hull. Pass `sea: .Some(w.sea)` as the last choice of `step_with`, before physics. The sea stays a plain saved field; its eight samples use fixed-step `cx.time.now` and density from its matter, without card feedback. Supported pools take priority at each sample in their XZ footprints, even when empty, so lift is never doubled. There are no breaking waves, underwater views, wakes or rivers.

[Accepted shore pictures, optical witnesses and 0.0.30 costs](../../docs/design/research/sea-optics.md) record the current native checkpoint and its browser limits.

[Floating crate and box-hull picture, native comparisons and replay proof](../../docs/design/research/sea-floating.md) cover `step_with` on the saved sea. `liquid_check.main -- sea-floating floating.png` captures the fixture without a window or sound.

`blood run liquid_check.main -- sea-quality` compares actual GPU heights, slopes and filtered energy against the CPU. `sea-quality-broken` changes the actual uploaded level by 1 cm and must fail its height tolerance. `vulkan` selects the engine's Vulkan backend for either probe.

[`examples/web_sea`](../../examples/web_sea) uses the ordinary browser host under its existing simple sky. Explicit `liquid.Show` retains cards and orders across host calls but still needs fresh loans for each picture. WGSL point-loads liquid depth copies without the optional float32 filtering feature. The [browser checkpoint](../../docs/design/research/sea-browser.md) records matching ordinary and baseline pictures, unchanged floating-body state, a visible sea-hide control and device recovery. It makes no claim about physical phone speed, browser pools or Outdoors.

A live browser prepares the near sea and a small horizon lit by its environment first. The detailed horizon and shore wetness prepare later, then fade in over 300 ms of presentation time. Changing wind, colour or level keeps that fade in progress. A picture without a sea or a new graphics device clears its arrival state. This needs no game option and changes neither the saved sea nor game time. Native and exact pictures use the detailed horizon directly. [Startup pairs](../../docs/design/research/sea-browser-arrival.md) and [high-view colour checks](../../docs/design/research/sea-horizon-followup.md) record the arrival.

```blood
// In a world with `ids`, `transform`, `phys: phys3.Part` and `liquid: liquid.Part`:
let pool = w.ids.spawn()
w.transform.add(pool, sack.Transform3 {})
w.liquid.pool.add(pool, liquid.Pool { depth: 0.8 })
let crate = w.ids.spawn()
w.transform.add(crate, sack.Transform3.at(math.Vec3.new(0.0, 1.4, 0.0)))
w.phys.body.add(crate, phys3.Body { mass: .Some(171.5) })
w.phys.collider.add(crate, phys3.Collider.of(phys3.Shape.box(math.Vec3.splat(0.7))))
w.liquid.floating.add(crate, liquid.Float { size: math.Vec3.splat(0.7) })
let mouth = w.ids.spawn()
w.transform.add(mouth, sack.Transform3.at(math.Vec3.new(0.8, 2.4, 0.4)))
w.liquid.pour.add(mouth, liquid.Pour { into: pool, rate: 0.025 })
```

The whole program is [`examples/liquid_check/pond.blood`](../../examples/liquid_check/pond.blood). Its fixed step is `liquid.step_with(mut w.liquid, w.transform, mut w.phys, mut cx)` followed by `phys3.step`. `Float` keeps size and drag; the body owns mass, velocity and spin. The exchange prepares new bodies and same-step edits without moving them, then applies continuous forces. Own physics implements `sack.Bodies`; neither package depends on the other. `liquid.step` handles pools and pours without bodies and names any Float that needs `step_with`.

For the picture, provide `liquid.Show` after `platform.Native`, then use `platform.play_with<Pond>(name) { w => liquid.show(w.liquid, w.transform) }`. The example's command-line program draws without a window. A layer that is not provided fails at compile time; a layer without a loan says what to write. A loan without pools has the exact standard passes and picture.

`Part.height` and `Part.volume` are safe for rules such as swimming and drowning. They use a horizontal calm CPU surface. Snapshots retain the water and every portion in flight. GPU waves never decide gameplay, and `Card` exposes no raw state download. Near a `Float` footprint, visual waves stay within 2 cm of the calm height. The body pushes a visual wake into the surrounding water; the card never pushes back. No clock, thread or delayed result enters a fixed step.

Body wakes approach a bounded local water speed rather than adding the body's velocity again every tick. The visual coupling uses `8 * dt / (1 + 8 * dt)`, with body speed capped at 4 metres per second on each horizontal axis and downward impact speed at 2 metres per second. Its target water speed is 8 percent of horizontal body speed plus a radial impact speed of at most 0.1 metres per second. Face fluxes also receive unresolved bottom and wall drag of 1 per second, in addition to material viscosity. These are visual approximations. They prevent a body driven along a closed channel from continually pumping up an end wall. Low-level `Surface.wake` and `Card.wake` accept the fixed interval in seconds, defaulting to 1/60; the frame layer supplies each recorded tick's actual interval. Neither coupling nor drag adds or removes water.

The model has one height per cell above a flat floor and closed rectangular walls. It cannot overturn, fill caves, stack layers or mix materials. A pool stays in place, upright and unscaled; overlapping pools are refused, including stacked layers. `problems()` names these mistakes, missing transforms, bad units and exhausted limits. To resize a pool, remove it for one step. Depth is read only when a pool is made. Water, honey, mud and lava approximate their feel: viscosity slows flow, yield stress retains mounds, and a thick pour has a continuous surface. Lava glows but does not calculate heat, damage or a temperature-dependent crust.

There are at most 16 pools, 8 pours, 1024 portions in flight and 512 by 512 visual cells per pool. Up to 16 floating bodies have protected visual footprints. The default pool has 40 by 40 cells. A box's lift uses eight sample prisms; it is exact for an upright fully or half immersed box away from pool edges, approximate for tilted boxes and at the edge. Bodies do not displace the calm surface. Gravity is upright, 9.81 metres per second squared. The CPU snapshot contract promises the same bits for the same program and processor kind.

The surface receives the frame's sun, shadow maps, lamps and sky. Opaque mud and lava cast shadows; clear liquids do not. Fog is composed through the frame's air volume. Glass and pools are interleaved by centre distance, with refraction copied after farther glass; intersecting transparent surfaces have the same ordering limitation as glass models. The normal lens passes smooth their edges. Large waves can leave temporal trails because the underlying opaque geometry supplies motion. Pours and waves restart from the current calm volume after a rewind, a new device or more than 600 unshown steps. This changes only the picture.

Visual arrivals retain the mouth height and radius from when their portion was born. A round footprint, at least two cells in radius, spreads each arrival with a normalised weight. A workgroup sums local and total headroom: water that no longer fits locally spreads into remaining room without disappearing. The face limiter also limits incoming water, so flow cannot exceed the pool's visual ceiling. That ceiling is no higher than its box or the lowest mouth seen, unless the authoritative calm surface has already risen above it. A submerged mouth cannot hold retained water below its calm surface. Thick materials relax slopes above 0.75 metres per metre while keeping volume. Wind detail, impact rings, foam, honey's in-scattering and lava's crust affect the picture only. `Matter.scattering` controls the body's extra colour independently of viscosity; a thick clear liquid can leave it at zero. Their motion uses the frame's simulated time, so it pauses with the game. The example's lava light is a normal point lamp in its scene, not simulated heat transfer.

The tests cover volume conservation through a dam break into dry cells, exact rest, free fall, viscous spreading, invalid inputs, analytic lift and snapshot continuation. Deliberately losing volume, adding flow to a flat field and removing positional gravity each fail their known-answer test. GPU command bindings are checked in `gpu.Sim`; a compiler refusal proves raw card state is private. The example's real `phys3` crate settles at its analytic half-immersion height.

```sh
blood run --release liquid_check.main -- quality
blood run --release liquid_check.main -- quality vulkan
blood run --release liquid_check.main -- scene pool.png
blood run --release liquid_check.main -- scene honey.png honey vulkan
blood run --release liquid_check.main -- compare pool.png pool-vulkan.png
blood run --release liquid_check.main -- empty
blood run --release liquid_check.main -- speed
blood run --release liquid_check.main -- scene water.png large strip
blood run --release liquid_check.main -- cost
```

`vulkan` selects the engine's own backend. `compare` uses the repository tolerance: at most one pixel in 1000 differs by more than 6/255. The example's picture is [here](../../examples/liquid_check/pictures/pool.png).

The 1080p example also has [honey](../../examples/liquid_check/pictures/honey.png), [lava](../../examples/liquid_check/pictures/lava.png) and before/after falling-crate strips for [water](../../examples/liquid_check/pictures/water-strip.png), [honey](../../examples/liquid_check/pictures/honey-strip.png) and [lava](../../examples/liquid_check/pictures/lava-strip.png). `large` selects 1920 by 1080; `strip` writes five extra frames at 0.017, 0.217, 0.417, 0.817 and 3.000 seconds. Each source frame has the full resolution; the strips fit the five views into a row for comparison. `cost` alternates the same scene with and without its pool, and `speed large` measures the CPU fixed step and a simulation step with one pour arrival as well as rendering.

Measured appearance update on Windows with an RTX 3090, code revision `1d061fb4697e9e2f320bb2fbb9f6419b03fece05e46b1fd9298b182b5e8b1cb0`, retained on `measurement/swarm-5-water-look`. The final handoff adds results and pictures to that code. One pool, one pour and one floating crate, 40 by 40 cells, four substeps, 1920 by 1080 pixels. Timings use the shared GPU scheduler.

| Work, milliseconds | Direct3D 12 | Owned Vulkan |
|---|---:|---:|
| Added pool rendering, median of seven paired differences | 0.1083 | 0.1101 |
| Full range of paired differences | 0.0765..0.1592 | -0.2095..0.3725 |
| CPU fixed step including phys3, median of three | 0.0075 | 0.0072 |
| Record a liquid step with one pour arrival, median of three | 0.0621 | 0.0439 |
| Submit and wait for that liquid step, median of three | 0.0365 | 0.0316 |
| Submit and wait per whole rendered scene, median of three | 2.1218 | 1.9734 |

`cost` warms 180 rendered frames, then alternates seven pairs of the same scene with and without its pool, reversing pair order each time. Every interval records 16 draws in one list and subtracts an empty submission. One full draw after each plan switch fills fresh lighting tables; the measured picture receives its own liquid loan. The delta is the median of the seven paired differences, not a difference of independent medians. One Vulkan baseline ran longer and gave a negative delta; all seven samples are retained. The upper observed added-render cost was 0.3726 ms, below the 1 ms target.

`speed large` takes three samples after 60 warm frames. Each simulation sample is the median of five alternating empty-list/64-step pairs after 20 warm steps. Every step includes an arrival of 0.025/60 cubic metres over a 0.09 metre footprint; recording and submission have their matching empty interval subtracted. CPU samples warm a cloned pond for 720 further fixed steps and measure 240, including steady-state history eviction. Each render sample repeats eight draws with no new simulation orders. Simulation and rendering are separate. All submission-and-wait values are wall-clock intervals, not GPU timestamps; renderer recording is outside the render interval. The CPU fixed ranges were 0.0068..0.0098 ms and 0.0070..0.0073 ms; simulation submission ranges were 0.0363..0.0380 ms and 0.0309..0.0321 ms, respectively.

Both backends pass the four 120-step reference cases and the new 30-second mud/lava pours. The largest GPU/CPU height gap is 1.225e-5 metres. Rest is exact; one-second free fall differs by 1.164e-6 metres. Each long pour adds 0.75 cubic metres, stays at or below its 1 metre mouth, and has a largest final slope of 0.755 metres per metre. Its relative volume error is 6.757e-7 on both backends. Corner footprints and filled local footprints also retain their volume; converging face flows respect the ceiling.

The sustained-wake regression uses a 4 by 24 metre channel, half-metre cells and 0.9 metre calm depth. A body moves at 3.4 metres per second for 60 seconds, either reversing at the ends or driven one way and continuing to push against the end. Both then rest for five seconds. The CPU reference checks every tick; the GPU checks every simulated second against it. Direct3D 12 and owned Vulkan both stay within 5.967 cm of calm while driven and within 1.616 mm after resting. Their largest relative volume error is 7.771e-6; the largest CPU/GPU height difference across all quality cases is 6.259e-7 metres. Thresholds are 15 cm while driven, 1 cm after five seconds, and the existing relative volume tolerance of 2e-5. A further CPU case runs capped extreme body motion for three minutes. The earlier additive wake on main failed the minute-long channel cases despite conserving water. The changed wake uses the same dispatches and resources; appearance timing above remains a measurement of its explicitly named earlier revision.

Wake results were checked on code revision `bae0540917dfe11cbe5b555777307fce2693e07db0cc4d0957f2433f43d11aa9`, once per backend in D3D12 then Vulkan order, after the shader layout was regenerated. The liquid package and CPU example pass 29 tests. Four deliberate faults are caught: accumulated wake momentum, missing bottom drag, uncapped body speeds and invalid intervals. A silent recording of the newcomer island game completes its deliveries and beacon with the fixed solver. Full repository verification remains pending in CI; this wake checkpoint did not exercise browser pool rendering.

At 1080p, the four D3D12/owned-Vulkan image pairs have 45 water, 41 honey, 42 mud and 36 lava pixels beyond 6/255, out of 2,073,600 each. Largest channel differences are 17, 14, 13 and 14. All pass the repository limit of one in 1000 pixels. An empty liquid layer has identical pass lists and all 38,400 checked pixels on each backend, and adds no passes or GPU resources to a game that starts without pools.

The changed liquid package and CPU example pass 22 tests. Deliberately restoring single-cell deposition, losing overflow, removing slope relaxation, removing the incoming limit and showing foam before contact each fail their test. Earlier conservation, rest, gravity and history-allocation mutations were also caught. Full repository verification remains pending in CI. Native Direct3D 12 and owned Vulkan were exercised; those pool checks did not exercise browser rendering.

The solver uses the virtual-pipe height-field model with a shared-face outgoing limiter. No source was copied from Bones. Its full 3D APIC solver was read as design context.

Bones' full 3D solver is worth considering as a second visual solver for a game that needs sheets that overturn, liquid in caves or detailed solid boundaries. It would add particle-to-grid transfer, a pressure solve, signed distances and a new surface extractor, with much more state and a higher cost than a pool. It should keep this package's CPU authority and one-way body forces. Porting delayed GPU forces into gameplay would abandon repeatability; a game that needs authoritative 3D fluid would also need a deterministic CPU model, not just that port.
