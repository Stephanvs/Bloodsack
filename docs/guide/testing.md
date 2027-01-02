# Tests, pictures and finding mistakes

## See a game without a window

Windows and Linux can open a window. On a build server without a graphics card, or for an agent that needs a picture without opening one, use:

```sh
sack shot                                  # game.png after two seconds
sack shot --frames 600 --png wave.png      # after ten, in a file of your choice
sack shot --replay play.txt --at 12.5      # a moment of a recording
```

A new game stands still behind its title until somebody presses a button, so `sack shot` shows the title. `sack shot --replay play.txt` presses Play first. A recording can be written by hand: `down D`, `step 60`, `up D`. For a game with pages, put `opening 1` after its `seed` line, as the current `play.txt` does. That chooses the order in which the first page holds gameplay. Old recordings must be made again. `sack shot --help` lists the other switches.

`--replay` starts with the save entries stored in the recording, including the scores and settings present when it began.

2D and menus look as they do in a window. 3D is a sketch: everything stands in its place and has its size, its colour, its light and its shadow. There are no reflections, no fog and no smooth edges. A line on the console names what is missing, such as `not drawn: 3 cards, fog`, menus that it did not find, and a picture in which nothing shows. A pink square stands in for a file that is not there.

A test can keep such a picture, and then it notices when the game looks different. This is one, with its game:

<!-- file: engine/shot/shop_tests.blood -->
```blood
/// A shop over a small meadow, and a test that knows how it looks. The guide shows this file.
namespace shop

@derive(sack.World)
pub struct Shop {
    pub ids: sack.Entities = sack.Entities.new()
    pub ui: gui.Ui = gui.Ui.new()
}

impl sack.Game for Shop {
    fn start(mut cx: sack.Ctx) -> Shop { Shop {} }

    fn update(mut w: Shop, mut cx: sack.Ctx) {
        let _ = w.ui.show<str>(mut cx) { mut v =>
            v.col(at: .Center, w: .Px(320.0), surface: .Panel, gap: 8.0) { mut v =>
                v.heading("Seeds")
                for name in ["Wheat 3", "Carrot 5", "Pumpkin 9"] { v.button(name, name.clone()) }
            }
        }
    }

    fn draw(w: Shop, mut cx: sack.Ctx) {
        cx.scene.background = sack.Color.rgb(0.35, 0.6, 0.3)
        cx.scene.shape(sack.Shape2.circle(math.Vec2.new(-420.0, 180.0), 60.0), color: sack.Color.YELLOW)
    }
}

test "the shop looks as it did" {
    let t: sack.Sim<Shop> = sack.headless()
    t.step(60)
    let told = provide { std.sys.Host } { shot.of(t, t.world.ui).check("engine/shot/shots/shop.png") }
    assert told == ""
}
```

The first run writes `shop.png` and fails, so that somebody looks at it. When the game looks different later, the message says how many pixels differ and where. `shop.new.png` beside it is the new picture, and `shop.diff.png` shows the places in red. If the new one is right, rename it to `shop.png`. A game without a `gui.Ui` writes `shot.plain(t)`.

In a project of your own, `sack add shot` names the package in `game/package.blood` and prints such a test for your game. Two things are different there. **A game with pages stands still behind its title, so the test presses Play first**, and its UI is `t.world.front.ui`. And a test has no files unless you give it some, so without `files` every picture from a file is pink:

```text
let t = sack.headless<World>(files: headless.files()?)
t.step(5)
t.tap(.Enter)        // Play
t.step(60)
assert shot.of(t, t.world.front.ui).check("game/shots/play.png") == ""
```

Both `headless.files` and `shot` read the disk, so these lines stand in `provide { std.sys.Host } { .. }`. `blood test --show-output` prints a long answer whole.

### A helper for tests that load files

<!-- find: test with assets, load files in a test, file-loading helper. -->

