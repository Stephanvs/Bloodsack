ISSUES

Lantern Valley was made as a newcomer trial on 2 January 2027, beginning at 13:51 CET. I used the guide, its topic pages, the tool's help, public lookup and `blood show`. I did not read engine source files, design documents, other trials or unlisted examples. `blood show sack.Recording.parse` did expose the public function's implementation; that was the permitted author-facing route I used to learn hand syntax. I made no engine changes and never pushed.

One protocol deviation is worth recording: I read the browser and physics topic pages through the guide before making their own targeted `sack find` queries. I stayed within allowed author material, but did not consistently follow the requested search-first order at that point.

The original engine was `swarm/joined` at `4580f2e2`. At the coordinator's request I rebased once onto `87be5422`, refreshed the copied author packages and repeated the failing pose recording unchanged. This distinction matters: the original fault was real, and the repaired tool subsequently saved the same edit. I did not take later API or number-formatting changes. This game's constructor therefore remains the version with `Terrain.new(..., edits: ...)`.

**What was made.** The external `newcomer6` project has a 321-line game, 59 lines of tests, one level and an 18,354-byte ground-edits asset. It has a walking and jumping character, pushable crates, five lanterns lit nearby with an action, a lamp, sparks and a chime for each, two small creatures that follow routes and face a nearby player, a slow finish, an overview camera and an end page with a saved best time. Shapes and sounds are built in. There are no downloaded assets or separate browser game sources.

The level has 30 instances of eight kinds: nine trees, six rocks, one hut, four fences, five lanterns, two crates, two creatures and one mud patch. All placement positions came from the tool. Two trees were copied together and moved together. The hut and a rock were turned and scaled through the repaired tool. The ground began flat. Two Raise gestures made hills, Lower made the muddy dip, Flatten was used on the already flat hut site, and Material painted the path. I never wrote a height, paint sample or level position by hand.

The successful ground hand contains ten clicks, five brush gestures and one camera-pan drag. The four saved-checkpoint recordings that produce the final level contain 101 clicks: 69 in the original authoring/recovery hand, nine in the repaired hut pose/save, twelve in the camera correction/save and eleven in a second kind's pose/save. They also contain four camera-pan drags, one two-entity duplicate and 28 group nudges. These include the failed pose and its recovery, but not every exploratory replay. Pointer-path interpolation was generated every three screen pixels; a hand recording with widely separated pointer positions made separate dabs.

I briefly used the brief's text fallback for the hut's rotation and scale after the tool could not save them. Every `at` literal stayed unchanged. After the repair I restored the pre-pose level and saved the turn and scale through the tool instead. The final asset therefore has tool-authored positions and poses. Its scale is written as `1.149999976158142` for the typed `1.15`; the coordinator reports a later formatting repair, which I did not retest.

**The first page, with a clock.** Setup, walkthrough and its check took about eight minutes, within the half-hour limit. The environment initially failed because my shell invocation did not resolve its path. Explicitly invoking Git Bash fixed that before Blood ran. Building the tool then took about three seconds. `new --3d` took seven seconds and needed no `BLOODSACK` setting. The first software picture checked code for twelve seconds and built for fifteen seconds. It showed a blue ball, green board, falling yellow boxes and the score.

The page's next instructions did not fit its 3D option. There was no `draw_basket`, no speed `15.5` and no matching 2D background line. I found `BasketKind.mesh`, speed `7.0` and `draw_yard` in under a minute, changed the ball to orange and the speed to `3.5`, and captured each edit. The supplied recording does not move, so the static speed picture alone proved nothing about speed. Adding the exact 2D sun expression gave a tiny mark rather than a sun near the upper left. The guide's requested check passed all four starter tests. A small 3D branch in the first page would prevent this confusion.

**Engine faults, worst first.** On the original version, applying uniform scale through the numeric pose editor changed the picture but blocked preserving the level. For a newly placed hut the source panel said, `The new placement's pose or tiles could not be written.` For a reloaded hut it said, `The size needs a number above zero.` The typed size was `1.15`. Review and Save disappeared, leaving Reload and restart. Undo recovered the unsaved placements, so I saved the level before trying the loaded-instance case. About ten minutes went into identifying the failed action, recovering, trying the saved case, looking up level syntax and making the temporary fallback; the later repair repeat and refresh were separate work.

![Original source refusal after applying a positive size.](newcomer-valley-size.png)

