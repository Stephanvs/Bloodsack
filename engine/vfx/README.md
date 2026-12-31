# vfx

Plays and draws the effects of `engine/fx` on the graphics card. A game describes effects as before. The card moves, sorts, lights and draws them.

## Use it

```blood
// Once. `stage` is where the game learns and plays its effects.
w.fx.stage.budget = 200000
let cards = vfx.Vfx.open(mut gpu, mut w.fx.stage)?

// Every frame, with the commands of that frame.
cards.play(mut gpu, mut c, mut w.fx.stage)?
cards.look(mut gpu, mut c, w.fx.stage, vfx.View.of(cx.scene.eye, 1920, 1080), vfx.Around {})?
// Draw the scene here.
cards.draw(mut gpu, mut c, picture, depth: .Some(depth))?
```

Nothing else changes. `stage.burst(blast, place)` and `fx.Playing.of(torch)` work as they do without a card.

- `play` runs the steps the stage has taken since the last call. Call it every frame.
- `look` makes the quads for one view, sorts them, and lists the lights that particles cast. Call it once for each view.
- `draw` puts the quads over the finished scene, in linear light. It fades them where they meet the scene. The depth is larger for what is closer.

An effect that gameplay reads belongs in a second stage that has no card. Both give the same particles.

A program that draws later than the game steps does not copy the stage. It keeps an `fx.Sheet`, which holds what a picture needs and no particles:

```blood
w.fx.stage.hand_over()
w.fx.stage.write_sheet(mut sheet)
// Later, without the world:
cards.play_orders(mut gpu, mut c, sheet, move orders)?
cards.look(mut gpu, mut c, sheet, view, light)?
```

`engine/scenery` does this for a game, so a game writes none of it.

## What there is

| For | Call |
|---|---|
| Light on smoke | `vfx.Around { sun, sun_color, shadow, sky, ground, lamps }` |
| Light in every pixel instead of once for each particle | `lit_by: .Pixel` in the style of `look` |
| Particles that light the scene | `cards.lamps()` after `look` |
| Smoke in a fog grid | `cards.smoke(mut gpu, mut c, vfx.FogGrid { .. })` for looks of `.Volume` |
| Bouncing off what the cameras see | `fx.scene(bounce: 0.4)` as a force, and `cards.see(mut gpu, mut c, view, depth)` in every picture when the solid things are drawn |
| Pictures of the game's own | `cards.pictures(mut gpu, images)`, then `fx.Sprite.Image(0)` |
| Solid particles | `cards.meshes(mut gpu, meshes)`, then `cards.draw_solids(..)` |
| A 2D game | `vfx.View.of_2d(camera)`, and `layer` in the effect's parameters |
| Sprites between effects | two looks and draws, with `highest: 5` and `lowest: 6` |
| Smooth motion between steps | `lag: (1.0 - scene.share) * fx.STEP` in the style |
| Far effects give way, hidden ones sleep | `stage.watch(view.sight())` before each step, or `stage.watch_all([one.sight(), two.sight()])` for a split screen |

## The same bits

The card gives every particle the bits that the processor gives it: number, age, place and speed. The tests compare them on Direct3D 12 and on Vulkan, for the whole library, every force and every shape, also when the budget is full. The shaders forbid the compiler to fuse a multiplication with an addition, and correct division and square root with whole numbers (`shaders/exact.slang`). Tested on an NVIDIA RTX 3090 only. Another card that rounds additions and multiplications as IEEE 754 says must agree too.

`fx.scene` is the exception. The processor does not know what the camera saw.

## Limits

| What | How many | What happens past it |
|---|---|---|
| Particles | `stage.budget` when the card opens | Births are refused and effects thin out by importance. It is never passed |
| Effects at once | `effects`, 512 | `play` fails and says so |
| Trails | `trails`, 16,384 | A particle lives without its trail |
| Quads in a picture | `quads` | The youngest are left out. `cards.quads` tells how many |
| Lights of particles | 256 | They merge. None of their light is lost |
| Lights that reach one cell of the view | 63 | The rest of that cell is left out |
| Smoke particles in a fog grid | 4,096 | The rest is left out |
| Solids of one model | 4,096 | The rest is left out |
| Emitters in an effect | 32 | `play` names the effect and says what to do |

## Smoke

Learn volume effects during setup. `Vfx.open` and later `play` prepare their pipelines when they first reach the card.
`scenery` and `air` also prepare an empty grid once, before the first burst. Unplayed effects draw no smoke and start no diagnostic readback.

`Style { smoke: vfx.ALL_CARDS }` shows `.Volume` as density-integrated balls when there is no fog grid. With a grid, set `Style.smoke` and
`FogGrid.ends` to the same pair of distances. Both split optical depth over that interval, so their combined transmission stays the same.
`FogGrid.view` keeps textures for each of the last eight cameras instead of making them again when differently sized views take turns.

`scenery.Scenery` connects this to `air.Outdoors` for a game. At this boundary it sets `FogGrid.weighted_shade` and calls
`air.Passes.prepare_smoke`, which sums sunlight weighed by smoke density before interpolation. The default `weighted_shade: false` keeps
the original meaning of `Smoke.glow.a`: the fraction of sunlight that gets through. With `true` it holds extinction times that fraction,
and the smoke-lighting shader divides by interpolated extinction. This stops empty cells from brightening far smoke.

`Vfx.smoke_problems` polls the number of block-list entries that found no room, without waiting. Call it before recording a new frame.
`scenery` adds those lines to `Renderer.problems`. A ball can touch many blocks, so this is a count of entries, not particles.
Cards retain their analytic chord extinction and wall clipping. Their illumination is projected once per view from the overlapping
smoke volume into a small 2D light map, so a bright puff does not ignore a dark neighbour. `Around.smoke` supplies the grid's mean sky
light and cloud shade. Sprite smoke and other lit particles retain their existing lighting; they do not sample that cloud map.
`Vfx.smoke_sources` reads original source densities and sun transmission for an independent CPU composition reference.
Fine detail stays in game smoke; its mean density is normalized and tested on both backends. `render.FogGrid.detail = 0` is for comparisons.

## Measure it

```sh
blood run --release vfx_check.main -- speed      # a million particles
blood run --release vfx_check.main -- quality    # against the processor and an exact sort
blood run --release vfx_check.main -- sheets DIR # every effect of the library
```

Add `vulkan` for the other backend.

## Build the shaders

`blood run tools/shaders/shaders.blood` compiles `shaders/`. The generated file must hold the bytes as constant arrays. As `Vec<u8>` literals, a release build does not finish in ten minutes.

## Sources

Harris, Sengupta and Owens, "Parallel prefix sum (scan) with CUDA" (2007), for the sums. McGuire and Bavoil, "Weighted blended order-independent transparency" (2013), for the cheap order. Hillaire, "Physically based and unified volumetric rendering in Frostbite" (2015), for the fog grid. Persson, "Graphics gems for games" (2011), for soft edges. The code is this package's own.
