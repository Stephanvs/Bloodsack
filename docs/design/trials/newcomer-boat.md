ISSUES

# Newcomer trial: Last Light

I made a small island post game from the 3D starter. A boat on the sea existed after about eight minutes. The playable game, level authoring and delivery trials took about half an hour; the whole trial and report took about 35 minutes. The strongest part was how quickly water, terrain, buoyancy and the full sky worked together. The hardest part was placing things on the terrain. One concurrent tool failure stopped a browser build; running compiler commands one at a time got past it.

The engine was local `swarm/joined` at `32c187c1`, with Blood 0.0.30. The trial branch is `feature/newcomer-boat`. The game lives outside the repository in a project called `last-light`, made with `sack new ... --3d`. No engine files were changed and nothing was pushed.

## What was made

The game has 219 lines in `game/game.blood`, 44 lines of tests, and one level file with twelve tree placements. Eleven trees were authored with the inspector: six direct Shift-click placements and five duplicates. The first tree was the seed placement I typed before opening the builder. Some of the first six remain partly buried; I kept them as evidence of what the initial placement produced. A lifted tree and its duplicates make the visible grove.

There are four terrain islands with sand rims, a harbour with a pier and lamp, and a campfire with smoke. The boat is made from boxes. A `phys3.Body` and `liquid.Float` carry it on `liquid.Sea`; its body is kept upright, so it rises and falls rather than rolling like a sailing simulation. Keyboard, arrows and the left stick steer it. A small `fx.smoke_column()` follows its exhaust. Everything is procedural or built into the engine; there are no downloaded assets.

Drive within ten metres of each island and return to the harbour within 180 seconds. `air.Outdoors` is provided explicitly, and `scene.day` advances the hour from 14:00 to 20:00. My final image is still dusk, although my losing message calls it night. Choosing a later deadline hour would improve my game; that is not an engine fault. Title, pause, Settings, win and losing end pages come from the starter. Best time persists after closing on both hosts.

![The boat at its harbour, with beaches and the open sea](newcomer-boat-harbour.png)

The final native harbour picture. The first camera was too far away; this one follows the boat.

## Clock record

Times are local, on 2 January 2027. Tasks overlapped where stated, so the costs below should not be added together.

| Time | What happened |
|---|---|
| 04:22 | Read the brief and author docs; made the fresh branch. |
| 04:25 | Author tool built; the 3D starter was created without `BLOODSACK`. |
| 04:27 | First scene written; compiler gave an exact fix for my closure syntax. |
| 04:29 | Resolved the overlapping terrain stores with `blood show worlds.Part`. |
| 04:30 | Looked at the first native boat-on-sea picture and reported it. Native build took 31 seconds. |
| 04:31 | Focused headless voyage test passed, including a saved best time after relaunch. |
| 04:33 | Browser build lost a compiler query to a concurrent inspector check. Reported it and serialized commands. |
| 04:35 | Six direct tree placements were in the builder draft. |
| 04:40 | Numeric height change, five duplicates, review and Save completed; added smoke and a closer camera. |
| 04:44 | Final browser bundle built: 9.8 MB, 174 reachable shader entries. |
| 04:45 | Final desktop recording won in 22.53 seconds; reopening retained best 22. |
| 04:47 | Headless Edge won with real key events in 20.72 seconds; pause held its tick. |
| 04:49 | Closing and reopening Edge restored the end checkpoint and best 20. |
| 04:51 | Native no-input run reached the losing end at 180 seconds. |
| 04:53 | A small sea-only program confirmed the missing software-picture warning. |

## Faults and misleading answers, worst first

### 1. A concurrent compiler owner stops the browser build

Smallest command reproduction: in one ordinary game project, start `sack build --web` in one shell, then start `sack run --inspect --offscreen --frames 10` in another while the first is querying the compiler. No boat-specific code is needed.

The browser command stopped with:

```text
sack: `blood show` could not answer: source was superseded by a newer owner (..., check)
```

I expected the two author commands either to wait for each other or to recover their queries. I had allowed two jobs, but these were not independent compiler jobs. The tool did not retry. About two minutes of attempt and retry time were lost, interleaved with inspector work. The coordinator confirmed this as a tool fault. I stayed on the tested version and ran compiler commands serially. A retry or a clear busy-and-wait answer would have prevented the stop. This was the only blocking tool fault I met.

### 2. `sack shot` does not name the missing sea

In the full game, the software picture has the boat and props floating against a plain background. It says that `ground.show` and `scenery.show` are not drawn. It says nothing about the absent `liquid.show_sea`. I did not expect GPU water quality from a sketch; I did expect the omission to be named.