The small trigger is a world with a level-loadable `Hut` containing a `Transform3` and a visible mesh: place one, select it, enter uniform Scale `1.15`, press Apply numbers and open Level file. The coordinator confirmed that rotation is not required for the fault; my exact tested repeat also entered Turn `[0, 35, 0]`. This is the essential declaration shape:

```blood
@derive(sack.Entity)
pub struct Hut {
    pub transform: sack.Transform3 = sack.Transform3 {}
    pub mesh: sack.Mesh = sack.Mesh { model: sack.BOX }
}
```

`hand-existing-pose.txt` is the complete, unchanged reproduction in the external trial project. Start it with the original `valley-before-pose.level` checkpoint, the trial's ground asset and the original inspector build. It selects the hut, types the turn and positive scale and applies them. `hand-fixed-pose-save.txt` has that exact recording as its prefix, followed only by opening source review and saving. After the single refresh, Save worked and the hut entry contained `turn: [0, 35, 0]` and the positive scale. The coordinator independently confirmed and repaired the numeric-value loss. The original fault remains part of this trial.

For reproducibility, this is the full small hand recording used on the saved level. The accompanying gameplay recording presses Enter after five frames, waits ten, presses V for the overview, then waits 600 frames. Run it with `sack run --inspect --offscreen --replay edit-play.txt --hand hand-existing-pose.txt --png pose.png`.

```text
sack recording 1
seed 1
opening 1
movement 1
step 30
tap F2
step 2
pointer 600 400
down MouseMiddle
step 1
pointer 400 400
step 2
up MouseMiddle
step 2
pointer 403 466
tap MouseLeft
step 3
pointer 1050 645
tap MouseLeft
step 1
down Control
tap A
step 1
up Control
type "[0, 35, 0]"
step 2
pointer 1210 625
step 2
scroll -4
step 20
pointer 1050 379
tap MouseLeft
step 2
down Control
tap A
step 1
up Control
type 1.15
step 2
tap Enter
step 2
pointer 1040 438
tap MouseLeft
step 3
pointer 1210 625
step 2
scroll 40
step 30
pointer 882 133
tap MouseLeft
step 3
pointer 1030 309
tap MouseLeft
step 3
```

A second fault called the selected hut `Tree 17v1`. Several kinds had the same component types with different defaults. The written level still said `Hut`; the label was wrong, not the saved kind. The coordinator confirmed that the old inspector guessed kinds by components and repaired it to use level ownership. This made me distrust the otherwise correct selection for several minutes. A useful small reproduction is `Tree` and `Hut` with the same component types and different mesh defaults, both loaded from a level, then select the hut.

The post-refresh selection picture also confirms the corrected `Hut 17v1` heading. The positive-size save and the kind label were both checked, rather than assuming that a successful build proved either one.

Same-frame pointer movement and wheel input was another concrete offscreen trap. From outside the panel, `pointer 1210 625`, `scroll -100`, `step 2` zoomed the scene away instead of scrolling the expected panel. `pointer 1210 625`, `step 2`, `scroll -40`, `step 30` routed correctly. I first reported this too broadly as a general wheel leak, then corrected the report after separating the pointer frame. The coordinator subsequently included a pointer-jump wheel repair in the refreshed version. I did not make a separate post-repair wheel comparison.

**Where I stopped.** These include mistakes I made; they are not all engine defects.

