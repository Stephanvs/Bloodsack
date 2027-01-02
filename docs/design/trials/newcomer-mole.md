ISSUES

# Newcomer five: a mole game

This is a timed author trial by a developer familiar with C#, TypeScript and Rust, but new to Blood and Bloodsack. The engine began at `369a2b6a`. I used the author guide, its topic pages, the linked Hopper example, the public API lists, `sack find`, and `blood show`. I read Blood's bundled 0.0.30 skill before editing Blood. I did not read engine implementation files or design documents. All play was hidden and muted.

## What I made

Molelight is a small side-view digging game outside this repository, in the requested trial project. Its authored level is 48 by 32 one-metre cells, with soil, grass and undiggable stone. The mole walks, jumps, digs beside itself or below, and falls through the opened ground. Two loose stones use rigid-body physics and lose their support when the map changes. Twelve gems, three beetles and three fixed lamps occupy the mine. Beetles use a ray for sight and `nav.seek` for pursuit. Three hits end a run; six collected gems also give an end.

The mole carries a lamp. Gems glow, fixed lamps light the chambers, and the tile layer casts shadows at the earth's edges. Dust is a small 2D effect description; pickups use a scaled built-in effect. The short sounds are the built-in click, coin, hit and jump. The starter's title, pause, settings, end and typed high score remain. Keyboard, gamepad bindings and browser touch controls use the same actions. Portrait play uses a narrower camera area.

The game has **355 lines of Blood**, with **189 lines of tests**, counting blank lines. Its dependency-free asset script is 82 Python lines and writes a 48 by 16 pixel atlas and a 58-line level file, including its 32 map rows. No assets were downloaded. The scaffold's bundled fonts and notices were retained.

The actual guide hour ended just after 09:26:32 UTC. I began the game at about 09:27:45. The first inspected native picture existed at about 09:40, roughly 13 minutes later. By about 09:54, the native and browser runs, saves, menus and touch digging, walking and jumping had been exercised. The second repair regression passed at about 10:07. That is roughly 40 minutes for the game, its checks and the second fault investigation, after the guide hour. Finishing this record and its local commit added a few minutes. The supplied compiler and shared cache were already available; these are not cold-install measurements. I ran at most two heavy jobs at once.

![Molelight on the native desktop renderer after an input-only digging recording.](newcomer-mole-desktop.png)

From the external project's root, the ordinary author commands work:

```sh
python make_assets.py
blood run sack_tool.main -- run --offscreen --silent --replay play.txt --png demo.png
blood run sack_tool.main -- run --offscreen --silent --replay trial/full-run.txt --png end.png
blood run sack_tool.main -- build --web
```

`play.txt` is a short ordinary-input digging demonstration. `trial/full-run.txt` continues with movement, digging and jumping until a three-hit end. The browser delivery is the whole generated `build/web/newcomer5` folder. It uses the same game source.

## The first page, timed separately

The clock started at 08:26:32 UTC. These are elapsed wall-clock minutes, including builds, reading and taking pictures. The requested three edits and final check were complete at minute 6.4. I continued with guide exercises for the rest of the requested hour before beginning the mole game.

| Step | Minutes for the step | Completed at minute | What happened |
|---|---:|---:|---|
| Build the tool and create the starter | About 1.6 | 1.6 | The documented tool build worked. `sack new` made the game, guide, API, tests and recording. No `BLOODSACK` setting was needed. |
| See the original game | About 1.5 | 3.1 | The page's `shot --replay play.txt` alternative showed three yellow stars, a blue basket and the score. The first literal `blood run ... shot` command itself took about 78 seconds. |
| Check the original game | About 0.5, overlapping the picture | 3.4 | Four tests, determinism, system reachability and the asset check passed. |
| Change the colour | About 0.7 | 4.1 | Replacing the one colour expression made the basket orange. The rest of the recorded scene stayed the same. |
| Change the speed | About 1.3 | 5.4 | The same one-second D recording moved the edited basket 8.0 metres. My first baseline reached the right-hand clamp, so its displacement was not a valid speed ratio. |
| Draw something and check | About 1.0 | 6.4 | The exact circle line made a yellow sun in the upper left. All four tests still passed. |

