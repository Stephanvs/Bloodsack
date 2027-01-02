# API of `inspect`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Looks into a running game: why does this thing not do what I think? Namespace `inspect`. The comment in [`package.blood`](package.blood) says how to begin. These are the 38 types and 52
functions of the package, in the namespace `inspect`.

| File | What it holds |
|---|---|
| `building` | Kinds, placement and structural gestures of a stopped authoring session |
| `effects` | The live effect tab |
| `hand` | Hand files belong to the inspector |
| `handles` | Screen-sized placement handles |
| `level_files` | File requests of the level editor |
| `levels` | Source drafts are separate from gameplay and from the undo list of a stopped session |
| `look` | An entity as rows of text |
| `painting` | Tile gestures belong to the stopped inspector; only their final bounded cell packets reach the game |
| `panel` | The panel: what it shows, and how it is laid out |
| `past` | The last half minute of a run |
| `pick` | What is under a place in the picture, and where that is |
| `picture` | External render passes see the stopped preview as well as ordinary scene drawing does |
| `placing` | A stopped edit session |
| `run` | The loop of a game that somebody looks into |
| `sculpting` | Stopped terrain brushes record final authored samples |
| `whose` | Which entity something in the picture belongs to |

## `building.blood`: Kinds, placement and structural gestures of a stopped authoring session

```blood
/// One value in a kind's level form.
@derive(std.Json)
pub struct BuildField { pub path: str, pub value: str, pub required: bool }

/// A kind declared by the game's own level loader.
@derive(std.Json)
pub struct BuildKind { pub name: str, pub doc: str, pub text: str, pub fields: Vec<BuildField>, pub dims: u32 }

/// What the Build panel shows. It belongs to the inspector alone.
pub struct BuildBoard {
    pub available: bool = false
    pub kinds: Vec<BuildKind> = []
    pub files: Vec<str> = []
    pub search: str = ""
    pub selected: str = ""
    pub file: str = ""
    pub values: Map<str, str> = Map.new()
    pub chosen: Set<str> = Set.new()
    pub armed: bool = false
    pub ready: bool = false
    pub remove: Vec<str> = []
    pub undo: u64 = 0
    pub redo: u64 = 0
}
```

## `effects.blood`: The live effect tab

```blood
/// A stage that retained its learned authoring descriptions in an inspect build.
pub struct EffectStage { pub path: str, pub editor: fx.EffectEditor }

/// The selected effect and the numbers being typed. A bad draft stays visible beside the last good effect.
pub struct EffectsBoard {
    pub stages: Vec<EffectStage> = []
    pub stage: u64 = 0
    pub effect: u64 = 0
    pub emitter: u64 = 0
    pub looping: bool = true
    pub drafts: Map<str, str> = Map.new()
    pub wrong: Map<str, str> = Map.new()
}

/// Only changed lines, grouped by the emitter that originally contains them.
pub fn effect_snippet(name: str, emitters: Vec<fx.EffectEmitter>) -> str
```

## `hand.blood`: Hand files belong to the inspector

```blood
/// A recording of the inspector's hands, with optional `press "Label"` and `fill "Label" value` lines.
/// Each widget command runs one host frame, so the next command sees the changed panel.
pub struct Hand {
    pub input: sack.Recording = sack.Recording.of(1, [])
    // private state
}

/// No scripted input or widget commands.
pub fn Hand.new() -> Hand

/// Reads ordinary recording input and inspector-only widget commands. Labels and quoted values use JSON strings.
pub fn Hand.parse(text: str) -> Hand fails { sack.BadRecording }
```

## `handles.blood`: Screen-sized placement handles

