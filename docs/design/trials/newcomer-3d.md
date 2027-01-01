ISSUES

# A newcomer builds Last light in 3D

Last light is a playable, packed desktop game made through the public guide and API. The main obstacle was slow, silent compilation. The most useful guide gaps concern the first fixed tick, scenery on paused pages, and where a finished weather effect belongs.

This was not a clean blind trial. Before opening the brief, the author requested the engine design document and saw part of its truncated output. Repository instructions, shared-machine rules and the mandatory official Blood skill were also read outside the author-document list. That skill described a later compiler, so the installed compiler's guide remained the syntax authority. No engine implementation, existing example game, engine test, previous trial or git history was read to solve a problem. The generated game's own source and tests, linked documentation comments, public API lists, help and diagnostics were sufficient.

The engine base was `98b6d2004bfbb9227afa4aa8a2437e50a59853273288b86214dbc70f72c1793a`, with Blood 0.0.27. The compiler pin was unchanged. Work stayed within the three-hour budget. Only this report belongs in the repository; the game, recordings, running log and pictures are separate handoff artifacts.

## 1. The game and its evidence

The player carries physical driftwood, one piece at a time, to three stone beacons. All three must burn at once before the crossing ends. Rain uses their fuel four times as fast. The island has height terrain with two colour materials, two hills, a shallow pool that slows the walker, pushable crates, throwing, jumping and a following camera. Models use boxes and balls. The fires use the library campfire effect; feeding one releases an original green-gold effect. The library rain description was adapted to the island's heights.

Title, pause, settings and end pages come from the starter. A best time survives closing the program. Keyboard movement, mouse interaction and gamepad actions work through the public input API. Four built-in sound cues have captions; three caption outputs are asserted in silent tests. There are no downloaded game assets or music.

Completed evidence:

- `sack check` exits 0: twelve tests pass, every game system is called, and the compiler proves the game's input dependence with the tool's usual four image-reader exceptions.
- Tests cover the initial title and pause, calm water before Play, real pickup and carrying, feeding, throwing, crate pushing, pool slowdown, rain extinction, mixed mouse/gamepad actions, actual captions, losing, deterministic replay, snapshots and persistent best time.
- A test player reads positions and sends ordinary stick and lift inputs. It never writes game state. Its recorded run lights all three beacons at `10.266682` seconds and wins again when replayed.
- The desktop host replayed that input without a window or sound, recorded it, and wrote the same winning time and three lit beacons to its state dump.
- `sack pack` produced a 22.5 MB Windows folder, with the executable, SDL library, licences and notices. No Visual C++ Redistributable is required.
- The actual packed executable ran offscreen from another folder. One process displayed the earlier saved best time on its title. Another replayed the full win and wrote a fresh `best_time` of `10.266682`.

Four selected desktop pictures are supplied with absolute locations in the handoff: the title with initialized water, carrying with a visible arm pose, rain with grounded splash rings, and a relit beacon under the late blue sky. Additional winning and packed-title pictures, recordings and state dumps are retained with the game.

The pictures were inspected. Text, controls and captions are legible. The first carrying pose looked suspended and was improved. The first title had a dry pool and was corrected. The first rain picture had splash rings in the air and was corrected. The sea and horizon remain plain, the small pond looks faceted under strong light, and the night fire washes a large area with orange. These are limits of this trial's presentation, not evidence of renderer defects.

## 2. Stops, worst first

Times are approximate elapsed stops or active authoring time, not an additive total or a performance benchmark. Preparation and separate jobs overlapped some waits.

1. **Compiler feedback: a thirty-minute blocked desktop attempt, plus quiet checks of about ten and twelve minutes.** The first game-only check passed after about ten minutes with no output. The first full authoring check took about twelve minutes to print its compilation result. The first desktop attempt with terrain, water, particles, dynamic lighting and atmosphere still had no output or picture after thirty minutes. Read-only inspection of that job found active Blood compilation and no running game. It was stopped under the brief's half-hour rule. The game continued with the basic sky and direct lighting. There was no untouched native starter baseline, and shared load was not isolated, so this does not establish a compiler defect or identify a responsible package. **Smallest prevention:** print the current compiler phase or progress, and give a realistic first-build expectation in the guide. Classification: compiler/tool feedback, with unresolved cause. Later cached single-test reruns took about eight seconds and were quite usable.