This reduced program in a fresh 3D starter with `sack add liquid` shows the problem. Remove the obsolete star-game tests when replacing its game file.

```blood
namespace sea_probe

@derive(sack.World)
pub struct World {
    pub ids: sack.Entities = sack.Entities.new()
    pub sea: liquid.Sea = liquid.Sea {}
}

impl sack.Game for World {
    fn start(mut cx: sack.Ctx) -> World { World {} }
    fn draw(w: World, mut cx: sack.Ctx) {
        cx.scene.look(math.Vec3.new(0.0, 3.0, 8.0), math.Vec3.ZERO)
        cx.scene.day(12.0)
    }
}

pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native, liquid.Show } {
        platform.play_with<World>("sea_probe", platform.DesktopOptions {}) { w => liquid.show_sea(w.sea) }
    }
}
```

`sack shot --frames 1 --png sea.png` exits successfully and makes a plain sky and background. Its only `not drawn` line is about missing menus, because there is no `screen.show`. There is no sea warning. The same program with `sack run --offscreen --frames 1 --png gpu-sea.png` visibly draws the sea. This took about two minutes to reduce and check. Naming the sea loan in the existing missing-feature report is the smallest useful change.

### 3. A browser startup warning blames the disk

The first final-bundle load in Edge eventually reached Title and played correctly, but kept this problem:

```text
pages: nothing has come for 5 seconds on the loading page, and the picture behind it is not whole. Either the disk is that slow, or it does not answer (step 0)
```

This game was also preparing atmosphere and effect shaders. I did not isolate which preparation caused the wait, so this is an observation, not a reduced engine failure. It did not stop play. Reopening the same profile was clean. The message should distinguish waiting for graphics from waiting for a file, or avoid claiming that a disk failed when it does not know. It cost about a minute of inspection, not five minutes of being blocked.

## Places where I stopped

### Combining the terrain and level recipes

I wanted islands and a file containing props. The terrain section says, "Keep `worlds.Terrain` in a component store and place each terrain with its `Transform3`." Its complete example has a standalone `terrain` store. I copied that shape, then added `worlds.Part` from the level recipe. I expected those recipes to compose.

The derive refused it because `worlds.Part` already has a `worlds.Terrain` store called `ground`. This is the reduced shape that fails:

```blood
namespace terrain_level_probe

@derive(sack.World)
pub struct World {
    pub ids: sack.Entities = sack.Entities.new()
    pub terrain: sack.Store<worlds.Terrain> = sack.Store.new()
    pub worlds: worlds.Part = worlds.Part {}
}
```

The diagnostic named both stores. `blood show worlds.Part` exposed `worlds.ground`, and moving all terrain calls there fixed it. It took about two minutes. This was a useful refusal, not a failed terrain solver.

The sentence I needed beside the terrain example was: **"If your world also contains `worlds.Part` for levels, use its `worlds.ground` store instead of adding another `Store<worlds.Terrain>`."**

### Placing things on terrain

I wanted a grove above the beach. I selected Tree, clicked Place on grid, held Shift and clicked six places on the harbour island. I expected usable surface positions. The review instead showed heights including 0 and -1.5, below the terrain at those X and Z positions. For example, `[-17.5, -1.5, -1.5]` lies inside this island, whose height there is about 2.63.

The guide does say that a 3D placement meets a model's bounds or the ground plane. I had read "ground" as useful terrain placement. I also made my own error: Tree uses a centred ball, but my comment called that centre its root. A correctly chosen mesh origin would still matter with a correct terrain hit.

The All list let me select a buried tree. I entered its position with Y=4, used Apply numbers, then duplicated it five times and nudged the duplicates with the arrow key. Review and Save kept the level comments and wrote the changes. Exploring the whole builder, including my input-recording mistakes, took about ten minutes. A short terrain placement example that explains the hit surface, prop origin and height adjustment would have prevented most of that time.

### Smaller stops