```blood
@derive(Copy, Eq)
pub enum Handle { X, Y, Z, XY, XZ, YZ, View, Turn, Scale }
@derive(Copy, Eq)
pub enum PlacementTool { Move, Turn, Scale }

/// A stopped entity's supported transform. Component names are the world's dump names.
pub struct PlacementPose {
    pub entity: sack.Id
    pub component: str
    pub flat: bool
    pub pos: math.Vec3
    pub rotation: math.Quat = math.Quat.IDENTITY
    pub flat_turn: f32 = 0.0
    pub scale: f32 = 1.0
    pub picture_scale: Option<math.Vec2> = .None
}

/// The same geometry is drawn and hit-tested. Coordinates are pixels of one player's view.
pub struct HandleFrame {
    pub part: u64
    pub view: sack.SceneView
    pub pose: PlacementPose
    pub origin: math.Vec2
    pub axes: [math.Vec2; 3]
    pub directions: [math.Vec3; 3]
    pub tool: PlacementTool
    pub turn_axis: u64 = 2
    pub ring: Vec<math.Vec2> = []
    pub density: f32 = 1.0
}

/// Builds fixed pixel lengths even when a camera zooms or the selected entity is far away.
pub fn handle_frame(pose: PlacementPose, part: u64, view: sack.SceneView, tool: PlacementTool, turn_axis: u64, local: bool, density: f32) -> Option<HandleFrame>

/// The catch area is deliberately wider than the visible strokes and wins before entity picking.
pub fn HandleFrame.hit(f: HandleFrame, p: math.Vec2) -> Option<Handle>

/// The world-space point of a drag on one axis or a plane, measured against its fixed starting pose.
pub fn HandleFrame.point(f: HandleFrame, h: Handle, p: math.Vec2) -> Option<math.Vec3>

/// A held modifier rounds displacement to the configured grid; it never changes the drag's starting pose.
pub fn snapped_delta(delta: math.Vec3, grid: f32, snap: bool) -> math.Vec3

/// Local grids snap in their own axes, so a rounded drag cannot drift off its selected axis.
pub fn HandleFrame.snap(f: HandleFrame, delta: math.Vec3, grid: f32, snap: bool) -> math.Vec3

/// The signed turn in radians on the selected axis, optionally snapped to an angle grid.
pub fn HandleFrame.angle(f: HandleFrame, start: math.Vec2, now: math.Vec2, snap: bool, step: f32) -> Option<f32>

/// Draws in the view's overlay, above game geometry, with a dark outline and a lit hovered handle.
pub fn HandleFrame.draw(f: HandleFrame, mut scene: sack.Scene, hover: Option<Handle>)
```

## `level_files.blood`: File requests of the level editor

```blood
@derive(Copy, Eq)
pub enum LevelOperation { Read, Save, Create }

/// A guarded source operation. Save compares every original byte before replacing the file.
pub struct LevelRequest {
    pub number: u64
    pub operation: LevelOperation
    pub file: str
    pub before: Vec<u8> = []
    pub after: Vec<u8> = []
}

/// A host's answer. A failure retains the editor's draft and original bytes.
pub struct LevelReply {
    pub number: u64
    pub file: str
    pub bytes: Vec<u8> = []
    pub why: str = ""
}
```

## `levels.blood`: Source drafts are separate from gameplay and from the undo list of a stopped session

```blood
/// A stopped source draft and its changed lines, as the panel presents them.
pub struct LevelsBoard {
    pub file: str = ""
    pub why: str = ""
    pub changed: u64 = 0
    pub reviewed: bool = false
    pub pending: bool = false
    pub stopped: bool = false
    pub difference: str = ""
    pub dirty: bool = false
}

/// File work awaiting the host. A test can answer it without a window or disk writes.
pub fn Session.level_requests<G>(mut s: Session<G>) -> Vec<LevelRequest>

/// Answers a file request. A successful Reload starts a fresh game and recording history.
pub fn Session.level_answer<G: sack.Game + sack.World + std.Clone + std.Storable>(mut s: Session<G>, answer: LevelReply) fails { sack.BadRecording }
```

## `look.blood`: An entity as rows of text

