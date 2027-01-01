# API of `replay`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Goes back and forth in a recorded run, compares two runs, and films one. The comment in [`package.blood`](package.blood) says how to begin. These are the 7 types and 31
functions of the package, in the namespace `replay`.

| File | What it holds |
|---|---|
| `compare` | Finds where two runs part: the first step, the entity, the component and the field |
| `playback` | Going back and forth in a recorded run |
| `run` | A headless run that remembers itself, for tests and tools: |
| `video` | Pictures at an even rate from a recording, for a video file |

## `compare.blood`: Finds where two runs part: the first step, the entity, the component and the field

```blood
/// The first thing in which two states differ.
@derive(Eq, Show)
pub struct Difference {
    /// The fixed step after which they differ.
    pub step: u64 = 0
    /// The entity, or `None` for a resource or a value of the engine.
    pub entity: Option<str> = .None
    /// The component, the resource, or `time`, `rng` or `camera` of the engine.
    pub what: str
    /// The field in it. Empty when the whole thing is only in one of the two.
    pub field: str = ""
    pub left: str
    pub right: str
}

/// `step 101: 0v1 Velocity2.linear is [0,0] on the left and [220,0] on the right`.
pub fn Difference.text(d: Difference) -> str

/// The first difference between two states of one game: entities first, then resources, then what the
/// engine keeps.
pub fn difference<G: sack.World>(a: G, a_cx: sack.Ctx, b: G, b_cx: sack.Ctx) -> Option<Difference>

/// Runs two recordings of one game side by side, from the start of each, and gives the first
/// difference. `None` when they agree to the end of the shorter one. `files` is the asset folder of both.
pub fn compare<G: sack.Game + sack.World + std.Clone + Storable>(a: sack.Recording, b: sack.Recording, files: Map<str, Vec<u8>> = Map.new()) -> Option<Difference> fails { sack.BadRecording }

/// `compare` for runs whose files differ: each playback was opened with its own folder.
pub fn side_by_side<G: sack.Game + sack.World + std.Clone + Storable>(mut x: Playback<G>, mut y: Playback<G>) -> Option<Difference> fails { sack.BadRecording }
```

## `playback.blood`: Going back and forth in a recorded run

```blood
/// Plays a recorded run. Read `world` and `cx` directly.
pub struct Playback<G> {
    pub world: G
    pub cx: sack.Ctx
    // private state
}

/// Builds the game anew from the recording's seed and saves, and goes to the first frame that it shows.
/// `files` stands in for the asset folder, as in `sack.replay`.
///
/// It fails when a file of the run is gone or changed. It also fails when the recording names another
/// version of the game, because the run may then end differently. Set the recording's `shape` to 0 to
/// open it all the same, for example to see whether a bug is gone.
pub fn open<G: sack.Game + sack.World + std.Clone + Storable>(r: sack.Recording, files: Map<str, Vec<u8>> = Map.new()) -> Playback<G> fails { sack.BadRecording }

/// Runs the next frame, and gives its picture and its sounds. `None` at the end.
pub fn Playback.next<G: sack.Game + sack.World + std.Clone + Storable>(mut p: Playback<G>) -> Option<sack.FrameOut> fails { sack.BadRecording }

/// Goes to the state after `frame` frames of the run, forwards or backwards.
pub fn Playback.seek_frame<G: sack.Game + sack.World + std.Clone + Storable>(mut p: Playback<G>, frame: u64) fails { sack.BadRecording }

/// What went wrong in the frames that ran, one line each, as `sack.Sim.problems` has it. A line comes once, also
/// when the run went back and forth.
pub fn Playback.problems<G>(p: Playback<G>) -> Vec<str>

/// `problems` as one text, for a test.
pub fn Playback.problem_text<G>(p: Playback<G>) -> str

/// Goes to `seconds` after the first frame that it shows.
pub fn Playback.seek<G: sack.Game + sack.World + std.Clone + Storable>(mut p: Playback<G>, seconds: f64) fails { sack.BadRecording }

/// Frames that have run, counted from the start of the run.
pub fn Playback.frame<G>(p: Playback<G>) -> u64

/// How many frames it shows.
pub fn Playback.len<G>(p: Playback<G>) -> u64
pub fn Playback.ended<G>(p: Playback<G>) -> bool

/// How many states it stores. For tests and for tools that watch memory.
pub fn Playback.states<G>(p: Playback<G>) -> u64

/// The state dump, to compare with the one of the run that was recorded.
pub fn Playback.dump<G: sack.World>(p: Playback<G>) -> str
```

