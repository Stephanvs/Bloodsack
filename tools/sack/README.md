# sack

The command line. `blood build sack_tool.main -o sack` makes the program, and `sack help` lists its commands. Without the program, write `blood run sack_tool.main -- help`.

```sh
sack new my_game
cd my_game
sack run
sack check
sack find chase
sack pack
sack build --web
```

[The guide](../../docs/guide.md#from-nothing-to-a-running-game) says what is in a new game, in 2D and with `--3d`. `new` copies the engine into the project, so the game builds the same next year. It finds the engine in the working folder or above it, above the program, or where `BLOODSACK` says. The project notes that place in the file `.sack`, so `sack add` finds it again. Git ignores the file. On another computer, set `BLOODSACK`. `BLOOD` names the compiler when it is not on the `PATH`.

The commands work on Windows and Linux. [Build SDL once on Linux](../../docs/linux.md); `run` then opens a window and `pack` makes an executable with SDL linked into it. The pack still carries SDL's licence.

The first command that needs missing Blood packages fetches the versions in `package.lock` automatically, including before a browser build's compiler queries. A long fetch reports progress on stderr and in `build/sack-progress.log`. If fetching fails, the message names `blood pkg fetch` to run in the project after correcting the problem. A query is retried once after a successful fetch.

`sack build --web` makes `build/web/NAME`, a folder for any static HTTP server. It discovers the game's world and writes the browser exports in a copied workspace. Game source stays unchanged. `sack build examples/swarm --web --out build/site` selects an example and another output folder. Browser support is copied from the engine when needed. The engine's 2D painter and shaders run through the shared WebGPU driver; see [browser support and its proof](../web/README.md).

Commands about a project accept its root as their first argument: `sack shot path/to/my-game --replay play.txt`, `sack check path/to/my-game`, `sack pack path/to/my-game release`, `sack profile path/to/my-game`, `sack design path/to/my-game` and `sack build path/to/my-game --web`. The same rule covers `run`, `add`, `test`, `play`, `bake`, `terrain`, `tiles` and `shaders`. Quote paths with spaces. Relative assets, recordings and output paths belong to that project; the calling terminal stays in place. A package folder inside the current workspace still works where a command already takes one. `sack shaders install` keeps its SDK-install meaning.

`sack add path/to/my-game liquid fx` changes that project's engine copy and manifest. Without a folder, `sack add liquid fx` uses the current project. `sack add --help` explains both forms without changing files.

`sack find smoke`, `sack find chase`, `sack find save` and `sack find button` search public names and explanations by purpose. Several words work too, as in `sack find remove tile` and `sack find 2D lamp`. Results begin with a name, explanation and a short code example when the source has one. Types list their associated functions. `sack find worlds.Grid` shows that exact type, its fields and those functions; `blood show NAME` remains the compiler's full reference. A missing optional package says `sack add NAME`. A guess such as `phys2.Shape.box` points to `phys2.Shape.rect` and its 3D counterpart.

Lookup compiles nothing and needs no network. It reads local API references, source comments, guide pages and example comments, keeping a disposable index in `build/sack-find.json`. Input names, sizes and modification times refresh the cache. The copied `docs/find.md` still supplies optional-package examples when the source package or original engine folder is absent. Engine-name failures printed by `sack` keep Blood's diagnostic and add a separate `Bloodsack lookup` hint.

## Is the game in order?

### Update the engine copy

`sack update --from ENGINE --dry-run` prints a plan. Without `--dry-run`, it backs
up originals in `build/engine-update-N` and updates copied engine, tool and guide
files. Author-only edits stay. Overlapping edits refuse the whole update unless
you ask for `--keep-mine`. An unchanged compiler pin is updated one line at a time;
game code, assets, saves, workspace members and `.gitignore` stay as they are.
`--all` expands long file lists. `--undo` restores the last backup if later edits
do not conflict. An interrupted update offers `--resume` or `--undo`.

New projects keep `.sack-engine.json`. An older copy needs
`sack update --record --from ORIGINAL_ENGINE`, using the checkout that originally
supplied it; local differences then count as author edits. See the
[update recipe](../../docs/guide/testing.md#bring-a-game-to-a-newer-engine).

### Check the game

`sack check` answers with one command. It ends with 0 when all is well, and each complaint says where it is and what to do.

```
ok: everything compiles
ok: 3 tests pass

game/game.blood:101: `my_game.drop_stars` calls `std.perf.now_ns`, which reads a clock. Two runs with the same input can differ. Use `cx.time.now` or `cx.time.tick`
    let t = std.perf.now_ns()
game/game.blood:156: no hook calls the system `my_game.wind`, so it never runs. Write `System_for_wind(mut w, mut cx)` in `fixed_update`, or delete the system
sack: 2 things to correct
```

- It asks the compiler who calls each system, so it does not matter behind which condition a call is.
- The compiler proves for a test that plays the game that nothing in reach depends on anything but the input. That holds on every path, also on one that no test takes. A game without such a test gets the line to add.
- A game that loads its own files uses Blood's image reader, and four functions of that are beyond the proof. Somebody has read them, and the check names them.
- A note is no failure. It lists the systems of a module that the game does not call.
- A note also says what `sack run --inspect` cannot change in the components of the game, and why: a choice with values of its own, a value that a type refuses, or a `save` that does not say where a field is. For that the check builds the game once more and plays a second of it. `--quick` leaves it out.
- A note says `nothing shows` when the game plays for a moment without a window and its picture has one colour, or shows none of its models. It names the place of the camera and of the first thing, because one of the two is mostly wrong. The check looks once, and three times more, a second apart, when it saw nothing. It is a note and no failure, because a game may want to begin in the dark. `--quick` leaves it out, and so does a project without `engine/shot`.
- A game may be split into packages. Those that `workspace.blood` names, wherever they are, and that the game uses count as the game's own. A system that nobody calls is found in them too. Blood says which packages these are, so it does not matter how a manifest is written.
- Each `sack.Image`, `sack.Sound` and `sack.Model` that the source names must be in the asset folder. No test finds a missing one, because a test without files has no asset folder.
- `--quick` runs only the tests that play the game. They prove that two runs are equal, so they cannot be left out. `sack check FOLDER` checks another package of the workspace.

On a small game it takes about a second when little has changed. A first native build can take minutes while the compiler builds the engine and drawing programs. Long builds, checks and tests report the task and elapsed time every ten seconds on stderr. `build/sack-progress.log` keeps those lines and the exact commands; short steps stay quiet. A final line gives the exit status. Compiler output keeps its original destination. `sack run` builds first, announces the launch once, and stays quiet while you play; the same holds for the inspector, watcher, profiler and picture commands.

A browser build also reports `reading the browser API` and `finding browser shaders`. Each phase keeps one elapsed clock across its short compiler questions, including the initial sprite-package scan. Quick preparation stays quiet, and progress uses stderr and the same log rather than the compiler's JSON output.

After `check` has run the tests, it announces terrain sources, deterministic input, system reachability, assets and inspector support before each phase starts. A package without a game names its package-determinism phase too. These status lines go to stderr, including a phase that finds a problem.

## What does it look like?

`sack shot` saves a picture of the game as `game.png`, on every system, without a window and without a graphics card.

```
game.png: 1280 by 720 pixels, 2.0 seconds after the start
not drawn: 3 cards
```

| Switch | What it does |
|---|---|
| `--png FILE` | Where the picture goes |
| `--frames N`, `--at SECONDS` | When it is taken. Without one of them it is after 120 frames |
| `--replay FILE` | Plays a recording, and takes the picture at its end, or where `--frames` or `--at` says |
| `--size 1920x1080` | The size of the window that the game sees |
| `--random`, `--seed N` | Somebody who tries every button plays. A recording has its own player and its own seed |
| `--assets DIR` | The asset folder, when `main` does not say it in a way that this tool reads |
| `--dump FILE` | Writes the state at the same moment |

- 2D and menus look as in a window. 3D is a sketch, and a line names what it leaves out. [`engine/shot/package.blood`](../../engine/shot/package.blood) says what to expect, and how a test keeps a picture.
- It shows the menus that `main` hands over in `screen.show(w.front.ui)`, and reads that line to find them. What `main` hands to another layer, such as `scenery.show`, is named as missing. A picture without menus says so, and so does one whose asset folder is a guess. When `main` shows one UI or the other, the picture has the last one that stands there, and a line names both. Menus in a field that is `priv` are missing with a line too, because the program that draws is not in the package of the game.
- It says `nothing shows` when the picture has one colour or none of the models is in it, as `sack check` does.
- When players have parts of the window, the picture has all of them, each through the camera of its player.
- `sack add shot` names the package in the `test_deps` of the game, and prints a test that keeps a picture.
- Like the profiler it plays a copy of the project, in `build/.shot`, where each game of a project has a folder of its own. The first picture waits up to a minute for the build. After that it takes some seconds when the game has changed.
- `sack shot FOLDER` takes a picture of another package of the workspace, such as `examples/hopper`, with the assets in its own folder.

## Where does the time go?

`sack profile` plays the game without a window and prints what each system cost, the costliest first. This is a game with two slow systems:

```
2000 frames. The game took 74.36 microseconds (us) a frame, and 3096.27 in the longest, frame 1, most of it in `fixed_update`.

  us a frame   share  longest frame  runs a frame  allocations  bytes a frame  system
       56.54    75 %        3079.71          0.85         0.00              0  my_game.brood in fixed_update, game/game.blood:159
       16.35    22 %          87.23          0.85       852.35          74938  my_game.hoard in fixed_update, game/game.blood:168
        0.17     0 %                         0.85         0.00              0  `fixed_update` outside of its systems
        0.73     1 %                                                           the engine: input, spawns, kills, events and the camera

Counted once a second, this run had at most 214 entities. `--replay FILE` measures a run of yours, such as one with more of them.
```

- Somebody who tries every button plays 600 frames. On a title page they press Play first. `--frames 3000` and `--seed 7` change that, and `--replay run.txt` plays a recording instead. When they find the button that quits, the game begins again until the frames are full.
- To measure what the bot of a test plays, such as a late wave with 500 enemies, call `t.record()` right after `sack.headless` and write `t.recording()` into a file at the end. `--replay` takes that file.
- `sack run --profile` plays the game in a window, shows the last second over the picture, and prints the table at the end. F8 hides the numbers. Several players in one window share them: they are there once, at the lower left.
- The table is about frames, so what `start` does is not in it.
- What `heavy(mut w)` in `heavy_update` took has a row of its own, which says how many threads could work on it. The memory in the table is what the thread of the game asked for, and not the others.
- `sack profile FOLDER` measures another package of the workspace that has a game. `sack run FOLDER` takes one too, with all its switches.
- The run ends in the same state as without the profiler. The numbers are nowhere in the game, and what the measuring itself takes is left out of them.
- A game must not read a clock. So `sack` builds the game from a copy in `build/.profile/NAME`, in which the engine has one. The project and every other build stay without it, and pay nothing. The copy is built for release, which takes a minute or two the first time.
- `build/NAME-profile.txt` has the numbers for another program, or the file that you name after `--profile`, with the least time of each system. That is the one to compare two versions by, because other programs on the computer only ever add to a time.
- The time of the graphics card is not measured yet.

## Why does this thing not do what I think?

`sack run --inspect` plays the game with a panel beside it. Click on a thing in the picture. The panel shows its components with their values, and for each component:

- which system changed it in the last step, and what the value was before
- which systems ran and left it alone
- which did not run, because their hook did not reach them
- which systems read it

What the engine and the packages said about the entity stands above that. When it dies, the panel names the system that killed it.

| Key | What it does |
|---|---|
| F1 | Shows and hides the panel. Without it, the game gets every click |
| F2 | Stops the game at the end of its next step, and lets it go on |
| F3 | Runs one step |
| F4 | Goes back a second, and with Shift one step. The inspector remembers the last half minute |
| F5 | Shows what the packages know, and hides it: see below |
| F6 | Puts the panel at the other side of the window, where it stays. The panel covers a part of the picture, such as most of the right half when two players share the window |

- Who changed what is known while the game stands still.
- While it stands still, a number, a text, a vector or a choice can be changed. The change comes with the next step, like a key.
- `sack run --inspect --replay FILE` looks into a recording. The game gets what is in the recording and nothing else, and your mouse and keys work the inspector. The recording waits while the game stands still. Where it ends the game stops, and whoever lets it go on plays from there.
- `Save run` writes the run up to here as a recording, each into a file of its own in `moments`. `--record FILE` writes it at the end. Both have the changes in them, as lines such as `edit 3v1 Health.left 5` that you can read and write. So `sack run --replay FILE` shows the same run, with or without the inspector.
- What the panel gets, such as a click on it, is not in the recording. After going back, the recording goes on from there, and the save data in the file is as it was then.
- `--hand FILE` plays a recording on the inspector in place of a person. With `--offscreen --png shot.png` a script can look into a game.

For a game with pages, a hand recording needs `opening 1` too, even though its input drives the panel. This `hand.txt` stops the inspector after fifteen frames:

```text
sack recording 1
seed 1
opening 1
step 15
tap F2
step 1
```

Run `sack run --inspect --offscreen --replay play.txt --hand hand.txt --png inspect.png`. The game gets `play.txt`, the inspector gets `hand.txt`, and the run ends with the hand recording.

- A click finds what is drawn there, in 2D and in 3D, and a second click the thing behind it. The game says nothing about whose a draw is, and need not. The inspector draws the picture again from copies in which some entities are missing, and sees with which one the thing is gone. A floor is nobody's. Something without a look or a place is in the list of all things.
- With several players in one window, a click looks through the camera of the part that it is in, and finds only what that player sees. The frame around the thing is in every part that shows it.
- `sack run FOLDER --inspect` looks into another package of the workspace, such as `examples/harbour`.
- Like the profiler it runs a copy of the project, in `build/.inspect/NAME`. No other build has anything of it.

### Build level, Review and Save level

**Stop**, then **Build level** lists a file's declared kinds. Choose a kind and
its required values. **Place at origin** adds one without canvas coordinates;
in **Thing**, type **Position**, **Turn (degrees)** and **Scale**, then **Apply
numbers**. **Review changes** shows the old and new source; **Save level** writes
only that reviewed change and refuses if the original changed on disk.
**Duplicate** copies every authored value. Shift-click several things in **All**
to move, turn or duplicate the group together.

### Inspector hand files

`--hand` accepts `press "Build level"` and `fill "Scale" 1.15` by exact widget
label. Each command runs one host frame, including while the game is stopped.
Unavailable or missing labels refuse with the labels that are there. The commands
never enter the game recording. The [testing guide](../../docs/guide/testing.md#build-a-level-with-a-hand-file)
has a complete select, place, turn, size, review and save hand. Its
[recording grammar](../../docs/guide/testing.md#recording-format-and-pointer-input)
covers raw pointer, button, text and frame lines.

## Where does the engine think that something is?

In a 3D game `scene.line3(a, b)` draws a line, in any system that draws. Everything else is in `debug`, for any system in 2D and in 3D. It takes `mut debug: sack.Debug`, and a hook has `cx.debug`:

```blood
debug.arrow(t.pos, f.goal)
debug.circle(t.pos, f.sight, color: sack.Color.RED)
debug.text("${f.left} left", t.pos, seconds: 2.0)
// The front of a thing in 3D.
debug.arrow(t.pos, t.pos.add(t.forward()))
```

There are `line`, `arrow`, `box`, `circle`, `ball` and `text`. A place is a `math.Vec2`, a `math.Vec3` or a transform, so the same call works in 2D and in 3D. A mark shows until its hook runs again, or as many seconds as you say.

The packages draw what they know, when somebody asks. `sack run --show nav,phys3` asks for two of them, `--show all` for each one, and F5 hides them and shows them again. In `sack run --inspect` the tab `Show` has a switch for each, which also works while the game stands still.

| Name | What it shows |
|---|---|
| `camera` | Where the camera wants to look |
| `fronts` | An arrow along `t.forward()` at everything with a transform: which way a walker, a car, a lamp or the ears face |
| `lights` | Each lamp with its shape, in its colour, and a faint ring as wide as it shines |
| `phys2`, `phys3` | Each shape, by colour: moves, sleeps, level, driven, sensor. Each point where two touch, with how hard they push. Each joint |
| `nav` | The mesh, walls and links, the way that is left to each walker, where it would go if nobody stood there, obstacles, and who is lost |
| `sound` | Each source with where it begins to fade and where nobody hears it any more, the ears and where they look, and the cone of one that speaks in one direction |

[This is `--show phys3`](../../docs/pictures/show-phys3.png), and [this is `--show nav`](../../docs/pictures/show-nav.png).

- Nothing in a game can read a mark, and no snapshot, dump or recording has one. So a game that draws runs as one that does not.
- `sack pack` and `sack profile` leave the code for it out. `sack pack` tells you about each call that is left in the game, with its file and line. It only tells: the game is packed all the same, and the calls do nothing in it.
- A game that moves in 2D and draws in 3D says in `draw` how its plane lies: `scene.plane = .Some(sack.Plane { right: math.Vec3.X, up: math.Vec3.NEG_Z })`.
- A package of your own shows what it knows with a function: `@sack.Part(debug: draw_debug)` under `@derive(sack.Part)`.

## Packages and recordings

`sack add gui` copies the UI kit into the project, and with it `screen`, which draws it. It names both in the manifest of the game, whichever way the list there is written, and prints the lines that a menu needs in the world, in `update` and in `main`. For any other package it says where to read how a game uses it.

`sack run --record run.txt` writes down what the player does, and `sack run --replay run.txt` does it again. `sack run --keep moments` saves the last 30 seconds when the player presses F9. All of them are the same kind of file, a `sack.Recording`.

`sack run --offscreen --replay walk.txt --png walk.png --png-every 60` saves a picture for each minute of the game too, as `walk-0060s.png`, `walk-0120s.png` and so on. The time is that of the game, so it stands still in a pause, and the same recording gives the same names. It works with a window and with `--frames` as well, and takes parts of a second. A recording that F9 saved gives pictures of its 30 seconds, and none of what leads up to them.

## Can it be finished?

`sack play` plays the game by itself until it is won. It needs no service and no window, and it works on Linux too.

```
> sack play examples/hopper
Won after 28.8 s of the game, with seed 1. 109245 steps were played for it.
examples/hopper/play/hopper.txt has the run.
See it with: sack run examples/hopper --replay examples/hopper/play/hopper.txt
```

- The game says in a few lines what somebody can do and what winning is. In a game without them the command prints the lines to write.
- The run that won is played first the next time. So after a change `sack play` says in a moment whether the level can still be finished that way, and only when it cannot the search begins again.
- When nobody wins, it says how far they came, which things nobody ever took, where most tries ended, and from where nobody got out.
- `--seeds N` and `--steps N` make it search longer. The same numbers give the same answer on every computer.

The first lines of [`engine/play/package.blood`](../../engine/play/package.blood) say how it plays, how a test keeps a run, and what it cannot do.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done |
| 1 | The game, a test, a build or an asset failed |
| 2 | Wrong arguments |
| 3 | The folder has no game, or is not empty |
| 4 | The compiler or the engine is missing |

## What `pack` puts in the folder

The program built for release, SDL's licence, `THIRD_PARTY.md` with the licences of everything else that others made, such as the fonts of the menus, and the assets with the baked form of every model and picture. Windows packs also contain `SDL3.dll`. The desktop host links Microsoft's VC runtime statically and uses the Universal CRT supplied by Windows 10 and 11, so the player needs no Visual C++ Redistributable. `pack` refuses an older engine or SDL library that still imports the optional runtime, before replacing the output. It then starts the program once from another folder.

It also writes `sack-pack.txt`, a list of the files that it has put there. The next pack replaces the files on that list and nothing else, so what you add to the folder stays. `pack` refuses a folder that has something in it and no such list, a folder that holds the project, and one that holds or lies in `game`, `assets`, `engine`, `tools` or `build/assets`. A pack from before this list has none, so delete that folder yourself before you pack again.

`sack bake` and `sack pack` also make simpler versions of every model, for wherever it is far away. A model of 20,000 triangles takes about half a second.

`sack bake` writes `build/assets`, and does the same with the list `sack-bake.txt` in it. A folder `build/assets` from before that has no list, so delete it once. Both name the game, so two games never share a folder. No file at the top of the asset folder may be called `manifest.json` or `sack-bake.txt`, because `bake` writes these two.

In the asset folder, a name counts as it is written, capitals too, because a game asks for the same. A baked file that you put beside its source stays as it is while the source is the same. When it is older, it is left out and made anew. One without a source goes into the pack as it is. Links, and names that start with a point, are not packed.

Linux packs link SDL into the executable. Build SDL and the game on the oldest supported Linux system; the player still needs a Vulkan loader and driver. See [Linux setup](../../docs/linux.md). macOS packs put the executable and resources inside an unsigned `.app` bundle; distribution still needs signing and notarization. See [macOS setup](../../docs/macos.md).

## Checks

`blood test tools/sack` covers the commands on a disk in memory. `python3 tools/core/prove.py SACK` runs `sack check` with the real compiler on games with planted mistakes. `sh tools/sack/check.sh` runs all of them with the real compiler and takes a few minutes.
