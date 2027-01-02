# How to write a game

This guide is for a person or a coding agent who has never seen Blood or Bloodsack. It has short programs, one for each thing that a game needs. Each one is complete: put it in a file such as `first_tests.blood`, run `blood check` and `blood test`, and change it. In a real game only the tests go in a file with `_tests` in its name. In the engine's repository a script takes the programs out of this page and runs them, so they work: `python3 docs/guide.py`.

[`api.md`](api.md) has a table of all packages and lists the public types and functions of each. `blood show sack.Sprite` prints one with its comment, also in your own game. In the engine's repository, [`examples/town`](https://github.com/Stephanvs/Bloodsack/tree/main/examples/town) is a game of forty components from three modules.

## From nothing to a running game

In the root of the engine's repository:

```sh
blood run sack_tool.main -- new ../my_game
cd ../my_game
blood run sack_tool.main -- run
blood run sack_tool.main -- check
```

A hyphenated destination works too: `sack new my-game` makes the folder `my-game`, derives the package name `my_game` and says so. Uppercase names such as `My-Game` are refused.

That is a small game with a picture, a sound and tests, and with a copy of the engine and of this guide beside it. `new ../my_game --3d` makes one in 3D. `run` opens it in a window on Windows and Linux. On Linux, build SDL once as [the Linux guide](linux.md) describes. On a build server or without a graphics card, `shot` saves a picture: see [below](guide/testing.md#see-a-game-without-a-window). `check` says whether it is in order: it compiles, its tests pass, no hook reads a clock, and a hook calls every system. `blood build sack_tool.main -o sack` makes a program of the tool, and then the last line is `sack check`.

The first native build also compiles the engine and its drawing programs; later builds reuse the compiler's cache. On a 16-core, 32-thread computer, the first cold build of a full 3D game with terrain, water, dynamic light and atmosphere took under a minute beside other work. Another computer can take longer. During a long build, check or test, `sack` names the task and its elapsed time every ten seconds on stderr, then reports how it ended. `build/sack-progress.log` keeps those lines and the exact commands. Steps under ten seconds add no progress output or log. A log that cannot be written is named on stderr and does not stop the build. `sack run` announces when the game starts and stays quiet while you play.

The first command that needs Blood packages fetches the versions in `package.lock` when they are missing. Long fetches use the same progress output and log. If fetching fails, its message names `blood pkg fetch`: run it in the project after correcting the reported problem, then retry the command.

The final folder name becomes the game's package name, with hyphens changed to `_`. Use lowercase letters, digits, `_` and hyphens, starting with a letter, such as `my-game` or `pong2`. Engine package names such as `sack` and `math` are reserved. Parent folders may have other names. `sack new --help` (or `-h`) shows the rule and creates no files.

From another folder, `sack run path/to/my-game` accepts the project root made by `sack new`. Relative asset paths, recordings and build output belong to that project; `sack run examples/hopper` still accepts a package folder in the current workspace.

**Your own game goes into the first part of `game/game.blood`:** what there is into `World`, what happens into `fixed_update`, and what it looks like into `draw`. The title, the loading page, the pause, the settings and the end are there from the first minute. They are in the function `show_pages` at the bottom, and [`engine/pages/package.blood`](../engine/pages/package.blood) says how to change them.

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

[`tools/sack/README.md`](../tools/sack/README.md) says more about each. The programs below need none of that. They show one thing at a time, and run as tests.

## What you need

A package has a file `package.blood` beside its source.

```
Package {
    name: "guide"
    caps: []
    deps: [Dep { name: "sack" }, Dep { name: "math", source: .Blood }]
}
```

`caps: []` says that the package cannot reach files, the network or the clock. A game does not need them.

Seven rules of Blood are enough to begin.

- There are no imports. You write the full name, such as `sack.Store`.
- `let` makes a variable, and you may change it. A line has no semicolon.
- A parameter `x: T` is only looked at. `mut x: T` may be changed, and the call says so too: `f(mut x)`.
- `.Some(x)` and `.None` are the two cases of an `Option`. `if o is .Some(x) { .. }` looks inside.
- A block after a call is a function that the call runs: `sack.read(store) { e, x => .. }`.
- A number needs a type. `let n: u64 = 0` has one, and so has `0.5` in a field of type `f32`.
- A label names a field of the struct that is the last parameter, and never a parameter. Right: `scene.shape(s, color: c)` and `sack.pixels(48.0)`. Wrong: `sack.pixels(per_metre: 48.0)`. `color:` alone does not stand for `color: color`. [`api.md`](api.md) shows such a struct as `how: ShapeStyle`.

## Choose the next thing

| Topic | What is there |
|---|---|
| [Components and systems](guide/components.md) | Complete programs and the details for this topic |
| [Input, menus and sound](guide/menus.md) | Complete programs and the details for this topic |
| [Records, saved runs and updates](guide/saving.md) | Complete programs and the details for this topic |
| [Models, lamps and effects in 3D](guide/3d.md) | Complete programs and the details for this topic |
| [Bodies, hands and cars](guide/physics.md) | Complete programs and the details for this topic |
| [Ground, islands and large terrain](guide/terrain.md) | Complete programs and the details for this topic |
| [Characters and animation from files](guide/characters.md) | Complete programs and the details for this topic |
| [Levels and tile rooms](guide/levels.md) | Complete programs and the details for this topic |
| [Running a game in a browser](guide/browser.md) | Complete programs and the details for this topic |
| [Tests, pictures and finding mistakes](guide/testing.md) | Complete programs and the details for this topic |

## Links from earlier pages

<a id="text-and-font-assets"></a>

[Text and font assets](guide/menus.md#text-and-font-assets).

<a id="a-frame-layer-of-your-own"></a>

[A frame layer of your own](guide/3d.md#a-frame-layer-of-your-own).