`sack add headless` brings the file collector. It belongs in `test_deps`, with `.Fs`, `.Stdio`, `.Env` and `.Scheduler` in both its dependency grant and `test_caps`; a new game's first test already has this setup. This helper gives a simulation the asset folder under the same relative names as a real run. Call it inside `provide { std.sys.Host }` in a disk-backed test. The complete example below uses an in-memory folder, so the guide itself needs no external file.

<!-- program: files_for_test -->
```blood
namespace guide.files_for_test

const NOTE: sack.Asset = sack.Asset { path: "note.txt" }

@derive(sack.World)
pub struct Reader { pub ids: sack.Entities = sack.Entities.new(), pub note: str = "" }
impl sack.Game for Reader {
    fn start(mut cx: sack.Ctx) -> Reader { Reader {} }
    fn update(mut w: Reader, mut cx: sack.Ctx) {
        if cx.files.read(NOTE) is .Some(file) { w.note = file.text() }
    }
}

fn from_assets<G: sack.Game + sack.World>() -> sack.Sim<G> needs { std.sys.Fs } fails { headless.Error } {
    sack.headless<G>(files: headless.files()?)
}

test "a test loads the same named file as the game" {
    provide { std.sys.MemFs } {
        std.sys.Fs.make_dir_all("assets")?
        std.sys.write_text("assets/note.txt", "the door is open")?
        let t = from_assets<Reader>()?
        t.step(3)
        assert t.world.note == "the door is open" && t.problem_text() == ""
    }
}
```

## The checks of a game

One command runs them all in a project that `sack new` made. `sack check examples/my_game` does the same for a package somewhere else.

```sh
sack check
```

```
ok: everything compiles
ok: 4 tests pass
ok: `World` depends on the seed, the saves and the input alone. The compiler proves that, except for `image.image_try_write_out_u8`, `image.png_decode_frame_into`, `image.png.inflate_rows_into`, `image.tiff_check_chain`, which come with Blood. Somebody has read them
ok: a hook calls every system, 4 systems in all
ok: 1 file that the source names is in the asset folder
ok: all is well
```

| Line | What it means |
|---|---|
| `everything compiles` | `blood check` passes, also for what no test reaches |
| `4 tests pass` | `blood test` ran them, with `sack.try_game` among them. `sack check --quick` runs only those that play the game |
| `a hook calls every system` | No function with `@derive(System)` is forgotten. For a module that the game names in its `package.blood`, a note lists the systems that it does not call |
| `1 file that the source names ..` | Every picture, sound, model and other `sack.Asset` that the game names lies in `assets` |
| `note: in .. nothing shows` | Somebody has played the game for a moment without a window, and the picture has one colour, or none of the models is in it. The line says where the camera is and where the first thing is |
| `note: in ..` | What the inspector cannot change in a component, and why. That is no mistake |
| `depends on the seed, ..` | No hook can reach a clock, a counter or a thread, on any path. The compiler proves that for a test that plays the game, so the game needs one. It names what it cannot prove and a person has read, as here for a game that loads pictures itself |

It ends with 0 when all is well, and with 1 when there is something to correct. Each complaint says where it is and what to do.

After the tests, status lines name the phase before it begins: terrain sources, deterministic input, system reachability, assets and inspector support. A package without a game also names its package-determinism check. These lines go to stderr, so a long check says what it is doing while compiler answers and the final result keep their own output.

## What goes wrong, and what the message means

Run `blood check` after every edit, and not only `blood test`. A test checks what it reaches, and `blood check` checks everything. These are the mistakes that people and agents made most. The script checks that each one is still refused with this text.

### A plain struct in a store

<!-- refused: a store holds a component, and `guide.mistake.Speed` is not one: add `@derive(sack.Component)` to `Speed` -->
```blood
namespace guide.mistake

pub struct Speed { pub x: f32 = 0.0 }

@derive(sack.World)
pub struct Race { pub ids: sack.Entities = sack.Entities.new(), pub speed: sack.Store<Speed> = sack.Store.new() }
```

