ISSUES

# Night post: writing a browser game as a newcomer

Night post is playable on desktop and in a browser. The complete `sack check`
passes: nine tests, the compiler's input-only proof, all five systems wired,
and all explicitly named assets present. A silent desktop replay and a fresh,
muted headless Microsoft Edge session both delivered a letter. The main stop
was a tool bug that hid a valid proof test when it contained a multiline
string. A static-server MIME problem also left the browser on an unhelpful
loading page. Initial browser title presentation also remains unresolved:
the canvas showed Loading before input even in successful delivery runs.

The engine was not repaired. This branch contains only this report and its
live chronology. The game and pictures are separate trial artifacts.

## 1. The game and its evidence

The game folder is named `newcomer-web`; its Blood package is `night_post`.
It is outside the engine checkout. The handoff supplies its absolute location
and picture locations separately, so this public report contains no local
machine paths.

The source is in `game/game.blood`, with tests beside it. The static browser
delivery is `build/web/night_post`. `README.md` explains playing, checking and
hosting it; the included `serve.py` supplies portable JavaScript MIME types.
`make_art.py` creates six original tiny pictures and `assets/night.level`
using only Python's standard library. The shader is
`game/glazes/letter.sprite.slang`, with its generated Blood companion.

The three principal pictures are:

- `trial/browser-pause.png`: the verified pause page over the village.
- `trial/browser-delivery.png`: an actual keyboard delivery in Edge, with a
  green delivered house, sparks and a sound caption.
- `trial/native-delivery.png`: the silent desktop replay, including lamp
  shadows and both pickup and delivery captions.

There is also a browser pause picture and a JSON browser result. The native
state dump confirms one delivery, three loaded tile maps and nine houses.

Implemented: three village layouts from a level file; one-letter trips from
the post office to lit houses; solid walls and water with walkable bridges;
a chasing dog that drops a carried letter; a countdown; title, pause,
settings and end pages; a saved best completion time; keyboard, gamepad and
finger input; lamps and shadows; an authored letter-glow sprite shader; three
built-in short cues with captions; and delivery/drop particles. The original
engine and font notices remain with the game.

The checks were deliberately limited to this game:

| Check | Result |
|---|---|
| `sack check` | Exit 0; nine tests pass; input-only proof, wiring and assets pass |
| Silent native replay | Exit 0; one delivery, PNG and state dump |
| `sack build --web` | Success; 26 reachable shader entries; reported 3.2 MB |
| Fresh muted headless Edge 159 | Two delivery/pause runs pass; one early Enter times out; initial title picture remains Loading; no runtime exceptions |

The nine tests cover actual file validation/loading, wall/water/bridge
collision, a keyboard delivery and caption, the dog dropping mail, touch and
gamepad events, a frozen pause clock, all three level transitions and a record
on relaunch, a full-asset randomized repeat/snapshot trial, and a separate
capability-free compiler proof trial. The browser check used normal keyboard
events and observed the ordinary page title become
`Night post | 1 of 9 delivered`; it did not modify the world through a private
testing interface.

No full repository verification was run. CI verification is pending.

## 2. Stops, worst first

Times are approximate. The proof and browser investigations overlapped; the
minutes below should not be added as independent elapsed time. A six-minute
quiet interval requested during the trial is excluded.

| Time lost | Kind | Stop | Smallest preventive change |
|---|---|---|---|
| About 16 minutes | Tool defect and misleading diagnostic | A valid pure test with inline multiline level text was not recognized. Adding the recommended test and moving it first did not help. | Read test bodies using compiler boundaries, or correctly skip multiline strings; name a discovery failure instead of blaming another test. |
| About 5.5 minutes | Hosting configuration, missing guide detail and missing visible error | A static server sent `.mjs` as `text/plain`. Edge stayed on `Loading game…`. | State that modules need a JavaScript MIME type and wasm needs `application/wasm`; show a startup failure instead of leaving the loading message. |
| About 4 minutes | Unresolved browser startup observation; premature evidence claim | Even after MIME correction, the initial canvas still showed Loading before Enter. An early Enter did not start play; a later one did. | Expose or document an observable readiness condition. Correct the trial automation so a window title alone cannot certify the title picture. Cause not established. |
| About 1 minute combined | CLI help and guide detail | `new --help` was rejected; a hyphenated destination could not supply a Blood package name. | Support creation help and include the directory naming rule there and in the first guide example. |
| About 1 minute | My caption-format assumption | Expected a centred cue without a direction suffix. Actual text includes `, centre`. | Include one complete centred-caption example beside the left-hand example. |
| Less than 1 minute | My Blood syntax mistake; good diagnostic | A list of signed float literals in a loop had no type. | No repair needed; the guide already warns about literal types. A signed-list example would have prevented my oversight. |

