# First-use frame audit

Build with `blood build first_use.main -o .scratch/first_use.exe`. Run from the workspace root:

```text
.scratch/first_use.exe dx core 1
.scratch/first_use.exe vk lens 1
.scratch/first_use.exe native other 1
.scratch/first_use.exe dx vfx 1
.scratch/first_use.exe dx glass 3
```

The backends are SDL Direct3D 12 (`dx`), SDL Vulkan (`vk`) and the engine's native Vulkan (`native`). Groups are `core`, `lens`, `other` and `vfx`; one case name is accepted too. Each output line is a JSON measurement, suitable for saving and ranking in a report.

Each case opens a fresh device and renderer, registers its small procedural assets, then draws sixty frames of a game-like scene. Frame 60 introduces one feature. The tool records its complete CPU-to-GPU-wait interval, its recording time, and thirty following frames. The baseline and subsequent costs are the medians of thirty frames. `largest_ms` and `largest_frame` retain delayed stalls. Pipeline creations after the first feature frame are retained separately in `events`.

`Count` wraps the driver and records each graphics or compute pipeline name and the time spent in its creation call. The standard renderer is provided again above that wrapper, so its driver calls are observed too. Merely wrapping `platform.Plain` leaves the earlier renderer's captured driver below the counter. Taking the audit and writing JSON are outside the measured interval.

`startup_ms` is renderer/assets setup plus its first baseline frame; `startup_pipelines` includes all creations in the sixty baseline frames. Comparing a layer present at startup with the corresponding case that activates it later shows where its cost lands. Pipeline objects are fresh in every case. The vendor driver's private code cache is retained, so this is not a measurement with a cleared driver cache. Record first observations as well as repeated medians.

Core cases cover glass, skinning, cut-outs, fading, a far caster, the first shadowed lamp under an already provided dynamic-light layer, activation of that layer, render-target resizing and an actual hidden-window resize. The far case can create its pipelines a few frames after the caster appears; the delayed events matter there. Bent and cut-out variants can already have been made with the baseline's ordinary solid pipelines.

Lens cases start with a plain look and antialiasing off, then enable each structural effect or a group of shared grading controls. The sharpening case has temporal antialiasing before and after the change. These controls share shaders: a changed uniform need not create another pipeline.

Other cases cover the liquid layer, 2D lamps, a first diffuse bounce after direct 2D lamps are warm, a real `screen.Screen` menu, the public `screen.Painter` caption compositor with a game image and text, and activation of `paths.Traced`. The caption case exercises the painter used by the desktop host; it does not play a sound or enter the host's private caption-history code.

VFX cases cover every non-volume look, per-pixel lighting and scene collisions through the public VFX API. They introduce the first effect after sixty frames without one. A correctly formatted Rgba16Float intermediate uses the engine's ordinary VFX pipeline formats; copies to and from it are present during the baseline too. The solid look also registers its tiny mesh in the first effect frame. The particle-light case builds the VFX lamp list; it does not add another dynamic-light layer. Volume/smoke belongs to its separate repair and is excluded here.

The program creates no visible window, never opens audio, and closes its own devices. The window-resize case uses a hidden window with vsync off. GPU timing runs must use the team's scheduler. No preparation or cache cure is implemented by this tool.

`measure.py EXE GROUP --rounds 3` repeats a group on all three backends, rotates backend order between rounds, and saves raw records plus `GROUP-all.json` under `.scratch/first-use`. Run that whole command through the GPU scheduler. `summarize.py` accepts the four combined JSON files, with `--csv FILE --table FILE` and optional `--chart FILE`; it ranks features by their slowest backend median, retains first-frame ranges and delayed events, and writes a complete comparison. The measured report and its cache limitations are in `docs/design/research/first-use.md`.