A struct in a `sack.Spawns` queue needs `@derive(sack.Entity)` in the same way. For a resource the message is `no impl of sack.Dump for ..`, and its hint tells you to write an `impl`. Put `@derive(sack.Dump)` on the struct instead.

### A world without entities

<!-- refused: a world needs one `sack.Entities` field: add `pub ids: sack.Entities = sack.Entities.new()` -->
```blood
namespace guide.mistake

@derive(sack.World)
pub struct Race { pub laps: u64 = 0 }
```

### A call to a system that has no derive

<!-- refused: unbound_name: System_for_drive -->
```blood
namespace guide.mistake

@derive(sack.World)
pub struct Race { pub ids: sack.Entities = sack.Entities.new(), pub laps: u64 = 0 }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Race, mut cx: sack.Ctx) }

fn drive(mut laps: u64) { laps += 1 }

impl sack.Game for Race {
    fn start(mut cx: sack.Ctx) -> Race { Race {} }
    fn fixed_update(mut w: Race, mut cx: sack.Ctx) { System_for_drive(mut w, mut cx) }
}
```

`System_for_drive` exists once `drive` has `@derive(System)`.

### The clock in a hook

<!-- refused: service_wiring -->
```blood
namespace guide.mistake

@derive(sack.World)
pub struct Race { pub ids: sack.Entities = sack.Entities.new(), pub began: u64 = 0 }

impl sack.Game for Race {
    fn start(mut cx: sack.Ctx) -> Race { Race {} }
    fn update(mut w: Race, mut cx: sack.Ctx) { w.began = std.sys.Clock.now() }
}
```

The hint tells you to add `needs { std.sys.Clock }`. A hook cannot have that, because a game is a function of its seed, its saves and its input. Use `cx.time.now` for the time and `cx.rng` for chance. What grew while nobody played is `cx.save.away()`, in seconds. A few functions of Blood, such as `std.perf.now_ns()`, pass `blood check` all the same. `sack check` finds them, and names the function and the line:

```
game/game.blood:101: `my_game.drop_stars` calls `std.perf.now_ns`, which reads a clock. Two runs with the same input can differ. Use `cx.time.now` or `cx.time.tick`
```

### The same store twice in one join

<!-- refused: argument 2 uses the same place argument 1 lends `mut` -->
```blood
namespace guide.mistake

@derive(Copy, sack.Component)
pub struct Speed { pub x: f32 = 0.0 }

fn slow(mut speed: sack.Store<Speed>) { sack.each2(mut speed, speed) { _, mut a, b => a.x -= b.x } }
```

`sack.each(mut speed)` is enough to change a store by its own values. To compare entities with each other, first copy what you need into a `Vec`.

### Other surprises

| What you see | Why |
|---|---|
| `no impl of std.Eq for view ..` | `store.get(e)` was compared, and the component has no `Eq`. Add it to the derives, or write `if s.get(e) is .Some(x) && x.n == 12` |
| Nothing happens after `new_things.add(..)` | The entity arrives when the hook returns. In a test, call `t.step(1)` or `sack.World.flush(mut t.world)` |
| Text that `update` writes never shows | Every picture starts empty, and only `draw` fills it. The terminal and `sack.try_game` say so |
| A press seems to be ignored in the first step after `t.tap(..)` | `update` runs after `fixed_update` of the same step |
| A hero seen from the side runs slower while W is held | `input.move_dir()` has a length of at most 1, for games seen from above. Take `input.move_side()` |
| A sprite fills the screen in a game in metres | One pixel is one unit. Write `scale: sack.pixels(48.0)` when 48 pixels make a metre |
| The mouse turns the camera only until it is at the edge of the window | Nothing holds it. Write `cursor: .Captured` in the `pages.Look`, or `cx.window.cursor = .Captured`, and read `input.pointer_delta()` |
| A listener hears an event one step late | Every hook hears it in its next run |
| `a + b` is refused for two vectors | Write `a.add(b)`, `a.sub(b)` and `a.scale(2.0)`. `blood map --sig 'math.Vec2*'` lists the rest |
| Two joins visit the same things in another order | A join follows the store with the fewest entities. Keep the id, and do not match two joins by their place |
| `the integer literal has no type` | Write `[30u64, 60]` or `let n: u64 = 30` |
| `sack.try_game` says that a field cannot be saved | Its type writes `sack.Dump` by hand. Add `save`, `load` and `shape`, or call `sack.try_game<G>(snapshots: false)` until it has them |