| Wanted | First try and expectation | What happened and time | Smallest useful change |
|---|---|---|---|
| Follow the first page in 3D | Use its named function, speed and sun line | 2D-specific names were absent; under a minute to find equivalents, then an unhelpful sun result | Show three matching 3D edits when `--3d` is chosen |
| Operate the inspector by hand file | Search recording and pointer terms | Queries did not give grammar; public `Recording.parse` did, about two minutes | A complete click, drag, text and wheel hand example on the testing page |
| Find the level builder | Search `level builder`, then `Build level` | Ray and navigation builders ranked ahead; correct guide link was seventh on the second query | Index the exact visible feature name as a purpose |
| Paint a path | Configure four drawing layers and select Material | No palette or explanation; about three minutes to discover the separate `Terrain.materials` names | Include source material names beside `ground.Style.layers` in the brush recipe; explain an empty palette |
| Read a field found by lookup | Follow `blood show worlds.Terrain.materials` | Compiler said no such definition and suggested unrelated names | Have lookup recommend showing the containing type for fields |
| Reach Review and Save | Scroll over the panel in the same frame as moving the pointer | Scene zoomed away; roughly five minutes across experiments | Correct event routing, and document a pointer-only frame until repaired |
| Reuse button coordinates | Continue after a placement, focus change or source action | Dirty messages, open sections and field focus moved controls; one wrong click opened a deletion prompt, which I cancelled | Keep search and commit controls in stable positions; make hand automation less dependent on pixels |
| Turn and size a newly placed hut | Apply valid numbers before first Save | Visible success, then source-save failure; recovered with Undo | Repair value transfer to source writing; keep a recoverable draft and a specific reason |
| Place rooted visual props | Use Place on surface for everything | Bounds resting gave some roots raised or buried; my centred colliders added another mismatch | Emphasize the existing Alt-origin hint in the rooted-prop recipe; show a collider offset too |
| See the player at the start | Use my first tree arrangement | Two trees obscured the camera; about eight minutes to select by ID, move together and actually save | My level needed a camera-view check sooner; the All list was the reliable recovery |
| Refresh copied packages for the repair | Copy every changed package file | I copied five test files whose helpers are deliberately absent from a new game; about two minutes | Follow the fresh-project update recipe or have an author-copy refresh command |
| Replay gamepad input | Replace keyboard action names in my recording generator | Prefix replacement changed Enter to PadWestnter; exact line-and-button error made this quick to fix | My generator needed whole-line replacement; diagnostic already helped |
| Finish a live browser route | Convert native frames directly to wall-time holds | Four lit, last approach short; second route with a longer final hold won | Treat real-time browser input as a different timing experiment |
| Observe a restored browser run | Wait for the game title after reload | Host was correctly waiting for Back to game; my 45-second wait timed out | My script should inspect the visible saved-run prompt; the guide already describes the gesture |

I also ran a picture from the engine root once. The tool clearly said the game manifest was missing and told me to go to the created project. I corrected the working directory. Early compiler errors were mine: mixing `Time.now`'s `f64` with `f32`, leaving `ground.Shelf` off a drawing helper, guessing a `files` argument on replay, and keeping a borrowed test view across stepping. Diagnostics gave exact locations; the first, second and fourth explained the correction directly. These took less than two minutes each and needed no engine-source reading.

**The builder and the ground by themselves.** Selecting a named kind, seeing its own comment and placing it repeatedly was fast. The UI's actual term is Place on surface, while the guide says Place on grid. The UI keeps placing on ordinary clicks, while the guide says to hold Shift. Copying a pair, undoing, nudging and guarded saving were useful. I would use the tool for terrain, approximate arrangements and group movement. For repeated exact fence layouts, a list of positions would be faster than pixel-based hand input, but I did not use that shortcut here. I would prefer a stable numeric transform panel and kind search over editing a level file manually, once saving is reliable.

The brushes were understandable as soon as the controls were visible. Raise, Lower and Flatten gave immediate geometric feedback. One gesture per Undo was the expected model. The reviewed final heights and paint weights make a compact, reviewable asset. Radius sliders were harder without a mouse: a guessed click gave radius 6.6 instead of about four, and another gave 0.6 instead of about one. Material names were the largest setup omission. I missed a documented hand gesture library, stable control positions and a way to ask the tool for widget coordinates. The tool need not expose game internals to provide that.

![Tool-sculpted hills, dip and path, before scenery placement.](newcomer-valley-ground.png)

**Guesses that worked first time.** `new --3d` needed no environment override. A literal missing edits filename started from the flat base and Save created it. `sack find 3D character jump push` immediately found the complete yard recipe. `keep_min` was exactly the best-time operation I wanted. Plain-colour ground layers needed no images. The declared entity names and comments became the builder palette without a separate registration file. The starter's pages remained useful after replacing its game. Left-stick direction is documented with positive Y upward, and gamepad action names matched their face-button positions.

**Every `sack find` query, in order.** Queries are transcribed as typed, not rewritten to make the search look better.

