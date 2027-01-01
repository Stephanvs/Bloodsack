<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: no-preference)" srcset="art/mascot/readme.webp">
    <img src="art/mascot/readme.png" width="840" alt="Bloodsack">
  </picture>
</h1>

<p align="center">An easy way to write 2D and 3D games in Blood.</p>

[![Engine checks](https://github.com/Stephanvs/Bloodsack/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Stephanvs/Bloodsack/actions/workflows/checks.yml)

Checks cover Linux tests, generated docs and compiler refusals, SDL and WebGPU with software Vulkan, and Windows tests without a card or window; Direct3D pictures, physical device loss and RTX baselines remain outside CI.

Bloodsack is a 2D and 3D game engine written in [Blood](https://blood-lang.org). Games are Blood source and assets, with no editor.

[Public website](https://bloodsack.pages.dev/)

## Make a game

In the root of this repository:

```sh
blood run sack_tool.main -- new ../my_game
cd ../my_game
blood run sack_tool.main -- run
blood run sack_tool.main -- check
```

The first line makes a small game that already runs, with a copy of the engine in it. The third one opens it in a window, on Windows or Linux, and the last one says whether it is in order. Then change `game/game.blood`, and read [`docs/guide.md`](docs/guide.md). [`tools/sack/README.md`](tools/sack/README.md) has every command, and says how to shorten them to `sack run`.

## Status

Games in 2D and 3D run with or without a window on Windows and Linux. [Linux setup](docs/linux.md) builds SDL once, without a system install. The engine is a set of packages around a core, and a game takes the ones that it needs: physics, animation, sound, menus, effects, a sky, light that bounces, navigation, levels. A game from `sack new` has a title, a pause, settings and an end from its first minute. Two things are not there yet: virtual geometry in the same picture as everything else, and real sockets for games over a network. [`docs/implementation-plan.md`](docs/implementation-plan.md) says for every part what works, what is missing and what comes next.

The design, with the options weighed for each decision and what the owner decided, is in [`docs/design/engine-design.md`](docs/design/engine-design.md).

## Layout

This repository is one Blood workspace that also holds the documentation and the website.

| Path | Contents |
|---|---|
| `workspace.blood` | The workspace root and the pinned compiler version |
| [`engine/sack/`](engine/sack/package.blood) ([list](docs/api.md)) | The engine package, in the namespace `sack` |
| [`engine/anim/`](engine/anim/package.blood) ([list](engine/anim/api.md)) | Animation for 2D and 3D: clips, skeletons, blending, state machines, inverse kinematics, sprites. A module in the namespace `anim` |
| [`engine/figure/`](engine/figure/package.blood) ([list](engine/figure/api.md)) | Characters from glTF files: a component names the clip, one call loads the files and one plays them. Namespace `figure` |
| [`engine/sound/`](engine/sound/package.blood) ([list](engine/sound/api.md)) | Sound mixed in Blood: voices, buses, effects, sound in space, music. A module in the namespace `sound` |
| [`engine/assets/`](engine/assets/package.blood) ([list](engine/assets/api.md)) | Loads glTF models, images, sounds and sprite sheets over many frames, and bakes them. Namespace `assets` |
| [`engine/bc/`](engine/bc/package.blood) ([list](engine/bc/api.md)), [`engine/png/`](engine/png/package.blood) ([list](engine/png/api.md)), [`engine/jpeg/`](engine/jpeg/package.blood) ([list](engine/jpeg/api.md)) | What `assets` stands on: pictures packed for the graphics card, and two readers that stop between rows, so that a large picture does not hold up a frame |
| [`engine/clusters/`](engine/clusters/package.blood) ([list](engine/clusters/api.md)) | Virtual geometry on the CPU: cuts a mesh into a hierarchy of clusters and picks the ones a view needs. Namespace `clusters` |
| [`engine/detail/`](engine/detail/package.blood) ([list](engine/detail/api.md)) | Makes simpler versions of a loaded model, for wherever it is far away. The bake and the window do it by themselves. Namespace `detail` |
| [`engine/fx/`](engine/fx/package.blood) ([list](engine/fx/api.md)) | Particle effects described as data, with a simulator and a library of 15 effects. A module in the namespace `fx` |
| [`engine/phys2/`](engine/phys2/package.blood) ([list](engine/phys2/api.md)) | 2D rigid bodies: a solver, joints, queries, and a character mover. A module in the namespace `phys2` |
| [`engine/nav/`](engine/nav/package.blood) ([list](engine/nav/api.md)) | Pathfinding on grids and meshes, crowds, steering, behaviour trees and senses. A module in the namespace `nav` |
| [`engine/phys3/`](engine/phys3/package.blood) ([list](engine/phys3/api.md)) | 3D rigid bodies: a solver, joints, triangle worlds, queries, and a character mover. A module in the namespace `phys3` |
| [`engine/soft/`](engine/soft/package.blood) ([list](engine/soft/api.md)) | Cloth, ropes, jelly and tyres, which bend, tear and push back on what they touch. A module in the namespace `soft` |
| [`engine/liquid/`](engine/liquid/package.blood) ([list](engine/liquid/api.md)) | Pools, continuous pours and floating bodies. Repeatable CPU volumes and buoyancy, visual GPU waves. Namespace `liquid` |
| [`engine/ground/`](engine/ground/package.blood) ([list](engine/ground/api.md)) | Terrain entities with levels of detail, culled chunks and near and far shadows. Drawing and physics use one placed origin. Namespace `ground` |
| [`engine/gpu/`](engine/gpu/package.blood) ([list](engine/gpu/api.md)) | The engine's own GPU contract, with a simulator for tests and a checker that explains each mistake. Namespace `gpu` |
| [`engine/rays/`](engine/rays/package.blood) ([list](engine/rays/api.md)) | One scene for rays, in compute shaders on any card: shadows, mirrors, bounced light. Namespace `rays` |
| [`engine/paths/`](engine/paths/package.blood) ([list](engine/paths/api.md)) | Path traced pictures while a game stands still, switched on with one line. Namespace `paths` |
| [`engine/render/`](engine/render/package.blood) ([list](engine/render/api.md)) | The renderer: 2D, 3D with materials, light, shadows and sky, and a list of passes that a game can add to. Namespace `render` |
| [`engine/glazes/`](engine/glazes/package.blood) ([list](engine/glazes/api.md)) | Custom sprite colour and glow from small Slang functions, with generated component fields. Namespace `glazes` |
| [`engine/light/`](engine/light/package.blood) ([list](engine/light/api.md)) | Light that follows whatever moves: many soft lamps, and light that bounces. Namespace `light` |
| [`engine/light2/`](engine/light2/package.blood) ([list](engine/light2/api.md)) | Light in flat games: lamps with soft shadows, and the dark between them. `platform.Native` has it. Namespace `light2` |
| [`engine/lens/`](engine/lens/package.blood) ([list](engine/lens/api.md)) | The camera of the 3D picture: smooth and steady edges, an exposure that adapts, glow, mirror images and film colours. Namespace `lens` |
| [`engine/platform/`](engine/platform/package.blood) ([list](engine/platform/api.md)) | The desktop backend for Windows: a window, input, the GPU and sound, through SDL3. It carries SDL 3.4.22 (zlib licence) in `vendor/` |
| [`engine/web/`](engine/web/package.blood) ([list](engine/web/api.md)) | Browser host: unchanged game hooks in wasm, input, fetch, saves and Web Audio. The engine's 2D renderer draws through WebGPU. [Build and proof](tools/web/README.md) |
| [`engine/wgpu/`](engine/wgpu/README.md) ([list](engine/wgpu/api.md)) | Experimental WebGPU backend. Loaded 2D pictures match Direct3D 12; 3D and browser integration are in progress. Namespace `wgpu` |
| [`engine/vulkan/`](engine/vulkan/README.md) ([list](engine/vulkan/api.md)) | The engine's own Vulkan backend, for a game that asks for it. It saves time on the processor, and it is not the default, because it has not run under the validation layer yet. Namespace `vulkan` |
| [`engine/cine/`](engine/cine/package.blood) ([list](engine/cine/api.md)) | Cameras for 2D and 3D, blends, shake, and cutscenes written as text. A module in the namespace `cine` |
| [`engine/replay/`](engine/replay/package.blood) ([list](engine/replay/api.md)) | Records a run, plays it again exactly, and compares two runs. Namespace `replay` |
| [`engine/worlds/`](engine/worlds/package.blood) ([list](engine/worlds/api.md)) | Levels as text, tile maps, terrain, generated layouts and streaming. A module in the namespace `worlds` |
| [`engine/vgeo/`](engine/vgeo/package.blood) ([list](engine/vgeo/api.md)) | Draws virtual geometry on the GPU, for scenes of hundreds of millions of triangles. Namespace `vgeo` |
| [`engine/net/`](engine/net/package.blood) ([list](engine/net/api.md)) | Multiplayer: shared components, a server with prediction, rollback for two to four players, and a simulated network. Namespace `net` |
| [`engine/air/`](engine/air/package.blood) ([list](engine/air/api.md)) | A real sky for any 3D game, as the layer `air.Outdoors`: sun, moon, stars, clouds, haze, and fog with the light of the sun and of lamps. `cx.scene.day(19.5)` says the hour. Namespace `air` |
| [`engine/vfx/`](engine/vfx/package.blood) ([list](engine/vfx/api.md)) | Runs and draws the effects of `engine/fx` on the GPU, with light and smoke. Namespace `vfx` |
| [`engine/scenery/`](engine/scenery/package.blood) ([list](engine/scenery/api.md)) | Draws what a game has besides models and sprites in the same frame. For now that is its effects from `engine/fx`. Namespace `scenery` |
| [`engine/vorbis/`](engine/vorbis/package.blood) ([list](engine/vorbis/api.md)) | Decodes OGG Vorbis in pure Blood. Namespace `vorbis` |
| [`engine/profile/`](engine/profile/package.blood) ([list](engine/profile/api.md)) | Adds up what each system costs in time and memory, for `sack profile` and `sack run --profile`. Namespace `profile` |
| [`engine/headless/`](engine/headless/package.blood) ([list](engine/headless/api.md)) | Plays a game without a window, on any system, with random input or a recording. Namespace `headless` |
| [`engine/play/`](engine/play/package.blood) ([list](engine/play/api.md)) | Plays a level by itself, for `sack play`: whether it can be finished, where players get stuck, and what nobody ever reached. Namespace `play` |
| [`engine/shot/`](engine/shot/package.blood) ([list](engine/shot/api.md)) | A picture of a game without a graphics card and without a window, for `sack shot` and for tests that keep one. Namespace `shot` |
| [`engine/inspect/`](engine/inspect/package.blood) ([list](engine/inspect/api.md)) | Looks into a running game, for `sack run --inspect`: a thing with its values and the systems that change it, stop, step and going back. [`inspect.png`](docs/pictures/inspect.png) shows it. Namespace `inspect` |
| [`engine/gui/`](engine/gui/package.blood) ([list](engine/gui/api.md)) | Menus and displays: layout, widgets, text in many scripts, gamepad focus, themes and translations. It carries the fonts Inter and Noto Sans Hebrew (OFL 1.1). Namespace `gui` |
| [`engine/pages/`](engine/pages/package.blood) ([list](engine/pages/api.md)) | The pages around a game: loading, title, pause, settings and the end, with their words in 12 languages. Namespace `pages` |
| [`engine/voice/`](engine/voice/package.blood) ([list](engine/voice/api.md)) | The Windows menu voice, which writes samples into memory and never opens a sound device |
| [`engine/screen/`](engine/screen/package.blood) ([list](engine/screen/api.md)) | Draws the menus of `gui` over the game, with one layer in `main` |
| `engine/refusals/` | Game code the compiler must refuse, checked by `engine/refusals.sh` |
| `engine/render-refusals/` | The same for code that uses the GPU contract and the renderer, checked by `engine/render-refusals.sh` |
| `examples/swarm/` | Swarm, the 2D reference game, with its tests and a benchmark |
| `examples/viewer/` | A 3D viewer with a model, a light, and a moving camera |
| `examples/moving/` | A module for things that move. A module is a library package that owns its component storage |
| `examples/harm/` | A second module, for health and damage |
| `examples/edit_check/` | Every component of the engine, each field changed once as `sack run --inspect` does it |
| `examples/rocks/` | A small game composed of those two modules, with its tests |
| `examples/rounds/` | The same modules in a game with a menu, rounds and a result. It shows game states and events |
| `examples/anim_check/`, `examples/anim_check_cli/` | A headless character and a sprite that exercise `engine/anim`. `anim_check.cli.main` prints the quality measures |
| `examples/sound_check/` | Writes WAV files of a small harbour scene made with `engine/sound`, and prints the quality measures |
| `examples/stroll/` | The shortest game with a character from a downloaded file. `engine/figure` does the work. `blood run --release stroll.cli.main` opens it |
| `examples/caves/` | A bat flies through a cave while the next one is dug in the background, with `sack.Jobs`. `blood run --release caves.cli.main` opens it |
| `examples/asset_check/` | Lists which glTF features `engine/assets` covers, each with a check. The comment in [`engine/assets/package.blood`](engine/assets/package.blood) shows how a game loads and ships its files |
| `examples/swap/` | A character whose picture, material, mesh and clip are replaced on the disk while the game shows it. `blood run --release swap.cli.main` does it and saves a picture before and after each |
| `examples/asset_card/`, `examples/stream_check/` | Assets on a real graphics card, and a flight over 1 GB of pictures and models with 256 MB for everything: `blood run --release asset_check.stream.main` |
| `examples/clusters_check/`, `examples/clusters_check_cli/` | Builds test meshes and prints the quality and speed of `engine/clusters` |
| `examples/levels_check/` | Walks toward a rock, a crate, a fence, a character and seven other things, and checks that nobody sees their simpler versions change, however small a line, a sign or a border on them is. [`jar.png`](examples/levels_check/pictures/jar.png) shows them beside the whole one |
| `examples/fx_check/` | Draws every effect of the library into pictures. [`sheets/library.png`](examples/fx_check/sheets/library.png) shows them all |
| `examples/phys2_check/` | A small physics game, and the scenes that measure `engine/phys2` |
| `examples/hopper/` | A platformer in metres on `engine/phys2`: lifts, one-way ledges, coins, spikes, the pages of `engine/pages`, and its level in a file. [`pictures/hopper.png`](examples/hopper/pictures/hopper.png) shows it |
| `examples/geese/` | A small game for one to four in one picture, to copy from: `camera.hold` shows everybody, `stay_in` ends the picture where the field does, and dots point at whoever is too far away. [`geese.png`](examples/geese/pictures/geese.png) shows it |
| `examples/moles/` | A small game for one to four with a split window, to copy from: a part, a camera and a score for each, and a beetle that whoever is near hears humming in the earth. [`moles.png`](examples/moles/pictures/moles.png) shows it |
| `examples/skates/` | The same in 3D, for two to four: a camera for each, and a name over whoever has the lantern. [`skates.png`](examples/skates/pictures/skates.png) shows it |
| `examples/magpies/` | A game for two to four people at one screen, to copy from: joining, a colour and a hint for each, rumble for one, a score. [`magpies.png`](examples/magpies/pictures/magpies.png) shows it |
| `examples/nav_check/` | Guards that patrol and chase a thief, and the measures of `engine/nav` |
| `examples/rays_check/` | Compares rays with a search through every triangle and with what the renderer draws, and measures them |
| `examples/paths_check/` | A small game with path tracing. Compares its light with sums by hand and with the reference path tracer, and measures it |
| `examples/phys3_check/` | A small 3D physics game, and the scenes that measure `engine/phys3` |
| `examples/wgpu_check/` | Holds the WebGPU backend to Direct3D 12 with scenes of the other examples |
| `examples/soft_check/` | A flag, a crate on a rope and a hero with a cape, and the measures of `engine/soft`. [`pictures/soft.png`](examples/soft_check/pictures/soft.png) shows them |
| `examples/liquid_check/` | A pool, a pour and a floating crate. Compares solver answers and backend pictures, and measures their cost. [`pictures/pool.png`](examples/liquid_check/pictures/pool.png) shows it |
| `examples/gallery/`, `examples/gallery_cli/` | Draws the renderer's test scenes, scores them against the path tracer, measures them, and adds passes of its own |
| `examples/gpu_check/` | What every backend of `engine/gpu` must do on a real card: draw, count, copy and read back |
| `examples/first_light/`, `examples/first_light_cli/` | A small program that draws with the GPU, and Swarm in a window |
| `tools/shaders/` | Compiles the Slang shaders of every package for Direct3D 12 and Vulkan, and writes them into the package. Building a game does not need it |
| `examples/cine_check/` | Camera rides and a cutscene, drawn as picture strips and measured |
| `examples/front_check/` | Holds the engine to one front: characters, walkers, cars, lamps, ears and voices that look at a place all face it |
| `examples/worlds_check/` | Draws and measures terrain, tile maps, a dungeon and a streamed world made with `engine/worlds` |
| `examples/vgeo_check/`, `examples/vgeo_check_cli/` | Flies through a canyon of 842 million triangles, a forest and a crowd, and measures time and quality. [`sheets/flight.png`](examples/vgeo_check/sheets/flight.png), [`sheets/forest.png`](examples/vgeo_check/sheets/forest.png) and [`sheets/crowd.png`](examples/vgeo_check/sheets/crowd.png) show them |
| `examples/net_check/` | A small online game played by scripted players, and the measures of `engine/net` |
| `examples/air_check/` | Draws and measures skies, fog and clouds. [`sheets/day.png`](examples/air_check/sheets/day.png) shows a day |
| `examples/sky_check/` | The sky in the renderer's frame, and what it costs: [`day.png`](examples/sky_check/pictures/day.png), a [`room.png`](examples/sky_check/pictures/room.png) in the morning and a [`street.png`](examples/sky_check/pictures/street.png) in fog |
| `examples/light_check/` | Compares the light of `engine/light` with the path tracer. `clouds` finds faint stains on smooth walls, which no mean over a picture shows, in steps of a display with 255 of them, and `crawl` says whether they move |
| `examples/views_check/` | Several cameras in one picture, such as the parts of two or four players: [`yard.png`](examples/views_check/pictures/yard.png). It holds that each sees what it would see alone, and measures what they cost |
| `examples/lens_check/` | Compares the camera of `engine/lens` with supersampled pictures, and measures each of its passes |
| `examples/whole_check/` | The picture with every layer that a game has, against the path tracer, in nine scenes. It prints where the picture is farthest off and which layer to look at. Run it before you hand over a change to a shader |
| `examples/sum_check/` | One number for all that the renderer sends to the card, for eleven scenes with every layer. The same numbers before and after a change prove that it changes no picture. It needs no card |
| `examples/vfx_check/` | Compares GPU effects with the CPU and measures a million particles. [`sheets/library.png`](examples/vfx_check/sheets/library.png) shows every effect, and [`sheets/porch.png`](examples/vfx_check/sheets/porch.png) rain and sparks that bounce off a house |
| `examples/harbour/` | A harbour at night in 3D: models with shadows, lamps, music, sounds, actions and a save, all loaded from files |
| `examples/saltglass/` | The largest example, an action game with 59 component types, a boss, a shop and saves. It shows how a big game is split into modules |
| `examples/saltglass_fight/`, `examples/saltglass_level/`, `examples/saltglass_play/` | Its damage module, its levels, and a program that lets a bot play it |
| `examples/walkers/` | An imported character that walks over ground, slopes and stairs with its feet planted |
| `examples/gui_check/` | A main menu, settings, an inventory and a score display. [`pictures/screens.png`](examples/gui_check/pictures/screens.png) shows them in each theme |
| `tools/speed/` | Compares the ways to a graphics card, Direct3D 12 and Vulkan through SDL and the engine's own Vulkan backend, scene by scene and in turns |
| `tools/design/` | Prints Swarm's components, its kinds of entity, its systems with what each reads, writes and spawns, one entity's view, and the state as JSON |
| `tools/reference/`, `tools/reference_cli/` | A path tracer with test scenes, and a tool that scores a picture against its result. The renderer is measured with it |
| `tools/sack/` | The command line: makes, runs, checks and packs a game |
| `tools/core/` | Checks for people who work on the engine's core: that `sack check` finds what it should, that every example starts, that the tests notice a broken engine, and how many cycles a step takes |
| `docs/guide.md` | How to write a game, in short programs. Start here |
| [`docs/changes.md`](docs/changes.md) | What to look at in a game of your own after an update of the engine |
| [`docs/api.md`](docs/api.md) | All packages in one table, each with its list of public types and functions, and the list of `sack` itself. `python3 docs/api.py` writes the lists from the source |
| `docs/design/` | Design documents, the earlier API sketches, and research notes |
| `website/` | The public site and its Cloudflare Pages build settings |

## Check the repository

You need the `blood` compiler, version 0.0.27. The full gate also needs `python3`.

```sh
blood check
blood test
sh docs/design/verify.sh
```

On Linux and macOS, `blood` fetches the version that a repository pins. On Windows, put it beside the version that you have, once:

```powershell
irm https://raw.githubusercontent.com/anomalyco/blood/HEAD/tools/install/install.ps1 -OutFile install.ps1
pwsh -File install.ps1 -Version 0.0.27 -InstallRoot "$env:LOCALAPPDATA\Blood\toolchains\v0.0.27" -NoPathUpdate
```

`blood` then uses 0.0.27 here, and your other projects keep their version. If you have no Blood yet, leave out `-InstallRoot` with its folder, and `-NoPathUpdate`.

## Ask the engine about a game

```sh
blood run design.main -- 30 0
```

This prints Swarm's design, the view of entity 0, and the state at fixed step 30.

## Play the example game

```sh
blood run first_light.cli.swarm.main
```

This opens Swarm in a window, on Windows.