| Wanted and first guess | What happened and what helped | Cost and smallest preventive change |
|---|---|---|
| Add packages to a project by passing its folder, as `run` accepts. | `sack add FOLDER phys3 ...` said there was no game in the current folder. Help showed that `add` accepts package names only. I changed directory. | Under a minute. State explicitly that `add` runs in the current project, or recognize a project argument. |
| Use a collection predicate directly in an `if`. | My trailing closure needed parentheses. The compiler printed both valid replacements. | Under a minute. The diagnostic was enough. |
| Query an API after replacing the starter game. | `blood show` first stopped on the old tests referencing `CATCH`. I replaced the tests with the voyage test and queried again. | Under a minute. The guide could mention that replacing the whole game also means replacing its starter tests. |
| Turn a boat with `Quat.axis_angle`. | The suggestion pointed to `Quat.from_axis_angle`, which worked. | Under a minute. The suggestion was enough. |
| Find smoke and spray by guessing `fx.smoke`, `fx.exhaust` and `fx.spray`. | Those names were absent. Listing the library found `fx.smoke_column` and `fx.campfire`; `fx.Playing` made them follow their entities. | About three minutes, mixed with builder work. Name these two effects in the smoke paragraph and point to `fx.library()`. |
| Drive only the inspector with `--hand`. | Its recording also needed `opening 1`. The refusal said exactly what to change. | Under a minute. Show a short hand-recording example beside the switch. |
| Know whether the browser build was progressing. | The actual compiler build reported elapsed time, but the preceding API/shader discovery phase was quiet for much longer than ten seconds. | About a minute of uncertainty, not a failed build. Give discovery its own elapsed-time line. |

Two further delays were my tools, not Bloodsack: the prescribed external cache needed sandbox write access, and my first multiline Playwright command suffered Windows command quoting. A file passed to `run-code --filename` fixed the latter. Neither belongs in the engine fault count.

## Guesses that worked first time

- `sack new last-light --3d` explained the hyphen-to-underscore package name and made a usable project. I never set `BLOODSACK`.
- Coloured `ground.Layer` values worked without image assets. A radial height function made both beach and submerged bed.
- `liquid.Sea`, `liquid.Float` and `step_with` before physics gave buoyancy without a graphics readback or a custom water solver.
- `input.move_dir()` covered WASD, arrows and the left stick. A recorded stick moved the boat about 8.84 metres sideways in one second.
- `scene.day` and an explicit `air.Outdoors` layer worked on both hosts. I did not need separate browser game code.
- The starter's pages held time before Play and while paused. The browser pause check saw no fixed tick advance.
- `save.write` and the starter's end page were enough for persistent best time. Desktop reopening and browser profile reopening both proved it.
- The scripted voyage test completed on its first run, with no headless runtime problems. Public browser `sack.inspect()` made real-key navigation observable without changing game state.

## The level builder by itself

Kind names, comments, the file choice and Shift for repeated placement were clear. Six clicks gave Undo (6). The review displayed readable added lines. Save was unavailable until review, and its separation from live changes was understandable. The All list was essential for selecting buried things. Numeric position, Apply numbers, Duplicate, arrow nudging and the second guarded save all worked.

The panel covered much of the picture, and its long selected-entity form needed scrolling. The terrain hit and my prop origin caused the real work, rather than the act of adding a kind. Five duplicates followed the adjusted height correctly. I did not test Delete, Undo after saving, prefabs or external file conflicts.

The guide explicitly says that games containing `fx.Stage` refuse structural authoring. I therefore authored and saved the level before adding effects. That got this trial done, but it is a significant workflow limit for an ordinary game that already has smoke. I did not remove the final effects and retest that refusal. A 9 needs terrain-aware placement and continued level authoring in a game with effects.

![Inspector review of a lifted tree and added duplicates](newcomer-boat-builder.png)

This review came from actual panel actions through `sack run --inspect` and its built offscreen executable. The level file was not typed to create these placements.

## Browser against desktop

The same game source produced a native executable and a 9.8 MB browser folder. Sea, beaches, props, pages and the campfire looked consistent in the pictures I inspected. I did not perform a pixel comparison. Edge reported no WebGPU errors. Its ordinary Windows power-preference warning was unrelated to the game. The cold graphics/loading warning above was the one game problem in the first browser session.

The native recording won at 22.53 simulated seconds and saved 22. The browser's feedback-driven real-key route won at 20.72 seconds and saved 20. Those were different input timings, including an initial wait in the native run; they are not a determinism or performance comparison. The browser route changed only real keyboard events. It read positions through `sack.inspect()` and did not teleport the boat or change the voyage.

Desktop title reopening showed best 22. Closing and reopening the isolated Edge profile restored the end checkpoint and best 20. Settings navigation and pause/resume worked in Edge. Gamepad input was recorded desktop input, not a physical controller trial. All runs were silent and hidden or offscreen, with no desktop input.

![The real-key browser playthrough reached the winning end](newcomer-boat-browser.png)