```blood
/// One field of a component, and what it holds as JSON.
@derive(Eq, Show)
pub struct Field { pub name: str, pub value: str }

/// The members of a JSON object, `{"left":3,"at":[1.0,2.0]}`, or of its inside with a comma in front, which is how
/// a world writes the components of an entity.
pub fn members(json: str) -> Vec<Field>

/// The numbers of `[1.0,2.0]`, or of the fields `x`, `y` and `z` of an object. Empty when it is something else.
pub fn numbers(json: str) -> Vec<f32>

/// A component of an entity, with all its fields. One that is a single value has one field without a name.
pub struct Component { pub name: str, pub fields: Vec<Field> }

/// The components that `World.dump_entity` wrote.
pub fn components(text: str) -> Vec<Component>

/// What an entity most likely is: the kind whose components it all has, the largest one when there are several.
/// Empty when no kind of the world fits.
pub fn kind_of(kinds: Vec<sack.KindInfo>, names: Vec<str>) -> str

/// Where an entity is, and in which component that stands.
pub struct Place { pub entity: sack.Id, pub at: math.Vec3, pub flat: bool }

/// Where these components say that the entity is: the engine's transform, else a field `pos`, `position`, `place`
/// or `at`, else a component with an `x` and a `y` of its own. `.None` for a thing without a place.
pub fn place_in(e: sack.Id, all: Vec<Component>) -> Option<Place>

/// Whether a line of `cx.problems` is about this entity. `3v1` is not in `13v1` or `3v12`.
pub fn is_about(line: str, label: str) -> bool

/// What a person reads: numbers with at most three digits after the point, and texts without quotes.
pub fn shown(json: str) -> str
```

## `painting.blood`: Tile gestures belong to the stopped inspector; only their final bounded cell packets reach the game

```blood
/// How a tile gesture fills cells.
@derive(Copy, Eq)
pub enum PaintTool { Brush, Line, Rectangle, Fill }

/// A palette item supplied by the tile package, with an atlas picture or a colour matched from the selected map.
@derive(std.Json)
pub struct PaintChoice {
    pub name: str, pub sign: str = "", pub automatic: bool = false, pub color: Vec<f32> = []
    pub color_known: bool = false, pub image: str = "", pub part: Vec<f32> = [], pub sample: Vec<f32> = []
}

/// Tile controls for the selected TilePlan. This is inspector state, never saved in a game.
pub struct PaintBoard {
    pub available: bool = false
    pub armed: bool = false
    pub set: str = ""
    pub choices: Vec<PaintChoice> = []
    pub tile: str = ""
    pub tool: PaintTool = .Brush
    pub why: str = ""
}
```

## `panel.blood`: The panel: what it shows, and how it is laid out

