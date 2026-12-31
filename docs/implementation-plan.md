# Bloodsack implementation plan

This plan lists every feature area of the engine, what exists in each, what gets built next, and what proves each step. It was written on 2026-12-30 and widened the same day, when the owner asked for an advanced engine with current graphics research, full animation, physics, audio and effects.

[`design/engine-design.md`](design/engine-design.md) records why the engine has its shape. This plan records the order of the work. When the two disagree, the design document wins on what to build, and this plan wins on when.

## How to read this

- A milestone ends in something that runs. It is not done until its proof exists.
- A proof is a test, a program you can start, a number from a benchmark, or a picture compared with a stored one.
- "Decision 5" means decision 5 in the design document.
- Status words are **done**, **in progress**, **next**, **later**, and **not planned**.

## Where the engine stands

Everything below runs headless today. Games in 2D and 3D also run in a window on Windows.

| # | Feature area | Exists today | Missing |
|---|---|---|---|
| 1 | Game structure | Entities, components in stores, systems as plain functions, entity types with spawn queues, one world struct per game, modules, events, game states | Parent and child links |
| 2 | Frame loop | `advance`, one function with no outside access, behind a real clock with even frame times and a pause without focus | A test in a visible window with vsync |
| 3 | Platform host | `engine/platform` for Windows, with a window, files, pictures and models read on threads, sound output, saves and recordings | Linux and macOS |
| 4 | Input | Keyboard, pointer, touch, typed text and gamepad as polled state, named actions the player can rebind, rumble | More than one gamepad, a test with real devices |
| 5 | GPU | `engine/gpu`, the engine's own contract, with a simulator for tests and a checker that explains each mistake. `engine/platform` supplies it through SDL, on Direct3D 12 and Vulkan. `engine/vulkan` is a backend of our own that a game can add. It reads the card's clock, which SDL does not offer | A run of `engine/vulkan` under the validation layer. A backend for the web |
| 6 | Shaders | `tools/shaders` compiles Slang for Direct3D 12 and Vulkan into constants of each package. It notices a change in any file that a shader includes | Metal |
| 7 | 2D rendering | In `engine/render`. Sprites, shapes and text in the order they were added, with one draw for up to eight images. 10,000 sprites take 1.1 to 1.9 ms on the CPU and 0.1 to 0.2 ms on an RTX 3090 (measured) | Atlases, blending modes, effects |
| 8 | 3D rendering | `engine/render`. glTF materials, instances, skinned models, cut-outs and see-through things. A frame is a list of passes, and a game adds one with a layer. The host loads models by their paths and copies them a part at a time. The longest frame was 13 ms while a model of a million triangles with a 4K picture arrived (measured). 10,000 copies of a model with 1,088 triangles take 1.7 to 2.2 ms on the CPU and 2.8 to 4.9 ms on an RTX 3090 (measured) | One frame with `engine/vgeo`, `engine/air` and `engine/vfx` |
| 9 | Text | `engine/gui` reads TrueType and OpenType fonts, breaks lines by the Unicode rules and makes distance fields, and `engine/screen` draws them sharp at every scale. One built-in stroke font in the renderer for games without `gui` | Joined Arabic letters |
| 10 | In-game UI | `engine/gui`, drawn by `engine/screen`. Layout, widgets, focus with a gamepad, themes, translations, typing, touch, images by path, labels over things in the world. 500 widgets take under 1 ms of the processor (measured by its worker) | Labels that keep clear of each other, half-typed text from input methods, safe areas, a screen reader |
| 11 | Assets | `engine/assets`. glTF 2.0, PNG, JPEG, WebP, WAV, FLAC and sprite sheets. Handles that know their store, one line in a game to load, live reload, a memory limit, uploads within a budget. Baking with pictures packed for the graphics card, simpler shapes for far away, and a list of what a finished game needs | The renderer using packed pictures, small vertices and simpler shapes. Proof on a quiet computer that uploads stay under 2 ms |
| 12 | Audio | `engine/sound`. A mixer with buses, effects, sound in 2D and 3D space, headphones with up and down, adaptive music, and WAV, FLAC and OGG files that play while they load. The desktop host plays it | A test with real speakers |
| 13 | Physics | `engine/phys2` and `engine/phys3` with rigid bodies, joints, queries, sensors and a character that pushes, and cars in 3D. Both have one vocabulary. `engine/soft` with cloth, ropes and soft bodies, on the processor | More than one processor core in a game. Cloth that keeps off itself in good time, soft bodies on the graphics card, fluids |
| 14 | Save data and dumps | Save slots as JSON, the whole world as JSON | Versioned snapshots, restore |
| 15 | Testing | Headless runs, scripted input, a property test, must-fail cases, one gate script, a path tracer and the FLIP measure to score pictures. `gallery.cli.main -- truth` scores the renderer with them | CI |
| 16 | Tools | The design tool, and `sack`, which makes, runs, tests, bakes and packs a game | Packing for Linux and macOS |
| 17 | Performance | One benchmark. A frame of Swarm with 10,000 enemies takes about 2.1 ms on one thread (measured) | Faster joins, systems on several threads |
| 18 | Hot reload | Nothing, by decision 10 | Restore from a dump, later |
| 19 | Platforms and packaging | Windows as the development machine | Linux, macOS, the web, a shippable folder |
| 20 | Docs and examples | The design document, the generated API listing, four example games | A guide for people and agents, more examples, the website |
| 21 | Animation | `engine/anim`, on the CPU. Clips, skeletons, blending, state machines, inverse kinematics, planted feet, 2D sprites and rigs, characters imported from glTF. A state that restores exactly | Choosing clips by motion matching, morph targets |
| 22 | Particles and effects | `engine/fx` describes and simulates 15 finished effects, and `engine/vfx` runs and draws them on the GPU with the same bits. A million particles take about 1.9 ms on an RTX 3090 at 2560 by 1440 (measured by its worker) | Smoke in the fog of `engine/air` |
| 23 | Virtual geometry | `engine/clusters` prepares and bakes meshes, and `engine/vgeo` culls, selects, draws and resolves them on the GPU, with streaming that never waits. It draws textures, leaves with cut-outs, moving characters and stretched copies. On an RTX 3090 at 2560 by 1440, without lighting, a canyon of 842 million triangles takes about 1.2 ms, a forest of 2,600 trees 2.3 ms and 1,000 walking characters 2.1 ms (measured) | Shadow cascades from the same clusters, a cheaper form for very far trees, a place in the renderer |
| 24 | Light and shadow | A sun with four shadow maps, lamps and light from the sky are in `engine/render`. `sack.LightForm` says what a light is: a point, a spot, a ball, a tube, a panel or a sun. `engine/light` is a layer that a game names in `main`. It adds soft shadows for every lamp, light that bounces, and glowing surfaces that light what is near them, with nothing baked. 4,096 lamps take 6.0 ms on an RTX 3090 at rest, and 7.7 ms when everything changes (measured by its worker) | Reflections of what is near, coloured light through glass, the light of the second bounce, which is up to a quarter too bright in closed rooms |
| 25 | Sky and air | `engine/air`. Atmosphere from the ground to space, sun, moon and stars, haze, volumetric fog with shafts and lamps, clouds, weather presets. About 1.3 ms on an RTX 3090 at 2560 by 1440 (measured by its worker) | Shadows of lamps in fog, sharper clouds, a warmer sunset, a place in the renderer |
| 26 | Image quality | `engine/lens`, a part of every game: antialiasing of five kinds, which the player chooses and a table compares, an exposure that adapts to the light of the scene and to the picture, glow, mirror images of what is on the screen, film colours, focus, blur of motion, and a scene drawn smaller to keep a pace | Ambient occlusion, a picture for screens with a high range |
| 27 | Navigation and game AI | `engine/nav`. Grids, navigation meshes, crowds, steering, behaviour trees, a utility scorer, senses | Rebuilding part of a mesh, detailed heights |
| 28 | Worlds and levels | `engine/worlds`. Levels as text, prefabs, tile maps with Tiled import, terrain with detail levels, erosion, generated layouts, entities that stream | Terrain and tiles that stream in pieces |
| 29 | Developer tools in the running game | `engine/replay` records, repeats and compares runs, and keeps the last 30 seconds | A frame profiler, debug drawing, a live inspector, writing a clip to a video file |
| 30 | Multiplayer | `engine/net`. Shared components by derive, a server with prediction and lag compensation, rollback, lobby and reconnecting, all on a simulated network | Real sockets, encryption, players who connect to each other directly |
| 31 | Cameras | `engine/cine`. Follow, orbit, first person, rail and framing cameras, blends, shake, and cutscene timelines | Roll in the picture, 2D wall avoidance |

