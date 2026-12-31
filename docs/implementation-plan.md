# Bloodsack implementation plan

This plan says what each part of the engine can do today, what is missing, and what is built next. It was first written on 2026-12-30, and written anew on 2026-12-31, when most of its first milestones were done.

[`design/engine-design.md`](design/engine-design.md) records why the engine has its shape. When the two disagree, the design document wins on what to build, and this plan wins on when.

## Where the engine stands

A game in 2D or 3D runs in a window on Windows and Linux, and without a window on both. On Linux it was tried with a software driver so far, and not yet with a real graphics card: see [`linux.md`](linux.md). `sack new my_game` makes one with a title, a pause, settings and an end, and `sack new my_game --3d` makes it in 3D.

| Area | Works | Missing |
|---|---|---|
| Game structure | Entities, components in stores, systems as plain functions, modules, events, states, parents and children, one world for each game | Two systems of one game side by side on several threads. A module can do heavy work of its own on them |
| Frame loop | Steps of a sixtieth of a second, whatever the display does, and pictures between two steps, so that everything moves evenly at 50 pictures a second and at 144. The same input gives the same run on every computer | Nothing that we know of |
| Saves | A player's progress survives a new version of the game. A whole run is kept and goes on | A run that goes on after the game has changed |
| Window and input | Windows and Linux, keyboard, mouse, touch, gamepads, buttons that the player chooses, up to eight people at one computer | A window on a Mac that a person has seen. A Linux system older than Debian 13 or Ubuntu 24.04 |
| Graphics card | A contract of the engine's own, a simulator for tests, and a checker that explains mistakes. Direct3D 12 and Vulkan through SDL. `engine/vulkan` on its own, with rays that the card answers. WebGPU in a window on Windows and Linux, for 2D and simple 3D | `engine/vulkan` under Vulkan's validation layer. Screens with a high range |
| 2D | Sprites, shapes, text, particles, tile maps, four ways to blend, lamps with soft shadows and one bounce of their light, paints for sprites, a part of the window for each of up to four players | Shaders of a game's own for sprites |
| 3D | glTF materials, instances, bent models, cut-outs, glass, cards and smoke. Models that are far away have fewer triangles by themselves. A part of the window for each player. A game adds passes with a layer | Virtual geometry in the same frame |
| Light | Many lamps with soft shadows, light that bounces, the glow of a door on a rough floor, coloured light through glass, nothing baked | Exact light after the first bounce in small rooms. Mirror images of what is not on the screen |
| Rays | One scene for rays in compute shaders, on any card | The card's own rays under it |
| Sky | An hour, a day of the year and a latitude give sun, moon and stars. Clouds, haze, fog with shafts and lamps, smoke with real thickness in it, shadows as far as 800 m | Smoke that casts a shadow on solid things |
| Camera picture | Five ways of smoothing edges for the player to choose, exposure that adapts, glow, mirror images, the broad sheen of rough floors, film colours, focus, blur of motion | Sheen without sparkles while the camera moves |
| Path tracing | A reference that scores the engine's pictures. In a game, while nothing moves, the picture becomes a traced one: `paths.Traced` | Fog, a filter for grain while something moves, and the card's own rays under it |
| Virtual geometry | Hundreds of millions of triangles, with streaming, in a picture of its own | A place in the frame of a game, with its light and shadows |
| Animation | Clips, blending, state machines, feet on the ground, 2D rigs, a character straight from a glTF file | Choosing clips by motion matching, faces |
| Physics | Rigid bodies, joints, queries, characters that weigh something and cars in 2D and 3D. Cloth, ropes and soft bodies. Pools, streams that fill them and things that float | Water that overturns or fills caves. Soft bodies on the graphics card. Ropes, springs and a hand that carries among the joints in 3D |
| Effects | 15 finished effects, a million particles on the graphics card, rain and sparks that bounce off whatever stands there | Effects of a game's own, seen while one changes them. Nothing may stop the game when it shows for the first time: the smoke no longer does, the rest is being measured |
| Sound | A mixer in 2D and 3D space, effects, adaptive music, songs from a file with one line, six small sounds without a file | A test with real speakers. Walls that muffle |
| Assets | glTF, PNG, JPEG, WebP, WAV, FLAC, OGG, loading over many frames within a budget, baking, changed files in the running game with `sack run --watch`, a loading page that waits until the picture behind it is whole | Files that are read in parts, for worlds larger than the memory |
| Menus | Layout, widgets, themes, 12 languages, gamepad focus, finished pages for loading, title, pause, settings and the end. Larger letters, stronger contrast, less motion and mono for whoever wishes them, a voice that reads the menus on Windows, and captions for sounds | Input methods for Chinese, Japanese and Korean. A voice on Linux and macOS. Trials with people who need these |
| Cameras | Follow, orbit, first person, rails, framing, everybody in one picture, shake, cutscenes as text | Walls in 2D |
| Ways and minds | Grids, navigation meshes that change with doors and crates, crowds, behaviour trees, senses | Ways through the air |
| Worlds | Levels as text, tile maps, terrain, generated layouts, things that stream | Terrain and tiles that stream in pieces |
| Tools | `sack` makes, runs, checks, measures and packs a game, plays a level by itself, and saves a picture of a game without a window or a graphics card. An inspector that stops, steps and goes back, drawing for debugging, recordings that play again exactly | A design view while the game runs |
| Multiplayer over a network | Prediction, rollback and a lobby, on a simulated network | Real sockets and encryption. On hold |
| Platforms | Windows and Linux. A 2D game with its menus in a browser with `sack build --web`, with the same pictures as on Windows to the last pixel. macOS draws the same pictures as Linux on a machine of GitHub, without a window | Lamps and 3D in a browser, a window and sound on a Mac, Xbox, PlayStation, Switch |