The software `sack shot` picture was much less useful than either GPU host for this particular game. It proved positions and menus, but omitted the island ground, water and effects. I looked at that picture as well as the GPU pictures.

## Marks

| Area | Mark out of 10 | What a 9 would need |
|---|---:|---|
| Getting started | 8 | Keep this starter; make project-targeting rules consistent and reduce quiet preparation time. |
| Guide | 8 | Add the terrain-plus-level composition sentence and one small terrain prop-placement example. |
| Error messages | 7 | Recover the superseded compiler query, name missing sea drawing, and distinguish graphics waits from disk waits. The closure and duplicate-store refusals were useful. |
| Names of things | 7 | Make the effect library easier to discover from the smoke example. `Sea`, `Float`, `Playing`, `day` and `save` otherwise said what I needed. |
| Level builder | 6 | Place on actual terrain with a clear prop origin and keep structural authoring available alongside effects. |
| Browser build | 8 | Preserve this same-source result, report the discovery phase, and remove misleading cold-load warnings. |
| Whole | 8 | Make terrain level authoring as easy to compose as water, physics and sky already are. |

## Scope and evidence

I used README, the author guide, the API index, tool help, Blood's installed language skill and guide, and selected public definitions through `blood show`. I also used `blood map --sig`, as the author guide and language skill suggest, and read the generated web index to find its mute query. Those two details go beyond the brief's literal short command list, so they are disclosed here. I did not open an engine source file, earlier trials, other design documents or other branches. No problem needed the fifteen-minute source-reading escape rule.

The focused headless voyage test passed before effects were added. Final native GPU replay and browser real-key play both reached the winning end with effects present. Native gamepad movement, both persistence checks, browser pause and Settings, the native timeout path, the software picture and the sea-only reduction were executed. This report does not claim full engine verification. Repository verification remains pending a CI result; no full verification or routine test suite was run for this report-only change.

## What became of it

An engine repair pass followed, starting at `3182ca48`. The observations and marks above describe the original trial and are unchanged.

| Finding | Outcome |
|---|---|
| Concurrent compiler ownership stopped a command | Already repaired on the joined branch in `241f7c2d`; queries retry. |
| Software pictures silently omitted the sea | Already repaired in `d43559f0`; the omitted sea loan is named. |
| Loading blamed a disk during graphics preparation | `c168d9ef` separates file names and graphics counts in both hosts and recordings. Graphics waits warn after 15 quiet seconds and fall back after 30; file-only waits keep 5/10. |
| Terrain and file-level recipes duplicated a store | `f45ffe62` adds the missing sentence and a complete tested island, level and grounded-prop program. |
| Smoke names and moving attachment were hard to find | `53e6be36` names the library, smoke column, campfire and `fx.Playing`, with a tested attachment and handover example. |
| `sack add` did not accept the project target I expected | `293be645` shares project dispatch with `run`, including paths with spaces, and adds useful help and refusals. |
| Browser API and shader discovery were quiet | `66cfe6f3` times both phases across short questions, long calls and retries, and reuses the initial package inventory. A real boat build showed the phase messages and completed. |
| Inspector hand recordings needed an undiscovered header | `e7165327` adds a parsed `opening 1` example beside `--hand` in help and docs, plus the sentence about replacing starter tests. |
| Terrain placement and structural authoring with effects | Assigned to slice 3; no implementation or completion claim in this repair. |
| Avoidable game boilerplate | [Seven proposed shorter forms](../research/newcomer-boat-shorter-forms.md) distinguish engine opportunities from author code that can already be removed. No proposed interface was implemented. |

Follow-up checks: 151 pages tests, 16 web tests and 16 desktop preparation tests passed. The sack package had 486 passes and a moved-value refusal in my new recording test; after that test was corrected, both new recording cases passed, giving 487 distinct verified cases. The tool package had 181 passes and one Linux-only skip. After the final phase plumbing, 15 targeted cases passed, overlapping the package run, and one new hand-recording case passed. The two new guide programs each passed a test; the island's window entry compiled too. Marker and generated API checks passed. Native absolute/relative project dispatch, actual package additions to a project with spaces, and the real boat browser build also passed.

The three graphics-wait regressions failed with the old timeout logic. Deliberately omitting graphics serialization, the terrain origin, smoke handover, a shared package inventory or the phase clock each made its relevant new test fail. All were restored before commit. The live browser build checked tool progress against the archived game; the repaired loading grace period was checked with controlled eight-second host answers, not a new measured cold-browser visit. Full platform and repository verification remain for CI.