## How the wide work runs

The milestones give the order for a playable engine. Areas that need no window are built beside them, each as its own package with no knowledge of the others.

| Wave | Packages | Waits for |
|---|---|---|
| 1 | `platform`, `assets`, `anim`, `phys2`, `phys3`, `sound`, `clusters`, `fx`, and a renderer architecture study | Nothing |
| 2 | The GPU contract and render graph, 2D and 3D rendering, the desktop host | `platform` and the architecture study |
| 3 | GPU virtual geometry, lights and shadows, sky and air, GPU particles, image quality | The render graph |
| 4 | Navigation, worlds and levels, UI kit, developer tools, soft physics, multiplayer, cameras, the larger game | Milestone 0. The UI kit, the developer tools and the larger game also want a window. Soft physics waits for `phys3` and the GPU contract |

Every area ships one benchmark and one quality measure. After an area works, it is hillclimbed. One change is made and measured at a time, and it stays only when the number improves and every test passes.

## One decision to revisit

Decision 5 chose SDL's GPU API. Its header says ray tracing and mesh shaders are not "near future" items for that API. It does have compute, storage buffers and indirect draws, so virtual geometry, volumetric fog and GPU particles are expected to work on it (inferred, tested in milestone 1). Hardware ray tracing is not possible on it. The engine's own GPU contract keeps a Vulkan backend open for later. The architecture study compares the two.