## What is built next

The order can change. What a player or an author meets first comes first.

These are under way side by side since the evening of 2026-12-31:

1. **The engine's own renderer in the browser,** in place of a smaller one beside it. It is quicker to start and not larger. Menus, lamps and 3D come with it. [`design/webgpu-fit.md`](design/webgpu-fit.md) says what WebGPU can do.
2. **A Mac application from `sack pack`.** Consoles need the consent of their makers and tools that may not be in a public repository, so each gets a backend of its own outside of this one.
3. **Checks on GitHub,** green in every lane.
4. **No stop at the first use of anything.** What a game provides is made ready before it plays.
5. **Two newcomers write a game each with the guide alone,** one in 2D and one in 3D. The places where they stop are the list of what to repair. The first four stopped 92 times.
6. **Virtual geometry in the frame of a game.** It is right, and twice as fast as models with fewer triangles where a hundred large rocks are near. It goes in when the engine chooses it only there.
7. **The card's own rays** under path tracing first, then under shadows and mirrors.
8. **Joints in 3D physics:** ropes, springs, a hand that carries, motors that go to a place, joints that break.
9. **Effects that change while one watches,** in the inspector.
10. **Walls that muffle sound.**

After them:

- **A shorter way from a button to the screen,** and going on when the graphics card is full. Both are built and wait for a test at a real computer.
- **Heaps and ragdolls as fast as those of the quickest engine we can compare with.** On 2026-12-31 a heap of 2,000 took 1.8 times as long and 160 people 2.3 times. `engine/phys3/SOLVER.md` says where the time goes.

## How the work runs

- Each piece is written by one worker, read by others who try to break it, repaired, and then tested as a whole before it goes to `main`.
- A piece brings its tests, and the proof that they notice when the piece is broken on purpose.
- What can be measured is measured before and after. A change that makes something slower or worse says so.

## What was asked at the beginning, and the answer

| Question | Answer |
|---|---|
| Can Blood drive a window, a graphics card, a gamepad and sound through C libraries? | Yes. `engine/platform` does it with SDL, and `engine/vulkan` calls the driver itself |
| Does a game stay readable when it is five to ten times as large as Swarm? | Yes, with changes that were made. `examples/saltglass` has 59 component types |
| Is a frame fast enough? | Yes. 10,000 sprites take 1.1 to 1.9 ms of the processor and 0.1 to 0.2 ms of an RTX 3090 |

Two risks stay. Blood promises no stable language before 1.0. And it takes no outside changes, so the engine can only work around a gap in the compiler.

## Not planned

- **An editor and visual scripting.** Levels are text, and games are written in Blood.
- **Changing code while a game runs.** Restarting is quick. Pictures, models and sounds change without it.