There was no blocking word or missing step on this first page. The visible expected results were particularly useful. I would keep the offscreen command beside the edits and add a short instruction to use the same recording when comparing movement. A supplied half-second movement recording would avoid my boundary mistake.

![The three first-page edits: an orange basket and a yellow sun.](newcomer-mole-first-hour.png)

During the rest of the guide hour I tried native offscreen play, browser play, pause and settings, saves, the level and tile-room recipes, removing support below a body and a walker, snapshots after a tile edit, actions, a gamepad, 2D light, effects and a direct chase. The exact level and tile-room examples passed four tests. Both added support-removal tests passed. A changed map and falling walker resumed to an identical dump after restoring a snapshot. The gamepad and rebind tests passed. A real desktop process saved a positive score, and the next process showed it on its title.

## Engine faults, worst first

### 1. The touch Pause button disappeared after using an action control

The portrait game initially showed Pause in its upper right, together with the generated movement stick and Jump, Dig and Dig down controls. Touch-only digging, walking and jumping worked, including collecting two gems. But Pause disappeared during that sequence, and tapping its old place did nothing. This prevented pausing with the visible phone controls. Keyboard Escape was a workaround.

The smallest sequence I observed was a fresh round in the same 390 by 844 touch context, then one tap on the generated Jump control. A short stick movement alone retained Pause. The relevant author setup was a normal `pages.Front`, `v.hud()` and `pages.Look.actions`; no custom touch controls or browser-specific game source were present. The action declaration was:

```blood
const JUMP: sack.Action = sack.Action {
    name: "Jump", buttons: [.Space, .W, .ArrowUp, .PadSouth]
}
// The ordinary pages.Look contains actions: [JUMP, DIG, DOWN].
```

With Pause visible, this real touch made it disappear while the mole jumped:

```js
await page.touchscreen.tap(335, 776);
await page.waitForTimeout(200);
await page.screenshot({path: 'after-jump.png'});
```

I reported it immediately and did not inspect the engine. The coordinator confirmed that the on-screen controls presented as a gamepad, which made the page think touch had ended. Another worker repaired it in `05301817`, `fix(pages): keep Pause while fingers use the controls on the screen`, and introduced the public `Input.by_touch()` query. I rebased and refreshed the game's engine copy at the coordinator's request.

The regression passed at about 10:07. In a fresh identical touch context I repeated the same sequence exactly once: quick Play, dig down, stick left, Dig, stick right, quick Jump and quick Pause. The inspected gameplay picture retained Pause after the action controls, and the next picture showed the pause menu. The live log said `Paused. Go on, button, 1 of 4`. No keyboard workaround or game-specific change was used.

### 2. A quick touch did not press Play

On the original engine, several ordinary quick taps on the starter's visible Play button did nothing. A touch held for 120 ms at the same place worked. This blocked quick touch interaction, but I could continue with held touches and keys.

The shortest reproduction was the generated 2D starter, built with `sack build --web`, served as the browser guide says, and opened in muted headless Edge with a 390 by 844 viewport, `isMobile: true` and `hasTouch: true`. Its canvas had those exact CSS dimensions and scale 1. Once the title was ready:

```js
await page.touchscreen.tap(195, 409);
await page.waitForTimeout(500);
await page.screenshot({path: 'after.png'});
```

The picture still showed the title. As a control, the same browser accepted this real touch:

```js
const cdp = await page.context().newCDPSession(page);
await cdp.send('Input.dispatchTouchEvent', {
  type: 'touchStart', touchPoints: [{x: 195, y: 409}]
});
await page.waitForTimeout(120);
await cdp.send('Input.dispatchTouchEvent', {
  type: 'touchEnd', touchPoints: []
});
```

That picture showed play, Pause and the automatic movement stick. Turning off menu reading with the documented F6 hold did not change the failure of a quick tap. This was not a viewport-coordinate error.

I reported it immediately. Another worker repaired the engine in `9684fa19`, `fix(input): hear a finger that came and left between two frames`. At the coordinator's request I rebased, refreshed the game's engine copy and rebuilt the browser delivery. At minute 40.5, exactly one ordinary quick tap at the same coordinate successfully started play. I inspected the before and after pictures. I did not read or change the repair implementation. The clock kept running during the repair.