## Three questions the early milestones answer

The owner is not yet sure that Blood is the right language for this engine. Three experiments answer that before much else is built. Each has a result that would stop the project or change its direction.

| Question | Answered by | A result that says stop and rethink |
|---|---|---|
| Can Blood drive a window, a GPU, a gamepad and a sound device through C libraries? | Milestone 1 | The bindings need compiler changes. Or a game in its own repository cannot use them, with no workaround among the three in decision 5 |
| Does game code stay readable when the game is five to ten times the size of Swarm? | Milestone 3 | System signatures or world structs become unreadable, or the derives run into compiler limits |
| Is a frame fast enough once it draws? | Milestones 2 and 3 | 10,000 moving sprites miss 60 frames a second on the development machine |

Two risks sit outside any experiment. Blood promises no stable language before 1.0, and the derive API the engine depends on may change. Blood takes no outside pull requests, so a compiler gap can only be worked around.

## Milestones in order

### Milestone 0. One label per concept, and modules (in progress)

**Goal.** A game says what each of its types is with one derive, and the compiler refuses a mix-up. A library package owns its own storage.

**Builds.**

- `@derive(sack.Component)`, `@derive(sack.Entity)`, `@derive(sack.Part)`, `@derive(sack.World)` and `@derive(System)`.
- The id of a living entity is `sack.Id`.
- A world can hold one field per module. A module lists its own stores in a part.
- An example game, `rocks`, built from two modules that do not know each other.

**Proof.** Every test passes. Seven must-fail cases are refused. Swarm's design output does not change.

### Milestone 1. The first platform program (done, except for a test with real speakers and a real gamepad)

**Goal.** One small program on Windows that touches every device the engine needs. It answers the first question above.

**Builds.**

- A platform package that holds the C bindings to SDL3. The engine package stays free of capabilities.
- A window with a frame loop.
- One textured quad drawn with a depth buffer through SDL's GPU API, with one shader written in Slang.
- A gamepad button read. A tone played. One line of text drawn.

**Proof.** The program starts and shows the quad and the text. A picture read back from the GPU matches a stored one.

**It also measures** the size of the bindings, whether they need `std.Unsafe`, how Slang output reaches SDL's GPU API, which font approach works, and whether a game outside this repository can use the package.

**Depends on.** Nothing. It can start now.

### Milestone 2. First playable (after milestone 1)

**Goal.** Swarm runs in a window, and the viewer shows a 3D model. This is the first milestone from decision 6, with 2D and 3D together.

**Builds.**

- The engine's GPU contract, with a depth attachment and samplers, and a simulator of it for tests.
- The SDL backend behind that contract, and the real `Host.Desktop`.
- The renderer, which belongs to the engine and turns the per-frame picture into GPU calls. It batches sprites and shapes, draws text, and draws meshes with one lit material.
- Image loading, glTF loading for one mesh with its material, and WAV and FLAC playback through a mixer in Blood.
- Device events turned into `sack.Input`.

**Proof.** Swarm is playable with keyboard and gamepad, with sound and a score display. The viewer shows a lit model. One stored picture per example matches. The headless tests still pass unchanged. A benchmark reports the frame time with 10,000 sprites on screen.

**Depends on.** Milestone 1.

### Milestone 3. A larger game (can run beside milestones 1 and 2)

**Result, 2026-12-30.** Saltglass, in `examples/saltglass`, has 2,909 lines, 59 component types and 67 systems. The verdict is to go on, with changes. Nine change requests needed code, and in eight the finished edit compiled the first time. The first version did not compile, because the derive for the world ran out of steps at 53 stores and 17 kinds of entity. The cause is one loop in `engine/sack/spawns.blood`, and its fix is part of the current work on the core. A size above 59 stores is not tested.

