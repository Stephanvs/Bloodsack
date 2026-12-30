# reference

The picture the renderer is measured against, and the ruler that measures it.

- A path tracer on the CPU. It draws fourteen small scenes with the renderer's own conventions.
- A comparison that turns two pictures into one number and a heat map.

This package has no capabilities. Files, threads and arguments belong to [`reference.cli`](../reference_cli). A renderer test can depend on this package with `caps: []`.

## From the command line

```sh
blood build reference.cli.main -o ref.exe
./ref.exe list
./ref.exe render all                         # 14 pictures in out/, about 40 s on 4 threads
./ref.exe render fence --samples 1024 --layers
./ref.exe compare out/fence.pfm mine.pfm --heat error.png
./ref.exe render mover --frames 8 --out ref  # then the same frames from the renderer
./ref.exe sequence ref/mover/full mine --motion ref/mover/motion --exposure 0.0035
./ref.exe export                             # every scene as JSON
./ref.exe quality                            # noise and furnace error, about 10 s
./ref.exe speed                              # rays per second, about 10 s
```

`blood run --release reference.cli.main -- render all` does the same without a separate build.

## From a test

```blood
let world = reference.World.build(reference.Subject.Fence.scene(0))?
let film = reference.render(world, reference.Options { width: 96, height: 64, samples: 256 })
let truth = film.picture(.Direct)
let score = reference.compare(truth, mine, .High)?
assert score.flip < 0.03
```

## Conventions

| Thing | Convention |
|---|---|
| Space | Metres, right-handed, `+Y` up, the camera looks along negative Z before it is turned |
| Pictures | Row 0 is the top. Linear Rec.709. Radiance in nits per channel |
| Pixel filter | A box one pixel wide for light. Guides and ambient occlusion look through the pixel's centre |
| Light units | Point and spot: candela. Sun: lux, facing it, above the air. Rectangle, ball, sky: nits |
| Distance falloff | `1 / d^2`, times `clamp(1 - (d / range)^4, 0, 1)^2` when `range` is above 0 |
| Spot falloff | `clamp((cos a - cos outer) / (cos inner - cos outer), 0, 1)^2` |
| Surface formula | At the top of [`material.blood`](material.blood), term for term, with the energy table in [`energy_table.blood`](energy_table.blood) |
| Depth | Metres along the view. `reversed_depth` gives the depth buffer's value for near 0.05 and far 10000 |
| Motion | Old place minus new place, as a share of the picture, from the top left |
| Ambient occlusion | The cosine-weighted share of the hemisphere that is open within a radius, with no falloff |
| Fog phase | Henyey-Greenstein. Air: Rayleigh, and Cornette-Shanks for haze |

## Layers

`Emission + DirectDiffuse + DirectSpecular + IndirectDiffuse + IndirectSpecular + Air = Full`.

Direct light comes from the scene's light list and is reflected once. Light from the sky and from glowing materials counts as indirect, because the renderer gathers it in its GI and reflection passes. `IndirectIrradiance` is what the renderer's diffuse GI buffer holds: irradiance over pi, before the surface colour.

Energy compensation is on by default. `Options.compensate` and `--plain` turn it off, which leaves the formula of the glTF 2.0 specification.

## Files

- `.pfm`, the portable float map: `PF`, width and height, `-1.0`, then 32-bit little-endian floats, bottom row first. Lossless.
- `.png`: 8-bit sRGB, for looking at. The scene's `exposure` multiplies the light, and nothing maps the tones.
- Scenes: JSON with `"format": "bloodsack.reference.scene"` and `"version": 1`. [`scene.blood`](scene.blood) documents each field. Lights, shapes and the sky carry a `kind`.

## The numbers

`compare` reports the mean FLIP error first. That is the number to climb. The 95th percentile and the worst 16 by 16 tile stand beside it, because a mean can hide a missing object.

A `.pfm` is compared by HDR-FLIP over the exposures the reference asks for. Two `.png` files are compared by standard FLIP. Both use 67 pixels per degree.

`sequence` reports `flicker`, the change of the error from frame to frame along the motion, and `ghost`, the share of the last frame that is left over. An exponential history with the weight 0.9 scores a ghost of 0.9.

Noise in the reference is part of every score. Compare two seeds first: a candidate cannot score below that.

## Baseline, 2026-12-30

Windows, 32 hardware threads shared with other work, so speeds are the medians of five runs in a quiet and in a busy minute. Quality does not depend on the machine.

| Measure | Value |
|---|---|
| Mean noise over all scenes, 96 by 64 at 16 samples, FLIP | 0.168 |
| Worst furnace error with compensation | -0.07 % |
| Worst furnace error of the plain glTF formula | -60.5 % |
| `cornell`, million rays per second, 1 thread and 4 threads | 1.0 to 1.5, and 2.6 to 6.1 |
| `dense`, million rays per second, 1 thread and 4 threads | 0.4 to 0.7, and 1.4 to 2.8 |
| `blood bench`, 1000 rays into the 96,000 triangles of `dense` | 0.9 ms |
| `blood bench`, one 16 by 16 tile of `cornell` at 4 samples | 4.3 to 5.7 ms |

## Sources

- FLIP: Andersson and others, 2020 and 2021. Constants follow the authors' code, https://github.com/NVlabs/flip, BSD 3-Clause.
- Random numbers: Philox4x32-10, Salmon and others, 2011. The test vectors are from Random123, https://github.com/DEShawResearch/random123.
- Surface: the glTF 2.0 specification, appendix B. Energy compensation: Turquin, 2019, and Kulla and Conty, 2017. Facet sampling: Heitz, 2018.
- Air: Hillaire, 2020. Its table's Mie absorption is replaced, as `Air` in `scene.blood` explains.
- Weighing colour channels in a medium: Miller, Georgiev and Jarosz, 2019.

The code is original. The scenes are made by code and use no files.