## Find out what a game does

| Question | Answer |
|---|---|
| Which system reads and writes what, and in which order? | `sack.design<G>().table()` |
| What is in the world now? | `sack.brief(t.world)`, one line for each entity, without default values |
| Are two runs equal? | `a.dump() == b.dump()` |
| Why does this thing not do what I think? | `sack run --inspect`, and a click on it. The panel shows its values, which system changed them in the last step, which ran and left them alone, and which did not run |
| Where does my code think that something is? | `scene.line3(a, b)` in a system that draws in 3D, or `debug.arrow(t.pos, f.goal)` in any system that takes `mut debug: sack.Debug`, in 2D and in 3D. `sack run --show nav,phys3` draws what these packages know. A packed game has nothing of it |
| Which system takes how long, and how much memory? | `sack profile` plays the game without a window, with random input, and prints a table. `sack profile --replay run.txt` plays a recording. `sack run --profile` shows the costliest systems over the game, and F8 hides them |
| Did I forget to call a system? | `sack check` |
| Can this level be finished, and where do players get stuck? | `sack play`. It plays by itself and keeps the run that won |

An offscreen inspector can take recorded panel input with `--hand`. For a game with pages, this recording also needs `opening 1`; driving only the inspector does not change the game's opening order. Save this as `hand.txt`:

```text
sack recording 1
seed 1
opening 1
step 15
tap F2
step 1
```

`sack run --inspect --offscreen --replay play.txt --hand hand.txt --png inspect.png` gives gameplay the first recording and the inspector the second. F2 stops the inspector, and the run ends with `hand.txt`.

### Build a level with a hand file

<!-- find: inspector hand files, semantic press widget fill field labels, script level builder without pixels. -->

The inspector's `--hand` also accepts `press "Save level"` and `fill "Scale" 1.15`.
Use the exact text of a button, tab or toggle, or the label of a field. Each of these
lines runs one host frame, including while game time is stopped. Fields below the
fold work too. A missing, ambiguous or unavailable target stops the run, names the
hand-file line, and lists the controls that are there. Quoted labels and values use
JSON escaping; `fill "Search" ""` clears a field. These commands belong only to
the inspector's hand, never to `--replay` or the game's recording.

Here is a whole 3D example. Run `sack new workshop --3d`, enter `workshop`, run
`sack add worlds`, and replace `game/game.blood` with this, changing its namespace
to `workshop`:

<!-- program: hand_builder -->
```blood
namespace guide.hand_builder

const LEVEL: sack.Asset = sack.Asset { path: "props.level" }

/// A wooden crate that can be placed, turned and sized in a level.
@derive(sack.Entity)
pub struct Crate {
    pub transform: sack.Transform3
    pub mesh: sack.Mesh = sack.Mesh { model: sack.BOX, color: sack.Color.rgb(0.6, 0.3, 0.1) }
}

@derive(sack.World, worlds.Levels)
pub struct Workshop {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub mesh: sack.Store<sack.Mesh> = sack.Store.new()
    pub crates: sack.Spawns<Crate> = sack.Spawns.new()
    pub worlds: worlds.Part = worlds.Part {}
}

impl sack.Game for Workshop {
    fn start(mut cx: sack.Ctx) -> Workshop { Workshop {} }
    fn update(mut w: Workshop, mut cx: sack.Ctx) { let _ = worlds.open_file(mut w, mut cx, LEVEL) }
    fn draw(w: Workshop, mut cx: sack.Ctx) {
        cx.scene.look(math.Vec3.new(6.0, 5.0, 9.0), math.Vec3.ZERO)
        cx.scene.day(12.0)
        sack.draw_meshes(mut cx, w.transform, w.mesh)
    }
}

test "the hand example loads its named crate" {
    let files: Map<str, Vec<u8>> = Map.new()
    files.insert(LEVEL.path.clone(), std.bytes.of_str("Crate first { at: [-2, 0, 0] }\n"))
    let t = sack.headless<Workshop>(files: files)
    t.step(5)
    assert t.problem_text().is_empty() && t.world.transform.len() == 1
}
```

