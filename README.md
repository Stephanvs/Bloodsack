<h1 align="center">
  <picture>
    <source media="(prefers-reduced-motion: no-preference)" srcset="art/mascot/readme.webp">
    <img src="art/mascot/readme.png" width="840" alt="Bloodsack">
  </picture>
</h1>

<p align="center">An easy way to write 2D and 3D games in Blood.</p>

Bloodsack is a 2D and 3D game engine written in [Blood](https://blood-lang.org). Games are Blood source and assets, with no editor.

[Public website](https://bloodsack.pages.dev/)

## Status

The engine's core exists. It is an entity component system in the package `sack`, with a headless runner, four example games, two example modules, and a tool that prints a game's design. The package `platform` opens a window on Windows. The package `render` draws what is in it: 2D games, and 3D scenes with materials, lamps, a sun with shadows, and a sky. Virtual geometry, air and GPU effects run on the same GPU contract. They do not share one frame with the renderer yet.

The design, with the options weighed for each decision and what the owner decided, is in [`docs/design/engine-design.md`](docs/design/engine-design.md).

## Layout

This repository is one Blood workspace that also holds the documentation and the website.

| Path | Contents |
|---|---|
| `workspace.blood` | The workspace root and the pinned compiler version |
| `engine/sack/` | The engine package, in the namespace `sack` |
| `engine/anim/` | Animation for 2D and 3D: clips, skeletons, blending, state machines, inverse kinematics, sprites. A module in the namespace `anim` |
| `engine/sound/` | Sound mixed in Blood: voices, buses, effects, sound in space, music. A module in the namespace `sound` |
| `engine/assets/` | Loads glTF models, images, sounds and sprite sheets over many frames, and bakes them. Namespace `assets` |
| `engine/bc/`, `engine/png/`, `engine/jpeg/` | What `assets` stands on: pictures packed for the graphics card, and two readers that stop between rows, so that a large picture does not hold up a frame |
| `engine/clusters/` | Virtual geometry on the CPU: cuts a mesh into a hierarchy of clusters and picks the ones a view needs. Namespace `clusters` |
| `engine/fx/` | Particle effects described as data, with a simulator and a library of 15 effects. A module in the namespace `fx` |
| `engine/phys2/` | 2D rigid bodies: a solver, joints, queries, and a character mover. A module in the namespace `phys2` |
| `engine/nav/` | Pathfinding on grids and meshes, crowds, steering, behaviour trees and senses. A module in the namespace `nav` |
| `engine/phys3/` | 3D rigid bodies: a solver, joints, triangle worlds, queries, and a character mover. A module in the namespace `phys3` |
| `engine/soft/` | Cloth, ropes, jelly and tyres, which bend, tear and push back on what they touch. A module in the namespace `soft` |
| `engine/gpu/` | The engine's own GPU contract, with a simulator for tests and a checker that explains each mistake. Namespace `gpu` |
| `engine/rays/` | One scene for rays, in compute shaders on any card: shadows, mirrors, bounced light. Namespace `rays` |
| `engine/render/` | The renderer: 2D, 3D with materials, light, shadows and sky, and a list of passes that a game can add to. Namespace `render` |
| `engine/lens/` | The camera of the 3D picture: smooth and steady edges, an exposure that adapts, glow, mirror images and film colours. Namespace `lens` |
| `engine/platform/` | The desktop backend for Windows: a window, input, the GPU and sound, through SDL3. It carries SDL 3.4.22 (zlib licence) in `vendor/` |
| `engine/cine/` | Cameras for 2D and 3D, blends, shake, and cutscenes written as text. A module in the namespace `cine` |
| `engine/replay/` | Records a run, plays it again exactly, and compares two runs. Namespace `replay` |
| `engine/worlds/` | Levels as text, tile maps, terrain, generated layouts and streaming. A module in the namespace `worlds` |
| `engine/vgeo/` | Draws virtual geometry on the GPU, for scenes of hundreds of millions of triangles. Namespace `vgeo` |
| `engine/net/` | Multiplayer: shared components, a server with prediction, rollback for two to four players, and a simulated network. Namespace `net` |
| `engine/air/` | The sky of a planet, haze, volumetric fog with light shafts, and clouds, on the GPU. A module in the namespace `air` |
| `engine/vfx/` | Runs and draws the effects of `engine/fx` on the GPU, with light and smoke. Namespace `vfx` |
| `engine/scenery/` | Draws what a game has besides models and sprites in the same frame. For now that is its effects from `engine/fx`. Namespace `scenery` |
| `engine/vorbis/` | Decodes OGG Vorbis in pure Blood. Namespace `vorbis` |
| `engine/profile/` | Adds up what each system costs in time and memory, for `sack profile` and `sack run --profile`. Namespace `profile` |
| `engine/headless/` | Plays a game without a window, on any system, with random input or a recording. Namespace `headless` |
| `engine/inspect/` | Looks into a running game, for `sack run --inspect`: a thing with its values and the systems that change it, stop, step and going back. [`inspect.png`](docs/pictures/inspect.png) shows it. Namespace `inspect` |
| `engine/gui/` | Menus and displays: layout, widgets, text in many scripts, gamepad focus, themes and translations. It carries the fonts Inter and Noto Sans Hebrew (OFL 1.1). Namespace `gui` |
| `engine/screen/` | Draws the menus of `gui` over the game, with one layer in `main` |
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
| `examples/asset_check/` | Lists which glTF features `engine/assets` covers, each with a check. The comment in [`engine/assets/package.blood`](engine/assets/package.blood) shows how a game loads and ships its files |
| `examples/clusters_check/`, `examples/clusters_check_cli/` | Builds test meshes and prints the quality and speed of `engine/clusters` |
| `examples/fx_check/` | Draws every effect of the library into pictures. [`sheets/library.png`](examples/fx_check/sheets/library.png) shows them all |
| `examples/phys2_check/` | A small physics game, and the scenes that measure `engine/phys2` |
| `examples/nav_check/` | Guards that patrol and chase a thief, and the measures of `engine/nav` |
| `examples/rays_check/` | Compares rays with a search through every triangle and with what the renderer draws, and measures them |
| `examples/phys3_check/` | A small 3D physics game, and the scenes that measure `engine/phys3` |
| `examples/soft_check/` | A flag, a crate on a rope and a hero with a cape, and the measures of `engine/soft`. [`pictures/soft.png`](examples/soft_check/pictures/soft.png) shows them |
| `examples/gallery/`, `examples/gallery_cli/` | Draws the renderer's test scenes, scores them against the path tracer, measures them, and adds passes of its own |
| `examples/first_light/`, `examples/first_light_cli/` | A small program that draws with the GPU, and Swarm in a window |
| `tools/shaders/` | Compiles the Slang shaders of every package for Direct3D 12 and Vulkan, and writes them into the package. Building a game does not need it |
| `examples/cine_check/` | Camera rides and a cutscene, drawn as picture strips and measured |
| `examples/worlds_check/` | Draws and measures terrain, tile maps, a dungeon and a streamed world made with `engine/worlds` |
| `examples/vgeo_check/` | Flies through a canyon of 842 million triangles, a forest and a crowd, and measures time and quality. [`sheets/flight.png`](examples/vgeo_check/sheets/flight.png), [`sheets/forest.png`](examples/vgeo_check/sheets/forest.png) and [`sheets/crowd.png`](examples/vgeo_check/sheets/crowd.png) show them |
| `examples/net_check/` | A small online game played by scripted players, and the measures of `engine/net` |
| `examples/air_check/` | Draws and measures skies, fog and clouds. [`sheets/day.png`](examples/air_check/sheets/day.png) shows a day |
| `examples/lens_check/` | Compares the camera of `engine/lens` with supersampled pictures, and measures each of its passes |
| `examples/vfx_check/` | Compares GPU effects with the CPU and measures a million particles. [`sheets/library.png`](examples/vfx_check/sheets/library.png) shows every effect |
| `examples/harbour/` | A harbour at night in 3D: models with shadows, lamps, music, sounds, actions and a save, all loaded from files |
| `examples/saltglass/` | The largest example, an action game with 59 component types, a boss, a shop and saves. It shows how a big game is split into modules |
| `examples/saltglass_fight/`, `examples/saltglass_level/`, `examples/saltglass_play/` | Its damage module, its levels, and a program that lets a bot play it |
| `examples/walkers/` | An imported character that walks over ground, slopes and stairs with its feet planted |
| `examples/gui_check/` | A main menu, settings, an inventory and a score display. [`pictures/screens.png`](examples/gui_check/pictures/screens.png) shows them in each theme |
| `tools/design/` | Prints Swarm's components, its kinds of entity, its systems with what each reads, writes and spawns, one entity's view, and the state as JSON |
| `tools/reference/`, `tools/reference_cli/` | A path tracer with test scenes, and a tool that scores a picture against its result. The renderer is measured with it |
| `tools/sack/` | The command line: makes, runs, checks and packs a game |
| `tools/core/` | Checks for people who work on the engine's core: that `sack check` finds what it should, that every example starts, that the tests notice a broken engine, and how many cycles a step takes |
| `docs/guide.md` | How to write a game, in ten short programs. Start here |
| `docs/api.md` | Every public signature of the engine, generated from its source |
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