## Places where I stopped during the guide hour

| Wanted | First attempt and expectation | What happened and time spent | Smallest useful change |
|---|---|---|---|
| Find digging and tile deletion | `sack find dig`, expecting an editable tile recipe | Dungeon generation and names containing `digest` led the results. `remove tile` had no result. About a minute of searching; the levels page supplied the operation. | Index an example that erases a tile and refreshes collision. |
| Find a 2D lamp and its darkness | `lamp`, `shadow`, `dark`, `ambient` | Mostly 3D and renderer internals. `light2` found `Scene.light2`; the components page and API explained `Scene.ambient`, `casts` and `glows`. About two minutes of lookup, spread between exercises. | Give the first page's lamp row a 2D recipe alongside its 3D one. |
| Convert a world position to a tile | Guessed `Grid.coords` and looked at `Grid` | The type's fields did not list its methods. The first error suggested unrelated names. `sack find worlds.Grid` immediately found `cell_at`. About a minute. | List associated public methods with a shown type, or link directly to that list. |
| Give a 2D loose body a box shape | Guessed `phys2.Shape.box` by analogy with 3D | It was refused. The public 2D API named `Shape.rect(width, height)`. Under a minute. | Suggest the nearby 2D rectangle in this diagnostic. |
| Use optional APIs | `blood show worlds.TileMap` before adding the package | It said the definition did not exist. `sack add worlds phys2`, as the levels guide says, made it available. Under a minute. | A missing optional engine name could name its package and the `sack add` command. |
| Drive browser menus in a script | Sent Down and Enter back to back | They could land in the same game frame, so I selected the old focus. Waiting briefly between navigation and activation worked. About two minutes to make my script reliable. | A browser-input example should separate game frames, as the headless examples already do with `step`. |
| Diagnose a browser console error | Fresh starter browser build | It requested `assets/star.png.color.baked`, received 404 and then rendered the original PNG correctly. It happened again on another load. No functional block. | Avoid logging an expected optional-file miss as a browser error. |

My own runner mistakes are separate from engine faults. I asked for a nonexistent `game/main.blood` before rereading the layout, launched a few targeted test commands from the wrong working folder, and initially treated the test filter as a regular expression. The compiler refused the latter commands without running tests. My first starter bot caught one star rather than the three I had assumed; one was enough for the save experiment. An optional image-comparison attempt found no Pillow installation, so I made no numerical pixel-parity claim.

A later chunk-boundary exercise initially left a walker standing after erasing a tile. Its state dump showed a floor one metre higher than intended. I had read only the `fill` signature and used `(48, 1)` as its far corner, making a two-row floor. The existing comment explicitly says both endpoints are included. Correcting it to `(47, 0)` made the walker cross the seam and fall through the distant edited cell. No engine or documentation repair was needed. This took about three minutes to diagnose and retest.

Two type-inference surprises each cost under a minute to correct: an `if` with `.None` needed an explicit `Option<phys2.BodyId>` result type, and `.Some(hit.body) == body` lacked an expected type on its left. `body == .Some(hit.body)` supplied one. The diagnostics clearly asked for the missing type or owner. A small version of these examples would help the guide's seven Blood rules.

## Guesses and recipes that worked first time

- The scaffold, offscreen recording and all three first-page edits worked as written.
- `keep_max` and a typed `read` were enough for a record. The desktop host wrote it after the frame.
- The level recipe required no hand-built collision mesh. Erasing a tile and retaining `stand_on_tiles` released both a settled rigid body and a walker.
- The tile-room recipe removed the door's shadow caster with its collision while leaving the other layer in place.
- A left-stick event moved the edited basket at its configured speed. Rebinding an action to D claimed D, and clearing that binding returned D to ordinary movement.
- `Scene.ambient`, `ShapeStyle.casts`, `glows` and `Scene.light2` produced the expected direct shadow. Software and native pictures were visually very close. Their PNG hashes were different.
- A CPU `fx.Part`, `Stage.burst2`, `fx.step2` and `fx.draw_discs` drew a 2D library burst and let it end without an extra drawing layer.
- The complete chase recipe passed its approach-and-stop test and `sack.try_game`.

