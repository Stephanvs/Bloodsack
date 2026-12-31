# API of `headless`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Plays a game without a window, a sound device or a graphics card, on any system that Blood runs on. The comment in [`package.blood`](package.blood) says how to begin. These are the 5 types and 9
functions of the package, in the namespace `headless`.

| File | What it holds |
|---|---|
| `headless` | `headless` |
| `search` | `sack play`: a program that plays a game by itself until it is won |

## `headless.blood`: `headless`

```blood
/// What a `main` needs for `headless.play`: files, the console, its arguments and threads.
pub bundle Computer = { std.sys.Fs, std.sys.Stdio, std.sys.Env, std.sys.Threads }

/// How to play.
pub struct How {
    /// Ends the run after this many frames. Each is one fixed step.
    pub frames: u64 = 600
    pub seed: u64 = 1
    /// Plays with somebody who tries every button. Without it nobody touches anything.
    pub random: bool = false
    /// Runs the recording in this file, to its end.
    pub replay: str = ""
    /// Ends the recording after so many frames. 0 runs all of it.
    pub cut: u64 = 0
    /// Writes the state at the end here, as JSON.
    pub dump: str = ""
    /// Writes what each system cost here, for `profile.parse`. The build has to measure: see `sack.MEASURES`.
    pub profile: str = ""
    /// The asset folder, seen from the working folder.
    pub assets: str = "assets"
    /// Prints what every system reads and writes, and plays nothing.
    pub design: bool = false
    /// Plays, and then prints what `sack run --inspect` cannot change in this world: the component, a tab and the reason.
    pub edits: bool = false
}

/// What kept a run from starting or from ending well.
@derive(Eq, Show)
pub struct Error { pub what: str, pub why: str }

/// The whole message: `could not replay run.txt: ..`.
pub fn Error.text(e: Error) -> str

/// Runs a game and gives the program's exit code: 0 when it ended well, 1 when it could not run, 2 when the
/// arguments are wrong. `name` is how the program calls itself.
pub fn play<G: sack.Game + sack.World + std.Portable + std.Shareable + std.Storable>(name: str) -> u8 needs { Computer }

/// What a run without a window leaves behind.
pub struct Left { pub frames: u64 = 0, pub costs: profile.Profile = profile.Profile.new() }

/// Says it, once the run is over.
pub service After { fn run() -> Left; }

/// Plays by itself for `how.frames`, so that there is something in the world. Then it tries every field of every component on it,
/// and prints what `sack run --inspect` cannot change: the component, a tab and the reason. `sack check` asks for it.
pub fn show_edits<G: sack.Game + sack.World + std.Storable>(how: How) needs { std.sys.Fs, std.sys.Stdio }

/// The switches, or nothing when they ask for help.
pub fn read_arguments(args: Vec<str>) -> Option<How> fails { Error }

/// The host: no window, no sound, one fixed step for each frame.
pub layer NoWindow(how: How): sack.Host, After needs { std.sys.Fs, std.sys.Stdio } fails { Error }

/// Everything in the asset folder, for a test: a test has no files unless it gets some.
///
/// ```blood
/// test "stars fall" {
/// let files = provide { std.sys.Host } { headless.files()? }
/// let t = sack.headless<World>(files: files)
/// }
/// ```
///
/// `folder` is seen from the root of the workspace, wherever the test was started. The game finds in a test what it finds in a
/// run, by the same names: a link that leads out of the folder is left out. A file that cannot be read fails the test, or the
/// test would go on without it and nobody would know. So does a folder that is not there, but for `assets`: a game without a file
/// has none once it comes out of git, which keeps no empty folder.
pub fn files(folder: str = "assets") -> Map<str, Vec<u8>> needs { std.sys.Fs } fails { Error }

/// Where something is that is named from the root of the workspace, for a program that may have been started in a folder below:
/// `blood test` runs in the folder in which somebody typed it. Outside of a workspace, and in its root, the path stays as it is.
pub fn from_root(path: str) -> str needs { std.sys.Fs }

/// Reads a file of the folder `root`: the baked form when there is one, else the file itself. A path or a link
/// that leads out of the folder is refused.
pub fn read_inside(root: str, want: sack.FileWant) -> sack.File needs { std.sys.Fs }
```

## `search.blood`: `sack play`: a program that plays a game by itself until it is won

```blood
/// How to search. Each field is a switch of the same name.
pub struct Quest {
    /// Each seed is a search of its own, on a thread of its own when there is one.
    pub seeds: u64 = 8
    /// How many steps of the game each of them may play. 60 are a second of the game.
    pub steps: u64 = 160000
    /// The asset folder, seen from the working folder.
    pub assets: str = "assets"
    /// The folder for the runs. The one that won lies there under the name of the game, and it is played first the next time.
    pub runs: str = "play"
}

/// The switches, or nothing when they ask for help.
pub fn read_quest(args: Vec<str>) -> Option<Quest> fails { Error }

/// Plays the game until it is won, and gives the program's exit code: 0 when it was won, 1 when not, 2 when the arguments are
/// wrong. `name` is that of the game.
pub fn search<G: sack.Game + sack.World + play.Playable + std.Clone>(name: str) -> u8 needs { Computer }
```