```blood
/// What somebody asks for in the panel.
pub enum Ask {
    Hold, Step, Back, Side, Keep, Tab(u64), Pick(u64), Other(u64), Search(str), Clicks(bool)
    /// Begins to change a value: the number of the component times `ROWS`, and the number of its field.
    Change(u64)
    Draft(str), Set, Leave
    /// Shows or hides what one package knows, by its place in `Board.views`, or all that was shown last.
    View(u64), Views
    EffectStage(u64), Effect(u64), Emitter(u64), Loop(bool), RevertNumbers(Vec<str>), RevertEffect, CopyEffect, SaveEffect
    PlaceTool(PlacementTool), PlaceAxis(u64), PlaceLocal(bool), PlaceGrid(str), PlaceAngle(str)
    PlaceUndo, PlaceRedo, PlaceDiscard, CopyPlacement(bool)
    PlaceNumber(u64, str), PlaceApply
    LevelPreview, LevelSave, LevelReload, LevelCopy
    ArrangeBuild, ArrangeSearch(str), ArrangeKind(u64), ArrangeFile(u64), ArrangeValue(str, str), ArrangeChoose(str)
    ArrangeArm, ArrangeOrigin, ArrangeCancel, ArrangeDuplicate, ArrangeDelete, ArrangeRemove, ArrangeAdopt
    PaintTiles, PaintChoice(str), PaintTool(PaintTool), PaintEnd
    SculptGround, SculptTarget(str), SculptTool(SculptTool), SculptRadius(f32), SculptStrength(f32), SculptSoft(f32), SculptMaterial(u32)
    SculptNumber(u64, str)
    SculptEnd, SculptReview, SculptSave, SculptReload
    /// Sets whether an inspector section is folded. It changes no game state.
    Fold(str, bool)
}

/// More fields than any component has.
pub const ROWS: u64 = 1000

/// What a system did to a component in the last frame.
@derive(Copy, Eq, Show)
pub enum Did {
    Changed
    /// It ran, and the component of this entity is as it was.
    Kept
    /// It ran. Whether it changed something is known only while the game stands still.
    Ran
    /// It did not run: its hook did not reach it, or the game is paused.
    Idle
    /// This build does not measure, so nobody knows what ran.
    Unknown
}

/// One field of the entity.
pub struct Row {
    pub name: str
    pub value: str
    /// What it held before the last frame, when that is known and it was something else.
    pub was: str = ""
    /// It changed within the last half second.
    pub fresh: bool = false
    /// Somebody may change it here.
    pub open: bool = false
}

pub struct Writer { pub system: str, pub did: Did }

/// One component of the entity, with the systems that reach it.
pub struct Part {
    pub name: str
    pub doc: str = ""
    pub rows: Vec<Row> = []
    pub writers: Vec<Writer> = []
    pub readers: Vec<str> = []
}

/// The entity in the panel.
pub struct Thing {
    /// Its kind, or its first component.
    pub title: str
    pub label: str
    pub parts: Vec<Part> = []
    /// What happened to it outside of the systems, and how it ended.
    pub notes: Vec<str> = []
    /// What was said about it.
    pub problems: Vec<str> = []
}

/// Everything that the panel shows.
pub struct Board {
    pub folds: Map<str, bool> = Map.new()
    pub selected: u64 = 0
    pub levels: LevelsBoard = LevelsBoard {}
    pub build: BuildBoard = BuildBoard {}
    pub paint: PaintBoard = PaintBoard {}
    pub sculpt: SculptBoard = SculptBoard {}
    pub effects: EffectsBoard = EffectsBoard {}
    pub placement: PlacementBoard = PlacementBoard {}
    pub held: bool = false
    /// The panel is at the left edge of the window. It covers a part of the picture, and on the other side it covers another one.
    pub left: bool = false
    pub frame: u64 = 0
    pub tick: u64 = 0
    pub tab: u64 = 0
    /// Clicks into the picture choose a thing. Otherwise they go to the game.
    pub clicks: bool = true
    pub thing: Option<Thing> = .None
    /// The other things under the last click.
    pub others: Vec<str> = []
    /// The rows of the list of all things, after the search.
    pub list: Vec<str> = []
    pub all: u64 = 0
    pub search: str = ""
    pub problems: Vec<str> = []
    /// What can be drawn over the picture, and what of it is.
    pub views: Vec<str> = []
    pub shown: Vec<str> = []
    /// The value that is being changed, as `Ask.Change` names it, what was typed, and what is wrong with that.
    pub change: Option<u64> = .None
    pub draft: str = ""
    pub wrong: str = ""
    /// The last thing that the inspector has to tell.
    pub said: str = ""
}

/// How wide the panel is, in units of the UI.
pub const WIDE: f32 = 440.0

/// The look: the theme `night` with small letters, because this is for reading and not for playing.
pub fn look() -> gui.Theme

/// Builds the panel.
pub fn panel(b: Board, mut v: gui.View<Ask>)
```

## `past.blood`: The last half minute of a run