### The proof-test stop

After the numeric correction, seven of eight tests passed. The caption
expectation was the only runtime failure. The check also said:

```text
game: the test `night_post.the file describes three complete villages` reaches something outside the input of `World`, and `sack check` does not know what. If the test itself reads a file or asks for a service, add `test "World holds together" { assert sack.try_game<World>() == "" }` to a file such as game/game_tests.blood. Otherwise look at the newest system that it runs
```

That named test deliberately reads the level from disk. A later full-asset
trial already followed the starter's Host/headless.files pattern. I added a
separate capability-free trial with a small inline level fixture, as the
message suggested. All nine tests passed, but the complaint remained. Moving
the pure test first also failed to change it.

After at least ten minutes at this stop, I used the trial's source-reading
exception. The tool accepts any one Pure, TargetPure or Sandboxed test, so my
declaration-order hypothesis was wrong. A list-only compiler query showed an
empty tier; I initially suspected missing metadata. That was another false
lead: executing the pure trial with JSON output returned `TargetPure` and a
passing verdict. Listing alone does not compute that tier.

The actual problem was `body_at` in `tools/sack/ask.blood`. It stops a test at
the next unindented line. The inline level's unindented text came before the
`sack.try_game` call, so the discovery code never saw that call. Moving the
identical level text to a constant outside the test made the complete check
pass. No game behavior or engine code changed.

### The browser stop

The first fresh headless browser stayed on `Loading game…` for 45 seconds.
Only the page and `host.mjs` appeared in the HTTP log; wasm was never fetched.
There were no collected runtime exceptions. A second disposable profile had
WebGPU and returned a real adapter immediately, yet showed the same symptom.

The local Python MIME table classified `.mjs` as `text/plain`. A small
trial-only static server explicitly supplied `text/javascript` for modules
and `application/wasm` for wasm. The unchanged delivery then started at once
and passed the browser play check. The only HTTP errors in that successful
run were requests for a missing favicon. No web-host source was read.

The server configuration was wrong; it is not evidence that the game or
WebGPU failed. The useful engine finding is that this common hosting mistake
gave the player no visible way forward. The guide's instruction to use a
static server did not explain module MIME types.

### A separate startup observation found during picture review

The first report incorrectly called its initial browser capture a title
picture. Visual review showed a grey canvas with Loading. The delivery and
pause pictures were valid. A retry waited for DOM loading text to disappear,
but that was also too weak: the canvas still showed Loading, and Enter then
did not start play within 30 seconds. Another fresh profile waited six more
seconds before capture. Its canvas still showed Loading, yet Enter, D and
Escape then completed another real delivery/pause run.

All game requests in these corrected-MIME runs returned 200, apart from the
favicon, and no runtime exception was recorded. This observation is separate
from the earlier MIME failure. A document title or transient DOM announcement
does not prove that the rendered title is ready. The report now uses the
verified pause picture and records the browser title presentation as
unresolved. No browser-host implementation was read and no engine fix was
attempted. The corrected report keeps the original evidence mistake visible
in the chronology.

## 3. Proven faults and shortest reproductions

### A pure test disappears when its body contains unindented multiline text

In the accompanying game, inline the value of `PROOF_LEVEL` at its use in
the capability-free proof test, with the level lines starting at column zero:

```blood
test "World holds together" {
    let files: Map<str, Vec<u8>> = Map.new()
    files.insert(LEVEL.path.clone(), std.bytes.of_str("""
Village { plan: { set: "village", legend: [{ sign: ".", tile: "grass" }], rows: ["........................"] } }
Door { at: [6.5, 2.5] }
"""))
    assert sack.try_game<World>(files: files) == ""
}
```

1. Run `blood test 'night_post.World holds together' --json`: it passes and
   reports `TargetPure`.
2. Run `sack check`: its tests pass, but it says no usable proof was found,
   naming the unrelated file-reading gameplay test in the message above.
3. Move only that identical multiline text into a constant outside the test.
   Run `sack check`: all checks pass.

The source lookup confirms why: `body_at` uses line indentation as a body
boundary, and `plays` searches the truncated text for the game-starting call.
This finding is limited to the tested multiline case. No compiler purity
failure was demonstrated.