**Goal.** One game with about 40 component types, written with modules. It answers the second question, and it decides which missing parts of game structure are worth building.

**Builds.**

- The game itself, under `examples/`. It has a menu, play and pause, several enemy types, pickups and levels.
- Only the engine features this game turns out to need. Events and game states with enter and exit steps exist already. Parent and child links are a candidate.
- Fixes for the known defects in the table below.
- A decision on running systems on several threads, with a measurement behind it.

**Proof.** The game's headless tests pass. The design tool's output for it is readable. Its frame benchmark is recorded.

**Depends on.** Milestone 0. It needs no window.

### Milestone 4. Three desktops (after milestone 2)

**Goal.** The same two examples run on Linux, on a Steam Deck and on macOS.

**Builds.** Backend fixes per system, a CI job per system that runs `blood check`, `blood test` and `blood lint`, and a build step that produces a folder with the program and its assets.

**Proof.** CI is green on three systems. Each example starts from its folder on each system.

### Milestone 5. Physics (after milestone 3)

**Goal.** Rigid bodies in 2D, then in 3D, both written in Blood (decision 7).

**Builds.** Bodies, colliders, contacts and a solver. Ray casts and overlap queries. Triggers. Character movement.

**Proof.** A stack of boxes stays standing. A recorded run replays to the same state. An example game uses it.

### Milestone 6. UI, audio and assets grow up (after milestone 2)

**Goal.** A game can ship a menu, music and a few hundred assets without workarounds.

**Builds.**

- The UI kit from decision 8, with layout, common widgets and focus that follows a gamepad.
- Audio voices, volume groups, looping and an OGG decoder.
- Asset baking, sprite atlases and asset reload while the game runs.

**Proof.** The larger game from milestone 3 gets a real menu, music and baked assets.

### Milestone 7. The web (after milestone 4)

**Goal.** The examples run in a browser.

**Builds.** A wasm32 build, a second GPU backend behind the engine's contract, and a JavaScript host.

**Proof.** Both examples run from a static page.

### Later

- **Mobile.** iOS and Android, after the web.
- **Restore after a rebuild.** The state dump already writes the world. Reading it back gives a reload that keeps the game's state.
- **A command-line tool.** It arrives when asset baking and packaging need one front door (decision 11).
- **The website.** After the first playable (decision 14).
- **Consoles.** Not possible until Blood can target them (decision 12).

### Not planned

An editor and visual scripting.

## Feature areas in detail

Each area lists its steps in order, with the milestone that holds the step.

### 1. Game structure

- **M0.** One derive per concept, modules as parts, `sack.Id`.
- **Done.** Two components with the same short name in different packages. Events. Game states. A kill queue that any module reaches.
- **M3.** Parent links, only if the larger game needs them.
- **M3.** The engine's own 2D and 3D components grouped into parts, if that reads better in the larger game.

### 2. Frame loop

- **M2.** A real clock and display timing behind `advance`. The function itself does not change.

### 3. Platform host

- **M1.** The platform package with the SDL3 bindings.
- **M2.** `Host.Desktop` for Windows.
- **M4.** Linux and macOS.
- **M7.** The browser host.

### 4. Input

- **M2.** Keyboard, pointer and gamepad events from SDL.
- **M3.** Named actions, so a game asks for "fire" and not for a key.
- **M6.** Rumble and pads that connect while the game runs.

### 5. GPU

- **M1.** Direct calls, to learn what the contract must cover.
- **M2.** The engine's contract, the SDL backend and the test simulator.
- **M7.** A second backend for the web.

### 6. Shaders

- **M1.** One Slang shader, compiled for Direct3D 12.
- **M2.** A build step that compiles every shader for the backend in use.
- **M4.** Vulkan and Metal output.

### 7. 2D rendering

- **M2.** Sprites, shapes, layers and the 2D camera.
- **M6.** Atlases and sprite animation.

### 8. 3D rendering

- **M2.** Meshes, one lit material, one light, depth and the perspective camera.
- **Later.** Shadows, more lights and more materials. Each waits for a game that needs it.

### 9. Text

- **M1.** One line, to choose between a rasterizer in Blood, a C rasterizer and a baked atlas.
- **M2.** Text in the picture, drawn by the renderer.
- **M6.** Wrapping and alignment for the UI kit.

### 10. In-game UI

- **M2.** Labels on screen.
- **M6.** The UI kit.

### 11. Assets

- **M2.** Images, one glTF mesh, WAV and FLAC, loaded when the game starts.
- **M6.** Baking, atlases and reload.

### 12. Audio