```blood
/// What a run was, up to now. It keeps a copy of the whole game every half second, and what each frame brought in
/// between. Any frame of the last half minute can be built again from that, because a run is a function of its input.
pub struct Past<G> {
    // private state
}

/// Of a run that has not begun. `shape` is the `sack.world_shape` of its world, for the recording.
pub fn Past.new<G: sack.World>(boot: sack.Boot, shape: u64) -> Past<G>

/// How many frames have run.
pub fn Past.frames<G>(p: Past<G>) -> u64

/// The earliest frame that `go_back` reaches.
pub fn Past.earliest<G>(p: Past<G>) -> u64

/// Call it before every frame, with the game as it is and what the frame is about to bring.
pub fn Past.note<G: std.Clone + Storable>(mut p: Past<G>, world: G, cx: sack.Ctx, input: sack.FrameIn)

/// The frame that ended `steps` steps ago, when the game is now at the step `tick`. It is one that had a step, because one
/// without tells little about the systems. A screen may show several frames for one step. A game that is paused has no
/// steps, and then its frames count. Never earlier than `earliest`.
pub fn Past.frame_before<G>(p: Past<G>, tick: u64, steps: u64) -> u64

/// A frame that the inspector went back to.
pub struct Return {
    /// Its picture.
    pub scene: sack.Scene
    /// What its systems drew for debugging.
    pub marks: Vec<sack.DebugMark>
    /// What the frames after it brought, which are forgotten now.
    pub forgotten: Vec<sack.FrameIn>
}

/// Goes back to the end of the frame `frame`, and forgets what came after it. `.None` changes nothing, when that is too
/// long ago or has not been yet. What the game has said in `cx.problems` stays said, so nobody hears it twice.
///
/// The keys that were held then may not be held now. So the next frame has to begin with `.FocusLost` and
/// `.FocusGained`, which lets go of all of them. What a host tells only once is in `Return.forgotten`.
pub fn Past.go_back<G: sack.Game + sack.World + std.Clone + Storable>(mut p: Past<G>, frame: u64, mut world: G, mut cx: sack.Ctx) -> Option<Return>

/// The whole run up to now, as a recording that `--replay` plays.
pub fn Past.recording<G>(p: Past<G>) -> str

/// One change of one entity in one frame.
@derive(Eq, Show)
pub struct Deed {
    /// The function with its namespace. Empty for the engine, and for a hook that did it outside of its systems. `YOU` for
    /// somebody who changed the value with the inspector.
    pub system: str
    pub component: str
    /// Empty when the whole component came or went.
    pub field: str
    /// The values as JSON. Empty when there was none.
    pub was: str
    pub now: str
}

/// What happened to an entity in the last frame.
pub struct Story {
    /// The systems that ran, in their order.
    pub ran: Vec<str> = []
    pub deeds: Vec<Deed> = []
    /// Whether nobody knows who did what, because more systems ran than are taken apart.
    pub unknown: bool = false
}

/// Who changed a value with the inspector. No system has this name, because every one is in a namespace.
pub const YOU: str = "you"

/// Who changed what of `e` in the last frame. It runs copies of that frame: first without any system and without what
/// somebody changed, then with that, then with the first system, then with two, and so on. What changes from one to the next
/// is the work of the one that came in, and that includes what the engine did because of it, such as a kill.
///
/// The build has to measure: see `sack.MEASURES`. In any other build all changes are by nobody.
pub fn Past.story<G: sack.Game + sack.World + std.Clone + Storable>(p: Past<G>, e: sack.Id) -> Story

/// What is different between two texts of one entity.
pub fn changes(was: str, now: str, by: str) -> Vec<Deed>
```

## `pick.blood`: What is under a place in the picture, and where that is

```blood
/// The part of the picture that a place lies in, and the pixel in it. `share` is the place as a share of the whole: `0, 0` is its top
/// left corner and `1, 1` its bottom right one. `.None` where nobody has a part, such as the fourth quarter of three players.
pub fn part_at(scene: sack.Scene, share: math.Vec2) -> Option<(sack.SceneView, math.Vec2)>

/// What is drawn at a place in a part of the picture, by its number, and what is in front comes first. Whose it is says `whose`.
pub fn under(scene: sack.Scene, part: sack.SceneView, sizes: screen.Sizes, at: math.Vec2) -> Vec<u64>

/// The entities that have their place near `at` in this part, the nearest one first. It finds what has no look, such as a spot
/// where enemies arrive.
pub fn near(scene: sack.Scene, part: sack.SceneView, places: Vec<Place>, at: math.Vec2) -> Vec<sack.Id>

/// What these draws take of a part of the picture, in pixels: its least and its greatest corner, with a little room. It
/// is for a frame around a thing. Without a draw that shows, it goes around `place`.
///
/// What is larger than the part is a ground or a sky, and a frame around that would tell nobody anything.
pub fn frame_of(scene: sack.Scene, part: sack.SceneView, sizes: screen.Sizes, draws: Vec<u64>, place: Option<Place>) -> Option<(math.Vec2, math.Vec2)>

/// Where a thing is in a part of the picture, in pixels. `.None` when it is behind the eye, and for a place in the plane when the
/// picture is in 3D and the game does not say with `Scene.plane` how the one lies in the other.
pub fn on_screen(scene: sack.Scene, part: sack.SceneView, p: Place) -> Option<math.Vec2>
```

## `picture.blood`: External render passes see the stopped preview as well as ordinary scene drawing does

```blood
/// Lends the stopped preview, or the live run, to a pass such as `ground.show`. It advances no game hook.
pub fn Session.lend_picture<G: sack.World + std.Storable>(mut s: Session<G>, each: (G) -> ())
```

