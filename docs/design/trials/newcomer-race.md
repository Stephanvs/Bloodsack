ISSUES

# Last lap: a newcomer trial

I used the author guide as a reader familiar with C#, TypeScript and Rust. The game works, but the trial found a browser terrain failure and a difference between raw-asset and baked-asset replay. I changed my game to get past the first. I did not change the engine.

The source project is [last_lap](E:/bloodsack-swarm/work/newcomer-race/last_lap). The final distribution is [playable-package](E:/bloodsack-swarm/work/newcomer-race/playable-package), and the browser build is [build/web/last_lap](E:/bloodsack-swarm/work/newcomer-race/last_lap/build/web/last_lap). The live log was kept in `.scratch/newcomer/log.md`, with timestamps, commands, exact output and elapsed times. Stop durations below are approximate and include investigation; build durations in the log are measured.

Four pictures:

1. [Title after reopening the saved best lap](E:/bloodsack-swarm/work/newcomer-race/title-playable.png).
2. [Two players, two cameras and four cars](E:/bloodsack-swarm/work/newcomer-race/split-playable.png).
3. [A completed recorded race](E:/bloodsack-swarm/work/newcomer-race/race-completed.png).
4. [Baseline browser mode with phone controls](E:/bloodsack-swarm/work/newcomer-race/web-baseline-playing.png).

## What was made and checked

There is a 24-checkpoint, one-lap course over a heightfield, with a matching road, sky, textured trees and poles. The pole model has a separate `.gltf` and `.bin`; the tree has a generated PNG. All models and audio were made for this game by code. The cars use `phys3.Car` wheels and springs, collide with one another, and push loose crates. Two opponents steer towards successive checkpoints. One person has the whole screen; two have side-by-side views. The pages provide title, pause, settings, per-player controls and an end. The best lap survives a new process.

The first tool build took 13 seconds. The first generated game compiled in 24 seconds; building and taking its first silent offscreen picture took 31.84 seconds altogether. It worked on the first attempt once run from the project directory. Later build times, including both browser variants and packing, are in the live log.

The final `sack check` passed all seven tests, the determinism proof, the system-call check and all seven named asset files, ending with `ok: all is well`. It took 182.14 seconds. The tests cover countdown and suspension, solo and split views, pause, repeat/snapshot behavior, silent audio and captions, a finishing input recording with exact replay and a saved best lap, and replacing each player's accelerator binding. The final browser build succeeded in 99.22 seconds; the final package was built and started successfully in 42.94 seconds.

The finishing run used ordinary gamepad input from a test controller, not edits to the world. The development executable and the same release executable with the original asset folder produced identical parsed state dumps. A fresh process read the resulting save and showed the best lap. Physical gamepads and a real handset were not used.

## Engine faults, worst first

### Browser heightfield drawing stops before play — about 13 minutes

At about 16:45 CET I wanted the guide's heightfield renderer to work in the browser. I used `ground.Show` and `ground.show(w.terrain, w.transform)` as described, built with `sack build --web`, and served the entire output with the guide's Python server and explicit module/WASM MIME types.

The build succeeded. Edge stopped after three graphics-recovery attempts:

```text
Binding size (256) of [Buffer (unlabeled)] is smaller than the minimum binding size (336).
binding: 1, visibility: ShaderStage::Vertex
buffer: {type: BufferBindingType::Uniform, minBindingSize: 336, hasDynamicOffset: 0}
ground_vs / ground_fs, group 1
```

Normal mode and `?test-device=baseline` gave the same error. This was not established from my racing scene alone: [starter_probe](E:/bloodsack-swarm/work/newcomer-race/starter_probe) reproduces it with one 32-cell sloping terrain, a camera and sun, and the guide's drawing loan. It needs no cars, physics, pages or external assets. Its [31-line program](E:/bloodsack-swarm/work/newcomer-race/starter_probe/game/game.blood), [error picture](E:/bloodsack-swarm/work/newcomer-race/web-terrain-probe-failure.png) and [browser diagnostics](E:/bloodsack-swarm/work/newcomer-race/ground-probe-diagnostics.json) are preserved.

Shortest reproduction: build that project with `sack build --web`, serve its web output as the guide describes, and open it in Edge. The scene stops at the uniform-binding error. The original failing race web folder is also preserved as [web-ground-failure-build](E:/bloodsack-swarm/work/newcomer-race/web-ground-failure-build).

