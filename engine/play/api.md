# API of `play`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Plays a level by itself, and says whether it can be finished, where players get stuck, and what nobody ever reached. The comment in [`package.blood`](package.blood) says how to begin. These are the 6 types and 6
functions of the package, in the namespace `play`.

| File | What it holds |
|---|---|
| `can` | What somebody can do in a game, and how it is pressed |
| `found` | `play.finish`, and what it says |
| `place` | What counts as somewhere new |

## `can.blood`: What somebody can do in a game, and how it is pressed

```blood
/// The directions that somebody can walk.
@derive(Copy, Eq, Show)
pub enum Ways {
    /// The game has no walking.
    None
    /// Left and right: A and D.
    Sideways
    /// Eight directions: W, A, S, D, and two of them at once. In 3D they go by the camera, as for a player.
    Around
}

/// What somebody can do in this game.
pub struct Can {
    /// The search presses the first button that each has now, so a game with other buttons is played in the same way.
    pub actions: Vec<sack.Action> = []
    pub ways: Ways = Ways.None
}

/// A game that can be played by itself. An author writes `can` and `won`, and the rest only where its own answer is wrong.
pub trait Playable {
    fn can() -> Can
    /// Whether the player has done what there is to do: `w.score.left == 0`.
    fn won(w: Self) -> bool
    /// Whether the player cannot go on. A game whose time stands still, as on its end page, has ended already.
    fn lost(w: Self) -> bool { false }
    /// What counts as somewhere new. Without it the search finds out who the player is and what the game counts: see `Place`.
    fn place(w: Self) -> Option<Place> { .None }
}
```

## `found.blood`: `play.finish`, and what it says

```blood
/// How to search.
pub struct How {
    /// The asset folder of the game, as in `sack.headless`: what it asks for, by path.
    pub files: Map<str, Vec<u8>> = Map.new()
    /// Each seed is a search of its own, and the seed of its game too. One search may miss a way that is there, so there are
    /// several.
    pub seeds: u64 = 8
    /// How many steps each search may play. 60 are a second of the game. It is no time, so the answer is the same on a slow
    /// computer.
    pub steps: u64 = 160000
    /// A recording of a run that won once, by the search or by a person who did not pause. It is played first, and only when it
    /// does not win any more the search begins, from where that run comes.
    pub old: str = ""
}

/// What a search found. `text()` is empty when the game was won.
pub struct Found {
    pub won: bool = false
    /// The old run still wins, so nobody searched.
    pub by_old: bool = false
    /// The seed of the game that the run belongs to.
    pub seed: u64 = 1
    /// How many steps were played for this answer.
    pub played: u64 = 0
    // private state
}

/// Tries to win the game, one seed after another, and stops at the first that does:
///
/// `test "the level can be finished" { assert play.finish<Hopper>(files: headless.files()?).text() == "" }`
///
/// It never says that a game cannot be won. It says for how long nobody has won it, how far they came, and what stopped them.
/// A search changes nothing outside: no save, no sound and no window.
pub fn finish<G: sack.Game + sack.World + Playable + std.Clone>(how: How = How {}) -> Found

/// `finish` with a thread for each seed. It gives the same answer.
///
/// `test "the level can be finished" { provide { std.tasks.PoolTasks } { assert play.finish_on_threads<Hopper>().text() == "" } }`
pub fn finish_on_threads<G: sack.Game + sack.World + Playable + std.Clone>(how: How = How {}) -> Found needs { std.tasks.Tasks }

/// Empty when the game was won. Otherwise what a person needs to look at next, on less than one screen.
pub fn Found.text(f: Found) -> str

/// How long the run takes, in seconds of the game.
pub fn Found.seconds(f: Found) -> f32

/// The run that won, or else the farthest one, for `sack run --replay` and for `sack.replay` in a test.
pub fn Found.recording(f: Found) -> str
```

## `place.blood`: What counts as somewhere new

```blood
/// Where the player is, and what the game has counted so far. The search keeps one state for each place, the one that was
/// reached in the fewest steps, and tries on from there. So a place that says too little hides the way, and one that says too
/// much, such as the time, makes every state a new one.
///
/// Without a `place` of the author's own the search finds one:
///
/// - The player is what moves most when somebody presses something, and a cell is as wide as they walk in ten steps.
/// - The game counts whatever whole number, choice or short word is in its own resources, and which of the first things are gone.
/// - What also changes in every run in which nobody does anything is a clock and does not count. Nor does what comes and goes,
/// such as the steps until somebody lands, or the shots in a gun.
pub struct Place {
    pub pos: math.Vec3 = math.Vec3.ZERO
    /// Any change of these is a step on the way: `[w.score.taken.to_i64()]`.
    pub counts: Vec<i64> = []
}

/// The place of something in 2D.
pub fn Place.flat(pos: math.Vec2, counts: Vec<i64> = []) -> Place
```