## `run.blood`: A headless run that remembers itself, for tests and tools:

```blood
/// How a headless run is made, and what it remembers.
pub struct RunOptions {
    pub seed: u64 = 1
    pub saves: Vec<sack.SaveEntry> = []
    /// The asset folder: what the game's file requests find, by path.
    pub files: Map<str, Vec<u8>> = Map.new()
    /// Seconds that `last` can always give, once the run is that old. 0 stores no states.
    pub keep: f32 = 30.0
    /// Seconds between two stored states. A state is a copy of the whole world.
    pub every: f32 = 2.0
    /// Fills `recording`. Without it a run without end takes no more and more memory.
    pub whole: bool = true
}

/// A headless run that remembers itself. It is used like a `sack.Sim`.
pub struct Run<G> {
    pub world: G
    pub cx: sack.Ctx
    /// The picture from the last frame that `step` or `frame` ran.
    pub scene: sack.Scene
    /// The run so far, with the bytes of its files.
    pub recording: sack.Recording
    // private state
}

/// Builds the game `G` and remembers its run from the first frame.
pub fn record<G: sack.Game + sack.World + Storable>(how: RunOptions = RunOptions {}) -> Run<G>

/// Runs one frame of the game, as `sack.advance` does, and remembers it.
pub fn Run.advance<G: sack.Game + sack.World + std.Clone + Storable>(mut r: Run<G>, input: sack.FrameIn) -> sack.FrameOut

/// What went wrong so far, one line each, as `sack.Sim.problems` has it.
pub fn Run.problems<G>(r: Run<G>) -> Vec<str>

/// `problems` as one text, for a test: `assert r.problem_text() == ""`.
pub fn Run.problem_text<G>(r: Run<G>) -> str

/// Input arrives at the start of the next frame that `step` or `frame` runs.
pub fn Run.send<G>(mut r: Run<G>, e: sack.InputEvent)
pub fn Run.hold<G>(mut r: Run<G>, b: sack.Button)
pub fn Run.release<G>(mut r: Run<G>, b: sack.Button)
pub fn Run.tap<G>(mut r: Run<G>, b: sack.Button)

/// Runs `n` frames of one fixed step each.
pub fn Run.step<G: sack.Game + sack.World + std.Clone + Storable>(mut r: Run<G>, n: u64)

/// Runs one frame of any length, as a display would.
pub fn Run.frame<G: sack.Game + sack.World + std.Clone + Storable>(mut r: Run<G>, elapsed_ns: u64)

/// The state dump, to compare with `Playback.dump`.
pub fn Run.dump<G: sack.World>(r: Run<G>) -> str

/// Frames so far.
pub fn Run.len<G>(r: Run<G>) -> u64

/// How many states are stored. It stays below `keep / every + 2`.
pub fn Run.states<G>(r: Run<G>) -> u64

/// Plays the last `seconds` of the run from a stored state, however long the run was before it. It
/// starts at the last state before that, so it may hold up to `every` more. `None` before the first
/// frame, and when `keep` is 0.
pub fn Run.last<G: std.Clone + Storable>(r: Run<G>, seconds: f32) -> Option<Playback<G>>
```

## `video.blood`: Pictures at an even rate from a recording, for a video file

```blood
/// A sound that starts during a picture.
pub struct CueIn {
    pub cue: sack.Cue
    /// Seconds after the start of the picture.
    pub after: f64
}

/// One picture of a film.
pub struct Picture {
    /// Counted from 0. It belongs at `number / rate` seconds.
    pub number: u64
    pub scene: sack.Scene
    pub cues: Vec<CueIn>
}

/// Turns a playback into pictures at an even rate. The game runs its frames as they were recorded, so
/// the film shows exactly what the player saw.
pub struct Film<G> {
    pub playback: Playback<G>
    // private state
}

/// A film of what a recording shows, with `rate` pictures a second.
pub fn film<G: sack.Game + sack.World + std.Clone + Storable>(r: sack.Recording, rate: f64, files: Map<str, Vec<u8>> = Map.new()) -> Film<G> fails { sack.BadRecording }

/// The next picture, or `None` at the end.
pub fn Film.next<G: sack.Game + sack.World + std.Clone + Storable>(mut f: Film<G>) -> Option<Picture> fails { sack.BadRecording }
```