| # | Query | Result |
|---|---|---|
| 1 | `level builder` | did not help |
| 2 | `terrain brush` | helped at once |
| 3 | `recording pointer` | did not help |
| 4 | `Build level` | helped after a second query |
| 5 | `sack.Recording` | did not help |
| 6 | `pointer recording format` | did not help |
| 7 | `3D character jump push` | helped at once |
| 8 | `ground material colour` | helped at once |
| 9 | `browser build` | helped at once |
| 10 | `ground.Layer` | helped at once |
| 11 | `fx pickup burst` | did not help |
| 12 | `save best time` | helped at once |
| 13 | `fx.Stage.burst` | helped at once |
| 14 | `fx.pickup` | helped at once |
| 15 | `actions pages` | helped at once |
| 16 | `sack.Save.keep_min` | helped at once |
| 17 | `fx.sparks` | helped at once |
| 18 | `sack.Transform3.look_at` | helped at once |
| 19 | `sack.Action` | helped at once |
| 20 | `select several things` | did not help |
| 21 | `sack.Sim.release` | helped at once |
| 22 | `group selection` | did not help |
| 23 | `sack.Button` | helped at once |
| 24 | `terrain materials inspector` | did not help |
| 25 | `Terrain.materials` | helped after a second query |
| 26 | `worlds.Material` | helped at once |
| 27 | `level size turn` | did not help |
| 28 | `worlds.guide` | helped at once |
| 29 | `sack.Input.move_dir` | helped at once |

**Browser against desktop.** The fixed-frame desktop recording won at 7.8 seconds and wrote the best time to the save file. A recorded gamepad run with the left stick, PadSouth and PadWest also won at 7.8 seconds. These are synthetic recorded gamepad events, not a claim of testing physical hardware. Four focused game tests passed: proximity and one-time lighting, the delayed ending and retained best, walking and jumping, and deterministic game integrity. I did not run full repository verification; CI verification remains pending.

The same game source built to a 9.4 MB browser delivery. Tool progress measured 34 seconds reading the browser API, 119 seconds finding 140 reachable shader entries and 81 seconds building wasm. The first captured browser title was 84 seconds after the launch command, but I worked on the repair while it loaded, so this is not a measured first-paint latency. The first desktop starter picture's actual work was twelve seconds checking plus fifteen building; the first inspector build later took seventeen seconds checking and 46 building. Warm offscreen inspector pictures took a few seconds.

Headless Edge with real key events won at 8.1 seconds. Reload offered a ready saved run; Back to game restored the end page and its best time. The browser reported no console errors. It warned that Windows ignores powerPreference and once warned about a zero-workgroup compute dispatch. Desktop screenshots used fixed steps; the browser used live timing and smooth edges. I did not infer performance equivalence from similar pictures.

![Browser keyboard win, with its saved best time.](newcomer-valley-desktop.png)

In portrait headless Edge at 390 by 844, real touchscreen taps opened Settings, returned to the title, started play, opened Pause and chose Start again. The final route used trusted browser touch events for the stick and action buttons, with two fingers for a jump while moving. It reached five lit and the End page at 9.7 seconds without keyboard events. This is touch emulation in Edge, not a physical phone test. The title and settings fitted well. The game's own keyboard-hint text still crowds the bottom stick area, and Light lantern becomes the documented initials `LL`; those are useful limits of this small game and viewport.

![Portrait gameplay with the generated touch stick and action buttons.](newcomer-valley-touch.png)

The full session took about 75 minutes including walkthrough, building the game, recording friction, the coordinator's repair repeat and writing this report. The first shaped-valley picture appeared about eighteen minutes after starting. No visible window, desktop input or speaker output was used. All browser sessions were isolated and muted. The final report keeps four small pictures; full recordings, state dumps, original and repaired pictures, the live notes and the playable project remain with the external trial game.

**Marks.** These score the original newcomer experience, with repaired results called out above rather than silently erasing the interruption.

| Area | Mark / 10 | What a 9 would need |
|---|---:|---|
| Getting started | 7 | A first page whose 3D option stays coherent through all three edits |
| Guide | 7 | Complete source-material setup, current builder wording and a practical hand example |
| Error messages | 8 | Positive-size save errors that identify the failing source conversion, and field lookup that names the containing type |
| Names | 8 | Consistent surface/grid wording and correct declared kinds in the inspector |
| `sack find` | 6 | Visible feature names outranking unrelated builders and rendering internals |
| Level builder | 6 | Reliable original pose saving and stable search/review controls; the repaired save is a material improvement |
| Shaping ground | 7 | Palette setup explained, less scrolling and precise radius entry for hand automation |
| Browser build | 7 | Shorter repeated compiler-query preparation and a first-picture timing recipe |
| Whole | 7 | A newcomer reaching a composed scene without source-save recovery or undocumented hand timing |