Add its entry point to the same file:

<!-- window: hand_builder -->
```blood
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native } { platform.play<Workshop>("workshop") }
}
```

Save `Crate first { at: [-2, 0, 0] }` in `assets/props.level`. Save this as
`build-hand.txt`. It selects the existing crate from **All**, places another at
the origin, sets its position, turn and size, reviews the changed source, then saves:

```text
sack recording 1
seed 1
movement 1
step 5
press "Stop  F2"
press "All"
press "Crate 0v1"
press "Build level"
press "Crate"
press "Place at origin"
fill "Position" 2, 0, 0
fill "Turn (degrees)" 0, 30, 0
fill "Scale" 1.15
press "Apply numbers"
step 1
press "Review changes"
press "Save level"
step 2
```

Run `sack run --inspect --offscreen --hand build-hand.txt --png built.png`.
`assets/props.level` keeps its first crate and gains the new crate with its authored
pose. **Place at origin** selects the new thing and opens **Thing**. For another
game, use the labels in its **All** list and builder palette. Games with pages
still need `opening 1` and enough raw hand input to start Play, or a separate
`--replay play.txt` as above.

### Select several things and move together

<!-- find: select several things, multiple selection, group selection, move together. -->

Stop the inspector. Shift-click adds or removes a thing; drag on empty ground
to frame a group. In **All**, Shift-click list entries to select things hidden
behind scenery. Moving or turning a group keeps their relative arrangement;
**Duplicate** copies the selected group. Scale one thing at a time.

With `sack run --inspect`, press **Stop** and choose a thing to move it. Drag an
arrow or plane handle, or use the arrow keys to nudge. **Local axes** follows a
3D thing's rotation. **Turn** rotates a thing around the chosen axis. Hold Shift to snap to **Grid**
or **Degrees**. Escape cancels a drag; Ctrl+Z and Ctrl+Y undo and redo. A second
click at the same place chooses the thing behind it, within that player's view.
The panel shows the parent chain; moving a child changes its local offset.
In 3D, click the red, green or blue Turn ring to choose X, Y or Z. Selected
model bounds shine faintly where another model hides them.
Game time and physics stay stopped. **Go** or **Step** applies the changes as
recorded input, teleports moved physics bodies, and ends this undo list.

### Level size and turn

<!-- find: level size turn, scale rotation position, typed transform numbers. -->

Type **Position**, **Turn (degrees)** and **Scale**, then **Apply numbers**.
Idle numbers show at most three decimals; untouched values and **Copy code** stay
exact. Scale changes uniform `Transform3.scale` or **Picture scale** for a
`Sprite`. Colliders keep their size.

### Review and Save level

<!-- find: Review, Review changes, Save level, save a level file, source changes. -->

A `.level` loaded with `worlds.open_file` shows its filename. **Review changes**
shows old and new lines; **Save level** writes the selected file. Comments,
spacing, line endings and unrelated placements stay as they were. Child changes
save local offsets; prefab changes write an override on that instance. Only
edits you made are saved, never positions changed by the running game.

**Undo** after saving makes the draft dirty again and leaves disk alone.
**Reload and restart** discards that file's unsaved changes and starts new
history. Save the changes to another level before restarting. A changed, missing
or read-only original refuses Save and keeps your draft; **Save copy** writes a
new `level-copy-#.level` in the recording folder. **Copy level file** copies the
whole file with your changes. Code-made things and inline levels still offer
**Copy code** for the exact transform or local offset. Their code is not rewritten.

### Build level and Duplicate