### A module MIME failure leaves the visible page loading indefinitely

1. Build the ordinary web target and serve its module files with Content-Type
   `text/plain`.
2. Open it in Edge with WebGPU available. The visible page stays on
   `Loading game…`; in the observed run, no wasm request followed.
3. Serve the same files with `text/javascript` for `.mjs`; the game starts.

This is a missing startup diagnostic and hosting guidance, with server
configuration as the trigger. It is not a request to change browser policy.

### Creation help is inconsistent with run/build help

`sack new --help` produces:

```text
sack: `sack new` has no switch `--help`
```

It supplies no creation usage. `sack run --help` and `sack build --help` work.
Global `sack help` supplies the creation syntax. The separate hyphenated-name
refusal was helpful and correctly explained the accepted characters; the
constraint itself was not treated as an engine defect.

No other engine faults were proved. The caption and literal-type stops were
author assumptions, and the sandbox/cache setup was outside the author trial.
The separate initial Loading/Enter timing observation above is reproducible
in this game, but its cause was not attributed to an engine component.

## 4. Surprises and pleasant parts

For a C# or Rust developer, `let` being mutable, explicit `mut` at both
declaration and call, full names instead of imports, named struct options
instead of named parameters, and vector methods instead of operators require
attention. The guide explains these clearly enough to use them immediately.
Generated `System_for_...` names would have been mysterious without their
explicit explanation. A resource's data-only requirement and deterministic
input model are stronger than the defaults I would expect from a game engine.

The strongest pleasant result was that the main game compiled after one
small numeric correction. Seven initial tests passed immediately.
The generated starter shows a complete game loop, tests, save handling and
front pages without requiring an example hunt. `sack add` names the package
manifest and the right starting documentation. The level format, tile
solidity, ordinary lamps, captions, save relaunch and Slang companion all fit
together through the documented interfaces.

The silent native replay and screenshot worked first try. The web build
needed no hand-written exports or different game source. Once hosted with
correct module MIME types, its lamps, art, captions and delivery matched the
native game's behavior. No general engine source knowledge was needed to
write the game; source was needed only to escape the proof-check defect.

## 5. What was left out or not proved

No requested feature was abandoned after a half-hour block. The dog uses a
simple collision-aware chase rather than navigation, and the village is
deliberately one screen. Houses are delivery landmarks; only the map's walls,
trees and water block movement. There is no music or downloaded art.

The browser's initial title presentation was not established: its pre-input
canvas remained on Loading in the reviewed pictures. The game has the
standard title page, and the successful browser runs begin after Enter, but
that does not prove a visibly presented title. This remains a trial issue.

Physical gamepad and mobile hardware were not exercised. Their input events
passed silent tests. The full nine-delivery campaign and best-time relaunch
were tested in simulation; the browser session played one actual delivery,
not the entire campaign or a best-time close/reopen cycle. Sound requests and
captions were verified silently; audible quality was not assessed. These
limits are distinct from the feature implementation.

The later browser automation used Edge's debugging protocol because the local
Playwright CLI was absent. It created disposable profiles, muted sound and
closed only its own browser/server processes. Nothing was installed or pushed.

## Sources outside the normal author documents

The required installed Blood agent skill and the machine's browser tooling
skill were read for tool operation. The generated starter and its tests were
read where the guide explicitly directs an author to work. During bootstrap,
before the actual trial brief arrived, five unrelated git history subjects
were read. They supplied no game implementation knowledge; this is disclosed
as a contamination of the strict reading rule.

After ten minutes at the proof stop, the narrow implementation lookup covered
`tools/sack/check.blood` for proof selection and its fallback message, and
`tools/sack/ask.blood` for compiler answers, `body_at` and `plays`. The exact
message search also exposed nearby focused excerpts in
`tools/sack/check_tests.blood`. About three minutes of source reading found
the cause. No other engine implementation, examples or design documents were
read. No source was read to solve the browser hosting problem.

## Live chronology

These notes were kept during the work, then shortened and stripped of local
machine information for this report. Times are UTC and approximate.

- **06:57-06:59, setup.** Read the repository instructions, shared machine
  rules, required Blood skill, guide opening, package table and linked sack
  README. Disclosed the bootstrap history read. Branch creation and compiler
  cache locks needed the official narrow sandbox permission mechanism. Both
  succeeded. These machine constraints are outside author friction.
- **06:59, tool build.** The requested one-time development build succeeded
  in under a minute once the supplied cache was accessible.
