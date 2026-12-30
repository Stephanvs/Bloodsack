# API of `headless`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Plays a game without a window, a sound device or a graphics card, on any system that Blood runs on. The comment in [`package.blood`](package.blood) says how to begin. These are the 2 types and 4
functions of the package, in the namespace `headless`.

| File | What it holds |
|---|---|
| `headless` | `headless` |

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

/// The switches, or nothing when they ask for help.
pub fn read_arguments(args: Vec<str>) -> Option<How> fails { Error }

/// The host: no window, no sound, one fixed step for each frame.
pub layer NoWindow(how: How): sack.Host needs { std.sys.Fs, std.sys.Stdio } fails { Error }

/// Reads a file of the folder `root`: the baked form when there is one, else the file itself. A path or a link
/// that leads out of the folder is refused.
pub fn read_inside(root: str, want: sack.FileWant) -> sack.File needs { std.sys.Fs }
```