<!-- find: level builder, Build level, Duplicate, place a kind, build an arrangement. -->

**Build level** lists the loaded level's declared kinds, with their comments and
a search. Choose a file and kind, confirm any marked required values, then
**Place on grid** in 2D or **Place on surface** in 3D, then click the picture.
Keep clicking to place more; Escape or **Stop placing** returns to selection.
In 2D the pointer gives the place; in 3D it meets a model's bounds or the
ground plane. A new placement follows the last of its kind, using its writing
style, or goes at the end of the file.

**Duplicate** or Ctrl+D copies every authored value, including pending pose
edits. **Delete...** names the things that go too; selecting an internal prefab
member deletes its whole instance. Undo restores components, children and links
without advancing physics. **Adopt selected thing** uses the declared kind's
current writable values; its code spawn still needs removing in code before
restart. Structural changes join the same guarded source review and Save.

Streamed levels, cached 3D terrain and unknown outside ownership refuse deletion
by name and suggest editing the file and restarting. Effects support structural
authoring: deleting an emitter's owner ends it, and Undo brings it back. The
inspector's descriptions and previews stay out of the game's saved shape.

In **Effects**, the inspector lists effects learned with `stage.learn(my_effect())`. Type, use Up/Down, or drag to tune rates, ranges and colour stops. Invalid text keeps the last good effect. Numbers show at most three decimals when idle; untouched values and exported Blood stay exact. Colour rows show linear RGB and an editable sRGB hex value. Revert appears for changed rows. Copy and Save export only changed lines for the original `fx.Emitter`. Real numeric changes follow Back, ordinary desktop replay and snapshots. Browser playback currently refuses changed-effect recordings, changed-effect snapshots and deletion of active GPU effect owners by name. The preview loops after a half-second pause and waits with a stopped game; it has its own stage and consumes no game seeds or particle budget. Layout, shapes, forces and looks stay fixed.

A call that makes no sense, such as a kick for a body that is gone, changes nothing and leaves a line. The terminal prints it once, with the package and the step. A test sees the lines of all packages at once, and that a file is missing when it has `files`:

`assert t.problem_text() == ""`

`sack.try_game` does that too. A system of your own adds a line with `mut problems: sack.Problems` and `problems.note("game", "the door has no key")`.

## Starting a project and understanding its tools

A hyphenated destination works too: `sack new my-game` makes the folder `my-game`, derives the package name `my_game` and says so. Uppercase names such as `My-Game` are refused.

