# Last light

Carry driftwood to three island beacons and keep them burning together before
the three-minute crossing ends. Rain drains their fuel faster. The island has
two hills, a shallow pool, a moving sea, changing daylight and learned effects.
The title remembers your best successful crossing.

```sh
sack run examples/last_light
sack build examples/last_light --web
```

Serve `build/web/last_light` over HTTP. The same game source and rendering
loans build for desktop and browser.

| Action | Keyboard / mouse | Standard pad | Touch |
|---|---|---|---|
| Walk | WASD or arrows | Left stick | Left stick |
| Lift wood / feed nearby beacon | E or left click | South / A | Lift |
| Throw | Q or right click | West / X | Throw |
| Jump | Space | North / Y | Jump |
| Pause | Escape | Start | Page control |

The game began as [a newcomer's first 3D game](../../docs/design/trials/newcomer-3d.md),
written with the guide alone. It has no asset files: terrain, geometry and effects are procedural. The four short sounds
use the engine's synthesized `sack/click`, `sack/boom`, `sack/hit` and
`sack/jump`. Engine fonts keep their existing notices. No external textures,
models, recordings or music were added. The migration replaces the old mesh
helper with `sack.draw_meshes` and the sea box with `liquid.Sea`; it adds no
browser-only game lines.

The twelve headless tests cover the crossing, rain, water, carrying,
pause, replay and save. `pictures.blood` is a silent hidden-window diagnostic
for matching staged day, rain, dusk and night scenes. Its `--measure` option
selects NativeVulkan only for hardware timestamps; ordinary play still uses
the desktop backend chosen by the engine. `body_cost.blood` is a
CPU-only gathering experiment, separate from the whole-frame measurements.

The [browser report](../../docs/design/research/last-light-browser.md) records
input, recovery, picture comparisons, delivery sizes and measurement limits.