## Every `sack find` query so far

These are author lookup results, not a claim that the engine ought to provide a game-specific type for every word.

| Query | Did it help? |
|---|---|
| `dig` | Poorly. Dungeon generation first, then `digest` substring matches. |
| `tile` | Partly. `stand_on_tiles` was useful, but GPU tiles appeared first. |
| `lamp` | Mostly 3D; did not lead me to the flat picture. |
| `shadow` | Mostly renderer and shader details. |
| `chase` | Yes. A short `nav.seek` example. |
| `save` | Very good. `keep_max`, `keep_min`, typed reads and writes. |
| `dust` | Partly. `fx.landing_dust` appeared after atmosphere math. |
| `touch` | No mobile-input lead; mostly collision and asset names. |
| `light2` | Yes. `Scene.light2` first. |
| `2D` | Broad results, beginning with the effects library. |
| `jump` | Built-in sound first; no walking recipe. |
| `collision` | Partly. Found tile collision after an unrelated streaming member. |
| `button` | Yes. `gui.View.button` and an example. |
| `rebind` | Yes. `Input.rebind` and `rebind_one`. |
| `gamepad` | Yes. Device, action and simulation-hand APIs. |
| `particle` | Found the particle types, but no short creation recipe. |
| `tiles` | Partly. Useful tile sets after GPU ray tiles. |
| `dark` | Mostly 3D and GUI themes. |
| `ambient` | Mostly atmosphere; no direct 2D ambient lead. |
| `remove tile` | No result. |
| `line of sight` | Only a 3D ray result. |
| `raycast` | No result. |
| `mover` | Yes, after a navigation type. |
| `point` | Too broad for tile coordinates. |
| `coordinates` | Mostly animation and terrain internals. |
| `camera` | `Camera2` eventually appeared, behind other camera types. |
| `flash` | Suggested effects; did not find the sprite-paint recipe. |
| `occlusion` | Mostly sound; did not help with a flat lamp. |
| `cell` | Very broad, including an unrelated saved-value result. |
| `worlds.Grid` | Excellent. The type and its associated functions, including `cell_at`. |
| `erase` | Yes. `TileMap.erase` first. |
| `collider` | Yes. The public physics types and constructors. |
| `gem` | Only substring matches in `arrangement`. |
| `double tap` | No result. |
| `aloud` | Found the menu-reading APIs, without suggesting a special touch gesture. |
| `effect` | Yes, the library and description types. |
| `puff` | Mostly volume smoke and renderer details. |
| `2D dust` | No result. |
| `spawn` | Yes. Entity and spawn-queue APIs. |
| `pause` | Partly. Found `pages.pause` after cinematic pause, but did not explain touch-origin behavior. |

## Stops while making the game

| Wanted | Tried first, expected and actual result | Time and smallest useful change |
|---|---|---|
| A reusable test setup that loads files | Put `provide { std.sys.Host }` inside `begun`. I expected a helper to grant the test's file access. The compiler refused it and explained that only `main` and test roots grant the whole machine. | Under two minutes. I passed the file map into a pure helper and granted access in each test. The diagnostic was good; a file-loading setup helper on the testing page would help. |
| A small pickup sparkle | Used `fx.pickup()` at the gem position. It worked, but its default ring obscured the small mole. | Under a minute. The public API showed that a `Transform3` scale applies to a whole flat effect too; scale 0.35 fitted the game. A short scaled-2D-burst example would save that lookup. |
| Know whether the final author check was still working | The eleven tests passed, then the command continued through its remaining queries without naming a new phase. I looked at the log. It eventually returned success. | About two minutes of uncertainty after the test result in this run. Name the remaining analysis or inspector phase, as builds already do. |
| Confirm a best score after closing | After a full recorded run saved 55, I replayed the short demo into the same explicit output save file. The next title showed 53. | About a minute. The public `Recording.saves` field clarified that a replay starts with its recorded saves. Running the full recording and then a fresh process without a recording correctly showed Best 55. Explain the recorded starting saves beside `--replay`; this was not a `keep_max` failure. |
| Pause after using touch actions | Used the generated controls and then the visible Pause position. The control had disappeared. | A real engine fault, reported and repaired externally as described above. No game-specific workaround was added. |