That is a small game with a picture, a sound and tests, and with a copy of the engine and of this guide beside it. `new ../my_game --3d` makes one in 3D. `run` opens it in a window on Windows and Linux. On Linux, build SDL once as [the Linux guide](../linux.md) describes. On a build server or without a graphics card, `shot` saves a picture: see [below](testing.md#see-a-game-without-a-window). `check` says whether it is in order: it compiles, its tests pass, no hook reads a clock, and a hook calls every system. `blood build sack_tool.main -o sack` makes a program of the tool, and then the last line is `sack check`.

The first native build also compiles the engine and its drawing programs; later builds reuse the compiler's cache. On a 16-core, 32-thread computer, the first cold build of a full 3D game with terrain, water, dynamic light and atmosphere took under a minute beside other work. Another computer can take longer. During a long build, check or test, `sack` names the task and its elapsed time every ten seconds on stderr, then reports how it ended. `build/sack-progress.log` keeps those lines and the exact commands. Steps under ten seconds add no progress output or log. A log that cannot be written is named on stderr and does not stop the build. `sack run` announces when the game starts and stays quiet while you play.

The first command that needs Blood packages fetches the versions in `package.lock` when they are missing. Long fetches use the same progress output and log. If fetching fails, its message names `blood pkg fetch`: run it in the project after correcting the reported problem, then retry the command.

The final folder name becomes the game's package name, with hyphens changed to `_`. Use lowercase letters, digits, `_` and hyphens, starting with a letter, such as `my-game` or `pong2`. Engine package names such as `sack` and `math` are reserved. Parent folders may have other names. `sack new --help` (or `-h`) shows the rule and creates no files.

From another folder, `sack run path/to/my-game` accepts the project root made by `sack new`. Relative asset paths, recordings and build output belong to that project; `sack run examples/hopper` still accepts a package folder in the current workspace.

**Your own game goes into the first part of `game/game.blood`:** what there is into `World`, what happens into `fixed_update`, and what it looks like into `draw`. The title, the loading page, the pause, the settings and the end are there from the first minute. They are in the function `show_pages` at the bottom, and [`engine/pages/package.blood`](../../engine/pages/package.blood) says how to change them.

If you replace the starter game, replace its `game/game_tests.blood` too: those tests name the starter's components and rules. Keep tests for the game you actually made, including `sack.try_game`.

**The time of the game stands still on every page, before the first fixed step too.** A world with `pages.Front` opens with a hold that `front.show` gives back when Play begins; no guard is needed in `fixed_update`. If nobody shows that field, `problems()` names it after a second and says to call `show` in `update`. So a run that nobody plays shows the title: `sack run --offscreen --frames 120 --png shot.png`. The file `play.txt` is a recording that presses Play, and `sack run --offscreen --replay play.txt --png shot.png` shows the game. New page recordings include `opening 1`; recordings from the earlier opening order are refused by name and must be recorded again. Games without pages keep their order and recordings.

| When | What to type |
|---|---|
| To begin | `sack new FOLDER`, `sack run`, `sack check`, `sack add phys3` |
| Something is wrong | `sack run --inspect`, `sack profile`, `sack design` |
| To see it without a window | `sack shot`, `sack shot --replay play.txt` |
| To repeat a run | `sack run --record FILE`, `sack run --replay FILE` |
| To give it away | `sack pack`, on Windows or Linux |
| To look something up | `blood map --sig engine/phys3`, `blood show sack.Store.edit` |

[`tools/sack/README.md`](../../tools/sack/README.md) says more about each. The linked topic pages show one thing at a time, in complete programs checked as tests.

## Recording format and pointer input

<!-- find: recording pointer, pointer recording format, recording grammar, sack.Recording, hand file. -->

A recording starts with `sack recording 1`, then `seed 1`. Add `opening 1` for a
game with pages and `movement 1` for current movement bindings. Raw input lines
wait for the following `step N` or `frame NANOSECONDS`. `step 60` runs sixty
fixed frames. End after a step so no input is left waiting.

| Line | Meaning |
|---|---|
| `down D`, `up D`, `tap Enter` | Hold, release, or press and release a named button |
| `pointer 640 360` | Pointer position in pixels from the top left of the window |
| `travel 8 -3` | Relative pointer travel, as when looking around with a captured pointer |
| `type "hello"` | Unicode text, with JSON string escaping |
| `scroll -2` | Wheel distance, with positive scrolling up |
| `view 1280 720 1` | Picture width, height and pixel scale |
| `stick left 0.5 0` | A gamepad stick, with positive Y upward |
| `touch began 1 640 360` | Finger number and position; use `moved` and `ended` with the same shape |

For example, `pointer 640 360`, `tap MouseLeft`, `step 1` clicks the middle of
that picture. The inspector's `--hand` sends raw input to the panel and canvas;
its `press "Label"` and `fill "Label" value` lines each run their own host frame.
Those widget commands are refused in `--replay`. See the complete
[builder hand example](#build-a-level-with-a-hand-file) above.

## Go back in a recording

<!-- find: rewind a recording, seek an earlier frame, inspect recorded gameplay. -->

`sack shot --replay play.txt --at 2.5` shows one earlier moment without changing the file. `sack add replay` brings `replay.Playback` for a tool that needs the world: `seek_frame` and `seek` go in either direction by rebuilding from the recording's seed, saves and files. Pass the same asset bytes when opening a run that used files.

<!-- program: rewind_recording -->
```blood
namespace guide.rewind_recording

@derive(sack.World)
pub struct Counter { pub ids: sack.Entities = sack.Entities.new(), pub steps: u64 = 0 }
impl sack.Game for Counter {
    fn start(mut cx: sack.Ctx) -> Counter { Counter {} }
    fn fixed_update(mut w: Counter, mut cx: sack.Ctx) { w.steps += 1 }
}

fn rewind(mut playback: replay.Playback<Counter>) fails { sack.BadRecording } {
    playback.seek_frame(0)?
}

test "seeking backward restores the earlier world" {
    let t = sack.headless<Counter>()
    t.record()
    t.step(3)
    let playback = replay.open<Counter>(sack.Recording.parse(t.recording())?)?
    playback.seek_frame(3)?
    assert playback.world.steps == 3
    rewind(mut playback)?
    assert playback.world.steps == 0
}
```

## Measure a frame

<!-- find: track frame time, profile a frame, find the slow system. -->

Run the same input when comparing frame costs:

```sh
sack profile --replay play.txt --frames 600 --profile build/frame-costs.txt
```

The tool makes a measuring build, plays it without a window and prints the table. `build/frame-costs.txt` keeps its numbers. Repeat a comparison; the least frame cost is less affected by other programs than one slow frame. These are CPU costs; the GPU pass clock is not implemented. Keep clocks out of game hooks. `sack add profile` brings the parser for your own tests or tools. A tool can read the saved numbers with this three-line helper:

<!-- program: frame_costs -->
```blood
namespace guide.frame_costs

fn longest_frame(text: str) -> u64 fails { profile.BadFile } {
    profile.parse(text)?.longest_ns
}

test "the report keeps the longest frame rather than the sum" {
    let measured = profile.Profile.new()
    measured.add([], 2_000_000)
    measured.add([], 1_000_000)
    assert longest_frame(measured.text())? == 2_000_000
}
```

## Bring a game to a newer engine

<!-- find: update the engine, upgrade a copied game, newer Bloodsack version. -->

A game made by `sack new` keeps local copies of the engine, tools and guide, with
their checksums in `.sack-engine.json`. Keep that record with the project. Build
the desired checkout's tool with the Blood version pinned in its `workspace.blood`,
then run that tool from the game:

```sh
sack update --from ../engine --dry-run
sack update --from ../engine
```

The first command prints the plan without writing files. The second prints the
plan, backs up originals and the old record in `build/engine-update-N`, then
updates the copies. More than twenty files of one kind are counted by folder;
`--all` prints every name. A file only you changed stays and is named. If both you
and the new engine changed the same file, the entire update refuses. Bring your
edit over by hand, or use `--keep-mine` to keep that file and update the rest.
Line endings that Git changed on checkout do not count as an edit.

The private `.sack` origin pointer follows the chosen checkout, so later
`sack add` uses that engine too. Undo restores the previous pointer.

An unchanged compiler-pin line moves to the new engine's version. If you edited
that line, the tool refuses with the exact line to review and write. The workspace
members list, `.gitignore`, game code, assets and saves stay as they are.

`sack update --undo` restores the latest backup. It refuses and names any file
edited since the update, so it cannot erase that later work. If the process was
interrupted, the next update says so: `sack update --resume` finishes from its
staged files, or `sack update --undo` restores the originals. Keep the built tool
until the update and the game's checks are finished.

Older projects have no record. Use `sack update --record --from ORIGINAL_ENGINE`
with the checkout that supplied the original copy. This compares against those
original bytes; different or missing local files count as your changes. It writes
the record and replaces no engine files. If that original checkout is unavailable,
restore it from version control before recording the baseline.

Read `docs/changes.md` from the date named at the end, run `sack check`, repair the
named migrations and repeat the game's recordings. A changed world shape needs
new recordings and full-run saves; typed progress and scores use the save-migration
rules in [Saving](saving.md). `sack add` still fills missing packages and records
their copied bytes; it does not replace existing packages.

## What next

[Back to the first hour](../guide.md), or continue with [Components and systems](components.md).
