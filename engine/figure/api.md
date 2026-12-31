# API of `figure`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Characters from glTF files, in a game. The comment in [`package.blood`](package.blood) says how to begin. These are the 5 types and 16
functions of the package, in the namespace `figure`.

| File | What it holds |
|---|---|
| `figure` | The component of a character, and the two calls for all of them: one loads, and one plays |
| `import` | From a glTF model to a skeleton, its clips and its skin, for a game that animates a character by itself |

## `figure.blood`: The component of a character, and the two calls for all of them: one loads, and one plays

```blood
/// Plays the clips of the model that the `sack.Mesh` of the same entity shows.
///
/// Set `clip` whenever you like, also to what plays already: `f.clip = if speed > 0.0 { "Walk" } else { "Idle" }`.
@derive(sack.Component)
pub struct Figure {
    /// The name of the clip in the file. Empty shows the pose in which the character was made. `Part.clips` lists the
    /// names that a file has.
    pub clip: str = ""
    /// Plays the clip once and holds its end. Else it goes round. `again` starts it over.
    pub once: bool = false
    /// Seconds until only a new clip shows.
    pub fade: f32 = 0.2
    /// How fast your game moves the character, in metres a second. The clip then plays as fast as its feet need, so
    /// they do not slide, also for a character that `Transform3.scale` makes large or small. Below 0 it walks backwards.
    /// 0 plays the clip at its own speed.
    pub pace: f32 = 0.0
    /// How far the feet are below the place of the entity, in metres. A character in a file has its place between its feet, and a
    /// body of `phys3` has it in the middle, so on one entity the character would float: `f.feet = m.feet()`, where `m` is its
    /// `phys3.Mover`. 0.9 is right for one of 1.8 metres.
    pub feet: f32 = 0.0
    /// The animation underneath, for what a clip alone cannot do: layers, reaching, marks. `anim` explains it.
    pub animator: anim.Animator = anim.Animator { rig: anim.RigId {} }
    /// What it plays now. `again` and `ended` are the way to it.
    pub playing: Playing = Playing.new()
}

/// What a figure plays by its `clip` and `once`.
@derive(sack.Dump, sack.Saved)
pub struct Playing {
    // private state
}

/// The default value of the field.
pub fn Playing.new() -> Playing

/// Starts the clip over in the next step, also when it plays or is over. A second blow with the same sword needs it:
/// `f.clip = "Chop"`, `f.once = true`, `f.again()`.
pub fn Figure.again(mut f: Figure)

/// Whether a clip that plays once is over.
pub fn Figure.ended(f: Figure) -> bool

/// The files of all characters, each once.
pub struct Actors {
    // private state
}

/// What a game puts in its world: `pub people: figure.Part = figure.Part {}`.
@derive(sack.Part)
pub struct Part {
    pub figure: sack.Store<Figure> = sack.Store.new()
    /// The files. A game may load its own things through it too.
    pub store: assets.Assets = assets.Assets.new()
    pub actors: Actors = Actors {}
}

/// Loads the files that the meshes name. Call it once in each `update`: `w.people.exchange(w.mesh, mut cx)`.
///
/// `update` goes on while the time of the game stands still, and `fixed_update` does not. So a character also arrives in a
/// pause and behind a loading page. Such a page asks `w.people.store` how far it is. The pictures of a character are not
/// among that, because the renderer loads them for itself. The page of `engine/pages` waits for what the renderer still loads.
pub fn Part.exchange(mut p: Part, mesh: sack.Store<sack.Mesh>, mut cx: sack.Ctx)

/// Plays every figure on by a step, and bends its mesh. Call it once in each `fixed_update`, after your own systems have
/// said what plays: `figure.step(mut w.people, w.transform, mut w.mesh, mut cx)`.
///
/// A character whose file is still on its way is not animated yet, and nothing waits for it. `Part.exchange` loads it.
pub fn step(mut p: Part, transform: sack.Store<sack.Transform3>, mut mesh: sack.Store<sack.Mesh>, mut cx: sack.Ctx)

/// The names of the clips in a file, once it is loaded. A clip without a name is called by its number, `clip 3`.
pub fn Part.clips(p: Part, path: str) -> Vec<str>

/// How many joints a character has. 0 before its file is there.
pub fn Part.joints(p: Part, path: str) -> u64

/// The number of a joint by its name in the file. `animator.model[n]` is where that joint is, seen from the
/// character. A sword goes there.
pub fn Part.joint(p: Part, path: str, name: str) -> Option<u32>

/// Whether the file of a character is there and can be played.
pub fn Part.is_ready(p: Part, path: str) -> bool

/// How fast a clip walks by itself, in metres a second, from the steps that its feet take. 0 for one that stands, and
/// before the file is there. A game that moves the character this fast needs no `Figure.pace`.
pub fn Part.speed(mut p: Part, path: str, clip: str) -> f32

/// What is wrong now, one line for each: a file that cannot be read, a clip that the file does not have, a game that never
/// calls `exchange` or `step`. A line goes when the fault does. Empty in a game without mistakes.
pub fn Part.problems(p: Part) -> Vec<str>

/// Forgets the problems so far. What is still wrong in the next step is told again.
pub fn Part.clear_problems(mut p: Part)

/// The two feet of a skeleton: the ankles that are named so, or else the two lowest joints on either side that end a
/// leg. Empty when it stands on something else.
pub fn feet_of(s: anim.Skeleton) -> Vec<anim.Foot>
```

## `import.blood`: From a glTF model to a skeleton, its clips and its skin, for a game that animates a character by itself

```blood
/// A character as it comes from a file. Nothing in it is animated yet: a game says which clips loop, finds
/// the steps, and makes an `anim.Rig` of it.
pub struct Import {
    pub skeleton: anim.Skeleton
    pub clips: Vec<anim.ClipSource> = []
    /// Every mesh of the character in one list, in the pose that its skin was made in.
    pub vertices: Vec<anim.Vertex> = []
    pub uvs: Vec<math.Vec2> = []
    /// Three for each triangle.
    pub indices: Vec<u32> = []
    /// `assets.Bones.mark` of the skeleton. It goes into `sack.Joints.of`, so that nobody bends another mesh with it.
    pub mark: u64 = 0
}

/// Reads the character of a model, over all its skins. Its joints have the numbers of `assets.Model.bones`, so what
/// `anim` makes for them also bends the model that the renderer shows.
pub fn import(model: assets.Model) -> Import fails { anim.Error }

/// The clip called `name`. The refusal lists the names that the file has.
pub fn Import.clip(c: Import, name: str) -> anim.ClipSource fails { anim.Error }

/// The clip called `name` as one that loops, or plays once, with the marks and the speed of its steps.
/// Then it carries the character, and its feet can be held. `root` is the top joint.
pub fn Import.walk_clip(c: Import, name: str, feet: [anim.Foot], root: u32, loops: bool = true) -> anim.ClipSource fails { anim.Error }
```