I did not need to look into the engine after being stuck for fifteen minutes. The two actual engine faults were isolated through input, pictures and public API access, then repaired by another worker. Copying the newly authorized engine versions into the trial's vendored copy was an intervention for those retests. No engine update command appeared in `sack help`; this was not part of the ordinary first-page setup.

## Browser against desktop

The software shot and native desktop picture were visually very close. The live Edge keyboard demonstration reached the same visible counters as the short native recording: two gems, three dug cells, score 53 and no hits. I did not claim numerical pixel parity. The later browser end used live timed keys, while the desktop end used an exact recording, so their later scores were not a same-input comparison.

The native recording ended with three hits and score 55. A fresh native process, with no recording, showed Best 55. The live browser run reached its three-hit end with Best 54. Closing and reopening its isolated persistent Edge profile offered the saved checkpoint; Back to game restored the end and Best 54. Browser pause and settings worked with real keys. The checks also exercised Again and a fresh mine.

The web build needed no separate game source and produced a 5.0 MB delivery. Its reported phases for the first Molelight build were 31 seconds reading the API, 52 finding shaders and 83 compiling wasm. Concurrent work and the supplied cache affect those wall times. The static server's module and wasm MIME settings came straight from the browser guide.

On the 390 by 844 touch viewport, the build offered a horizontal stick and the three current action buttons with useful labels. I used real touch events for Play, digging down, facing and digging beside the mole, walking right, collecting two gems and jumping. The narrower camera kept the mole readable. The touch failures were the two faults above, not a missing game input path.

![Molelight in portrait Edge with the engine's generated touch controls.](newcomer-mole-browser.png)

The browser console still reported a missing optional `tiles.png.color.baked` before loading the original PNG successfully. Its other warning said the browser ignored `powerPreference` on Windows. Neither stopped the game. No module, shader or wasm error blocked startup.

Touch was emulated in headless Edge, not tested on a physical phone. Gamepad bindings, movement, jumping and digging were exercised through the engine's simulated gamepad input, not a physical controller. Sound commands were checked through the silent simulation's heard counts; I made no speaker-listening claim.

## Checks and boundaries of the result

The external game's `sack check` returned success with all eleven tests, system reachability and both declared assets. Its determinism proof named four standard image-reader exceptions: `image.image_try_write_out_u8`, `image.png_decode_frame_into`, `image.png.inflate_rows_into` and `image.tiff_check_chain`. I did not inspect those implementations. Optional-package notes about unused `fx.follow3`, `fx.draw_glows` and `worlds.show_problem` were informational.

Those checks passed on `9684fa19`, before applying the second external touch repair. After that repair, the requested browser touch regression passed on `05301817`. The full repository gate was not run locally; repository CI verification remains pending. I changed no engine implementation and never pushed. This repository receives only this report and three pictures. The playable game, asset script, recordings, saves and build products stay outside it.

The complete native and live browser playthroughs exercised a loss. The six-gem end condition is implemented; I did not play a complete six-gem winning run.

## Marks

| Part | Mark out of 10 | What would make it a 9 |
|---|---:|---|
| Getting started | 9 | It already reached 9 in the supplied environment: a running scaffold, three obvious edits, useful pictures and tests. A similarly clear compiler-install path would be needed outside this prepared setup. |
| Guide | 8 | Keep the strong first page and complete level recipes. Add a short 2D lamp/dig/effect path, plus the small file-loading test helper. |
| Error messages | 8 | Keep the precise capability and expected-type diagnostics. Suggest the nearby 2D shape and the package command for an optional engine name. |
| Names | 8 | Most game-facing names are clear. Make associated methods easier to discover, and show 2D counterparts when a 3D name is guessed. |
| `sack find` | 5 | Rank author tasks above renderer internals, index common phrases and examples, and avoid substring noise such as `gem` finding `arrangement`. Known-type searches already worked well. |
| Browser build | 7 | The single command and same source are good. Both touch regressions need permanent coverage; reduce the slow repeated preparation and the alarming optional-file 404s. |
| Whole | 8 | The engine let me make this game quickly after the guide hour. A 9 needs reliable touch menus and discovery that starts from ordinary 2D game tasks. |