My workaround was to generate a glTF grid from the same heights and draw that model. Physics still uses `worlds.Terrain` and `stand_on`; neither the heightfield nor its collisions was replaced. This let the same game source run on desktop and browser without changing engine files. The smallest preventive engine change is to make the browser ground binding agree with its shader and include this plain-heightfield startup in browser verification. A guide warning would help authors meanwhile, but would not fix the failure.

### Baked assets change a recorded race's outcome — about 6 minutes

At about 17:01 CET I inspected the packaged recording's picture rather than treating exit status 0 as proof of a finish. It had reached only checkpoint 14 of 24. The matching headless and development runs finished at checkpoint 24, with a lap of 1,019 ticks, or 16.98 seconds.

I kept the exact version used for this comparison. Use [final-package](E:/bloodsack-swarm/work/newcomer-race/final-package) with [replay-probe-race.txt](E:/bloodsack-swarm/work/newcomer-race/replay-probe-race.txt). Its matching [source](E:/bloodsack-swarm/work/newcomer-race/replay-probe-game.blood.txt), [tests](E:/bloodsack-swarm/work/newcomer-race/replay-probe-tests.blood.txt) and [headless state](E:/bloodsack-swarm/work/newcomer-race/replay-probe-headless.json) are preserved separately from subsequent control changes.

From that package folder:

```sh
./last_lap.exe --offscreen --silent --replay ../replay-probe-race.txt --dump packed.json
./last_lap.exe --offscreen --silent --assets ../last_lap/assets --replay ../replay-probe-race.txt --dump raw.json
```

The ordinary package run ended at engine tick 1,199 with 14 checkpoints and no best-lap save. Changing only `--assets` on the same release executable produced tick 1,200, all 24 checkpoints, the best-lap save, and exactly the headless state. The development executable agreed with that result too. [package-final.json](E:/bloodsack-swarm/work/newcomer-race/package-final.json) and [package-raw-final.json](E:/bloodsack-swarm/work/newcomer-race/package-raw-final.json) retain the comparison.

This isolates the observed difference to the asset-root/baked-asset path; it does not prove a release compiler or physics arithmetic fault. I did not inspect the internal cause. Startup/load scheduling is a possible explanation for the first differing tick. The preventive change is to preserve recorded behavior when packing assets, or clearly report an incompatible replay. A test comparing raw and packed playback would have caught this case. Using the original asset folder is a working author workaround.

## Bad messages and tool behavior

- **Project folder versus package folder, about 1 minute.** I tried `sack run E:/bloodsack-swarm/work/newcomer-race/last_lap` because `run --help` accepts `FOLDER`. It answered that `last_lap/package.blood` was missing. Its own `new` had put the manifest in `game/package.blood`. Changing into the project and running `sack run` worked. Accepting a generated project root, or naming `FOLDER/game` explicitly in help, would prevent this stop.
- **Generic ownership hint, about 1 minute within the car investigation.** A borrowed optional `Car` could not be assigned back; the compiler's alternatives included `.to_owned()`. That call was then refused because this payload was a `phys3.Car`, not a value with that method. Explicit `.clone()` worked. Naming the applicable operation for the actual payload would have saved a round trip. Most other compiler messages gave the exact correction.
- **Failure output repeats all tests, about 1 extra minute.** One failed full check first ran `blood --json test game` for 31 seconds, then `blood test --show-output game` for 26 seconds. Four passing tests and the failure ran twice before the useful answer appeared. These exact commands are in the tool's progress log. Reusing the first output, or rerunning only failed tests, would remove this extra wait. The ten-second progress messages themselves were useful.

## Missing guide recipes and wrong assumptions

- **Keeping a car's state, about 5 minutes.** I wrapped `phys3.Car` in an optional component field. My local modifications drove the space, but stored speed, wheel drop and ground contact remained at their initial values. Assigning the borrowed payload back was refused. The working sequence was to match it, clone it into an owned `Car`, drive that value, then store it back. A small optional non-Copy payload example would have prevented this. Public JSON diagnostics showed speed near 5 m/s and all four wheels grounded after the correction.
- **Joining `Car` to `Part`, about 3 minutes.** The API explains that `body_of` exists after the first physics step, but there is no car-in-a-game lifecycle recipe. I initially ran `step_for(..., 0)` in `fresh` to obtain body IDs. Since Play calls `fresh` from `update`, `try_game` correctly reported that `phys3.simulate` and `phys3.walk` had run in an undiscovered `update` branch. I instead let the first ordinary fixed step create bodies, then initialized the cars. A short `Car`/`Part` example should show this order. The determinism test caught the mistake.
- **Loading and scripted Play, about 4 minutes.** My fixed five-frame waits worked for the small starter and failed after adding the larger height mesh. An input was consumed during loading, so the script stopped on Join. I initially mistook zero samples for an audio problem. `front.ui.outline()`, the page name and mixer counters exposed the real state. Waiting for the Play button, asserting Join, pressing Start, and asserting `playing()` fixed it. The guide should show this state-based automation pattern alongside its short recordings.
- **Raw movement versus rebound actions, about 4 minutes including checking the fix.** This was my game bug. `move_dir()` still reads WASD and arrows, so using it as an analog fallback made old W accelerate even after rebinding Gas to I. A new two-player test failed on that behavior before the correction. Reading `stick(.Left)` separately leaves keyboard and pad buttons to their named actions. Both seats can then replace their bindings.