## `placing.blood`: A stopped edit session

```blood
/// The placement controls shown beside the selected component's numbers.
pub struct PlacementBoard {
    pub count: u64 = 1
    pub ready: bool = false
    pub flat: bool = true
    pub chain: str = ""
    pub position: str = ""
    pub turn: str = ""
    pub tool: PlacementTool = .Move
    pub axis: u64 = 2
    pub local: bool = false
    pub grid: str = "0.25"
    pub angle: str = "15"
    pub undo: u64 = 0
    pub redo: u64 = 0
    pub level: bool = false
    /// Copy level includes the complete source file when its placement is known.
    pub source: bool = false
    pub why: str = ""
    pub drafts: Map<u64, str> = Map.new()
    pub wrong: str = ""
    pub size: str = ""
}
```

## `run.blood`: The loop of a game that somebody looks into

```blood
/// What the loop has to know from the outside.
pub struct How {
    /// Writes the whole run to this file when it ends, as a recording. Empty writes none.
    pub record: str = ""
    /// Where the button `Keep` puts its recordings.
    pub folder: str = "moments"
    /// A recording to look into, with its files. The game gets it frame by frame, and nothing else. What the host reports
    /// is for the inspector alone, and the recording waits while the game stands still. Where it ends the game stands
    /// still, and whoever lets it go on plays from there.
    pub replay: Option<sack.Recording> = .None
    /// Ends the run where the recording ends, because nobody is there to go on.
    pub ends: bool = false
    /// Inspector-only widget commands, timed by host frames even while the game is stopped.
    pub hand: Hand = Hand {}
}

/// The state of the inspector. Nothing of it is in the game, and the game cannot see it.
pub struct Inspector {
    pub ui: gui.Ui
    pub board: Board = Board {}
    /// The panel is on the picture. While it is not, the game gets everything but F1 to F6.
    pub open: bool = true
    /// How large what is drawn is, as far as the renderer has said.
    pub sizes: screen.Sizes = screen.Sizes {}
    // private state
}

/// For a game with this design. `layout` is the `sack.layout` of its world, and `types` its `sack.types_of`.
pub fn Inspector.new(design: sack.Design, layout: sack.Layout, types: sack.Types, views: Vec<str> = []) -> Inspector

/// Whether the game runs in this frame.
pub fn Inspector.runs(i: Inspector) -> bool

/// Sorts what somebody did into what the panel gets and what the game gets, which is the answer. While the game
/// stands still it gets nothing. What it must not miss, such as a key that is let go, waits for its next frame. A game that
/// has its input from a recording hears nothing of the hands that are here now.
pub fn Inspector.sort(mut i: Inspector, input: sack.FrameIn) -> sack.FrameIn

/// A character as text, in UTF-8.
pub fn letter(c: u32) -> str

/// Does what somebody asked for in the panel.
pub fn Inspector.ask(mut i: Inspector, move a: Ask)

/// Takes the change that somebody made. It becomes a part of what the next frame brings, and the world stays as
/// it is until then. Whether it can be made is tried on a copy of the world, so the panel promises nothing else.
pub fn Inspector.take_change<G: sack.World + std.Clone + std.Storable>(mut i: Inspector, world: G)

/// A frame of the game ran: what its systems cost, and what was said for the first time. `stepped` is whether it had a
/// step. On a screen that is faster than the game most frames have none, and `out.running` says whether that is the reason.
pub fn Inspector.saw(mut i: Inspector, costs: Vec<sack.Cost>, out: sack.FrameOut, stepped: bool)

/// Brings the board up to date with the game. `scene` is the picture that the player sees.
pub fn Inspector.look<G: sack.Game + sack.World + std.Clone + std.Storable>(mut i: Inspector, world: G, cx: sack.Ctx, past: Past<G>, scene: sack.Scene)

/// Builds the panel for this frame, and does what somebody asked for in it.
pub fn Inspector.show(mut i: Inspector, view: math.Vec2, scale: f32, seconds: f32)

/// Puts a frame around the chosen thing, in each part of the picture that shows it.
pub fn Inspector.mark(i: Inspector, mut scene: sack.Scene)

/// A run that somebody looks into. `run_with` gives it one frame of the host after the other, and a test can do the same.
pub struct Session<G> {
    pub run: sack.Sim<G>
    pub past: Past<G>
    pub inspector: Inspector
    /// The picture of the game, without the frame around the chosen thing.
    pub scene: sack.Scene = sack.Scene.new()
    /// What its systems drew for debugging in the last frame that ran. It stays while the game stands still.
    pub marks: Vec<sack.DebugMark> = []
    /// What has to be written, with the paths. A `#` in one is for a number that no file there has yet.
    pub files: Vec<(str, str)> = []
    // private state
}

