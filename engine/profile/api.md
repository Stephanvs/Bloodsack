# API of `profile`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Adds up what the systems of a game cost, and shows it. The comment in [`package.blood`](package.blood) says how to begin. These are the 4 types and 10
functions of the package, in the namespace `profile`.

| File | What it holds |
|---|---|
| `profile` | `profile` |

## `profile.blood`: `profile`

```blood
/// What one system cost in all the frames that were added.
pub struct Line {
    /// The function with its namespace: `foes.chase`. Empty for the whole hook.
    pub system: str
    /// The hook that runs it. A system in two hooks has two lines. Empty for what the engine did after the hooks.
    pub hook: str
    pub runs: u64 = 0
    pub ns: u64 = 0
    /// The most that it took in one frame, with all its runs there.
    pub longest_ns: u64 = 0
    /// The least that it took in a frame in which it ran. Other programs on the computer make a frame longer and
    /// never shorter, so this is the number to compare two versions of a system by.
    pub least_ns: u64 = std.u64.MAX
    /// How often it asked for memory, and for how many bytes.
    pub allocs: u64 = 0
    pub bytes: u64 = 0
    // private state
}

/// What one pass on the graphics card took. No backend has a clock for it yet, so nobody adds one.
pub struct Pass { pub name: str, pub ns: u64 = 0 }

/// The costs of a run, and of its last second.
pub struct Profile {
    pub frames: u64 = 0
    /// The time of the game in all frames: its systems, and what the engine does around them.
    pub whole_ns: u64 = 0
    pub longest_ns: u64 = 0
    /// Which frame that was, counted from 1, and the hook that took most of it. Empty when the engine itself did.
    pub longest_frame: u64 = 0
    pub longest_in: str = ""
    /// How many entities there were at most, or 0 when nobody has counted them. A run counts them once a second, so a
    /// shorter peak can be missing.
    pub things: u64 = 0
    pub lines: Vec<Line> = []
    pub passes: Vec<Pass> = []
    // private state
}

/// Nothing measured yet.
pub fn Profile.new() -> Profile

/// Adds one frame: what its systems took, and what the whole frame did.
pub fn Profile.add(mut p: Profile, costs: [sack.Cost], whole_ns: u64)

/// Notes how many entities the world has now.
pub fn Profile.saw(mut p: Profile, things: u64)

/// Adds the frames of another run of the same game.
pub fn Profile.join(mut p: Profile, more: Profile)

/// Adds the time of one pass on the graphics card in one frame.
pub fn Profile.add_pass(mut p: Profile, name: str, ns: u64)

/// Writes the last full second over the picture, the costliest system first, on a dark plate at the bottom left. Several players
/// share it: it is there once, whoever has that corner of the window. Call it when the game has drawn everything.
pub fn Profile.show(p: Profile, mut scene: sack.Scene)

/// The whole run as a table, the costliest system first. `place` says where a system is written, such as
/// `game/game.blood:104`, or nothing.
pub fn Profile.table(p: Profile, place: str -> str) -> str

/// A file that another program wrote and this one cannot read.
@derive(Eq, Show)
pub struct BadFile { pub why: str }
pub fn BadFile.text(e: BadFile) -> str

/// The numbers as text, for another program: a line for the run, and one for each system and pass.
pub fn Profile.text(p: Profile) -> str

/// Reads what `text` wrote.
pub fn parse(text: str) -> Profile fails { BadFile }
```