- **07:00, creation.** `new --help` failed. The requested hyphenated folder
  name was refused with a useful identifier rule. Global help showed no
  independent name option. Created with `night_post` and moved only the new
  folder to its requested destination. About one minute for both stops.
- **07:01-07:04, orienting.** Read the generated game, tests and manifests,
  and guide/API sections for input, lamps, captions, saves, levels, pages and
  glazes. A guessed separate CLI file did not exist; main is at the game's
  end. Running add from the wrong working directory gave a clear missing
  manifest message. Both package additions worked once in the game folder.
- **07:07-07:13, excluded quiet interval.** Started no builds, tests or browser
  runs. Wrote the game, tests, art generator and shader. Review caught a
  guessed rgba constructor; the colour struct was the documented choice.
- **07:13, first execution.** Original art and three map layouts generated
  successfully. Started the first `sack check` using the supplied Slang tool.
- **07:14, numeric type.** The compiler refused
  `for x in [-0.24, 0.24]` with `untyped_literal` and suggested an f32/f64
  suffix or list annotation. Used `[-0.24f32, 0.24]` in both loops. Under one
  minute; the diagnostic directly resolved it.
- **07:15, browser tooling.** The no-install Playwright CLI query reported a
  missing package. No package was installed. This did not affect engine use.
- **07:16, first results.** Everything compiled; seven of eight tests passed.
  The keyboard delivery and sound count passed but its final caption-string
  assertion failed. The check also raised the outside-input complaint.
- **07:18, caption.** A focused test with the guide's debug-print technique
  showed `[A letter reaches its door, centre]` and enabled caption wishes.
  Corrected the expected text and removed debug output. About one minute.
- **07:21, proof still missing.** All nine tests passed after adding the
  requested capability-free trial. The outside-input complaint remained.
- **07:23, declaration-order hypothesis rejected.** Moving the pure test
  first changed nothing in a focused check. Started the independent native
  replay and normal web build without modifying the engine.
- **07:24, native success.** Offscreen silent replay exited 0, delivered one
  letter, and produced the state and picture described above. No messages.
- **07:25, web build success.** The ordinary build produced its wasm and
  static folder, reporting 3.2 MB and 26 shader entries. Launched isolated,
  muted headless Edge with normal keyboard automation.
- **07:26, browser stop.** After 45 seconds the page still said
  `Loading game…`; only host.mjs had been fetched. Captured the failure and
  closed that profile's processes.
- **07:27, source exception used.** The proof stop exceeded ten minutes.
  Searched the exact complaint and read the narrowly relevant tool code.
- **07:28, metadata false lead.** Listing the pure test returned an empty
  tier. Running it with JSON output instead returned a passing TargetPure
  result. The compiler metadata was not the underlying fault.
- **07:29, MIME discovery.** A second browser had a working WebGPU adapter
  but still did not fetch wasm. The static server classified modules as
  text/plain. Added explicit MIME types in a trial-only server.
- **07:30, scanner cause.** Found that unindented lines in the inline level
  literal cut off the pure test's scanned body before try_game. Moved the
  identical fixture into a constant and started the complete check.
- **07:31, browser success.** The unchanged web delivery started under the
  corrected server. Enter, D and Escape produced title, delivery and pause
  pictures. The visible delivery count reached one; no runtime exception.
- **07:32, complete check success.** Nine tests, purity, wiring and assets
  all passed; `sack` ended with `ok: all is well`. About sixteen minutes for
  the proof stop, with the separate browser investigation overlapping it.
  Prepared the portable game README and this report. CI remains pending.
- **07:38, artifact count correction.** The generator makes six original
  PNGs, not the seven its summary initially claimed. The seventh asset PNG
  was the unused starter star. Corrected the report and generator message;
  no production code, pixels or level data changed.
- **07:40, evidence correction.** Gallery review showed that the purported
  browser-title picture was still Loading. The earlier label was wrong.
  Delivery and pause pictures remained valid. Started a focused retry using
  visible DOM loading text as the readiness condition.
- **07:42, early input timeout.** That DOM condition passed before the
  canvas was ready; the picture still showed Loading and Enter did not
  begin play within 30 seconds. No game request failed and no runtime
  exception was recorded.
- **07:44, later input works but title remains unresolved.** A further fresh
  profile waited six seconds longer. Its initial picture still showed
  Loading, but Enter, D and Escape completed another delivery/pause run.
  Replaced the principal title picture with the verified pause picture.
  Kept the startup observation unresolved and corrected the earlier report
  and automation success wording. No engine or game behavior changed.
