# Bloodsack implementation plan

This plan says what each part of the engine can do today, what is missing, and what is built next. It was first written on 2026-12-30, and written anew on 2026-12-31, when most of its first milestones were done. The table was last brought up to date on 2027-01-02.

[`design/engine-design.md`](design/engine-design.md) records why the engine has its shape. When the two disagree, the design document wins on what to build, and this plan wins on when.

## Where the engine stands

A game in 2D or 3D runs in a window on Windows and Linux, and without a window on both. On Linux it was tried with a software driver so far, and not yet with a real graphics card: see [`linux.md`](linux.md). `sack new my_game` makes one with a title, a pause, settings and an end, and `sack new my_game --3d` makes it in 3D.

| Area | Works | Missing |
|---|---|---|
| Game structure | Entities, components in stores, systems as plain functions, modules, events, states, parents and children, one world for each game | Two systems of one game side by side on several threads. A module can do heavy work of its own on them |
| Frame loop | Steps of a sixtieth of a second, whatever the display does, and pictures between two steps, so that everything moves evenly at 50 pictures a second and at 144. The same input gives the same run on every computer | Nothing that we know of |
| Saves | A player's progress survives a new version of the game. A whole run is kept and goes on | A run that goes on after the game has changed |
| Window and input | Windows and Linux, keyboard, mouse, touch, gamepads, buttons that the player chooses, up to eight people at one computer | A window on a Mac that a person has seen |
| Graphics card | A contract of the engine's own, a simulator for tests, and a checker that explains mistakes. Direct3D 12 and Vulkan through SDL. `engine/vulkan` on its own, with rays that the card answers. It starts without a Vulkan library on the computer. WebGPU in a browser, and in a window on Windows and Linux | `engine/vulkan` under Vulkan's validation layer. Screens with a high range |
| 2D | Sprites, shapes, text, particles, tile maps, four ways to blend, lamps with soft shadows and one bounce of their light, paints for sprites, shaders of a game's own for sprites that change while it runs, a part of the window for each of up to four players | Nothing that we know of |
| 3D | glTF materials, instances, bent models, cut-outs, glass, cards and smoke. Models that are far away have fewer triangles by themselves. A part of the window for each player. A game adds passes with a layer. Very detailed solid models draw as clusters in the same frame | Models that bend, and cut-outs, as clusters |
| Light | Many lamps with soft shadows, light that bounces, the glow of a door on a rough floor, coloured light through glass, nothing baked | Exact light after the first bounce in small rooms |
| Rays | One scene for rays in compute shaders, on any card. The path tracer uses the card's own rays with native Vulkan | The card's own rays under shadows and mirror images |
| Sky | An hour, a day of the year and a latitude give sun, moon and stars. Clouds, haze, fog with shafts and lamps, smoke with real thickness in it, shadows as far as 800 m. The same sky in a browser, when the game asks for it | Smoke that casts a shadow on solid things |
| Camera picture | Five ways of smoothing edges for the player to choose, exposure that adapts, glow, mirror images, also of what is not on the screen when the player or the game asks for it, the broad sheen of rough floors, film colours, focus, blur of motion | Sheen without sparkles while the camera moves |
| Path tracing | A reference that scores the engine's pictures. In a game, while nothing moves, the picture becomes a traced one: `paths.Traced` | Fog. The filter for a picture in which something moves is an experiment: lamps that move leave soft clouds |
| Virtual geometry | Hundreds of millions of triangles, with streaming, in a picture of its own, and solid models in the frame of a game | Streaming in the frame of a game |
| Animation | Clips, blending, state machines, feet on the ground, 2D rigs, a character straight from a glTF file, motion matching with a generated clip collection ([measurements](design/motion-matching/results.md)) | Faces; motion-matching quality on recorded locomotion and replay across machines |
| Physics | Rigid bodies, joints, queries, characters that weigh something and cars in 2D and 3D. Ropes, springs, motors that go to a place, joints that break and a hand that carries and throws. Cloth, ropes and soft bodies. Pools, streams that fill them, a sea with waves, and things that float on all of them. A player, a crate and a car stand on ground that is read in parts | Water that overturns or fills caves. Soft bodies on the graphics card |
| Effects | 15 finished effects, and a game's own, which change in the inspector while one watches, a million particles on the graphics card, rain and sparks that bounce off whatever stands there | Nothing may stop the game when it shows for the first time. Games prepare their programs behind the loading page, in the browser and on the desktop; sky, water and the other optional layers too |
| Sound | A mixer in 2D and 3D space, effects, adaptive music, songs from a file with one line, six small sounds without a file, walls that muffle | A test with real speakers |
| Assets | glTF, PNG, JPEG, WebP, WAV, FLAC, OGG, loading over many frames within a budget, baking, changed files in the running game with `sack run --watch`, a loading page that waits until the picture behind it is whole | Nothing that we know of |
| Menus | Layout, widgets, themes, 12 languages, gamepad focus, finished pages for loading, title, pause, settings and the end. Larger letters, stronger contrast, less motion and mono for whoever wishes them, a voice that reads the menus on Windows, and captions for sounds. Text through the input method of the computer or the phone, and Chinese, Japanese and Korean with a font that the game brings along | A voice on Linux and macOS. Trials with people who need these |
| Cameras | Follow, orbit, first person, rails, framing, everybody in one picture, shake, cutscenes as text | Walls in 2D |
| Ways and minds | Grids, navigation meshes that change with doors and crates, crowds, behaviour trees, senses | Ways through the air |
| Worlds | Levels as text, tile maps, terrain with four painted materials that one can dig, terrain larger than the memory that one can walk and drive on and dig, and what was dug is saved, generated layouts, things that stream. A tile map is solid with one line | Tile maps larger than the memory |
| Tools | `sack` makes, runs, checks, measures and packs a game, plays a level by itself, and saves a picture of a game without a window or a graphics card. An inspector that stops, steps and goes back, drawing for debugging, recordings that play again exactly. A stopped game lets one place, copy, remove, move, turn and scale things, paint tiles, and writes that back to the level's file | Shaping ground larger than the memory |
| Multiplayer over a network | Prediction, rollback and a lobby, on a simulated network | Real sockets and encryption. On hold |
| Platforms | Windows and Linux, back to Ubuntu 22.04 and Debian 12. 2D and 3D games with menus, lamps, terrain, the sea, models from files, captions, saves and gamepads in a browser with `sack build --web`; a fresh 3D starter in Edge shows its first 3D picture in 2.29 s cold / 0.38 s warm and its usable Play title in 2.41 / 0.47 s (2027-01-02, [paired immediate-close measurements](design/research/browser-startup-layers.md)). An unsigned Mac application, which draws the same pictures as Linux on a machine of GitHub, without a window | A trial of a browser game on a phone. A window and sound on a Mac that a person has seen. Xbox, PlayStation, Switch |

