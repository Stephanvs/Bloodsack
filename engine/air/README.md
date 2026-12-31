# air

The sky and everything in it: the atmosphere of a planet from the ground to space, the sun, the moon and the stars, haze over distance, fog with light shafts, and clouds. The time of day and the weather are a few numbers with good defaults.

A game needs two lines. The layer goes into `main`:

```blood
provide { platform.Native, light.Dynamic(light.Options {}), air.Outdoors(air.Options {}), platform.Desktop(options) } { sack.run<MyGame>()? }
```

And `draw` says what time it is:

```blood
cx.scene.day(19.5)              // half past seven in the evening
```

The sun of this sky then lights the scene and throws its shadows, and at night the moon does. The light from all around, the haze, the clouds and the exposure follow the hour.

## The weather

`day` comes first, and single fields of the sky after it:

```blood
cx.scene.day(6.5, sack.Almanac { latitude: 60.0, date: 100.0 })
cx.scene.sky.fog = 0.4
cx.scene.sky.fog_height = 15.0
cx.scene.sky.clouds = 0.6
```

`sack.Sky` has the numbers of the weather, and `sack.Almanac` the place on Earth, the day of the year, the moon, and how dark a night is. A number that cannot be drawn with is a line in `Renderer.problems`, and so is a new `Sky` or a second sun after `day`.

While the camera is in a room without windows, set `cx.scene.sky.open = 0.02`. The camera then adapts to the lamps in there.

## A clock, and mist at a place

A game whose rules ask for the hour keeps it in its world, with an `air.Part`:

```blood
w.air.weather = air.golden_hour()                    // in `setup`
w.air.clock.hours_a_minute = 0.5
air.System_for_pass_time(mut w.air, mut cx)          // in `fixed_update`
w.air.show(w.transform, mut cx.scene)                // in `draw`, in the place of `cx.scene.day(..)`
```

`w.air.turn_to(air.storm(), 60.0)` lets a storm come up in a minute. The presets are `clear_noon`, `golden_hour`, `overcast`, `storm`, `misty_morning` and `moonlit_night`. An entity with `air.Mist` has fog around it: a ball at `soft: 1.0`, and a box that fills a cellar at `soft: 0.0`. The lamps of the scene shine into it by themselves.

[`package.blood`](package.blood) says what all of this costs, and `blood run --release sky_check.main -- hours DIR` draws it.

## Without the engine's renderer

Everything from here on is for tools and for renderers of your own. A game does not need it.

Fog shader variants, including smoke variants, bind the far sun array with a comparison sampler after `solid`: slot 8 with `LISTED`, or slot 6 without it. Their `Shadows` uniform has 156 floats. `air.Outdoors` supplies `Frame.far_shadow()` and `Frame.shadow_numbers()`; a standalone `Air` may leave the far maps absent.

```blood
let sky = air.Air.open(mut gpu, 1920, 1080)?
// Each frame:
let view = air.View.looking(eye, target, width: 1920, height: 1080)
let frame = sky.frame(air.Scene { view, weather: air.golden_hour(), seconds })?
let c = gpu.commands()?
sky.begin(gpu, mut c, frame)
draw_my_things(mut c, view.to_clip(), frame.daylight, frame.exposure, solid, depth)
sky.finish(mut c, frame, solid, depth, picture)
c.submit()?
// At the end, before the GPU closes:
sky.close(gpu)
```

- `solid` and `picture` are `.Rgba16Float` textures in linear light, and `depth` is `.Depth32`. All have the size of the picture, and `solid` and `depth` need `sampled` and `target`.
- Clear `depth` to 0 and test with `.GreaterEqual`. That is the engine's reversed depth, and `view.to_clip()` fits it. Set `reversed: false` in the view for ordinary depth.
- Multiply the light in `solid` by `frame.exposure`. Tone mapping comes after `picture`.
- `sky.frame` is the only call each frame that can fail. It names what is wrong with a number and what it may be. It also reports a forgotten `finish` and textures of the wrong size.

### Light your things

`frame.daylight` has all a renderer needs.

```blood
let direct = day.lux.scale(facing_the_light * shadow * 0.31831)
let around = day.ambient.on(normal)
let shown = albedo.mul(direct.add(around)).scale(day.exposure)
```

`day.toward` is the sun by day and the moon by night. Point the shadow map along it. `day.ambient` holds nine numbers for each colour, for a shader too. The shadows of the clouds are in the texture `sky.clouds.shade`, and `cloud_shadow` in `shaders/air.slang` reads it.

### The weather in numbers

```blood
let evening = air.Weather { hour: 19.5, clouds: 0.5 }
let mist = air.Weather { fog: 0.4, fog_height: 20.0, ..air.golden_hour() }
```

| Number | Meaning |
|---|---|
| `hour`, `day`, `latitude`, `moon` | Where the sun, the moon and the stars are |
| `turbidity` | 1 is pure gas, 2 a clear day, 10 thick haze |
| `fog`, `fog_height`, `fog_base` | Fog on the ground. 0.3 hides hills and 1 hides your feet |
| `clouds`, `storm`, `wind` | Cover from 0 to 1, from fair weather to thunderclouds |