2. **Timed win route: about ten minutes of calibration across several short reruns.** A fixed key script fed the last log just outside the game's interaction radius. After starting props were placed closer to rest, different contacts made a westward approach miss too. The failed assertions correctly exposed this. `dbg`, `sack.to_json` and the printed rerun command showed the walker position, fuel and delivery count. A position-guided test player then produced a successful ordinary-input recording on its first run. **Smallest prevention:** use feedback or generous margins in a physics playthrough, and show a contextual feeding prompt to players. Classification: a game-author assumption, not an engine failure. Input speed multiplied by key duration is not exact displacement on slopes or against bodies.

3. **Rain splashes above the island: about eight minutes including picture review.** The effect was put on a raised cloud entity, assuming its origin meant its cloud. Its floor moved up with it. The public force API explains that `fx.floor` passes through the effect's origin. Keeping the root at world zero and replacing root floor forces with `fx.ground`, sampled from the island, pond and sea heights, fixed the picture. The bounce/death settings were preserved. No implementation lookup was needed. **Smallest prevention:** the rain-library comment or a weather example should state that its description already includes fall height, explain its floor origin, and show height terrain. Classification: an author placement error made easy by a missing specific example.

4. **Dry pool on the paused title and unfinished starting pose: about five minutes of authoring.** After fixed work was guarded by `front.playing()`, the pool had no initial liquid state until Play. The title showed a dry hole; the same pool held water during play. The public `liquid.simulate` call initialized a calm pool during setup without advancing the crossing clock. Props were also moved nearer rest height, and arms made carrying readable. **Smallest prevention:** explain how to initialize simulation-backed scenery before a time-paused page, beside the liquid example. Classification: a composition gap and game-side art mistakes, not a proven liquid-renderer fault.

5. **The title already played one tick: about two minutes to diagnose and prepare the correction.** The guide promises that time stands still on every page. A clock incremented in the fixed hook was already `0.0166666675` on the untouched title. The diagnostic printed the differing numbers, source line and exact native-test rerun command. The first fixed hook runs before the first menu update establishes its pause. Guarding fixed gameplay with `cx.run.when(w.front.playing())` kept the clock at zero, but required the explicit scenery setup above. **Smallest prevention:** document the initial fixed-step and initialization convention next to the page-time promise. Classification: a lifecycle explanation gap. The general hook order is stated elsewhere in the guide.

6. **Directory and package names: under a minute.** A requested hyphenated destination could not name a game. The message clearly said to use small letters, digits and underscores. A nested underscore-compatible name worked. **Smallest prevention:** separate the destination directory from the package name, derive a valid name, or offer a name override. Classification: CLI friction; the validation message itself was helpful.

7. **Generator help: under a minute.** `sack new --help` answered `` sack: `sack new` has no switch `--help` ``. `sack run --help` worked and explicitly promised no window or sound for offscreen use. Global `sack help` lists the generator syntax. **Smallest prevention:** support the same help entry point for every command. Classification: CLI inconsistency.

Two setup stops were separate from the product: a sandbox cache-lock permission was resolved through the official approval mechanism, and a guessed URL for the mandatory language skill needed the repository's actual default branch. Each cost under a minute of direct work. Neither is an engine defect.

## 3. What can be reproduced

No functional engine defect was established. These are the observed behaviours and the boundaries of that conclusion:

- **Initial fixed tick:** in a game with pages shown in `update`, increment a zero-default counter in an unguarded `fixed_update`. Step a headless game without pressing Play. The counter is one while the title remains open. The trial observed the equivalent one-tick elapsed time. Guarding gameplay keeps it zero. This demonstrates the initial ordering and the guide's wording gap.
- **Paused liquid setup:** gate fixed work on `front.playing()`, create a pool, and leave all liquid initialization in that fixed hook. Render the title without pressing Play. The pool is absent there and appears after Play. An explicit calm initialization during setup prevents it. Both pictures were retained.
- **Weather origin:** place the library rain on a transform several metres above the ground. Its default floor and splash rings are raised with the effect. The force API documents the floor origin. The original bad picture and the corrected sampled-ground picture were retained.
- **Help:** run `sack new --help`. It is rejected as an unknown switch. `sack help` is the available alternative.
- **Pack note about text:** this game's GUI-only `show_pages` is reported as a possible caller of `sack.Debug.text`. The note explains that same-named GUI methods can share the compiler's caller list. The packed title and win retain their GUI correctly. This is conservative diagnostic noise, not evidence that the game contains debug drawing. Under a minute was spent on it; qualifying receiver information would avoid the ambiguity.
- **Complete rendering attempt:** the exact initial desktop source and a corrected source with the complete rendering layers are retained as text with the game. The initial command was `sack run --offscreen --frames 120`, with picture and save destinations. It was still compiling at the thirty-minute cutoff and was explicitly cancelled. It produced no renderer diagnostic. This is an observed incomplete build under the trial conditions, not a repeatable timing claim or an isolated layer failure.

The fog diagnostic was particularly good: it said that the scene requested fog without anything to show it and named the exact `air.Outdoors(air.Options {})` layer and placement. Since that layer was deliberately omitted, the game removed its fog request. The check's unused `fx` helpers were notes about alternative paths; blindly adding 2D drawing to a 3D game would not have helped.

## 4. Surprising and pleasant

The first authored game and nine tests compiled without a syntax, ownership or API correction. The first execution passed nine of ten tests, including a real carrying-and-feeding recording, throwing, water slowdown, rain extinction, persistence, replay and the default random-input snapshot trial. The sole failure was the initial title tick. The guide's small programs composed well.

A Rust developer must remember that `let` is mutable, a store view is borrowed, and matching a payload does not provide mutable access to the original. A C# developer must learn that a labelled argument names a field in a final options struct rather than an arbitrary function parameter. There are no imports or vector operators. The guide explains these early, so they did not cause an edit-and-compile loop here. The generated `System_for_` functions are unusual, but their explanation was sufficient.

The public terrain API caught a wrong assumption before execution: 33 is a requested cell count rounded up to 64, not a vertex count for 32 cells. Asking for 32 gave the intended island. The game author's initial crate density would have produced roughly 131 kg crates; explicit 35 kg mass made the intended push test sensible. Neither was an engine fault. Mentioning cells and power-of-two rounding where the guide introduces terrain would save the lookup.

The physical hand, shared terrain placement for drawing and collision, CPU water height, effects expressed as data, remappable actions, declarative captions, saved pages and headless simulation are strong defaults. Adapting the finished rain needed only public data and functions. The compiler's assertion values and copyable rerun command made diagnosis straightforward. The authoring check continued with determinism and system coverage after a failed test, so its result was useful even before the one correction.

## 5. Left out and not proven

The advanced atmosphere and dynamic lamp-shadow layers were omitted after the blocked compilation reached the half-hour limit. The basic day/night sky, direct fire illumination and sun/moon shadows remain, but the pictures do not justify claiming convincing fire-cast shadows. The complete rendering source is preserved for further work. It was not repaired or investigated through implementation code during this trial.

The sea is a visual backdrop; only the pond uses the liquid solver. Models and materials are intentionally simple. The fire can look overbright and the small pond faceted. Sound cues are built-in abstract effects, and their timbre was not auditioned. Physical gamepad hardware and other desktop operating systems were not exercised; recorded and simulated controls were. No game assets were taken from the internet.

Repository-wide verification was not run and remains pending CI. The standalone game's check, actual desktop win, recorded replay, packed release win and cross-process persistence were completed. The early design-document read means these results must not be presented as a pristine guide-only blind test.

## 6. What the review of the pictures found

By day nothing in the pictures casts a shadow: not the walker, not the crates, not the wood. That was a fault of the engine. Drawing the terrain's shadow emptied the shadow map first. It is repaired, and a test now puts a crate on terrain and compares the ground in its shadow with the ground beside it. The trial did not notice it, and neither did the pictures that the engine compares, because none of them had a model standing on terrain in the sun.