- **M1.** A tone.
- **M2.** A mixer in Blood that pushes blocks to the device (decision 9).
- **M6.** Voices, groups, looping and OGG.

### 13. Physics

- **M3.** Whatever overlap queries the larger game needs.
- **Wave 1.** The 2D solver and the 3D solver for rigid bodies, on the CPU.
- **Wave 4.** Cloth, ropes, soft bodies and fluids. A study compares extended position based dynamics with augmented vertex block descent, and runs the better one in GPU compute.

### 14. Save data and dumps

- **M3.** Save slots used by a real game.
- **Later.** Restore from a dump.

### 15. Testing

- **M2.** Picture comparison through the GPU simulator and through a real offscreen target.
- **M4.** CI on three systems.

### 16. Tools

- **Done.** The design tool shows full paths where short names clash, so two modules can each own a type named `Velocity`.
- **M6.** Asset tools.
- **Later.** The command-line tool.

### 17. Performance

- **M3.** Faster joins. A join over two stores costs about 2.3 ns per entity today, against 0.36 ns for packed rows (measured).
- **M3.** Systems on several threads. A game hook cannot start a task today (measured), so the thread pool has to enter above the hooks.
- **M2 and M3.** Frame benchmarks with drawing.

### 18. Hot reload

- **Later.** See "Restore after a rebuild".

### 19. Platforms and packaging

- **M2.** Windows.
- **M4.** Linux, Steam Deck, macOS, and a shippable folder.
- **M7.** The web.

### 20. Docs and examples

- **M0.** The `rocks` example.
- **M2.** A short guide for people and agents on how to write a game, shipped in the repository.
- **M3.** The larger game.
- **Later.** The website.

### 21. Animation

- **Wave 1.** Clips, skeletons, blending, state machines, inverse kinematics, 2D rigs and sprite frames, on the CPU.
- **Wave 3.** Skinning on the GPU, and skinned meshes in virtual geometry.

### 22. Particles and effects

- **Wave 1.** Effects as plain data, a CPU simulator, a library of effects.
- **Wave 3.** The same data run in GPU compute, lit and volumetric particles.

### 23. Virtual geometry

- **Wave 1.** The builder and a CPU reference of the selection, with tests that prove there are no cracks.
- **Wave 3.** Culling and selection in compute, a visibility buffer, streaming.

### 24. Light and shadow

- **Wave 3.** Many lights, shadow maps, then indirect light. The architecture study picks the methods.

### 25. Sky and air

- **Wave 3.** Atmospheric scattering, distance haze, volumetric fog, then clouds.

### 26. Image quality

- **Wave 3.** Exposure and tone mapping first, then temporal antialiasing, ambient occlusion and bloom. Pictures are compared with path-traced references.

### 27. Navigation and game AI

- **Wave 4.** Grid and mesh pathfinding, steering, behaviour descriptions as plain data.

### 28. Worlds and levels

- **Wave 4.** A level format, tile maps and terrain, then streaming.

### 29. Developer tools in the running game

- **Wave 4.** Debug drawing and a frame profiler, then a live inspector.
- **Wave 4.** Recording a clip of a run, from its input or from its pictures.

### 30. Multiplayer

The owner asked for it on 2026-12-30.

- **Wave 4.** A server that owns the truth, with prediction and correction on each client. Rollback for small fast games. Both use the fixed step and the state that the core already has.
- **Wave 4.** Replication that a component opts into with its derive, so the compiler knows what crosses the network.
- **Wave 4.** A simulated network with delay, loss and reordering, so every test runs without sockets. The real transport belongs to the platform package.

### 31. Cameras

- **Wave 4.** Follow, orbit and rail cameras, shakes, cuts and blends. Then cutscene timelines that also start animations, sounds and effects.

## Known defects

| Defect | Seen how | Fixed in |
|---|---|---|
| A struct of stores inside a world leaked the components of killed entities | A test that asserted the leak passed | M0 |
| Two components with the same short name are refused | The compiler refused the world | Done |
| The design table shows type names without their package | Read from its output | Done, where two names clash |
| A join over two stores looks up each entity twice | Benchmark | M3 |
| No system can run on a second thread | The compiler refused each attempt | M3 |
| The 3D picture has no materials | Read from the code | Done |

## Open choices for the owner

1. **What follows milestone 0.** The recommendation is milestone 1, with milestone 3 beside it when there is time. Milestone 1 answers the biggest unknown and blocks the first playable.
2. **The names of Swarm's entity types.** They are still `EnemyKind`, `PlayerKind` and `ShotKind`, because `Enemy`, `Player` and `Shot` are components there.
3. **The scope of 3D in milestone 2.** The plan assumes one mesh, one material and one light.