`Scene` takes more: lamps that shine into the fog, bodies of fog and smoke, a shadow map for light shafts, another planet such as `air.Planet.mars()`, how far the wind has come, and `cut: true` for a frame when the camera jumps. Smoke from particles goes in as plain data: `air.Body.puff(pos, radius, density, color)` for each puff.

A window that changes its size needs `sky.fit(mut gpu, width, height)` before `frame`. It makes only those textures anew that go with the size.

### See-through things

Draw them after `finish`, over `picture`. Include `shaders/air.slang` and pass your colour through `through_air`, which puts the haze and the fog before it. `sky.sheets()` gives its four textures in order, and `frame.numbers` is its uniform. `examples/air_check/shaders/glass.slang` is a complete example. Clouds before a see-through thing are not in it.

### Shadow maps

`air.Shadow` takes one flat depth texture, smaller nearer to the light, and up to four matrices that each map the world onto their part of it. `air.to_map` makes one from the clip matrix the map was drawn with.

## What it does not do

- Haze takes no shadows from hills. Only clouds, and the shadow map within `fog_reach`, throw shafts.
- Lamps throw shadows into the fog with the layer `light.Dynamic`, or when `Scene.listed` has their shadow maps. Without either they shine through walls.
- Fog dims the sun by the height of what it shines on. The light from all around is the same everywhere: the one at the foot of the fog. So a hill that stands out of thick fog gets a little more of it than it should.
- Fog beyond `fog_reach` is height fog only.
- Light that bounces inside clouds is an approximation with four terms.
- For a turbidity of 2 the brightness of the sky is off by 3 percent on average and by 13 at worst, from noon to sunset. Along the horizon alone it is about 10 percent on average and 23 at worst, and with a high sun it is too bright there. Finer tables do not change that. It is the limit of the method, which takes light that has bounced many times to come from everywhere.
- A change of `turbidity` or of the planet shows after about half a second, because its tables are built a row a frame. A `cut` builds them at once, which takes some tens of milliseconds.

## How it is built

The pure part (`planet`, `tables`, `light`, `weather`, `fog`) needs no GPU. `passes.blood` holds each pass as a plain function of named textures, for a render graph.

| Pass | Writes |
|---|---|
| `planet` | What gets through the air (256 by 64) and light scattered again (32 by 32), when the planet changes |
| `cloud_shade` | The shadows of the clouds on the ground (512 by 512, 24 km wide) |
| `sky`, `haze` | The sky around the eye (256 by 256), and the haze before it (64 by 64 by 48) |
| `cloud_trace`, `cloud_keep` | Clouds at a quarter of the size in each direction, built up to half over four frames |
| `fog` | A grid of an eighth of the size by 64 slices |
| `compose` | The finished picture |

`Frame.build` and `Frame` in `shaders/air.slang` hold the same numbers in the same order. Change both together.

## Pictures

[`examples/air_check/sheets`](../../examples/air_check/sheets) holds a day in twelve frames, the presets, clouds at three covers, light through a window, lamps in fog, the night sky and the planet from space.

## Measure it

From the workspace root:

```sh
blood run --release air_check.main -- quality     # errors, flicker, ghosts and bands, with one score
blood run --release air_check.main -- speed       # GPU time of each pass at 2560 by 1440
blood run --release air_check.main -- pictures out day
blood bench engine/air                            # the CPU side
```

Set `AIR_BACKEND=vulkan` for the other backend.

## Smoke from effects

With `scenery.Scenery`, `.Volume` effects join this view's fog grid before `air fog`. The grid and the far cards share cloud shade,
mean sky light and one smoke-scattering law. Mist keeps its own phase law. A frame without volume smoke uses exactly the original shaders;
the two extra lighting pipelines are made only when smoke first appears.

A pass that supplies its own smoke can call `Passes.prepare_smoke` before recording the frame, and supply sunlight weighed by extinction
in `Smoke.glow.a`, as `vfx.FogGrid { weighted_shade: true }` writes it. The original fog pipelines still accept unweighted sunlight.
Smoke does not cast a shadow on the ground.

## Sources

- Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique", 2020.
- Bruneton and Neyret, "Precomputed Atmospheric Scattering", 2008, and Bruneton's implementation of 2017 (BSD-3-Clause) for constants and spectra.
- Nakajima and Tanaka, 1988, and Wiscombe, 1977, for light that dust sends almost straight on.
- Wronski, "Volumetric Fog", 2014. Hillaire, "Physically Based and Unified Volumetric Rendering in Frostbite", 2015.
- Schneider, "The Real-time Volumetric Cloudscapes of Horizon Zero Dawn", 2015. Wrenninge, Kulla and Lundqvist, "Oz: The Great and Volumetric", 2013.
- Ramamoorthi and Hanrahan, "An Efficient Representation for Irradiance Environment Maps", 2001.

The code is original.