## What is built next

The order can change. What a player or an author meets first comes first.

Done since the evening of 2026-12-31: the engine's own renderer in the browser with menus, lamps and 3D, a Mac application from `sack pack`, very detailed models in the frame of a game, the card's own rays under path tracing, the joints of 3D physics, effects that change while one watches, and walls that muffle sound.

These are under way side by side on 2027-01-02:

1. **Standing on tile maps larger than the memory,** and after that digging in them and saving what was dug. [The plan](design/world-pages.md).
2. **The last waits of a browser game:** about 0.2 s in the menu and about 0.2 s shortly after Play. [`design/research/first-five-minutes.md`](design/research/first-five-minutes.md) says what was repaired. Ready-made pictures for the effects were built and measured too; nobody would see a gain, so they stay out.
3. **A 2D camera that stays in the room of the player,** and the whole-way tests of the level builder on GitHub.
4. **What stopped the sixth newcomer,** who built a 3D valley with the level builder: [`design/trials/newcomer-valley.md`](design/trials/newcomer-valley.md). A first page that fits 3D, a builder that a script can operate by the words on its buttons, and a command that brings a game to a newer engine.

3D physics got its day on 2027-01-02. A heap of 1,000 takes 31 % fewer contact passes, and its last stage skips what cannot change anything. A heap of 2,000 still takes about twice the work of the quickest engine we can compare with, mostly for the finer steps that keep loaded towers standing: [where the cycles are](design/research/phys3-cycle-attribution.md), [the finer steps](design/research/phys3-finer-steps.md), [what does not pay](design/research/phys3-anchored-budget.md).

Done on 2027-01-02: a level built with the tool alone, painting tiles, ground that is dug and saved in worlds larger than the memory, solid tile maps, ground shaped with a brush in the stopped game, tile maps larger than the memory to look at, slow motion, a title in about three seconds in a browser, a guide in pages with a short first one, bodies that keep their support on sharp ground, and controls on a touch screen that answer a quick tap.

Done on 2027-01-01: the first build of a game takes about a minute instead of many and says what it does, `sack` fetches missing packages by itself, pages of a game open paused, a browser game has thumb controls and saves that stay on a phone, [`design/trials/newcomer-repairs.md`](design/trials/newcomer-repairs.md) lists what was repaired for the newcomers, and broad sheen is calmer while the camera moves. Also the walk and the drive across a world larger than the memory, a sea, a car in one line, terrain without painted materials in a browser, captions on a plate, a fire that lights its surroundings from inside a glowing model, mirror images of unseen things in a browser, and the move to Blood 0.0.30.

Native Vulkan is no longer under way: it starts without a Vulkan library, and SDL takes over when something fails while a game loads. SDL stays the default, and [`design/default-backend.md`](design/default-backend.md) says why.

After them:

- **More newcomers who write a game with the guide alone.** The places where they stop are the list of what to repair. The first four stopped 92 times, and the fifth and the sixth a dozen times each. What they find is repaired the same day.
- **Consoles.** They need the consent of their makers and tools that may not be in a public repository, so each gets a backend of its own outside of this one.
- **A shorter way from a button to the screen,** and going on when the graphics card is full. Both are built and wait for a test at a real computer.
- **Heaps and ragdolls as fast as those of the quickest engine we can compare with.** On 2026-12-31 a heap of 2,000 took 1.8 times as long and 160 people 2.3 times. `engine/phys3/SOLVER.md` says where the time goes. On 2027-01-01 sharing out the joints of a crowd among threads was tried and did not pay.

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