/// A run at its beginning, or where the recording begins that somebody wants to see.
pub fn Session.new<G: sack.Game + sack.World + std.Clone + std.Storable>(how: How, boot: sack.Boot) -> Session<G> fails { sack.BadRecording }

/// One frame of the host: the game runs or stands still, and the panel is built. The answer is for the host.
pub fn Session.frame<G: sack.Game + sack.World + std.Clone + std.Portable + std.Shareable + std.Storable>(mut s: Session<G>, input: sack.FrameIn) -> sack.FrameOut needs { std.tasks.Tasks } fails { sack.BadRecording }

/// `sack.run_with` for a game that somebody looks into. `write` puts a text into a file, by its path. A `#` in the path is for
/// a number that no file there has yet, and the answer is the path that was written.
pub fn run_with<G: sack.Game + sack.World + std.Clone + std.Portable + std.Shareable + std.Storable>(how: How, write: (str, str) -> str, each: (G) -> ()) needs { sack.Host, screen.Glass, std.tasks.Tasks } fails { sack.HostError }

/// The inspector with a host that can compare and replace original level files.
pub fn run_with_files<G: sack.Game + sack.World + std.Clone + std.Portable + std.Shareable + std.Storable>(how: How, write: (str, str) -> str, each: (G) -> (), source: (LevelRequest) -> LevelReply) needs { sack.Host, screen.Glass, std.tasks.Tasks } fails { sack.HostError }
```

## `sculpting.blood`: Stopped terrain brushes record final authored samples

```blood
/// How a stopped ground brush changes authored samples.
@derive(Copy, Eq)
pub enum SculptTool { Raise, Lower, Flatten, Smooth, Material }

/// An ordinary ground's authoring binding, supplied by its package.
@derive(std.Json)
pub struct SculptGround {
    pub path: str = "", pub file: str = "", pub base: u64 = 0, pub revision: u64 = 0
    pub size: u32 = 0, pub spacing: f32 = 1.0, pub ready: bool = false, pub why: str = ""
    pub existed: bool = false, pub source_known: bool = false, pub materials: Vec<str> = []
    pub heights: u64 = 0, pub paints: u64 = 0
}

/// Ground controls and the guarded source draft shown by the inspector.
pub struct SculptBoard {
    pub grounds: Vec<SculptGround> = [], pub current: SculptGround = SculptGround {}, pub armed: bool = false
    pub tool: SculptTool = .Raise, pub radius: f32 = 2.0, pub strength: f32 = 3.0, pub soft: f32 = 0.5
    pub material: u32 = 0, pub changed: bool = false, pub reviewed: bool = false, pub pending: bool = false
    pub difference: str = "", pub why: str = "", pub bytes: u64 = 0
    pub undo: u64 = 0, pub redo: u64 = 0
    pub numbers: Map<u64, str> = Map.new(), pub number_errors: Vec<str> = []
}
```

## `whose.blood`: Which entity something in the picture belongs to

```blood
/// The entities that these draws of `scene` belong to, by the numbers that `under` gives. What is always there, such as a
/// floor, is nobody's and is left out.
pub fn whose<G: sack.Game + sack.World + std.Clone + std.Storable>(world: G, cx: sack.Ctx, scene: sack.Scene, draws: Vec<u64>) -> Vec<sack.Id>

/// What is drawn because of `e`, by its numbers in `scene`. When the game draws nothing at all without `e`, such as
/// without the player, it is what is also drawn for `e` alone.
pub fn drawn_for<G: sack.Game + sack.World + std.Clone + std.Storable>(world: G, cx: sack.Ctx, scene: sack.Scene, e: sack.Id) -> Vec<u64>
```