Other avoidable mistakes were mine: I used labels for scalar parameters despite the guide's warning, put `.to_owned()` on an already-owned join value, guessed the wrong failure type for `headless.files`, and reused values after moving them. Each received an actionable compiler message. Requesting the whole `std.sys.Host` bundle in my test helper also caused a `.Process` capability error. An untouched generated starter passed; narrowing my helper to `std.sys.Fs` resolved it. There was no template defect.

## Browser and player observations

The static-server recipe worked as written. Apart from the terrain drawing workaround above, I needed no separate browser game implementation. Starting with one joined player gives the entire screen. Normal Edge and baseline mode both reached actual play with the model-heightfield version.

The phone check used a 430 by 932 emulated touch display, not a handset. A left stick and four round action buttons appeared after a touch on the game canvas. My first action order used the four slots for gas, brake, left and right, hiding recovery. That limit is documented; it was my ordering error. The final order puts Recover before redundant steering buttons, and shorter labels fit better, although Recover still wraps. A fresh race with captions on reached 18 km/h under simultaneous touch input. Basic two-thumb driving works in emulation; I did not complete a full race with thumbs. The prior checkpoint resumed through Back to game, as documented.

A parked car initially stayed at zero during a touch hold. Turning captions off seemed to fix it, suggesting that the caption band swallowed virtual controls. That comparison was confounded by car position and collisions. A fresh race worked with captions on, so I did not count it as an engine fault. Resolving this false lead and a script that assumed settings focus reset took about 12 minutes. The settings correctly remembered their previous focus; my script needed to observe it.

I looked at the pictures as a player. Initially the wheels floated because my wheel state was not retained. Terrain also poked through the middle of my road: one broad strip interpolated the curved heights too coarsely. Subdividing it across its width fixed that. Cars initially filled too much of the lower frame; moving the camera back and looking closer improved the view. Terrain, trees and posts cast visible shadows. The split view and HUDs are readable, but the start gantry can cross the camera. The caption band reserves substantial space even when a caption has expired. On the phone, an idle car and its distant road are less informative than a race in motion.

Collisions can tip an opponent onto a crate. The opponents follow the course, but have no general obstacle avoidance or recovery after a rollover. The player has Recover. This is a small playable trial game, with one course and one lap, rather than a finished racing product.

## What was pleasant, and what was not established

The package table, public signatures, `sack new` and package additions were enough to find most of what I needed. Units and facing directions were explicit. Entity/component storage, the generated system calls, camera splitting, built-in pages and per-seat input fit together without registration code. JSON state, UI outlines, silent tests and offscreen pictures made mistakes observable. `try_game` found a lifecycle error that ordinary gameplay tests missed. Saving and reopening the best lap needed very little code.

For a Rust reader, the implicit borrow/copy behavior around joins and enum payloads needs care. For a C# or TypeScript reader, there are no imports, a label initializes a final options struct rather than naming a parameter, and service/capability requirements are part of the call contract. The guide explains these rules; my first attempts still fell back to familiar syntax.

I did not listen through speakers, send desktop input, or test real controllers, a real phone, or two human players. The sound test established nonzero samples and the actual captions `[engines hum, centre]` and `[racing music, centre]`. I did not add AI rollover recovery or change either engine fault. No full repository verification was run.

Outside the permitted author material I read only the required Blood skill and supplied setup/safety material, plus the generated project's own notes and scaffold. The online skill lookup failed, so I used its installed compiler copy. A short local Edge DevTools script handled the requested headless browser checks. I did not read engine source, repository examples, engine test files, design documents, git history, or any previous trial report, even after a stop passed ten minutes.
