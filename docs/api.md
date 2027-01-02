# API of the engine

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Each package has a list of its public types and functions, and a comment that says how to begin. A game from `sack new` has the packages that it uses, and `sack add phys3` brings one more.

| Package | What it is for | Its types and functions |
|---|---|---|
| `sack` | Bloodsack as an entity component system | below |
| [`air`](../engine/air/package.blood) | Sky and air: a real sky with a sun, a moon, stars and clouds, haze over distance, and fog with the light of the sun and of lamps in it | [list](../engine/air/api.md) |
| [`anim`](../engine/anim/package.blood) | Animation for 2D and 3D games | [list](../engine/anim/api.md) |
| [`assets`](../engine/assets/package.blood) | Loading files into typed assets | [list](../engine/assets/api.md) |
| [`bc`](../engine/bc/package.blood) | Block compression: pictures that a graphics card reads while they are packed | [list](../engine/bc/api.md) |
| [`cine`](../engine/cine/package.blood) | Cameras and cutscenes for 2D and 3D | [list](../engine/cine/api.md) |
| [`clusters`](../engine/clusters/package.blood) | Virtualized geometry: a mesh as a hierarchy of small clusters, and the choice of which ones to draw | [list](../engine/clusters/api.md) |
| [`detail`](../engine/detail/package.blood) | Simpler versions of a model, for wherever it is far away | [list](../engine/detail/api.md) |
| [`figure`](../engine/figure/package.blood) | Characters from glTF files, in a game | [list](../engine/figure/api.md) |
| [`fx`](../engine/fx/package.blood) | Particle effects: described as plain data, baked to a flat binary form, and simulated from it | [list](../engine/fx/api.md) |
| [`glazes`](../engine/glazes/package.blood) | Sprite functions written in Slang, with generated component fields and the engine's drawing, light and ordering | [list](../engine/glazes/api.md) |
| [`gpu`](../engine/gpu/package.blood) | The engine's own GPU contract | [list](../engine/gpu/api.md) |
| [`ground`](../engine/ground/package.blood) | Draws terrain entities in the engine's frame, with levels of detail, culled chunks, light and shadows | [list](../engine/ground/api.md) |
| [`gui`](../engine/gui/package.blood) | The UI kit: menus, settings, inventories, score displays, and labels over things in the game | [list](../engine/gui/api.md) |
| [`headless`](../engine/headless/package.blood) | Plays a game without a window, a sound device or a graphics card, on any system that Blood runs on | [list](../engine/headless/api.md) |
| [`inspect`](../engine/inspect/package.blood) | Looks into a running game: why does this thing not do what I think? Namespace `inspect` | [list](../engine/inspect/api.md) |
| [`jpeg`](../engine/jpeg/package.blood) | Reading JPEG pictures in steps, so that a large one does not hold up a frame | [list](../engine/jpeg/api.md) |
| [`lens`](../engine/lens/package.blood) | The step from a correct picture to a beautiful one: smooth and steady edges, a camera that adapts to light, mirror images, glow, and colour like film | [list](../engine/lens/api.md) |
| [`light`](../engine/light/package.blood) | Light that follows whatever moves | [list](../engine/light/api.md) |
| [`light2`](../engine/light2/package.blood) | Light in flat games: lamps with soft shadows, one diffuse bounce, and the dark between them | [list](../engine/light2/api.md) |
| [`liquid`](../engine/liquid/package.blood) | Pools, pours and open sea | [list](../engine/liquid/api.md) |
| [`nav`](../engine/nav/package.blood) | Navigation and game AI for 2D and 3D games | [list](../engine/nav/api.md) |
| [`net`](../engine/net/package.blood) | Multiplayer: what is shared between machines, a server with prediction and lag compensation, rollback for two to four players, and a simulated network to test on | [list](../engine/net/api.md) |
| [`pages`](../engine/pages/package.blood) | The pages around a game: loading, title, pause, settings and the end | [list](../engine/pages/api.md) |
| [`paths`](../engine/paths/package.blood) | Path traced pictures while a game stands still | [list](../engine/paths/api.md) |
| [`phys2`](../engine/phys2/package.blood) | 2D rigid bodies for platformers, physics puzzles and games seen from above | [list](../engine/phys2/api.md) |
| [`phys3`](../engine/phys3/package.blood) | 3D rigid bodies: piles, characters, ragdolls, cars and triangle levels | [list](../engine/phys3/api.md) |
| [`platform`](../engine/platform/package.blood) | The desktop backend: a window, input, a GPU and a sound device through SDL3 (zlib licence) | [list](../engine/platform/api.md) |
| [`play`](../engine/play/package.blood) | Plays a level by itself, and says whether it can be finished, where players get stuck, and what nobody ever reached | [list](../engine/play/api.md) |
| [`png`](../engine/png/package.blood) | Reading PNG pictures in steps, so that a large one does not hold up a frame | [list](../engine/png/api.md) |
| [`profile`](../engine/profile/package.blood) | Adds up what the systems of a game cost, and shows it | [list](../engine/profile/api.md) |
| [`rays`](../engine/rays/package.blood) | One scene for all rays | [list](../engine/rays/api.md) |
| [`render`](../engine/render/package.blood) | The engine's renderer | [list](../engine/render/api.md) |
| [`replay`](../engine/replay/package.blood) | Goes back and forth in a recorded run, compares two runs, and films one | [list](../engine/replay/api.md) |
| [`scenery`](../engine/scenery/package.blood) | Shows what a game has besides models and sprites, in the same frame | [list](../engine/scenery/api.md) |
| [`screen`](../engine/screen/package.blood) | Shows a game's menus: it draws what `engine/gui` built, over the engine's picture | [list](../engine/screen/api.md) |
| [`shot`](../engine/shot/package.blood) | A picture of a game without a graphics card and without a window, on any system that Blood runs on | [list](../engine/shot/api.md) |
| [`soft`](../engine/soft/package.blood) | Cloth, ropes and soft bodies in 3D: flags, capes, rope bridges, jelly and tyres | [list](../engine/soft/api.md) |
| [`sound`](../engine/sound/package.blood) | Bloodsack's sound | [list](../engine/sound/api.md) |
| [`vfx`](../engine/vfx/package.blood) | Plays and draws the effects of `engine/fx` on the graphics card | [list](../engine/vfx/api.md) |
| [`vgeo`](../engine/vgeo/package.blood) | Virtualized geometry on the GPU: scenes of hundreds of millions of triangles, drawn with as much detail as the screen can show | [list](../engine/vgeo/api.md) |
| [`voice`](../engine/voice/package.blood) | The voice of Windows, for `engine/platform`: it reads a text into samples and plays nothing | [list](../engine/voice/api.md) |
| [`vorbis`](../engine/vorbis/package.blood) | Decodes OGG Vorbis files in plain Blood | [list](../engine/vorbis/api.md) |
| [`vulkan`](../engine/vulkan/package.blood) | The engine's own Vulkan backend for `engine/gpu` | [list](../engine/vulkan/api.md) |
| [`web`](../engine/web/package.blood) | A browser host | [list](../engine/web/api.md) |
| [`wgpu`](../engine/wgpu/package.blood) | An experimental WebGPU backend | [list](../engine/wgpu/api.md) |
| [`worlds`](../engine/worlds/package.blood) | Worlds and levels for 2D and 3D: a text format, tile maps, terrain, generated layouts and streaming | [list](../engine/worlds/api.md) |

`blood show phys3.Body` prints one type or function with its comment, and `blood map --sig engine/phys3` the
signatures of a package. Both also work in a game that has the package.

`math.Vec2`, `math.Vec3` and `math.Quat` are Blood's own, and Blood has no `+` and `*` for them. These are the ones that
nearly every system needs:

- `t.pos = t.pos.add(v.linear.scale(time.dt))` moves a thing. `a.sub(b)`, `a.length()` and `a.distance(b)` go the same way.
- `goal.sub(t.pos).normalize_or_zero()` is the way to a goal, 1 long. At the goal it is zero.
- `t.look_at(goal)` turns a thing to a place. `t.rotation = t.rotation.mul(math.Quat.from_rotation_y(speed * time.dt))`
  turns it to its left, in radians a second.
- `let .Some(hero) = transform.get(who) else { return }` looks at another entity. After it, `hero.pos` is its place.
- `scene.line3(a, b)` draws a line in 3D, to see what your code thinks. `debug.line(a, b)` and `debug.arrow(a, b)` do it in
  2D and in 3D, from any system that takes `mut debug: sack.Debug`. A packed game draws none of them.

`+Y` is up. Things face along `+Z`: characters, walkers, cars, lamps, ears and voices. `t.forward()` says which way that is
now, and `t.right()` is their right hand, `-X`.

`blood map --sig 'math.Vec3*'` lists the rest, and `blood map --sig 'math.Quat*'` all about turning.

# The package `sack`

Every game has it. These are its 218 types and 562 functions, in the namespace `sack`.

| File | What it holds |
|---|---|
| `marks` | The derives that say what a type is |
| `world` | The world struct and its derive |
| `entity` | Entities |
| `store` | Component storage and joins |
| `spawns` | Kinds of entity and their queues |
| `events` | Events between systems and modules |
| `state` | Game states and the gates that run systems by state |
| `links` | Links between entities, and transforms that follow them |
| `between` | What moves in steps, shown between two of them |
| `edits` | Changing a component from outside |
| `fields` | One field in the bytes of a component |
| `costs` | What each system costs, in a build that measures |
| `system` | Systems |
| `components` | Components and systems the engine brings |
| `collide` | Shapes and collision queries |
| `game` | The contract, the context, and the frame |
| `design` | The design tool |
| `dump` | State as JSON, and what a type adds to a snapshot |
| `saved` | Private state in a snapshot |
| `kept` | What a snapshot does with the context |
| `snapshot` | Snapshots of a run, and the run that goes on from one |
| `problems` | What went wrong while a game runs |
| `trial` | The one test that every game has |
| `time` | Time, timers, and chance |
| `input` | Keyboard, pointer, and gamepad |
| `actions` | Named actions that the player can rebind |
| `scene` | The picture and the UI |
| `lights` | Lights by name, and the camera that adapts to them |
| `debug` | Drawing for debugging, from any system |
| `debug_draw` | How that comes into the picture |
| `devices` | Assets, sound, saves, window, and camera |
| `files` | Files read while the game runs |
| `sim` | Headless runs |
| `record` | Recordings of a run, as text |
| `host` | The platform boundary |
| `heavy` | Work that several threads share |
| `vec` | Colour and vector helpers |
| `aloud` | Menus that are read aloud, for somebody who cannot see them or cannot read them well |
| `arrangement` | Atomic recorded entity arrangements, with an exact before-state guard and part ownership checks |
| `arriving` | How a loading page waits for the first picture of a game |
| `asset_inputs` | Authored data takes ordinary file replies before gameplay sees it |
| `bodies` | The small part of a physics package that another module needs to read and push a body |
| `camera_hold` | One picture for several: the camera shows everybody, and comes as close as that allows |
| `captions` | Words for sounds on a temporary plate, or in an optional reserved band |
| `eyes` | Colours for people who do not see all of them |
| `flat_light` | Light in flat pictures: lamps with a `Transform2`, and how dark it is where none of them shines |
| `framing` | The rules by which a camera shows several at once |
| `glaze` | The optional data of a sprite function |
| `ground` | Height ground shared by terrain authors and physics, without a dependency on either package |
| `ground_pages` | The small contract between a paged source and physics |
| `inspection` | A tool can ask a resource for its editor without the engine knowing the package that owns it |
| `jobs` | Work that takes longer than a frame has: digging a cave, finding a long way, unpacking a picture |
| `local_frame` | Draws appended in a local coordinate frame |
| `old_saves` | Save data that another version of the game wrote, and save data that is damaged |
| `on_screen` | What a player reads and presses, for a test |
| `overlay` | Bounded immutable page storage |
| `paint` | Effects on a sprite that nearly every flat game wants: a flash for a hit, an outline for what can be picked up |
| `presents` | Resources that hand their fixed steps to a picture without advancing the simulation |
| `seats` | Several players at one computer: who sits where, and the input of each one |
| `sheets` | The same image rectangles for native drawing and a CPU picture |
| `sky` | The sky of the 3D picture, and the time of day |
| `small_sounds` | Six sounds that every game has, so that something is heard before there is a file |
| `tile_ground` | Tile collision shared by map authors and physics, without a dependency on either package |
| `views` | Several players in one window: who has which part of it, and the camera of each |
| `wishes` | What a player wishes of the picture and the sound: larger letters, less motion, quieter effects |

## `marks.blood`: The derives that say what a type is

```blood
/// Data that an entity carries: `@derive(sack.Component)` on a struct or on an enum.
/// It writes `sack.Dump` for the type too. A world is refused when a `sack.Store` in it holds
/// anything else.
@deriver(sack.derive_component, outputs: ["default", "impl sack.Dump for {T}"], uses: [sack.Dump])
pub trait Component {}

/// A kind of entity: `@derive(sack.Entity)` on a struct whose fields are the components an entity of
/// the kind starts with. A field may also be another kind, for components that several kinds share. It
/// writes `sack.Dump` for the type too. A world is refused when a `sack.Spawns` in it holds anything else.
@deriver(sack.derive_entity, outputs: ["default", "impl sack.Dump for {T}"], uses: [sack.Dump])
pub trait Entity {
    /// How many components an entity of this kind starts with.
    fn component_count(e: Self) -> u64
}

/// A module's storage: `@derive(sack.Part)` on a struct of `sack.Store`, `sack.Spawns`, `sack.Events`
/// and `sack.State` fields and resources. A library declares one for what it stores, and a game puts
/// it in its world:
///
/// `pub moving: moving.Part = moving.Part {}`
///
/// The world's derive and the game's systems reach what is inside as if the world held it. The
/// fields are public for that reason. The world alone has the `sack.Entities`, and a part holds no
/// other part.
///
/// The derive checks the part where it is written, so a module's author sees a mistake without a
/// game: a store holds a component, a queue holds a kind of entity, and an event, a state and a
/// resource derive `sack.Dump`.
///
/// A world tells a part from a resource by its stores, queues, events and states. A part that has none
/// of them must be named `Part`, and the derive refuses another name.
@deriver(sack.derive_part, outputs: ["default", "fn {T}_resources_need_derive_sack_Dump"])
pub trait Part {
    /// Whether the part shows something for debugging: see `debug`.
    fn shows() -> bool { false }
    /// Draws what the package knows, for somebody who asks. The derive writes it for a part that names a function:
    /// `@sack.Part(debug: draw_debug)` under `@derive(sack.Part)`.
    fn debug(p: Self, mut d: Debug) {}
    /// Tells a package about the pictures between two steps, when it draws from numbers of its own and not from transforms. The
    /// derive writes it for a part that names two functions: `@sack.Part(between: show_between, keep: keep_noted)`. The first
    /// one notes where its things are when a step `begins`, keeps a `sack.Stepped` to know what counts, and asks with `follow3`
    /// and `carry3` where the picture shows what belongs to an entity. A game says nothing about it.
    fn between(mut p: Self, mut x: Between) {}
    /// Hands over what `between` has noted. A network session shows a copy of the world that the steps run in, and makes a new
    /// one after each step: `next` is that copy, and `old` the one that heard the step begin.
    fn keep(mut next: Self, mut old: Self) {}
    /// Retires outside data when entities are added or removed by a recorded arrangement. Set handled after checking ownership.
    fn arranged(mut p: Self, mut x: ArrangementLife) {}
    /// Answers package editor queries and bounded recorded commands using the part's own stores.
    /// The derive forwards the function named by `@sack.Part(inspect: inspect_part)`.
    fn inspect(mut p: Self, mut q: Inspection) {}
}

pub fn derive_component(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
pub fn derive_entity(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
pub fn derive_part(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `world.blood`: The world struct and its derive

```blood
/// What the engine can do with a game's world without knowing its components.
///
/// A game never implements this by hand. It writes `@derive(sack.World)` on a struct that has
/// one `sack.Entities` field, one `sack.Store<C>` field per component type, one `sack.Spawns<K>`
/// field per kind of entity that systems spawn, one `sack.Events<T>` field per type of event, a
/// `sack.State<S>` field if it has game states, a `sack.Links` field if entities hang on each other, one `sack.Part` per module it uses, and any other
/// field as a resource, which is a single value every system can be handed.
///
/// `C` derives `sack.Component`, `K` derives `sack.Entity`, and `T`, `S` and a resource derive
/// `sack.Dump`. What a part holds counts as the world's own, so a world has one store per component
/// type in all. Two modules may each have a component named `Health`: the namespace tells them apart.
///
/// A world holds data and no functions, so that it can be saved, compared, replayed, shown and shared by threads.
/// The derive refuses a field with a `fn` in it. A choice has a name in an enum, and one function answers it.
@deriver(sack.derive_world, attrs: sack.WorldAttrs, outputs: ["default", "fn {T}_resources_need_derive_sack_Dump"], uses: [sack.Id, sack.Sim])
pub trait World {
    /// The field whose type says `@sack.World(opens_paused: true)`, or empty. The engine holds its first step until
    /// that resource or part calls `cx.opening_shown(false)` from its show function. Hand-written worlds pass it on.
    fn opening() -> str { "" }
    /// Marks `e` dead. `flush` drops its components.
    fn kill(mut w: Self, e: Id)
    /// Creates the entities that wait in every `sack.Spawns` queue. Then drops the components of
    /// every killed entity from every store. The engine calls it after each hook.
    fn flush(mut w: Self)
    /// The engine calls it before each hook. It sets out the events the hook has not seen, and begins
    /// the states that systems asked for.
    fn begin(mut w: Self, stage: Stage) {}
    /// Prepares resource loans after the last update, before the read-only draw. Derived for resources marked `presents`.
    fn picture(mut w: Self, mut scene: Scene) {}
    /// Accepts authored file replies before fixed steps. Unmarked worlds compile to a constant true.
    fn load_assets(mut w: Self, mut cx: Ctx) -> bool { true }
    /// The engine calls it around a step and around the hooks after it, to show what moves between two steps. A world that is
    /// written by hand passes it on to the world that it holds.
    fn between(mut w: Self, mut x: Between) {}
    /// Every living entity.
    fn live(w: Self) -> Vec<Id>
    /// The names of the components `e` has, in the order the world declares them.
    fn names(w: Self, e: Id, mut out: Vec<str>)
    /// Writes `e`'s components as JSON members, each with a leading comma.
    fn dump_entity(w: Self, e: Id, mut out: str)
    /// Writes the resources as JSON members.
    fn dump_resources(w: Self, mut out: str)
    /// `dump_entity` without what has its default value: see `sack.brief`.
    fn brief_entity(w: Self, e: Id, mut out: str) { World.dump_entity(w, e, mut out) }
    /// Reads or changes one component from outside: see `sack.Edit`. A world that is written by hand passes it on to the
    /// world that it holds, or refuses it with `x.refuse(why)`.
    fn edit(mut w: Self, mut x: EditJob)
    /// Queries or changes a resource through the editor supplied by its package.
    fn inspect(mut w: Self, mut q: Inspection) {}
    /// Lists the component types, the kinds, the events and the resources, with their docs and fields.
    fn layout(w: Self, mut out: Layout)
    /// Lets each part draw what it knows, when somebody asks for it: see `sack.debug_views`. A world that is written by hand
    /// passes it on to the world that it holds.
    fn debug(w: Self, mut d: Debug)
    /// What the world refused so far: see `Entities.problems`.
    fn problems(w: Self) -> Vec<str> { [] }
    /// A copy of the whole world, for `sack.restore`.
    fn duplicate(w: Self) -> Self fails { BadSnapshot } { fail unsaved() }
    /// Writes the whole world into a snapshot: see `sack.snapshot`.
    fn save(w: Self, mut out: Saver) fails { BadSnapshot } { fail unsaved() }
    /// Reads what `save` wrote over this world.
    fn load(mut w: Self, mut from: Loader) fails { BadSnapshot } { fail unsaved() }
    /// Describes every field and the types in it. It needs no world, so the engine knows the shape before `start`
    /// has built one.
    fn shape(probe: Option<Self>, mut out: Shapes) {}
    /// Makes a run with `make`, lets `body` change it, and gives it back. Whatever starts a game for a type
    /// that it does not know, such as `sack.run`, does it in here.
    ///
    /// Blood refuses to change a value of an unknown type in the function that made it, because the value
    /// could be read-only. Here the type is known, so the compiler can see that it is not.
    fn hold(how: Headless, make: fn(Headless) -> Sim<Self>, body: (mut Sim<Self>) -> ()) -> Sim<Self>
    /// Reads what `save` wrote into a copy of this world. `rest` reads what comes after it. The copy takes
    /// the place of this world when `rest` says yes, and otherwise nothing changes.
    fn reload(mut w: Self, mut from: Loader, rest: (mut Loader) -> bool) fails { BadSnapshot } { fail unsaved() }
    /// The entities, component stores, links and level identities used by a recorded arrangement. Other resources stay live.
    fn save_arrangement(w: Self, mut out: Saver) fails { BadSnapshot } { fail unsaved() }
    /// Their shape, independent of unrelated resource and inspector state.
    fn arrangement_shape(probe: Option<Self>, mut out: Shapes) {}
    /// Loads an arrangement into a copy and commits it only when every byte and ownership check succeeds.
    fn reload_arrangement(mut w: Self, mut from: Loader, rest: (mut Loader) -> bool) fails { BadSnapshot } { fail unsaved() }
    /// Lets parts retire outside data of removed entities. An objection leaves the original arrangement unchanged.
    fn arranged(mut w: Self, before: Vec<Id>) -> str { "This world has no arrangement lifecycle." }
    /// `Heavy.share` of every part with a `sack.Crew`: how many pieces of work there are now.
    fn share(mut w: Self) -> u64 { 0 }
    /// `Heavy.trade` of the part that piece `at` belongs to.
    fn trade(mut w: Self, mut desk: Self, at: u64) {}
    /// `Heavy.work` of the part that piece `at` belongs to.
    fn work(w: Self, mut desk: Self, at: u64) {}
    /// All the work that waits in the parts with a `sack.Crew`, on this thread.
    fn work_alone(mut w: Self) {}
    /// An empty world for a thread to work on. A field without a default value is a copy of what `w` has there. So `w` is a
    /// world that has just begun, or another desk: a copy of a whole level would take long.
    fn desk(w: Self) -> Self from {} fails { NoDesk } { fail NoDesk {} }
    /// Whether it has a field with `sack.Jobs`, in itself, in a part or in a resource.
    fn has_jobs() -> bool { false }
    /// Hands a job to a desk or takes one back from it: see `sack.Jobs`.
    fn jobs(mut w: Self, mut desk: Self, mut r: JobRound) {}
    /// Looks at the jobs of the world alone.
    fn look_at_jobs(mut w: Self, mut r: JobRound) {}
    /// Does the job that lies on a desk.
    fn work_on_jobs(mut desk: Self) {}
}

/// A mark on the type of a resource or part, read by the world's derive without reading its private fields.
pub struct WorldAttrs {
    /// This resource or component implements `sack.Loads` for authored assets.
    pub loads: bool = false
    /// This resource implements `sack.Presents`. Its picture bookkeeping is prepared before draw, without stepping it.
    pub presents: bool = false
    /// Hold the first fixed step until this resource or part has shown its opening page. It need not derive World.
    pub opens_paused: bool = false
    /// Opt into recorded arrangements without a level stage. File-level worlds need no setting.
    pub arrangements: bool = false
}

/// One component type, one type of event or one resource, as the world declares it.
pub struct ComponentInfo {
    /// The name the dump and the design table use: `Enemy`, or `foes.Enemy` when the world has
    /// another component named `Enemy`.
    pub name: str
    /// The type with its namespace, which is what tells two types apart: `foes.Enemy`.
    pub path: str
    /// The world's field that holds it, `enemy`, or its path when a part does, `harm.health`.
    pub field: str
    /// The type's doc comment.
    pub doc: str
    /// Its fields: `pos: Vec2, rotation: f32`.
    pub fields: str
}

/// One kind of entity, as the world declares it.
pub struct KindInfo {
    /// The type's name: `EnemyKind`, or with its namespace when the world has another such name.
    pub name: str
    /// The type with its namespace: `swarm.EnemyKind`.
    pub path: str
    /// The world's queue for it, `new_enemies`, or its path when a part has it.
    pub field: str
    /// The type's doc comment.
    pub doc: str
    /// The components an entity of this kind starts with, in the order the kind declares them.
    pub components: Vec<str>
    /// The ones among them that have no default, so every spawn gives them.
    pub given: Vec<str>
}

/// What a world struct declares. Filled by derived code.
pub struct Layout {
    pub world: str = ""
    pub components: Vec<ComponentInfo> = []
    pub kinds: Vec<KindInfo> = []
    pub events: Vec<ComponentInfo> = []
    pub resources: Vec<ComponentInfo> = []
    // private state
}

pub fn lend<W>(mut run: Sim<W>, body: (mut Sim<W>) -> ())
pub fn reads(mut from: Loader, rest: (mut Loader) -> bool) -> bool

/// Removes an entity and all its components now. It flushes the world, so queued entities arrive
/// too. Needs the whole world, so a system that calls it takes the whole world by `mut` and shows up
/// in the design table as writing everything. A system that lists its stores calls `Entities.kill`
/// instead.
pub fn despawn<W: World>(mut w: W, e: Id)

/// What a world declares: its component types, its kinds and its resources.
pub fn layout<W: World>(w: W) -> Layout

/// The components `e` has.
pub fn components_of<W: World>(w: W, e: Id) -> Vec<str>

/// The entities and resources as JSON: `{"entities":[{"id":"0v1","Enemy":{}}],"resources":{}}`.
/// An entity that still waits in a `sack.Spawns` queue is not in it.
pub fn dump_world<W: World>(w: W) -> str

/// The entities as text to read, one line for each: its id, and its components with the fields that do not
/// have their default value.
///
/// `3v1 Transform2 {"pos":[4.0,0.0]} Health {} Shot {"left":2}`
///
/// It is for a person or an agent who looks for something. To compare two runs, use the whole dump.
pub fn brief<W: World>(w: W) -> str
pub fn derive_world(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `entity.blood`: Entities

```blood
/// Names one entity. It goes stale when the entity dies, and no later entity of the same run gets it.
///
/// An id belongs to the world that made it and to every copy of that world: a clone, a restored
/// snapshot, or a second run with the same seed and input. Those agree on what each id names, up to where they
/// part. So an id that was given out after a snapshot means nothing once that snapshot is restored: another
/// entity may get it. Whoever keeps ids outside the world, such as a tool, drops them then.
///
/// A program that has two different worlds at once numbers them, with `Entities.numbered`, and then neither
/// world accepts an id of the other.
@derive(Copy, Eq, Show)
pub struct Id {
    // private state
}

/// Its place in `Entities.at`, for tools that pick an entity by number.
pub fn Id.index(e: Id) -> u64

/// The number of the world that made it, 0 unless the world has one.
pub fn Id.world(e: Id) -> u64

/// How a dump names it: index, `v`, generation. `3v2w1` is of the world with the number 1.
pub fn Id.label(e: Id) -> str

/// Hands out entity ids and knows which are alive. A world has exactly one.
pub struct Entities {
    // private state
}

pub fn Entities.new() -> Entities

/// The entities of a world that lives beside another one, such as a preview beside the level. Give each
/// world its own number, 1 to 255. An id of a world with another number is never alive here, and no
/// store of this world has it.
///
/// `pub ids: sack.Entities = sack.Entities.numbered(1)`
pub fn Entities.numbered(world: u8) -> Entities

/// A new entity with no components. Give it some with `Store.add`.
pub fn Entities.spawn(mut es: Entities) -> Id

/// Whether `e` is alive. No for an entity that died, for one whose slot has a newer entity, and for an
/// id of a world with another number.
pub fn Entities.alive(es: Entities, e: Id) -> bool

/// How many are alive.
pub fn Entities.len(es: Entities) -> u64

/// Kills `e`. `alive` says no at once, and collision queries skip it. Its components stay until
/// the running hook returns, because a system may be in the middle of a join over them.
pub fn Entities.kill(mut es: Entities, e: Id)

/// Entities that systems have asked to kill. There is one, `cx.kills`, so a system of any module is
/// handed it by its type:
///
/// `fn apply(health: sack.Store<Health>, mut kills: sack.Kills)`, and in it `kills.add(e)`
///
/// They die when the running hook returns. Until then `Entities.alive` still says yes, so a later
/// system of the same hook can meet them. A system that must know at once who is dead takes the
/// world's `mut ids: sack.Entities` and calls `Entities.kill`.
pub struct Kills {
    // private state
}

/// Asks to kill `e`. Asking twice, or for an entity that is already dead, does nothing more.
pub fn Kills.add(mut k: Kills, e: Id)

/// The requests that came from `draw`, one line each. A picture must not change the game, so they do
/// nothing. `sack.try_game` looks at them.
pub fn Kills.problems(k: Kills) -> Vec<str>

/// Forgets the lines of `problems`.
pub fn Kills.clear_problems(mut k: Kills)

/// Whether somebody asked to kill `e` in the hook that runs now. A module that must do something for whoever
/// dies, such as leaving behind what it carried, looks here while the components are still there.
pub fn Kills.has(k: Kills, e: Id) -> bool

/// How many requests are waiting.
pub fn Kills.len(k: Kills) -> u64

/// Every living entity, oldest slot first.
pub fn Entities.all(es: Entities) -> Vec<Id>

/// The living entity with this index, for tools that pick one by number.
pub fn Entities.at(es: Entities, index: u64) -> Option<Id>

/// What the world refused so far, one line each, oldest first and at most 32: each component that was
/// given to an entity that was not alive. It is empty in a game without mistakes. `cx.problems` has them too, so
/// a test says `assert t.problem_text() == ""`, which prints them when it fails. `sack.try_game` looks at them.
pub fn Entities.problems(es: Entities) -> Vec<str>

/// Forgets the lines of `problems`.
pub fn Entities.clear_problems(mut es: Entities)
```

## `store.blood`: Component storage and joins

```blood
/// Every component of one type, packed in one `Vec`, with the entity that owns each.
/// A world has one store per component type.
///
/// Stores that are filled together keep their entities in the same order, and a join over them then
/// looks nothing up.
pub struct Store<T> {
    // private state
}

pub fn Store.new<T>() -> Store<T>
pub fn Store.len<T>(s: Store<T>) -> u64
pub fn Store.is_empty<T>(s: Store<T>) -> bool
pub fn Store.has<T>(s: Store<T>, e: Id) -> bool

/// Gives `e` this component, or replaces the one it has.
///
/// An entity that is not alive cannot keep a component. When a newer entity has the place of `e`,
/// nothing changes. Otherwise the component goes when the running hook returns, and
/// `Entities.problems` says so.
pub fn Store.add<T>(mut s: Store<T>, e: Id, move x: T)

/// Takes this component away from `e`. Does nothing when it has none.
pub fn Store.remove<T>(mut s: Store<T>, e: Id)

/// `remove`, handing the component over.
pub fn Store.take<T>(mut s: Store<T>, e: Id) -> Option<T>

/// The component of `e`, to look at. It is a view into the store, so match it instead of comparing it:
///
/// `if health.get(e) is .Some(h) && h.left == 0 { .. }`
///
/// To keep the value, copy what you need out of it: `let left = h.left`. To change it, use `edit`. A system that can do
/// nothing without it asks once, for example for the place of the player:
///
/// `let .Some(hero) = transform.get(who) else { return }`
pub fn Store.get<T>(s: Store<T>, e: Id) -> Option<view T>

/// Changes one entity's component in place. Does nothing when it has none.
pub fn Store.edit<T>(mut s: Store<T>, e: Id, change: (mut T) -> ())

/// Keeps the components `keep` answers true for, and takes the rest away from their entities.
pub fn Store.retain<T>(mut s: Store<T>, keep: T -> bool)

/// The entities that have this component, in storage order.
pub fn Store.entities<T>(s: Store<T>) -> Vec<Id>

/// The first entity that has this component. For a component only one entity has.
pub fn Store.first<T>(s: Store<T>) -> Option<Id>

/// The component of the first entity that has one. For a component that marks one thing.
pub fn Store.one<T>(s: Store<T>) -> Option<view T>

/// Drops the components of entities that were killed.
pub fn Store.purge<T>(mut s: Store<T>, es: Entities)

/// Every entity that has an `A`, which the closure may change.
pub fn each<A: Storable>(mut a: Store<A>, f: (Id, mut A) -> ())

/// Every entity that has an `A` and a `B`. The closure may change the `A`.
pub fn each2<A: Storable, B: Storable>(mut a: Store<A>, b: Store<B>, f: (Id, mut A, B) -> ())

/// Every entity that has an `A`, a `B` and a `C`. The closure may change the `A`.
pub fn each3<A: Storable, B: Storable, C: Storable>(mut a: Store<A>, b: Store<B>, c: Store<C>, f: (Id, mut A, B, C) -> ())

/// Every entity that has all four. The closure may change the `A`.
pub fn each4<A: Storable, B: Storable, C: Storable, D: Storable>(mut a: Store<A>, b: Store<B>, c: Store<C>, d: Store<D>, f: (Id, mut A, B, C, D) -> ())

/// Every entity that has an `A` and a `B`. The closure may change both.
pub fn both2<A: Storable, B: Storable>(mut a: Store<A>, mut b: Store<B>, f: (Id, mut A, mut B) -> ())

/// Every entity that has an `A`, a `B` and a `C`. The closure may change the `A` and the `B`.
pub fn both3<A: Storable, B: Storable, C: Storable>(mut a: Store<A>, mut b: Store<B>, c: Store<C>, f: (Id, mut A, mut B, C) -> ())

/// Every entity that has an `A`, to look at.
pub fn read<A: Storable>(a: Store<A>, f: (Id, A) -> ())

/// Every entity that has an `A` and a `B`, to look at.
///
/// This and the other joins follow the store with the fewest entities, so two joins over different stores may go in
/// another order. Do not match them by their place. Keep the id.
pub fn read2<A: Storable, B: Storable>(a: Store<A>, b: Store<B>, f: (Id, A, B) -> ())

/// Every entity that has an `A`, a `B` and a `C`, to look at.
pub fn read3<A: Storable, B: Storable, C: Storable>(a: Store<A>, b: Store<B>, c: Store<C>, f: (Id, A, B, C) -> ())
```

## `spawns.blood`: Kinds of entity and their queues

```blood
/// New entities of one kind, waiting for the running hook to return.
///
/// A kind is a struct the game declares with `@derive(sack.Entity)`. Each field is one component that
/// an entity of the kind starts with, and a field may have a default. The world has one queue per
/// kind. A system that spawns takes the queue by `mut` and names only what varies:
///
/// `new_enemies.add(EnemyKind { transform: sack.Transform2.at(pos) })`
///
/// Kinds that share components can share them as a kind: a field of a kind may be another kind, and its
/// components belong to the entity as if they were written out.
///
/// `pub struct TuskerKind { pub base: FoeKind, pub teeth: Teeth = Teeth {} }`
///
/// `World.flush` creates the entities, in the order they were queued.
pub struct Spawns<K> {
    // private state
}

pub fn Spawns.new<K>() -> Spawns<K>

/// How many are waiting.
pub fn Spawns.len<K>(q: Spawns<K>) -> u64

/// Queues one entity.
pub fn Spawns.add<K>(mut q: Spawns<K>, move kind: K)

/// `add`, handing over the new entity's id, for a component that links to it. The id is alive at
/// once. Its components arrive with the flush, unless the entity is killed first.
pub fn Spawns.spawn<K>(mut q: Spawns<K>, mut ids: Entities, move kind: K) -> Id
```

## `events.blood`: Events between systems and modules

```blood
/// Messages of one type. A module or a game declares them as a field of its part or its world, and
/// nothing has to be registered:
///
/// `pub died: sack.Events<Died> = sack.Events.new()`
///
/// A system that sends takes them by `mut` and calls `died.send(Died { who: e })`. A system that
/// listens takes them without `mut` and loops: `for d in died.read() { .. }`. The design table shows
/// both. `T` derives `sack.Dump`, as a resource does.
///
/// **How long an event lives.** It can be read once the hook that sent it has returned. Every hook
/// then sees it in exactly one run, its next one. So a listener never misses an event and never sees
/// it twice, however many fixed steps a frame has and whichever system the hook names first. When all
/// four hooks have had their run, it is gone.
///
/// `fixed_update` does not run while the game is paused, so events wait for it until it resumes. A
/// listener behind a closed gate, such as `while_in`, misses what that run of the hook would show it.
///
/// An event about an entity can outlive the entity, so it carries what a listener needs to know.
pub struct Events<T> {
    // private state
}

pub fn Events.new<T>() -> Events<T>

/// Sends one event. Listeners see it once the running hook has returned.
pub fn Events.send<T>(mut q: Events<T>, move event: T)

/// The events that this run of the hook sees, oldest first.
///
/// Between two frames, as in a test after `Sim.step`, it is what `draw` last saw: everything sent
/// since the picture before.
pub fn Events.read<T>(q: Events<T>) -> [T]
```

## `state.blood`: Game states and the gates that run systems by state

```blood
/// Which of a few situations the game is in. `S` is an enum with `@derive(Eq, sack.Dump)`, and
/// the world or a part holds the state as a field:
///
/// `pub screen: sack.State<Screen> = sack.State.new(.Menu)`
///
/// A system changes it with `screen.set(.Playing)`. The change takes effect when the running hook
/// returns, so all systems of one run of a hook agree on the state.
///
/// A hook stays the list of what runs. It puts systems behind a state with three gates, and the
/// systems behind them stay in the design table:
///
/// - `if cx.run.on_enter(w.screen, .Playing) { .. }`
/// - `if cx.run.while_in(w.screen, .Playing) { .. }`
/// - `if cx.run.on_exit(w.screen, .Playing) { .. }`
pub struct State<S> {
    // private state
}

/// A state that begins as `first`. Every hook enters `first` in its first run.
pub fn State.new<S: std.Clone>(first: S) -> State<S>

/// The state the game is in.
pub fn State.now<S: std.Clone>(s: State<S>) -> S

/// Asks for the state `to`. It begins when the running hook returns. When systems of one hook ask for
/// different states, the last one wins. Asking for the state the game is already in changes nothing.
pub fn State.set<S: std.Clone>(mut s: State<S>, to: S)

/// True in the first run of the hook that is in the state `x`. While the design tool is listing, it
/// answers as `when` does.
///
/// Each hook compares with its own last run, so each hook that asks enters once. A state that begins
/// and ends between two runs of a hook is one that the hook never enters.
pub fn Schedule.on_enter<S: std.Clone + Eq>(mut s: Schedule, state: State<S>, x: S) -> bool

/// True in every run of the hook that is in the state `x`. While the design tool is listing, it answers
/// as `when` does.
pub fn Schedule.while_in<S: std.Clone + Eq>(mut s: Schedule, state: State<S>, x: S) -> bool

/// True in the first run of the hook after the state `x` has ended. While the design tool is listing, it
/// answers as `when` does.
pub fn Schedule.on_exit<S: std.Clone + Eq>(mut s: Schedule, state: State<S>, x: S) -> bool
```

## `links.blood`: Links between entities, and transforms that follow them

```blood
/// Who hangs on whom. The world, or one of its parts, holds one:
///
/// `pub links: sack.Links = sack.Links.new()`
///
/// A system takes it by `mut` and calls `links.attach(sword, hand)`. From then on
///
/// - the child dies when its parent dies, in the same flush, and so do its own children
/// - `sack.carry2` or `sack.carry3` places the child where its `Offset2` or `Offset3` says, seen from
/// its parent.
///
/// An entity has at most one parent. To let a child outlive its parent, call `detach` first.
pub struct Links {
    // private state
}

pub fn Links.new() -> Links

/// How many entities have a parent.
pub fn Links.len(l: Links) -> u64

/// What `e` hangs on.
pub fn Links.parent(l: Links, e: Id) -> Option<Id>

/// What hangs on `e` directly, in the order it was attached. It looks at every link.
pub fn Links.children(l: Links, e: Id) -> Vec<Id>

/// Whether `e` hangs on `above`, directly or through others.
pub fn Links.is_under(l: Links, e: Id, above: Id) -> bool

/// Hangs `child` on `parent`, and takes it off the parent it had. Its own children come along.
///
/// It says no, and changes nothing, when `child` is `parent` or `parent` hangs on `child`: that would be
/// a circle. `Entities.problems` then says so too. A child or a parent that is dead, or is of another
/// world, is noticed at the flush: the link goes, and whichever of the two is alive lives on.
pub fn Links.attach(mut l: Links, child: Id, parent: Id) -> bool

/// Takes `child` off its parent. It stays where it is, and its own children stay on it.
pub fn Links.detach(mut l: Links, child: Id)

/// Where a 2D thing is on its parent, and how it is turned against it. `sack.carry2` reads it.
@derive(Copy, Component)
pub struct Offset2 {
    pub pos: math.Vec2 = math.Vec2.ZERO
    pub rotation: f32 = 0.0
}

/// Where a 3D thing is on its parent, how it is turned against it, and how big it is beside it.
/// `sack.carry3` reads it.
@derive(Copy, Component)
pub struct Offset3 {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
    pub scale: f32 = 1.0
}

/// `v`, turned by `radians` anticlockwise.
pub fn turned(v: math.Vec2, radians: f32) -> math.Vec2

/// Puts every child that has an `Offset2` where its parent carries it. Call it after the systems that
/// move the parents. A child of a child follows in the same call.
pub fn carry2(mut cx: Ctx, mut transform: Store<Transform2>, offset: Store<Offset2>, links: Links)

/// `sack.carry2` in 3D, for children with an `Offset3`.
pub fn carry3(mut cx: Ctx, mut transform: Store<Transform3>, offset: Store<Offset3>, links: Links)
```

## `between.blood`: What moves in steps, shown between two of them

```blood
/// A component that the picture shows between two steps. The world's derive knows the four that there are.
pub trait Moves {
    /// One to copy into.
    fn blank() -> Self
    /// Copies what moves of `x` into `into`, in the memory that is there.
    fn note(mut into: Self, x: Self)
    /// Whether nothing moved.
    fn rests(a: Self, b: Self) -> bool
    /// How far it went, for `judge`.
    fn way(a: Self, b: Self) -> math.Vec3 { math.Vec3.ZERO }
    /// Whether a scale changed its sign. Half way it would be a line.
    fn flips(a: Self, b: Self) -> bool { false }
    /// Whether it lives in the plane, where the length of a jump goes by the camera.
    fn is_flat() -> bool { false }
    /// Whether it is a place, on which other things hang. They jump with it.
    fn leads() -> bool { false }
    /// Where something is that was at `child` and hangs on this, after this has gone from `a` to `b`.
    fn carried(a: Self, b: Self, child: math.Vec3) -> math.Vec3 { child }
    /// Whether it turned or grew, so that what hangs on it goes round.
    fn turns(a: Self, b: Self) -> bool { false }
    fn place(x: Self) -> math.Vec3 { math.Vec3.ZERO }
    fn put(mut x: Self, at: math.Vec3) {}
    /// Adds what a tool needs to draw something else where the picture shows this.
    fn tell(mut out: Vec<Shown>, who: Id, truth: Self, shown: Self) {}
    /// Whether only `draw` sees it in between.
    fn is_drawn() -> bool { false }
    fn mix(mut out: Self, a: Self, b: Self, share: f32)
    /// Puts `shown` where `now` is, and `back` puts `now` back to `truth`. What has much to copy swaps the two instead.
    fn show(mut now: Self, mut shown: Self) { Moves.note(mut now, shown) }
    fn back(mut now: Self, mut shown: Self, truth: Self) { Moves.note(mut now, truth) }
    /// Finds the numbers in `now` that are not what was `put` there. The way of each begins and ends where it is now. The
    /// answer has a bit for each.
    fn take(mut a: Self, mut b: Self, put: Self, now: Self) -> u32
    /// `take`, where `b` is what was put there.
    fn agree(mut a: Self, mut b: Self, now: Self)
    /// What number `n` is called, and how far it is from `a` to `b`.
    fn name(n: u32) -> str { "" }
    fn apart(a: Self, b: Self, n: u32) -> f32 { 0.0 }
}

/// Where something is, and where the picture shows it.
@derive(Copy)
pub struct Shown {
    // private state
}

/// How something went in the last steps, to tell a jump from a way: see `judge`. Squares of lengths.
@derive(Copy, Dump)
pub struct Pace {
    // private state
}

/// That of something that rests.
pub fn Pace.new() -> Pace

/// One of these rounds. The world hands it to each store of something that moves.
pub struct Between {
    // private state
}

/// Whether a step comes next that the pictures after it show in between. A package that draws from numbers of its own notes now
/// where its things are.
pub fn Between.begins(x: Between) -> bool

/// Whether that step has just run.
pub fn Between.ends(x: Between) -> bool

/// How much of the last step the picture shows from now on: 0.25 is a quarter of the way through it, and 1.0 is where everything
/// is. `None` when nothing changes about that. `sack.Stepped` keeps it for a package.
pub fn Between.share(x: Between) -> Option<f32>

/// Whether a picture comes next, and a package has to say with `follow2` or `follow3` to which entities its things belong.
pub fn Between.asks(x: Between) -> bool

/// Asks where the picture shows the `Transform2` of `e`, for `carry2`.
pub fn Between.follow2(mut x: Between, e: Id)

/// Asks where the picture shows the `Transform3` of `e`, for `carry3`. Somebody may have both, one for the rules and one for the
/// looks, so a package says which of them it was given.
pub fn Between.follow3(mut x: Between, e: Id)

/// Where the picture shows what is at `t` and belongs to the `Transform2` of `e`: a flame at the place that its torch has given it.
/// It is right after a jump, a turn, a respawn and a shift of the origin. For when `share` has just answered, and `e` is one that
/// was asked for with `follow2`. `t` itself when `e` is not on its way.
pub fn Between.carry2(x: Between, e: Id, t: Transform2) -> Transform2

/// `carry2` for the `Transform3` of `e`, asked for with `follow3`.
pub fn Between.carry3(x: Between, e: Id, t: Transform3) -> Transform3

/// Whether a package's own thing has jumped when it goes by `way` in this step, by the rules for transforms: see `judge`. For
/// what belongs to no entity. `p` is kept from one step to the next. For when the step `ends`.
pub fn Between.is_jump(x: Between, mut p: Pace, way: math.Vec3, flat: bool) -> bool

/// Whether a package has moved its things in the last step. Only then does a picture show them on their way. A game may leave
/// the package out for a while, behind a game over or in a hit-stop, and what stands still has no way.
///
/// The package keeps one, calls `step` when it moves its things, and `look` in the function that `@sack.Part(between: ..)`
/// names. After that `share` is the one that counts.
@derive(Copy)
pub struct Stepped {
    // private state
}

/// One that has not moved yet.
pub fn Stepped.new() -> Stepped

/// The package moves its things in this step.
pub fn Stepped.step(mut s: Stepped)

/// Hears of the step and of the pictures after it.
pub fn Stepped.look(mut s: Stepped, x: Between)

/// Whether they moved in the step that has just run.
pub fn Stepped.has_moved(s: Stepped) -> bool

/// How much of the last step the picture shows of the package's things.
pub fn Stepped.share(s: Stepped) -> f32

/// What was noted goes over to a copy of the world: see `Part.keep`.
pub fn Stepped.keep(mut next: Stepped, old: Stepped)

/// What the context knows of the last step, for the pictures until the next one.
@derive(Copy, Dump)
pub struct LastStep {
    // private state
}

/// Moves everything by `by`, and what the engine knows of the last step too. So nothing has gone anywhere, and the picture
/// goes on evenly. For a large world whose origin moves along with the player, from any hook.
///
/// The camera moves along with `sack.shift_camera`, or it jumps ahead of everything for one step.
pub fn shift2(mut s: Store<Transform2>, by: math.Vec2)

/// `shift2` in 3D. What the cameras look at moves along with `sack.shift_targets`.
pub fn shift3(mut s: Store<Transform3>, by: math.Vec3)

/// `shift3` for what every `Camera3` looks at.
pub fn shift_targets(mut s: Store<Camera3>, by: math.Vec3)

/// `shift2` for `cx.camera` and the cameras of `cx.views`: where each is and where it wants to be. What a film shows moves along.
pub fn shift_camera(mut cx: Ctx, by: math.Vec2)

/// Puts a copy of a run where its last picture shows it. For a tool that draws the picture again, or that draws something
/// on it: between two frames a world has the true places, which are up to a step ahead of the picture. Do this to a copy
/// alone, because nothing puts it back.
pub fn as_shown<G: World>(mut world: G, mut cx: Ctx)

/// Lends a run to whoever draws from it after a frame, with everything where the picture shows it. Then it is back where it is.
/// `share` is that of the picture: see `Scene.share`. `tells` is for `sack.debug_views`: the packages then draw what they know
/// of a thing where the picture shows the thing.
pub fn lend_shown<G: World>(mut world: G, mut cx: Ctx, share: f32, tells: bool, each: (G, Ctx) -> ())

/// The picture of a run that stands still between two frames, with everything where it is and nothing on its way. For a tool
/// that holds a game. A film shows what it showed in the last frame.
pub fn draw_again<G: Game + World>(world: G, cx: Ctx) -> Scene
```

## `edits.blood`: Changing a component from outside

```blood
/// A field of a component of one entity, and what it is to hold.
@derive(Eq, Show)
pub struct Edit {
    pub entity: Id
    /// A resource path instead of an entity component. Use `Edit.of_resource` for a package's inspector command.
    pub resource: str = ""
    /// The component and its field as a dump names them: `Health.left`, or `harm.Health.left` in a world with two
    /// `Health`. A component that is a choice, and has no field, stands alone.
    pub what: str
    /// The value as somebody writes it: `3`, `[1.5,2]`, `true`, `Angry`, or a text without quotes.
    pub value: str
}

/// A recorded command for the editor of a resource such as `fx.stage`. `what` and `value` belong to its package.
pub fn Edit.of_resource(resource: str, what: str, value: str) -> Edit

/// The bytes of one component on their way through the stores of a world, and how that went.
pub struct EditJob {
    // private state
}

/// For a world that must not be changed from outside: says why, in place of a change. See `World.edit`.
pub fn EditJob.refuse(mut x: EditJob, why: str)

/// Whether a world had the component and did what the job says.
pub fn EditJob.is_done(x: EditJob) -> bool

/// Makes the same change in one more world, which holds the same entities, such as the picture of a match.
pub fn EditJob.also<W: World>(mut x: EditJob, mut w: W)

/// Makes a change in a copy of a world, and says why it cannot be made, or nothing. A tool asks this before it promises
/// something. A change of the game itself comes with `FrameIn.edits`, or no recording would know of it.
pub fn edit_fault<W: World>(mut copy: W, e: Edit) -> str

/// A change that somebody could make in the panel of `sack run --inspect`, and that went another way than they meant.
@derive(Eq, Show)
pub struct EditSurprise {
    /// The type with its namespace, `harm.Health`.
    pub component: str
    /// Empty when the component is a choice.
    pub field: str
    /// Both, as a dump names them: `Health.left`.
    pub what: str
    pub value: str
    /// Why it was refused. Empty when the change was made.
    pub why: str = ""
    /// Nobody can change this field at all, whatever they write.
    pub never: bool = false
    /// What the dump shows changed, when that is not this field alone.
    pub changed: Vec<str> = []
}

/// Changes every field of every kind of component that this world has, once, and puts each back. It compares what the dump
/// says, which knows nothing of the bytes. The answer is what went another way.
///
/// That need not be a mistake. A type may refuse a value because it must, and a dump that is written by hand may leave out
/// what changed. So `try_game` does not ask this, and no game has to. The engine asks it about its own components.
pub fn try_edits<W: World>(mut w: W) -> Vec<EditSurprise>

/// What nobody can change from outside in a component, and why.
@derive(Eq, Show)
pub struct EditNote {
    /// The type with its namespace, `harm.Health`.
    pub component: str
    pub text: str
}

/// What `sack run --inspect` cannot change in the components of this world, in plain words, for `sack check`: a choice with
/// values of its own, a value that a type refuses, and a `save` that does not say where its fields are. A dump that shows less
/// than there is has a reason, so nothing is said about it.
pub fn edit_notes<W: World>(mut w: W) -> Vec<EditNote>

/// The members of a JSON object, `{"left":3,"at":[1.0,2.0]}`, or of its inside with a comma in front, which is how
/// a world writes the components of an entity.
pub fn json_members(json: str) -> Vec<(str, str)>
```

## `fields.blood`: One field in the bytes of a component

```blood
/// The types of a world, by name, with their fields or variants in words.
pub struct Types {
    // private state
}

/// The types of a world.
pub fn types_of<W: World>(_w: W) -> Types

/// Whether somebody can change this field: a number, a text, yes or no, a vector, or one of several words.
pub fn Types.opens(t: Types, component: str, field: str) -> bool

/// Why a field cannot hold what somebody typed, or nothing when it can.
pub fn Types.objection(t: Types, component: str, field: str, text: str) -> str
```

## `costs.blood`: What each system costs, in a build that measures

```blood
/// Whether this build measures.
pub const MEASURES: bool = false // sack profile

/// The clock in nanoseconds, and what the thread has allocated until now.
@derive(Copy)
pub struct Reading { pub ns: u64 = 0, pub allocs: u64 = 0, pub bytes: u64 = 0 }

/// What one run of one system took, or of a whole hook.
pub struct Cost {
    /// The function with its namespace: `foes.chase`. Empty for the hook itself, with all its systems. A text
    /// with spaces is something that the engine did for the game.
    pub system: str
    pub stage: Stage
    /// Whether it ran after the hooks, and not in one.
    pub outside: bool = false
    pub ns: u64
    /// How often it asked for memory, and for how many bytes. What other threads ask for is not in it.
    pub allocs: u64
    pub bytes: u64
    /// For a hook: how long the measuring itself took in it. The other numbers are without that.
    pub measuring_ns: u64 = 0
}

/// Lets only the first `n` systems run that are called from now on, and leaves out the others. A tool runs a copy of
/// a frame with one system more each time, and sees which one changed something. It works in a build that measures,
/// and does nothing in any other.
pub fn Ctx.run_first(mut cx: Ctx, n: u64)

/// What every system took since the last call, in the order they ran. Empty in a build that does not measure.
pub fn Ctx.take_costs(mut cx: Ctx) -> Vec<Cost>
```

## `system.blood`: Systems

```blood
/// The hook a system runs in.
@derive(Copy, Eq, Show, Dump)
pub enum Stage { FixedUpdate, Update, LateUpdate, Draw }

/// The hook's name, as a game writes it.
pub fn Stage.name(s: Stage) -> str

/// One system, as its signature declares it.
pub struct SystemInfo {
    /// The function's name: `chase`, or `foes.chase` when another module's `chase` runs too.
    pub name: str
    /// The function with its namespace: `foes.chase`.
    pub path: str
    /// The function's doc comment.
    pub doc: str
    pub stage: Stage
    /// The component and resource types it takes by read borrow.
    pub reads: Vec<str>
    /// The component and resource types it takes by `mut`.
    pub writes: Vec<str>
    /// The kinds of entity it can spawn: those whose `sack.Spawns` queue it takes by `mut`.
    pub spawns: Vec<str>
    /// The types of event it can send: those whose `sack.Events` it takes by `mut`.
    pub sends: Vec<str> = []
}

/// Runs the systems a hook names, in the order the hook names them. The design tool switches it
/// to listing, and then each call to a system's twin records the system without running it.
pub struct Schedule {
    // private state
}

/// The number of the hook that runs now. `None` outside of one, as in a test that calls a module by hand. Each such
/// call is a step of its own. A module that must run once in a hook sees by it that it runs a second time.
pub fn Schedule.hook(s: Schedule) -> Option<u64>

/// True when `cond` is. While the design tool is listing, a gate says yes and, in another run of the
/// hook, no. So the systems behind it stay in the design table, and so do those behind an `else`.
pub fn Schedule.when(mut s: Schedule, cond: bool) -> bool

/// A function with `@derive(sack.Unbound)` gains a twin, `Unbound_for_<name>`, that takes a
/// `mut sack.Schedule` and then the function's own parameters. A hook calls the twin:
///
/// `Unbound_for_glide(mut cx.run, mut w.spot, w.drift)`
///
/// This is for a system that no world is named for. The engine's built-in systems have plain calls
/// such as `sack.move2(mut cx, mut w.transform, w.velocity)`. A game's systems and a
/// module's use a trait of their own, and then a hook does not repeat their parameters: see
/// `sack.derive_wired`. There a game can also lend a module what only its world has. To kill, a module
/// needs only `mut kills: sack.Kills`.
///
/// The twin runs the system. It is also how the design table learns the system exists, which hook
/// runs it, in which order, and what it reads, writes, spawns and sends. A `sack.Spawns` queue taken
/// by `mut` is a spawn, `sack.Events` taken by `mut` are sent, any other parameter taken by `mut` is a
/// write, and the rest are reads, so the table states what the compiler enforces.
@deriver(sack.derive_unbound, uses: [sack.Schedule])
pub trait Unbound {
    fn system(probe: Option<Self>)
}

/// Implementation detail for the engine's Ctx calls. A private `raw_name` gains a scheduled twin
/// that records `name`, preserving the system names used by inspectors and profiles.
@deriver(sack.derive_engine_system, uses: [sack.Schedule])
pub trait EngineSystem {
    fn system(probe: Option<Self>)
}

pub fn derive_unbound(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }

/// Emits the engine's scheduled implementation with its original system name.
pub fn derive_engine_system(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }

/// Derives a game's systems. The game declares one trait that names its world:
///
/// `@deriver(sack.derive_wired) pub trait System { fn run(mut w: Swarm, mut cx: sack.Ctx) }`
///
/// A function with `@derive(System)` then gains a twin, `System_for_<name>`, that takes the world and
/// the context and hands the system its parameters. A hook calls the twin:
/// `System_for_chase(mut w, mut cx)`.
///
/// Each parameter is the field of the world, of a part in it or of `sack.Ctx` that has its type. When
/// none has it, it is the field of `cx.scene` that does, such as `sack.Ui`. When several fields have
/// the type, the parameter's name says which. When two parts use one name for them, the parameter
/// spells the path: `harm_total` is `w.harm.total`. A parameter of the world's own type is the whole
/// world.
///
/// The twin takes the world by `mut` only when the system changes something in it. A system that only
/// reads the world is called with a plain `w`, also from `draw`.
///
/// A library does not know the game's world. A module's trait names its `sack.Part` in the world's
/// place, `fn run(mut w: Part, mut cx: sack.Ctx)`, and the game's hook passes the part:
/// `moving.System_for_drift(mut w.moving, mut cx)`.
///
/// Most modules need the places of things too, and those are in the game's world. The trait then says what
/// the game lends, between the part and the context:
///
/// `fn run(mut w: Part, mut at: sack.Store<sack.Transform2>, mut cx: sack.Ctx)`
///
/// A system takes it by its type like everything else, and every twin has the same parameters:
/// `loot.System_for_pick_up(mut w.loot, mut w.transform, mut cx)`. A value that the system only reads is
/// passed without `mut`. A module that serves many worlds, with different things to lend, uses
/// `sack.Unbound`.
pub fn derive_wired(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `components.blood`: Components and systems the engine brings

```blood
/// Where a 2D thing is and which way it faces.
@derive(Copy, Component)
pub struct Transform2 {
    pub pos: math.Vec2 = math.Vec2.ZERO
    pub rotation: f32 = 0.0
}

pub fn Transform2.at(pos: math.Vec2) -> Transform2

/// How fast a 2D thing moves, in units a second. This line in `fixed_update` applies it:
///
/// `sack.move2(mut cx, mut w.transform, w.velocity)`
///
/// In 3D that is `Velocity3` with `move3`.
@derive(Copy, Component)
pub struct Velocity2 {
    pub linear: math.Vec2 = math.Vec2.ZERO
}

/// What a 2D thing collides as, centred on its transform. `sack.touching` finds who meets whom. In 3D the package
/// `phys3` does this, with a `phys3.Collider` beside a `phys3.Body`, and things push each other there.
@derive(Copy, Component)
pub struct Collider2 {
    pub half: math.Vec2
    pub round: bool
}

pub fn Collider2.circle(radius: f32) -> Collider2

/// An upright box in whole sizes, like `Shape2.rect`.
pub fn Collider2.rect(width: f32, height: f32) -> Collider2

/// The image a 2D thing is drawn with.
@derive(Component)
pub struct Sprite {
    pub image: Image
    pub color: Color = Color.WHITE
    /// Higher draws on top.
    pub layer: i32 = 0
    /// The part of the image that shows, such as one frame of a sheet.
    pub area: Area = Area {}
    /// 1 is one pixel a world unit. A negative number mirrors it. In a game in metres write how many pixels make a metre:
    /// `scale: sack.pixels(48.0)` shows a picture of 48 pixels one metre wide.
    pub scale: math.Vec2 = math.Vec2.ONE
    /// How it is laid over what is behind it: `.Add` for fire and sparks, `.Multiply` for shadows and filters.
    pub blend: Blend = Blend.Cover
    /// It throws a shadow in the light of lamps, where its picture covers at least half. In 2D nothing has a height, so the engine
    /// cannot know which of two things stands up and which lies on the ground: a wall casts, and a floor does not.
    pub casts: bool = false
    /// It shows its own colours in the dark, as a lit window or an eye does. By itself it lights nothing around it.
    pub glows: bool = false
    /// A flash, an outline, or another effect. See `Paint`.
    pub paint: Paint = Paint.Plain
}

/// The `Sprite.scale` with which so many pixels are one metre. It may stand in the default of a field, where a division may
/// not. With a number that is not above 0 the picture has one pixel a metre.
pub fn pixels(per_metre: f32) -> math.Vec2

/// Where a 3D thing is, how it is turned and how big it is. `+Y` is up. One that is not turned faces along `+Z`, as a
/// model from a glTF file and a character of `anim` do.
@derive(Copy, Component)
pub struct Transform3 {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
    pub scale: f32 = 1.0
}

pub fn Transform3.at(pos: math.Vec3) -> Transform3

/// The way it faces, 1 metre long: `t.pos = t.pos.add(t.forward().scale(speed * time.dt))`. `look_at` turns it.
pub fn Transform3.forward(t: Transform3) -> math.Vec3

/// The way to its right hand, 1 metre long. For a thing that is not turned that is `-X`, since it looks towards you.
pub fn Transform3.right(t: Transform3) -> math.Vec3

/// The way to its upper side, 1 metre long.
pub fn Transform3.up(t: Transform3) -> math.Vec3

/// Turns it so that it faces a place, and stays upright: `t.look_at(goal)`. When the place is straight above or below, it
/// leans back or forward and keeps the way it was turned. At its own place nothing changes. A walker that should not lean
/// takes a goal at its own height: `t.look_at(math.Vec3.new(goal.x, t.pos.y, goal.z))`.
pub fn Transform3.look_at(mut t: Transform3, goal: math.Vec3)

/// Where a place on the thing is in the world: a camera 2 metres above and 5 behind stands at
/// `t.to_world(math.Vec3.new(0.0, 2.0, -5.0))`.
pub fn Transform3.to_world(t: Transform3, p: math.Vec3) -> math.Vec3

/// Where a place in the world is, seen from the thing: `z` in front of it, `y` above it and `-x` to its right.
pub fn Transform3.to_local(t: Transform3, p: math.Vec3) -> math.Vec3

/// How fast a 3D thing moves, in metres a second. This line in `fixed_update` applies it:
///
/// `sack.move3(mut cx, mut w.transform, w.velocity)`
///
/// For things that fall, push and stop at walls, take the package `phys3`: a `phys3.Body` has a velocity of its own.
@derive(Copy, Component)
pub struct Velocity3 {
    pub linear: math.Vec3 = math.Vec3.ZERO
}

/// Models that every game has, 1 metre large and with their middle at the origin. `GROUND` is a square
/// of 200 metres that faces up. They need no file. A door or a wall is a box with a `stretch`, which is then its sides
/// in metres: `sack.Mesh { model: sack.BOX, stretch: math.Vec3.new(1.0, 2.2, 0.1) }`.
pub const BOX: Model = Model { path: "sack/box" }
pub const BALL: Model = Model { path: "sack/ball" }
pub const GROUND: Model = Model { path: "sack/ground" }

/// The joints that bend a model: three rows for each. A game copies them from what animates it.
@derive(Saved)
pub struct Joints {
    pub rows: Vec<math.Vec4> = []
    /// Which skeleton they are for: `assets.Bones.mark`, or any other number that the model has too. A file can change while
    /// the game runs, and the picture then waits until model and pose are for the same bones. 0 fits every model.
    pub of: u64 = 0
}

/// The model a 3D thing is drawn with.
@derive(Component)
pub struct Mesh {
    pub model: Model
    pub color: Color = Color.WHITE
    /// Where the model's centre is from the entity's origin, before `Transform3` turns and scales it.
    /// Measured in entity-local units, independently of `stretch`: a four-metre crown can have `offset: math.Vec3.Y.scale(2.0)`.
    /// This changes the picture and its bounds, not the entity, its children or its colliders.
    pub offset: math.Vec3 = math.Vec3.ZERO
    /// How often as wide, as high and as deep as the model it is drawn, before `Transform3` turns it. A number below 0
    /// mirrors: `stretch: math.Vec3.new(-1.0, 1.0, 1.0)` makes a right shoe of a left one.
    pub stretch: math.Vec3 = math.Vec3.ONE
    /// This player does not see it: `hidden_from: .Some(me)` on the head and the body in a game in first person. Their shadow and their mirror
    /// image stay, and everybody else sees them. In one picture that several players share nothing is hidden.
    pub hidden_from: Option<Player> = .None
    /// Empty shows a model with joints in its rest pose.
    pub joints: Joints = Joints {}
}

/// What kind of light it is. The numbers that only one kind has are in that kind, in metres. All but a sun
/// are lamps: they stand at their transform, and their light ends at `Light.range`.
///
/// With `engine/light` a ball, a tube and a panel light as softly as their size says. Without it they light from their
/// middle, and a panel still only to its front.
@derive(Copy, Eq, Show, Dump)
pub enum LightForm {
    /// Shines all around from one place.
    Point
    /// Shines the way its transform faces, `+Z`, and opens `cone` degrees wide.
    Spot { cone: f32 }
    /// A glowing ball, such as a round bulb.
    Ball { radius: f32 }
    /// A glowing tube along `X`.
    Tube { length: f32, radius: f32 }
    /// A flat panel, `width` along `X` and `height` along `Y`. It shines along `+Z` and is dark behind.
    Panel { width: f32, height: f32 }
    /// Shines along `+Z` from very far away, on everything alike. It has no place and no range.
    Sun
}

/// A light: a point that shines all around, unless `form` says otherwise.
///
/// ```
/// sack.Light { intensity: 30.0, form: .Spot { cone: 36.0 } }
/// ```
///
/// `intensity` is lux for a sun and candela for a lamp. A white wall that faces a sun of intensity 3 looks almost white.
/// A lamp of intensity 3 does the same from 1 metre away, and a quarter of it from 2. `Light.lamp`, `Light.sunlight` and
/// their neighbours make lights by name.
@derive(Copy, Component)
pub struct Light {
    pub form: LightForm = LightForm.Point
    pub color: Color = Color.WHITE
    pub intensity: f32 = 1.0
    /// Metres from a lamp to where its light ends. At 10 metres an intensity of 3 leaves less than one
    /// hundredth of white. Short ranges make many lamps cheap. A sun has none.
    pub range: f32 = 10.0
}

/// A perspective camera. The picture is seen from its entity's place, looking at `target`. How the entity is turned does
/// not count. To look the way it faces, set `target` to `t.pos.add(t.forward())`.
@derive(Copy, Component)
pub struct Camera3 {
    pub target: math.Vec3 = math.Vec3.ZERO
    /// Vertical field of view in degrees.
    pub fov: f32 = 60.0
    /// Keeps the authored width below this aspect. 0 keeps the vertical angle fixed.
    pub frame_aspect: f32 = FRAME_ASPECT
    /// The widest vertical angle automatic window framing may choose. 180 keeps the whole authored width.
    pub frame_limit: f32 = 100.0
    /// In whose part of the window it shows, once players have parts of their own: see `sack.Views`.
    pub player: Player = Player {}
}

/// A number that names this entity and no later one, for `Draw3.key`.
pub fn Id.key(e: Id) -> u64

/// Moves everything that has a velocity by one step.
/// Try: sack.move2(mut cx, mut w.transform, w.velocity)
pub fn move2(mut cx: Ctx, mut transform: Store<Transform2>, velocity: Store<Velocity2>)

/// Moves every 3D thing that has a velocity by one step.
/// Try: sack.move3(mut cx, mut w.transform, w.velocity)
pub fn move3(mut cx: Ctx, mut transform: Store<Transform3>, velocity: Store<Velocity3>)

/// Draws every entity that has a transform and a sprite.
pub fn draw_sprites(mut cx: Ctx, transform: Store<Transform2>, sprite: Store<Sprite>)

/// Draws every entity that has a 3D transform and a mesh.
pub fn draw_meshes(mut cx: Ctx, transform: Store<Transform3>, mesh: Store<Mesh>)

/// Puts every light in the picture.
pub fn draw_lights(mut cx: Ctx, transform: Store<Transform3>, light: Store<Light>)

/// Shows the 3D picture through the first camera. When players have parts of the window, each part shows what the first `Camera3` of its player
/// sees.
pub fn look_through(mut cx: Ctx, transform: Store<Transform3>, camera: Store<Camera3>)
```

## `collide.blood`: Shapes and collision queries

```blood
/// A circle or an upright box, placed in the world.
@derive(Copy, Eq)
pub struct Shape2 {
    pub pos: math.Vec2
    /// Half the size of the box around it. A circle's radius, twice.
    pub half: math.Vec2
    pub round: bool
}

pub fn Shape2.circle(pos: math.Vec2, radius: f32) -> Shape2

/// An upright box with its middle at `pos`, in whole sizes: `sack.Shape2.rect(t.pos, 40.0, 10.0)`.
pub fn Shape2.rect(pos: math.Vec2, width: f32, height: f32) -> Shape2
pub fn Shape2.touches(a: Shape2, b: Shape2) -> bool

/// Two entities that touch. `a` has the first component asked for and `b` the second, so a
/// system knows what each one is without asking.
@derive(Copy, Eq, Show)
pub struct Touch {
    pub a: Id
    pub b: Id
}

/// Every touching pair of an entity with an `A` and an entity with a `B`, ordered by `a`'s place
/// in its store, then `b`'s. Only living entities with a transform and a collider count.
/// Near-linear in the store sizes.
///
/// It makes its working memory anew each time. A system that asks in every step can keep it in the
/// world: see `sack.TouchFinder`.
pub fn touching<A, B>(ids: Entities, transform: Store<Transform2>, collider: Store<Collider2>, a: Store<A>, b: Store<B>) -> Vec<Touch>

/// The first living entity with a `B` that touches `e`.
pub fn first_touching<B>(ids: Entities, transform: Store<Transform2>, collider: Store<Collider2>, e: Id, b: Store<B>) -> Option<Id>

/// `sack.touching` with its working memory kept, so that a system that asks in every step allocates
/// nothing once the game is warm. The world or a part holds it as a resource:
///
/// `pub finder: sack.TouchFinder = sack.TouchFinder.new()`
///
/// and a system takes it by `mut`:
///
/// `for t in finder.touching(ids, transform, collider, shot, enemy) { kills.add(t.b) }`
///
/// Nothing in it is state, so a dump and a snapshot leave out what it holds.
pub struct TouchFinder {
    // private state
}

pub fn TouchFinder.new() -> TouchFinder

/// What `sack.touching` answers. The pairs are there until the next question.
pub fn TouchFinder.touching<A, B>(mut f: TouchFinder, ids: Entities, transform: Store<Transform2>, collider: Store<Collider2>, a: Store<A>, b: Store<B>) -> [Touch]
```

## `game.blood`: The contract, the context, and the frame

```blood
/// A game: a world type and the hooks that run its systems.
///
/// A hook is a list of systems, top to bottom in the order they run. The game's own are called as
/// `System_for_chase(mut w, mut cx)`, which `sack.derive_wired` explains. The engine's are called with
/// their arguments: `sack.move2(mut cx, mut w.transform, w.velocity)`.
///
/// A run is a function of its seed, its saves and its input: the same build gives the same state, byte
/// for byte, on the same kind of processor. Two checks hold that up. A hook cannot declare `needs`, so a
/// system that asks for the clock, a file, the network, chance or a task does not compile. A few
/// functions of Blood read a clock or a counter without asking, such as `std.perf.now_ns`.
/// `sack check` finds a hook that can reach one, and names the line.
pub trait Game {
    /// Builds the world once.
    fn start(mut cx: Ctx) -> Self

    /// Gameplay. Runs 0 or more times a frame, always covering 1/60 s. Skipped while paused. Use it for
    /// everything that `heavy_update` is not for.
    fn fixed_update(mut w: Self, mut cx: Ctx) {}

    /// The rest of the same step, right after `fixed_update`. Use it for physics with a thousand bodies or more,
    /// and for what has to come after that physics in the same step:
    ///
    /// ```blood
    /// fn heavy_update(mut w: Town, mut cx: sack.Ctx, heavy: (mut Town) -> ()) {
    ///     phys3.begin_step(mut w.phys, w.transform, mut cx)
    ///     heavy(mut w)
    ///     phys3.end_step(mut w.phys, mut w.transform, mut cx)
    /// }
    /// ```
    ///
    /// The two are one hook in two parts. What the first queues, such as a spawn or an event, takes effect
    /// after the second. `phys3.step` goes out of `fixed_update` then, or everything moves twice.
    ///
    /// All the work is done when `heavy(mut w)` returns, so what comes after it can ask the space for a ray or
    /// give a body a kick. Before `end_step` it may use that space and nothing else, because `end_step` writes over
    /// the components. `cx.problems` names whoever writes there.
    /// In a window all threads do the work together. In a test and in a network session one thread does it. The
    /// hook cannot tell which, and both end in the same state: `sack.same_on_threads` tests that.
    ///
    /// Each thread works on an empty world of its own. That has the default value of each field, and a copy of a field without
    /// one as `start` left it. So give a large thing, such as a map, a small default, and fill it in `start`.
    fn heavy_update(mut w: Self, mut cx: Ctx, heavy: (mut Self) -> ()) {}

    /// Once a frame, also while paused: menus and pause, and what has to answer the player at once, such as a camera that
    /// turns with the mouse.
    ///
    /// From here to `draw` every transform is where the picture shows it, on its way through the last step: see
    /// `Window.smooth`. So a camera that follows somebody here does not shake, and a name over a head stands over it. What you
    /// write here is where things are, and the next step starts from it. What decides the game belongs in `fixed_update`,
    /// which sees the true places.
    ///
    /// Two things keep their true places, up to one step ahead of the picture. The bodies in a physics space do, so ask the
    /// space in `fixed_update` what a click hits. And whatever you write back as you have read it does. To stop a thing where
    /// the player sees it, keep the place and write it in the next `fixed_update`.
    fn update(mut w: Self, mut cx: Ctx) {}

    /// Once a frame, after the engine has moved the camera.
    fn late_update(mut w: Self, mut cx: Ctx) {}

    /// Fills `cx.scene`. It gets the world read-only, so drawing cannot change the game. What a system
    /// here adds to `cx.kills` does nothing, and `sack.try_game` names it.
    fn draw(w: Self, mut cx: Ctx) {}
}

/// The engine's resources. A system takes the ones it needs: `time: sack.Time`, `mut rng: sack.Rng`.
pub struct Ctx {
    /// The host may prepare new letter fields over several pictures. Presentation only: omitted
    /// from snapshots and recordings. Public so existing `Ctx {}` construction remains valid.
    pub live_picture: bool = false
    pub time: Time = Time {}
    pub input: Input = Input {}
    pub audio: Audio = Audio {}
    pub save: Save = Save {}
    pub window: Window = Window {}
    pub haptics: Haptics = Haptics {}
    /// Files from the asset folder, read while the game runs.
    pub files: Files = Files {}
    pub camera: Camera2 = Camera2 {}
    /// Who has a part of the window of their own, and the camera of each. See `views.blood`.
    pub views: Views = Views {}
    /// How many units of a flat world are a metre. Say it once, in `start`: `cx.unit = 32.0` in a game that counts in pixels and whose
    /// tiles of 32 pixels are a metre. The range and the strength of lamps go by it. `phys2.Config.unit` has to be the same number.
    pub unit: f32 = 1.0
    pub rng: Rng = Rng {}
    /// What dies when the running hook returns. A module kills through it, because the world alone
    /// has the `sack.Entities`.
    pub kills: Kills = Kills {}
    /// Where a package says what it refused, so that the host can print it.
    pub problems: Problems = Problems {}
    /// Where any system draws lines and words into the world, to see what it does. No game depends on it.
    pub debug: Debug = Debug {}
    /// The picture of this frame. Systems in `draw` fill it.
    pub scene: Scene = Scene {}
    /// What the UIs of this frame show, for a test: see `t.click` and `t.shows`.
    pub on_screen: OnScreen = OnScreen {}
    /// Goes in with `cx.wish`, and comes out as `cx.scene.wishes` in `draw`.
    pub wished: Wished = Wished {}
    /// What is read aloud for a player who wants that: `cx.speech.say("Ten seconds left")`. See `aloud.blood`.
    pub speech: Speech = Speech {}
    /// The memory of an earlier picture, for the next one. See `Ctx.recycle`.
    pub spare: Spare = Spare {}
    /// What the engine needs for the pictures between two steps.
    pub last: LastStep = LastStep {}
    /// Runs the systems a hook names. An engine system's twin takes it first. A hook puts systems
    /// behind a condition with `if cx.run.when(..)`.
    pub run: Schedule = Schedule {}
    /// The engine-owned opening hold, present only for a world with a marked resource or part.
    pub opening: Opening = Opening {}
}

/// The engine-owned opening hold. Its fields are private; a page reports itself through `Ctx.opening_shown`.
pub struct Opening {
    // private state
}

/// A resource marked `@sack.World(opens_paused: true)` calls this from its show function. It confirms that somebody
/// shows the opening page, and releases the initial hold when that page lets gameplay run. Later pauses use `time.paused`.
pub fn Ctx.opening_shown(mut cx: Ctx, paused: bool)

/// Memory of a picture that is no longer shown. It has a type of its own, so that a system's `Scene` can
/// only be `cx.scene`.
pub struct Spare {
    // private state
}

/// Whether only the picture's new letters may arrive in later frames. This is a painter's policy;
/// measurement and input stay exact, and recordings and state dumps do not contain it.
pub fn Ctx.is_live_picture(cx: Ctx) -> bool

/// Hands back a picture that is no longer shown, and leaves it empty. The next frame draws into its
/// memory, so a warm frame allocates nothing. Whoever calls `advance` may do this before the call.
/// Nothing in a game depends on it.
pub fn Ctx.recycle(mut cx: Ctx, mut old: Scene)

/// What the outside world did since the last frame.
pub struct FrameIn {
    /// Fits 3D cameras to the whole window when it is narrower than their authored frame. Exact/offscreen runs leave it false.
    pub fit_window: bool = false
    /// Presentation only. Live hosts prepare new letters gradually. It is not recorded, and never
    /// changes text measurement, UI input, or the state that is saved. Exact runs leave it false.
    pub live_picture: bool = false
    pub elapsed_ns: u64 = TICK_NS
    pub events: Vec<InputEvent> = []
    /// The size of the picture in pixels.
    pub view: math.Vec2 = math.Vec2 { x: 1280.0, y: 720.0 }
    /// Pixels in one point.
    pub scale: f32 = 1.0
    /// The window's new size in points, when the player or the system changed it.
    pub resized: Option<math.Vec2> = .None
    /// Files that a system asked for in an earlier frame.
    pub files: Vec<File> = []
    /// The player closes the window. The game hears of it, and this frame is the last one.
    pub closed: bool = false
    /// The run ends after this frame, and the game does not hear of it: a recording is over, or the frames that somebody
    /// asked for.
    pub ends: bool = false
    /// Asks for `FrameOut.snapshot`, the live state dump.
    pub snapshot: bool = false
    /// Components that somebody changes who looks into the game.
    pub edits: Vec<Edit> = []
    /// The packages that show what they know: see `sack.debug_views`. The game hears nothing of it.
    pub show: Vec<str> = []
    /// The program shows files in their new form when they change: see `Files.is_watched`.
    pub watch: bool = false
    /// How far the host is with the picture that a loading page waits for: see `Files.await_picture`. `.None` from a host that
    /// shows no pictures, or whose runs have to repeat exactly.
    pub picture: Option<Arriving> = .None
}

/// What one frame asks of the outside world.
pub struct FrameOut {
    pub scene: Scene
    pub cues: Vec<Cue>
    /// Finished sound: interleaved stereo at `SAMPLE_RATE`.
    pub samples: Vec<f32>
    /// What of `samples` is music and speech, or empty when there is none. `HeardAs` makes each as loud as the player wishes.
    pub music: Vec<f32> = []
    pub speech: Vec<f32> = []
    pub rumbles: Vec<Rumble>
    /// What the game wants to be read aloud: see `Reader`.
    pub spoken: Spoken = Spoken {}
    /// Descriptions from mixers. Short sound cues carry theirs in `Sound.caption`.
    pub captioned: Vec<SoundCaption> = []
    pub saves: Vec<SaveEntry>
    /// Files to read. Each answer goes into a later `FrameIn.files`.
    pub wants: Vec<FileWant>
    /// What a loading page waits for. `Awaited` is the host's part of that.
    pub awaits: Awaits = Awaits.Nobody
    pub snapshot: Option<str>
    /// What went wrong for the first time in this frame.
    pub problems: Vec<Problem> = []
    /// The fields of the world with a job that this frame had to wait for: see `Jobs`.
    pub waited: Vec<str> = []
    /// What the systems have drawn with `cx.debug`, and what the packages show for `FrameIn.show`. `sack.draw_marks` puts
    /// them into the picture.
    pub marks: Vec<DebugMark> = []
    /// What each system took, in a build that measures. `sack.run_with` fills it in.
    pub costs: Vec<Cost> = []
    /// How many entities there are. A build that measures counts them once a second and in the last frame, and it is 0 in all
    /// others.
    pub things: u64 = 0
    /// How many fixed steps the game has run. Sixty are a second of it, and a pause has none.
    pub tick: u64 = 0
    /// Whether fixed steps can run: the game is neither paused nor away.
    pub running: bool = true
    /// The game ends with this frame.
    pub last: bool = false
}

/// Runs the fixed step `tick` alone: the events and states of the step are set out, `fixed_update` and
/// `heavy_update` run, and what they queued takes effect. `advance` calls it for each step of a frame. A network session
/// calls it to run a step again.
pub fn fixed_step<G: Game + World>(mut world: G, mut cx: Ctx, tick: u64)

/// Runs one frame: input, fixed steps, update, the camera, late update, draw.
///
/// What a system queues takes effect when the running hook returns. Entities it spawned arrive, the
/// ones it killed lose their components, its events can be read, and the state it asked for begins.
/// Whatever a test queued between two frames takes effect before the first hook.
pub fn advance<G: Game + World>(mut world: G, mut cx: Ctx, input: FrameIn) -> FrameOut

/// `advance`, with the heavy work and the new `Jobs` of the game on every thread that `std.tasks.Tasks` gives. `desks` is memory
/// for the next frame. It ends in the same state as `advance`. All of it is done when it returns: only `run` lets a job go on
/// beside the frames.
pub fn advance_together<G: Game + World + std.Portable + std.Shareable + std.Storable>(mut world: G, mut cx: Ctx, input: FrameIn, mut desks: Vec<G>) -> FrameOut needs { std.tasks.Tasks }

/// The live state dump: every entity with its component values, the resources, and the engine
/// state a replay depends on.
pub fn dump<G: World>(world: G, cx: Ctx) -> str
```

## `design.blood`: The design tool

```blood
/// A game's design: its components, its kinds, its events, its resources, and its systems in the order
/// they run.
pub struct Design {
    /// The world type's name. A system that lists it reads or writes every component.
    pub world: str
    pub components: Vec<ComponentInfo>
    pub kinds: Vec<KindInfo>
    pub events: Vec<ComponentInfo>
    pub resources: Vec<ComponentInfo>
    pub systems: Vec<SystemInfo>
    /// The hooks with so many gates inside each other that not every way through them was followed. A
    /// table with such a hook may lack systems, and says so.
    pub cut_short: Vec<Stage> = []
}

/// Reads the design from the code: `sack.design<Swarm>()`.
///
/// The components, kinds, events and resources come from the world's derive. The systems come from calling
/// each hook on a fresh world with the schedule set to listing, so every call to a system's
/// twin records the system and runs nothing. Nothing in the result is written by hand, so it cannot
/// drift from the code.
///
/// A hook is called again for each gate, with that gate shut, so an `else` after `on_enter`, `while_in`,
/// `on_exit` or `when` is listed too. A plain `if` on something in the world is not a gate, and what it
/// hides on a fresh world is not listed: write `cx.run.when(..)`. `sack.try_game` names a system that ran
/// and is not in the design, and `sack check` names a system that no hook calls.
pub fn design<G: Game + World>() -> Design

/// What the named system takes by read borrow. Empty when no hook calls it.
pub fn Design.reads(d: Design, system: str) -> Vec<str>

/// What the named system takes by `mut`. Empty when no hook calls it.
pub fn Design.writes(d: Design, system: str) -> Vec<str>

/// The kinds of entity the named system can spawn. Empty when no hook calls it.
pub fn Design.spawns(d: Design, system: str) -> Vec<str>

/// The types of event the named system can send. Empty when no hook calls it.
pub fn Design.sends(d: Design, system: str) -> Vec<str>

/// The systems one hook runs, in order.
pub fn Design.order(d: Design, stage: Stage) -> Vec<str>

/// The systems that can change this component, in the order they run.
pub fn Design.writers(d: Design, component: str) -> Vec<str>

/// The systems that look at this component without changing it, in the order they run.
pub fn Design.readers(d: Design, component: str) -> Vec<str>

/// The systems that can spawn this kind, in the order they run.
pub fn Design.spawners(d: Design, kind: str) -> Vec<str>

/// The systems that can send this event, in the order they run. `Design.readers` says who listens.
pub fn Design.senders(d: Design, event: str) -> Vec<str>

/// The design table as Markdown: every component, every kind with what it starts with, every
/// resource, and every system with what it reads, writes and spawns, in the order the systems run. A
/// game with events also has a table of them, and a column with what each system sends.
pub fn Design.table(d: Design) -> str

/// One entity: its components and the systems that touch them.
pub struct EntityView {
    pub entity: Id
    /// The components it has now, in the order the world declares them.
    pub components: Vec<str>
    /// Every system that reads or writes one of them, in the order the systems run.
    pub systems: Vec<str>
    /// The ones among those that can change it.
    pub writers: Vec<str>
}

/// The entity view: `sack.inspect(t.world, e, design)`.
///
/// A system touches an entity when its signature names one of the entity's component types, or
/// the whole world. That is what the system may reach, which can be more than it does reach.
/// A system that only spawns touches no entity that exists.
pub fn inspect<W: World>(w: W, e: Id, d: Design) -> EntityView

/// The entity view as text: each component with its value and the systems that write and read it.
pub fn EntityView.text<W: World>(v: EntityView, w: W, d: Design) -> str
```

## `dump.blood`: State as JSON, and what a type adds to a snapshot

```blood
/// Writes a value as JSON. A resource derives it: `@derive(sack.Dump)`. `sack.Component` and
/// `sack.Entity` write it for their types.
///
/// The engine owns this trait, so it can implement it for Blood's `math` types. `std.Json`
/// cannot be derived for a struct that holds a `math.Vec2`, and no other package may implement it.
@deriver(sack.derive_dump)
pub trait Dump {
    fn dump(x: Self, mut out: str)
    /// An optional resource editor. Ordinary game loops never call it. A package handles only its own commands.
    fn inspect(mut x: Self, mut q: Inspection) {}

    /// `dump` without the fields that have their default value: see `sack.brief`. Derived with `dump`.
    fn brief(x: Self, mut out: str) { Dump.dump(x, mut out) }

    /// The type's doc comment, for the design table. Derived with `dump`.
    fn about(probe: Option<Self>) -> str { "" }

    /// Writes the value into a snapshot, exactly. Derived with `dump`. An impl that is written by hand
    /// needs `save`, `load` and `shape` beside `dump`. Without them `sack.snapshot` refuses the world, and
    /// names the field. `sack.Saved` shows how to write each in one line.
    fn save(x: Self, mut out: Saver) fails { BadSnapshot } { fail unsaved() }

    /// Reads what `save` wrote.
    fn load(mut from: Loader) -> Self fails { BadSnapshot } { fail unread() }

    /// For a type that holds assets, such as a mixer with its clips. It keeps those of `x`, reads what `save`
    /// wrote about the rest over it, and says `true`. It fails when an asset of the snapshot is not there.
    /// For every other type it reads nothing and says `false`, and then `load` does it all. A derive asks
    /// every field, so a mixer may be anywhere in a struct that is a resource, but not in a `Vec` or an `Option`.
    fn load_over(mut x: Self, mut from: Loader) -> bool fails { BadSnapshot } { false }

    /// Writes the items of a list. Only a type of which a game may have a hundred thousand in one list does it in
    /// another way than one by one. The bytes are the same.
    fn save_all(xs: [Self], mut out: Saver) fails { BadSnapshot } {
        for i in 0..xs.len() { Dump.save(xs[i], mut out) catch { e => fail e.within("[$i]") } }
    }
    /// Reads `n` items as `save_all` wrote them. `None` says to read them one by one.
    fn load_all(mut from: Loader, n: u64) -> Option<Vec<Self>> fails { BadSnapshot } { .None }

    /// Describes the type, so that a snapshot of another build is refused with the name of what changed. The
    /// `?` of an impl that leaves it out makes `sack.snapshot` refuse the world.
    fn shape(probe: Option<Self>, mut out: Shapes) { out.put("?") }
}

/// A type's doc comment: `sack.about_of(w.score)`.
pub fn about_of<T: Dump>(_x: T) -> str

/// A value as JSON text.
pub fn to_json<T: Dump>(x: T) -> str

/// A struct becomes an object of its fields. An enum becomes the name of its variant: `"Point"`. With fields it
/// is an object with that name: `{"Spot":{"cone":0.5}}`, or `{"Wait":[2.0]}` for fields without names.
pub fn derive_dump(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `saved.blood`: Private state in a snapshot

```blood
/// What a `@sack.Saved(..)` in front of a field may say.
pub struct SavedAttrs {
    /// Leaves the field out, and gives it its default value when it is read. The text says why. Only
    /// `@derive(sack.Saved)` looks at it. `@derive(sack.Dump)` writes every field.
    pub skip: str = ""
}

/// Writes a value into a snapshot and reads it back, exactly. `@derive(sack.Saved)` does it for a struct
/// or an enum, with private fields and with payloads. A field that is added later is saved too, without
/// anybody having to remember it.
///
/// A resource whose dump is written by hand uses it like this:
///
/// ```blood
/// @derive(sack.Saved)
/// pub struct Tank { priv level: f32, priv waves: Vec<Wave> }
///
/// impl sack.Dump for Tank {
/// fn dump(x: Tank, mut out: str) { .. }
/// fn save(x: Tank, mut out: sack.Saver) fails { sack.BadSnapshot } { sack.Saved.save(x, mut out)? }
/// fn load(mut from: sack.Loader) -> Tank fails { sack.BadSnapshot } { sack.Saved.load(mut from)? }
/// fn shape(probe: Option<Tank>, mut out: sack.Shapes) { sack.Saved.shape<Tank>(.None, mut out) }
/// }
/// ```
///
/// Every field has `sack.Saved` or `sack.Dump`. Working memory that lasts for one step only is left out
/// with `@sack.Saved(skip: "why")`, and needs a default value.
@deriver(sack.derive_saved, attrs: sack.SavedAttrs)
pub trait Saved {
    fn save(x: Self, mut out: Saver) fails { BadSnapshot }
    fn load(mut from: Loader) -> Self fails { BadSnapshot }
    fn shape(probe: Option<Self>, mut out: Shapes)
    /// See `sack.Dump.save_all`.
    fn save_all(xs: [Self], mut out: Saver) fails { BadSnapshot } {
        for i in 0..xs.len() { Saved.save(xs[i], mut out) catch { e => fail e.within("[$i]") } }
    }
    fn load_all(mut from: Loader, n: u64) -> Option<Vec<Self>> fails { BadSnapshot } { .None }
}

pub fn derive_saved(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `kept.blood`: What a snapshot does with the context

```blood
pub fn derive_kept(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }

/// Asks the host again for every file that is still on its way. Whoever goes on with a run somewhere else needs that, because
/// nobody is left who was asked before.
pub fn Ctx.ask_for_files_again(mut cx: Ctx)
```

## `snapshot.blood`: Snapshots of a run, and the run that goes on from one

```blood
/// Why a snapshot could not be made or read.
pub struct BadSnapshot {
    /// The field it is about, as a path in the world: `harm.health of 3v1.left`. Empty when it is about
    /// the snapshot as a whole.
    pub at: str
    pub why: str
}

/// The whole message: `harm.health of 3v1.left: it ends early`.
pub fn BadSnapshot.text(e: BadSnapshot) -> str

/// The same reason, seen from one level further out: `name` goes before the path. For a `load` that is
/// written by hand.
pub fn BadSnapshot.within(e: BadSnapshot, name: str) -> BadSnapshot

/// Everything the game goes on from: the world with its queues, events and states, and of the context what
/// belongs to the game, such as the time and the random numbers. What belongs to the world around the
/// game, such as held keys, the player's settings and the save data, is not in it. The table in `kept.blood` says it for each field.
///
/// `let saved = sack.snapshot(t.world, t.cx)?`
///
/// Take it between two frames. A run that is restored from it ends exactly as the run that went on, when
/// the player does the same:
///
/// `sack.restore(mut t.world, mut t.cx, saved)?`
///
/// A system cannot do this in the middle of a hook. It asks with `save.keep_run("slot")` and
/// `save.resume_run("slot")`.
///
/// It fails when a type in the world writes `sack.Dump` by hand without `save`, `load` and `shape`, and
/// names the field. `sack.try_game` finds that in a test, before a player does.
pub fn snapshot<G: World>(world: G, cx: Ctx) -> Vec<u8> fails { BadSnapshot }

/// Puts the run back to where `saved` was taken. When it fails, `world` and `cx` stay as they are.
///
/// A button that was down then and is up now is let go: the game sees `released` once. An id that was given
/// out after `saved` was taken means nothing any more.
///
/// The snapshot must be of the same game in the same shape. When a component has gained, lost or changed
/// a field since, the message says which. Assets that the game loaded, such as the clips of a mixer, are
/// not in the snapshot: they stay, and the message says when one is missing.
pub fn restore<G: World>(mut world: G, mut cx: Ctx, saved: [u8]) fails { BadSnapshot }

/// Bytes on their way into a snapshot.
pub struct Saver {
    // private state
}

/// A whole number, in as few bytes as it needs.
pub fn Saver.u64(mut out: Saver, x: u64)

/// The lowest `count` bytes of `x`.
pub fn Saver.fixed(mut out: Saver, x: u64, count: u64)

/// Many numbers side by side, each in 4 bytes, as `Dump` writes them one by one. A delay line of a room has
/// a hundred thousand.
pub fn Saver.f32s(mut out: Saver, xs: [f32])
pub fn Saver.text(mut out: Saver, x: str)

/// Bytes of a form that somebody else defines, with their number in front.
pub fn Saver.bytes(mut out: Saver, xs: [u8])
pub fn Saver.id(mut out: Saver, e: Id)

/// Bytes on their way out of a snapshot. Every read says so when the bytes end too early.
pub struct Loader {
    // private state
}

/// Whether the player of the snapshot goes on at once, with everything as they set it. `sack.try_game` does that,
/// to compare a run with one from its middle. A game says no: the player may have changed the settings since.
///
/// It is for a `load_over` of a type that holds a choice of the player, such as the language of a menu. The type
/// saves the choice, and takes it from the snapshot only when this says yes.
pub fn Loader.same_player(from: Loader) -> bool
pub fn Loader.u64(mut from: Loader) -> u64 fails { BadSnapshot }

/// Reads the next whole number without consuming it, including when the number is cut off.
pub fn Loader.peek_u64(mut from: Loader) -> u64 fails { BadSnapshot }
pub fn Loader.u32(mut from: Loader) -> u32 fails { BadSnapshot }

/// A whole number that is at most `most`.
pub fn Loader.small(mut from: Loader, most: u64) -> u64 fails { BadSnapshot }

/// `Saver.bytes`, read back.
pub fn Loader.bytes(mut from: Loader) -> Vec<u8> fails { BadSnapshot }
pub fn Loader.fixed(mut from: Loader, count: u64) -> u64 fails { BadSnapshot }

/// `Saver.f32s`, read back: `n` numbers.
pub fn Loader.f32s(mut from: Loader, n: u64) -> Vec<f32> fails { BadSnapshot }

/// How many things follow. Bad bytes cannot ask for all memory: more than 16,777,216 things are refused
/// when there are fewer bytes than things.
pub fn Loader.count(mut from: Loader) -> u64 fails { BadSnapshot }
pub fn Loader.text(mut from: Loader) -> str fails { BadSnapshot }
pub fn Loader.id(mut from: Loader) -> Id fails { BadSnapshot }

/// What the types in a world look like, one line for each: `harm.Health = left: u64`.
pub struct Shapes {
    // private state
}

/// Adds text to the type being described.
pub fn Shapes.put(mut s: Shapes, text: str)

/// Names the type `path`. When it is new, what follows describes it, up to `leave`.
pub fn Shapes.enter(mut s: Shapes, path: str) -> bool

/// `enter` for the name that began with `Shapes.name`.
pub fn Shapes.enter_named(mut s: Shapes) -> bool
pub fn Shapes.leave(mut s: Shapes)

/// Every type in a world and how it is saved, one line for each: `harm.Health = left: u64`. A tool reads a value in
/// the bytes of a component with it.
pub fn shape_of_world<W: World>() -> str
pub fn Entities.save(es: Entities, mut out: Saver)
pub fn Entities.load(mut from: Loader) -> Entities fails { BadSnapshot }
pub fn Store.save<T: Dump>(s: Store<T>, field: str, mut out: Saver) fails { BadSnapshot }
pub fn Store.load<T: Dump>(mut s: Store<T>, ids: Entities, field: str, mut from: Loader) fails { BadSnapshot }
pub fn Spawns.save<K: Dump>(q: Spawns<K>, field: str, mut out: Saver) fails { BadSnapshot }
pub fn Spawns.load<K: Dump>(mut q: Spawns<K>, field: str, mut from: Loader) fails { BadSnapshot }
pub fn Events.save<T: Dump>(q: Events<T>, field: str, mut out: Saver) fails { BadSnapshot }
pub fn Events.load<T: Dump>(mut q: Events<T>, field: str, mut from: Loader) fails { BadSnapshot }
pub fn State.save<S: Dump>(s: State<S>, field: str, mut out: Saver) fails { BadSnapshot }
pub fn State.load<S: Dump + std.Clone>(mut s: State<S>, field: str, mut from: Loader) fails { BadSnapshot }
```

## `problems.blood`: What went wrong while a game runs

```blood
/// One thing that went wrong.
@derive(Eq)
pub struct Problem {
    /// The package that says so: `phys2`.
    pub from: str
    /// What was wrong, and what to do about it.
    pub line: str
    /// The fixed step in which it came up first.
    pub tick: u64
}

/// Where a package says what it refused. It is `cx.problems`.
///
/// A package keeps its own list, `x.problems()`, and passes it on at the end of its step function:
///
/// `cx.problems.pass_on("phys2", p.problems())`
///
/// The game does nothing for that. The desktop host prints each line once, `t.problems()` has them in a
/// test, and `sack.try_game` looks at them. A system of the game may write a line of its own with `note`.
///
/// Nothing in a game can read the lines, so no game depends on them. They are in no snapshot. A run that goes
/// back in time and a step that a network session runs again do not say them twice.
pub struct Problems {
    // private state
}

/// An empty list.
pub fn Problems.new() -> Problems

/// The fixed step that runs now, or the last one that ran. A line that is noted now gets this number.
pub fn Problems.tick(p: Problems) -> u64

/// Keeps a line once, with the step it came up in. A package has room for 32. More than that mostly has one
/// cause, and the first lines name it. One more line then says that there is more.
pub fn Problems.note(mut p: Problems, from: str, line: str)

/// Keeps one current line with this package and prefix. The first is announced once; later values
/// replace its text for problems() without adding another historical problem or announcement.
pub fn Problems.latest(mut p: Problems, from: str, prefix: str, line: str)

/// What was missing the last time that a package looked, such as the transform of a body.
///
/// What a hook spawns exists only when the hook has returned, and one system may give an entity a component that a
/// later one completes. So something that is missing is no mistake yet. It is one when it is still missing after the
/// hook:
///
/// ```blood
/// p.owners.absent.look(cx)
/// ..
/// if owners.absent.still(line) { note(mut owners.noted, line) }
/// ```
@derive(Saved)
pub struct Missing {
    // Without a limit, because a later system may complete any number of entities.
    // private state
}

/// The default value of the field.
pub fn Missing.new() -> Missing

/// Begins to look. A package calls it once, before it asks `still`. A second time in one hook changes nothing. A test
/// that calls the package by hand is in no hook, so there each time is a new one.
pub fn Missing.look(mut m: Missing, cx: Ctx)

/// Remembers that something is missing now, and says whether it already was the last time. `line` tells what it is,
/// and so it is what a package notes.
pub fn Missing.still(mut m: Missing, line: str) -> bool

/// Notes every line of a package's own list. Lines that are known already cost a comparison and change
/// nothing, so a step function passes on the whole list each time.
pub fn Problems.pass_on(mut p: Problems, from: str, lines: [str])
```

## `trial.blood`: The one test that every game has

```blood
/// How `sack.try_game` tries a game.
pub struct Trial {
    /// How many frames it plays. 3,600 are a minute of the game, less its pauses, so what a game does late is tried too. That
    /// takes a few seconds at most, but longer with thousands of things that push each other: such a game gives fewer.
    pub frames: u64 = 3600
    /// The seed of the game and of the input.
    pub seed: u64 = 1
    /// Whether the game must go on from a snapshot. Say no while a module in it cannot be saved.
    pub snapshots: bool = true
    /// The asset folder, as in `Headless.files`. With one, the game gets past its loading screen, and a file that it
    /// asks for and that is not there is named.
    pub files: Map<str, Vec<u8>> = Map.new()
    /// How many people play it: the first at the keyboard, and each other one with a gamepad. For a game for several, as in
    /// `sack.try_game<Boats>(players: 4)`.
    pub players: u64 = 1
}

/// Plays the game with random keys, pointer, sticks and frame times, and says what is wrong, one line
/// for each problem and the gravest first. A good game has none, so every game has this test:
///
/// `test "my game holds together" { assert sack.try_game<MyGame>() == "" }`
///
/// A failing `assert` shows the first 200 characters, which are enough for the first line.
/// `blood test --show-output` prints them all.
///
/// It plays the same input twice, and once more from a snapshot in the middle. On a title page it presses Enter first,
/// and in any other pause it tries what ends one. Now and then the window loses the focus for a few frames. It reports when
///
/// - two runs with the same seed and input differ, with the place in the state
/// - the run from the snapshot does not go on like the first, or a field cannot be saved
/// - a component was given to an entity that was not alive, an entity was hung on one that hangs on it,
/// or `draw` asked for a kill, and everything else that a package says in `cx.problems`
/// - a system ran that the design table does not have, because a plain `if` or an early `return` hides it.
///
/// It answers with text and not with a list, because a failing `assert` shows nothing of a list.
///
/// `sack check` proves the first for every path, and names the line. It needs a test that runs the
/// game, and this is one.
pub fn try_game<G: Game + World>(how: Trial = Trial {}) -> str

/// Plays the game twice with the same random input, once on one thread and once on every thread that
/// `std.tasks.Tasks` gives, and says where the two differ. It says nothing when they do not. It is the test
/// of a game with `heavy_update`:
///
/// `test "Town is the same on threads" { provide { std.tasks.PoolTasks } { assert sack.same_on_threads<Town>() == "" } }`
///
/// The test starts threads, so its package needs `.Scheduler` in `caps`, as a game from `sack new` has it, or
/// `test_caps: [.Scheduler]` beside `caps: []`. The hooks of the game still cannot start one.
pub fn same_on_threads<G: Game + World + std.Portable + std.Shareable + std.Storable>(how: Trial = Trial {}) -> str needs { std.tasks.Tasks }

/// Somebody who tries every button, and sometimes looks at another window. `sack.try_game` plays with one, and
/// so does a host that has no player.
pub struct Visitor {
    // private state
}

/// A visitor whose choices follow from the seed.
pub fn Visitor.seeded(seed: u64) -> Visitor

/// What a player might do in one frame. After a while in a pause they press again what began it, and then what else ends
/// one, because a paused game shows few mistakes.
pub fn Visitor.input(mut v: Visitor, paused: bool) -> Vec<InputEvent>
```

## `time.blood`: Time, timers, and chance

```blood
/// One fixed step in nanoseconds: 1/60 s.
pub const TICK_NS: u64 = 16_666_667

/// One fixed step in seconds.
pub const TICK: f32 = 0.016666667

@derive(Copy, Eq, Dump)
pub struct Time {
    /// Seconds this call covers: `TICK` in `fixed_update`, the frame time in `update` and
    /// `late_update`, 0 in `update` while paused.
    pub dt: f32 = 0.0
    /// Like `dt`, and it goes on while the game is paused or away: the real length of the frame in `update` and
    /// `late_update`. For menus and whatever else moves over a game that stands still.
    pub real_dt: f32 = 0.0
    /// Simulated seconds since the start. Stops while paused.
    pub now: f64 = 0.0
    /// Fixed steps so far.
    pub tick: u64 = 0
    /// Frames so far.
    pub frame: u64 = 0
    /// Set it to stop `fixed_update`. `update` and `draw` still run.
    pub paused: bool = false
    /// How fast the whole game runs: 1 is normal, 0.25 is slow motion, 2 is twice as fast, and it stays until it is set again.
    /// Steps of `fixed_update` come less or more often, so physics, effects, animation and timers follow together, and a
    /// recording plays the same. Menus and sounds keep their own pace. From 0 to 4. See `slow` for a moment of it.
    pub speed: f32 = 1.0
    /// How much of the last step the picture shows: at 0.25 everything is a quarter of the way from where it was before that
    /// step. The engine puts transforms and the 2D camera there by itself. What draws from numbers of its own takes this to
    /// blend them. 1 in `fixed_update`, while paused, and in a test that runs whole steps.
    pub share: f32 = 1.0
    // private state
}

/// Slows the whole game down for a moment of real time, and then it goes on at its `speed` by itself. A hit that stops everything
/// for an instant is `cx.time.slow(0.0, 0.08)`, and a last enemy that falls slowly is `cx.time.slow(0.2, 1.5)`.
/// A second call while one runs takes its place. Time in a pause does not count.
pub fn Time.slow(mut t: Time, to: f32, seconds: f32)

/// How fast the game runs at this moment: its `speed`, and `slow` while that lasts.
pub fn Time.pace(t: Time) -> f32

/// A moment in simulated time. It is a value, so nothing has to count it down.
@derive(Copy, Eq, Dump)
pub struct Timer {
    // private state
}

/// A timer that is not running.
pub fn Timer.new() -> Timer

/// A timer that runs for `seconds` from now.
pub fn Timer.lasting(time: Time, seconds: f32) -> Timer

/// Runs for `seconds` from now, rounded up to whole fixed steps.
pub fn Timer.start(mut t: Timer, time: Time, seconds: f32)
pub fn Timer.running(t: Timer, time: Time) -> bool

/// The seconds until it ends, and 0 when it is not running. For a clock on the screen, in whole seconds:
/// `scene.ui.text("${std.f32.ceil(clock.left(time)).to_u64()}")`.
pub fn Timer.left(t: Timer, time: Time) -> f32

/// True at most once per `seconds`: `if held && reload.every(time, 0.15) { fire() }`. A new timer is true at once. To
/// wait first, as an autosave does, call `start` on it in `Game.start`.
pub fn Timer.every(mut t: Timer, time: Time, seconds: f32) -> bool

/// A seeded generator (SplitMix64). `cx.rng` is the only source of chance a game can reach.
@derive(Eq, Dump)
pub struct Rng {
    // private state
}

pub fn Rng.seeded(seed: u64) -> Rng
pub fn Rng.next_u64(mut r: Rng) -> u64

/// A whole number in `0..n`. `n` must not be 0.
pub fn Rng.below(mut r: Rng, n: u64) -> u64

/// A number in `[0, 1)`.
pub fn Rng.unit(mut r: Rng) -> f32
pub fn Rng.range(mut r: Rng, lo: f32, hi: f32) -> f32

/// A place in a circle around the middle, each as likely as any other: `at.add(rng.in_circle(3.0))`.
pub fn Rng.in_circle(mut r: Rng, radius: f32) -> math.Vec2

/// `in_circle` for a ball.
pub fn Rng.in_ball(mut r: Rng, radius: f32) -> math.Vec3

/// True as often as `p` says: `rng.chance(0.3)` in 3 of 10 calls. 0 is never, and 1 is always.
pub fn Rng.chance(mut r: Rng, p: f32) -> bool

/// One of these, each as likely as the others: `rng.pick([Coin.Copper, .Silver, .Gold])`. The list must not be empty.
pub fn Rng.pick<T: std.Clone>(mut r: Rng, from: [T]) -> T
```

## `input.blood`: Keyboard, pointer, and gamepad

```blood
/// Every digital input on every device, so `held`, `pressed` and `released` cover them all.
/// Keys are physical positions named by their US label. Pad buttons follow `PadSouth` = Xbox A.
@derive(Copy, Eq, Ord, Show, Dump, std.Json)
pub enum Button {
    A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z,
    Digit0, Digit1, Digit2, Digit3, Digit4, Digit5, Digit6, Digit7, Digit8, Digit9,
    F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12,
    Space, Enter, Escape, Tab, Backspace, Shift, Control, Alt,
    ArrowUp, ArrowDown, ArrowLeft, ArrowRight,
    MouseLeft, MouseRight, MouseMiddle,
    PadSouth, PadEast, PadWest, PadNorth, PadUp, PadDown, PadLeft, PadRight,
    PadL1, PadR1, PadL2, PadR2, PadL3, PadR3, PadStart, PadSelect,
}

/// Whether it is on a gamepad. The others are keys, and buttons of the mouse.
pub fn Button.is_pad(b: Button) -> bool
@derive(Copy, Eq, Show)
pub enum Side { Left, Right }

/// What a finger on a touch screen just did.
@derive(Copy, Eq, Show)
pub enum TouchPhase { Began, Moved, Ended }

/// What a platform backend or a test script reports. Game code reads `Input` instead.
@derive(Copy, Eq)
pub enum InputEvent {
    Down(Button)
    Up(Button)
    /// Pixels from the top left corner of the view.
    Pointer(math.Vec2)
    /// Pixels the mouse travelled while the cursor is captured. The pointer stays where it is. No window sends it while the cursor
    /// is free, and neither does a test.
    Travel(math.Vec2)
    /// One character of typed text, or 8 for Backspace. Only while `Window.typing` is on.
    Typed(u32)
    /// An input method's uncommitted text. Zero starts an empty composition; following Unicode scalars append to it.
    Composition(u32)
    /// The selected clause in the current composition, in Unicode scalars. Zero length is its caret.
    /// Without this event the caret follows the entire preview, as in older recordings.
    CompositionRange { start: u32, length: u32 }
    /// `finger` tells fingers apart while they touch. `at` counts like `Pointer`.
    Touch { finger: u32, phase: TouchPhase, at: math.Vec2 }
    Scroll(f32)
    Stick { side: Side, value: math.Vec2 }
    /// The window lost focus: everything held is let go.
    FocusLost
    /// The window has the focus again.
    FocusGained
    /// A gamepad was plugged in, or was there at the start.
    PadAdded
    /// A gamepad was unplugged. What was held on it is let go.
    PadRemoved
    /// The events after this one, in the same frame, come from this device. Before the first of these, what a gamepad does
    /// comes from the first one, and everything else from the first keyboard.
    From(Device)
}

/// A finger on the screen.
@derive(Copy, Eq, Dump)
pub struct Finger {
    pub id: u32
    /// Where it is, in view pixels.
    pub at: math.Vec2
    /// Where it first touched.
    pub from: math.Vec2
}

pub struct Input {
    /// The pointer in view pixels, `+Y` down. `camera.to_world(input.pointer)` places it.
    pub pointer: math.Vec2 = math.Vec2.ZERO
    /// The fingers on the screen, in the order they touched. The first one also acts as the mouse.
    pub fingers: Vec<Finger> = []
    /// The buttons the player chose for actions. Save this list and assign it back to restore them. A run
    /// that is saved does not have them, so an older one leaves them as they are.
    pub bindings: Vec<Binding> = []
    /// How many gamepads are connected. `gamepads()` has their numbers.
    pub pads: u64 = 0
    /// How many players may sit down. While there are fewer, a device that nobody plays on takes a seat with the first button
    /// that it presses, but not with Escape or one of F1 to F12. 0 is a game for one player, and `players().len()` lets nobody
    /// else in. See `Input.of`.
    pub seats: u64 = 0
    /// The player whose gamepad is gone and for whom a page asks. Another device takes the place with A, Enter or Space. Without
    /// a page that asks it is `EVERYBODY`, and the seat waits for its own gamepad.
    pub asks_for: Player = EVERYBODY
    // private state
}

/// Whether it is down, or went down since this hook last ran. So a click that was over before the step began still
/// fires a gun that asks `held`, and the next run of the hook sees it `released`. The two are never true together.
pub fn Input.held(i: Input, b: Button) -> bool

/// Went down since this hook last ran. Right in `fixed_update` and in `update`.
/// A mouse click is `.MouseLeft`; its view-pixel position is `input.pointer`.
/// Try: let clicked = cx.input.pressed(.MouseLeft)
pub fn Input.pressed(i: Input, b: Button) -> bool

/// Came up since this hook last ran.
pub fn Input.released(i: Input, b: Button) -> bool

/// Whether it came up since this hook last ran, also when it had only just gone down. A game asks `released`, which waits
/// for the next run then. This is for a package that goes through presses and releases one by one, such as a UI.
pub fn Input.came_up(i: Input, b: Button) -> bool

/// Whether buttons came up since this hook last ran although the player may still hold them: the window lost
/// the focus, a gamepad was unplugged, or an older run goes on. `released` says yes for them, so nothing
/// stays held. A bow that shoots when the button is let go asks this first.
pub fn Input.interrupted(i: Input) -> bool

/// How far the mouse went since this hook last ran, in pixels, for looking around. A cursor that nobody holds stops at the edge
/// of the window. So hold it: `cursor: .Captured` in the `pages.Look`, or `cx.window.cursor = .Captured`. A test moves the mouse with
/// `t.send(.Travel(math.Vec2.new(40.0, 0.0)))`.
pub fn Input.pointer_delta(i: Input) -> math.Vec2
pub fn Input.scroll(i: Input) -> f32

/// The fingers that left the screen since this hook last ran, each where it was last. A quick tap begins and ends between two
/// runs, so `fingers` never has it and this does.
/// Try: for tap in cx.input.lifted() { if tap.at.distance(tap.from) < 20.0 { .. } }
pub fn Input.lifted(i: Input) -> Vec<Finger>

/// The button that went down since this hook last ran, if one did. A menu that asks for a new key for
/// an action waits for it.
pub fn Input.any_pressed(i: Input) -> Option<Button>

/// Adds what the player typed since this hook last ran to `text`, and takes characters away for
/// Backspace. Turn `cx.window.typing` on while a text field has the focus.
pub fn Input.type_into(i: Input, mut text: str)

/// The input method's current preview, or none after committed text. It never becomes typed text by itself.
pub fn Input.composition(i: Input) -> Option<str>

/// The selected clause's start and length in Unicode scalars, or none when the host supplies only text.
/// It belongs to the current uncommitted composition and never inserts or changes typed text.
pub fn Input.composition_range(i: Input) -> Option<(u32, u32)>

/// A stick with its dead zone removed: `+Y` is up, and the length is at most 1.
pub fn Input.stick(i: Input, side: Side) -> math.Vec2

/// WASD, the arrow keys, the d-pad and the left stick as one direction of length at most 1, for a game seen
/// from above. In one seen from the side W jumps, and with W held this gives less to the side: take `move_side`.
/// A player's explicit action overrides claim their buttons, so those buttons no longer move that player.
/// Moving, clearing or resetting the override gives them back; raw button reads and the left stick are unchanged.
pub fn Input.move_dir(i: Input) -> math.Vec2

/// Left and right alone, from -1 to 1: A and D, the arrow keys, the d-pad and the left stick. For a game seen from
/// the side, where up is a jump and slows nobody down. Respects the same action overrides as `move_dir`.
pub fn Input.move_side(i: Input) -> f32

/// An overridden movement button, if one is claimed by this input or any of its seats. Recording readers
/// use this to refuse older runs whose meaning changed; it does not depend on which buttons are held.
pub fn Input.claimed_movement(i: Input) -> Option<Button>

/// Four buttons as a direction, for keys the player can rebind.
pub fn Input.vector(i: Input, left: Button, right: Button, down: Button, up: Button) -> math.Vec2

/// -1, 0 or 1 from two buttons.
pub fn Input.axis(i: Input, minus: Button, plus: Button) -> f32

/// True when the last thing touched was a gamepad. Use it for aiming and for button prompts.
pub fn Input.using_pad(i: Input) -> bool

/// Whether the player uses a touch screen now. The sticks and buttons that a browser draws count as touch too. A game that
/// draws a button for fingers shows it while this is true.
pub fn Input.by_touch(i: Input) -> bool
```

## `actions.blood`: Named actions that the player can rebind

```blood
/// Something the player can do. Declare it as a constant, so a misspelled one does not compile.
@derive(Eq, Show)
pub struct Action {
    /// Tells it apart from other actions and names it in the player's saved bindings.
    pub name: str
    /// The buttons it starts with. Any of them does it.
    pub buttons: Vec<Button>
}

/// The buttons a player chose for one action.
@derive(Eq, Show, Dump, std.Json)
pub struct Binding {
    pub action: str
    pub buttons: Vec<Button>
}

/// The buttons that do `a` now: the player's choice, or else the ones it starts with.
/// When several play, these are the ones that the next player begins with. Each has their own: `input.of(p).buttons_for(a)`.
pub fn Input.buttons_for(i: Input, a: Action) -> view Vec<Button> from

/// Lets `buttons` do `a` from now on. An empty list turns the action off.
pub fn Input.rebind(mut i: Input, a: Action, buttons: Vec<Button>)

/// Lets `button` do `a` in place of those that did it on the same device. A new key leaves the button of the gamepad
/// as it is, and the other way round: `cx.input.rebind_one(FIRE, b)`, with the `b` of `any_pressed`.
///
/// Space, Enter, the arrows, Tab and Escape work the menus of `engine/gui`, so an action on one of them does not fire
/// while a menu has the focus.
pub fn Input.rebind_one(mut i: Input, a: Action, button: Button)

/// Goes back to the buttons that `a` starts with.
pub fn Input.reset_binding(mut i: Input, a: Action)

/// Whether a button for it is down. When several play, this and the next two are about anybody, each with their own
/// buttons, and `JUMP.held(input.of(p))` is about one. A device without a seat counts too, with the buttons of the whole, so
/// Escape on the keyboard opens the pause while two gamepads play.
pub fn Action.held(a: Action, i: Input) -> bool

/// Whether it began since this hook last ran. A second button for the same action does not start it
/// again while the first is down.
pub fn Action.pressed(a: Action, i: Input) -> bool

/// Whether it ended since this hook last ran.
pub fn Action.released(a: Action, i: Input) -> bool

/// -1, 0 or 1 from two actions, such as left and right.
pub fn Input.between(i: Input, minus: Action, plus: Action) -> f32
```

## `scene.blood`: The picture and the UI

```blood
/// How a thing is laid over what is behind it. Sprites, shapes, cards, bands and the particles of `fx` have the same four.
///
/// The engine mixes light, and a paint program mostly mixes the numbers of a colour. So `Screen` looks a little brighter here.
@derive(Copy, Eq, Show, Dump)
pub enum Blend {
    /// Covers it, as paint does. What is see-through lets some of it show.
    Cover
    /// Adds its light: sparks, fire, a beam. Black shows nothing, and much of it ends in white.
    Add
    /// Takes light away, as a colour filter or a shadow does: what is behind is multiplied by the colour. White shows nothing.
    Multiply
    /// Makes brighter and never more than white, as two projectors on one wall do: haze, a soft glow. Black shows nothing.
    Screen
}

@derive(Copy)
pub struct ShapeStyle {
    pub color: Color = Color.WHITE
    pub layer: i32 = 0
    pub blend: Blend = Blend.Cover
    /// See `Sprite.casts` and `Sprite.glows`.
    pub casts: bool = false
    pub glows: bool = false
    /// In radians, anticlockwise, about the middle of the shape.
    pub rotation: f32 = 0.0
}

/// What a 2D draw shows. Images and text are indices into the scene's tables.
@derive(Copy, Eq)
pub enum Look2 {
    Image(u32), Shape(Shape2), Text(u32)
    /// An image whose pixel rectangle is in the scene's sheet table. `Scene.sheet` makes it.
    Sheet { image: u32, cell: u32 }
}

/// A part of an image, in its pixels from the top left. With `w` and `h` 0 it is the whole image.
@derive(Copy, Eq, Show, Dump)
pub struct Area {
    pub x: u32 = 0
    pub y: u32 = 0
    pub w: u32 = 0
    pub h: u32 = 0
}

/// A cell of an image sheet. Its pixel rectangle is worked out from the loaded image, by both picture backends.
@derive(Copy)
pub struct SheetCell {
    pub tile: u32
    pub columns: u32
    pub rows: u32
    /// The whole size in world units, before the draw's rotation. A negative side mirrors it.
    pub size: math.Vec2
}

/// Called by tile-map drawing to retain shared raster edges. Ordinary draws leave it alone.
@derive(Copy)
pub struct TileEdges {
    // private state
}

/// One 2D draw, ready for an instance buffer.
pub struct Draw2 {
    /// Set by tile-map drawing; ordinary shapes keep smooth edges.
    pub tile_edges: TileEdges = TileEdges {}
    pub look: Look2
    pub pos: math.Vec2 = math.Vec2.ZERO
    pub rotation: f32 = 0.0
    /// 1 draws a pixel of the image one world unit large. A negative number mirrors it.
    pub scale: math.Vec2 = math.Vec2.ONE
    /// The part of the image that shows.
    pub area: Area = Area {}
    pub blend: Blend = Blend.Cover
    pub color: Color = Color.WHITE
    /// Higher draws on top. Equal layers draw in the order they were added.
    pub layer: i32 = 0
    /// See `Sprite.casts` and `Sprite.glows`.
    pub casts: bool = false
    pub glows: bool = false
    /// See `Sprite.paint`. It is for images alone, and `Scene.painted` makes it.
    pub paint: Painted = Painted.Plain
}

/// One 3D draw. `model` is an index into the scene's table.
pub struct Draw3 {
    pub model: u32
    pub pos: math.Vec3
    pub rotation: math.Quat
    pub scale: f32
    pub color: Color
    /// How much wider, higher and deeper than `scale` says, along the model's own axes. A number below 0 mirrors it, so
    /// that a left shoe becomes a right one, and 0 makes it flat.
    pub stretch: math.Vec3 = math.Vec3.ONE
    /// The same number each frame for the same thing, so a renderer knows where it was. `Id.key` gives
    /// one. Most things need none: a renderer finds them again by their order among those of the same model. Give one
    /// to things that a game sorts anew in each frame, or that jump and must still be known.
    pub key: u64 = 0
    /// One bit for each player who does not see it. Its shadow and its mirror image stay.
    pub hidden_from: u8 = 0
    /// Its joints in `Scene.joints`: the first row, and how many rows. None shows the rest pose.
    pub first_joint: u32 = 0
    pub joint_rows: u32 = 0
    /// `Joints.of` of the pose.
    pub skeleton: u64 = 0
    /// Shape weights in `Scene.shapes`. Empty keeps the model's rest weights.
    pub first_shape: u32 = 0
    pub shape_count: u32 = 0
}

/// One line of text in the world.
pub struct WorldText {
    pub text: str
    /// Its height in world units.
    pub size: f32
}

/// What a card shows.
@derive(Copy, Eq)
pub enum CardLook {
    /// A round glow with no edge.
    Soft
    /// An image, by its place in the scene's table.
    Image(u32)
}

/// A flat picture in 3D space, for effects: sparks, smoke, leaves. It faces the camera.
@derive(Copy)
pub struct Card {
    pub pos: math.Vec3
    pub size: f32 = 1.0
    pub look: CardLook = CardLook.Soft
    pub area: Area = Area {}
    /// Its colour as linear light, and how much it covers in `a`. 1 is as bright as white paper in the same picture,
    /// by day and by night, and it may be above 1.
    pub color: Color = Color.WHITE
    pub blend: Blend = Blend.Cover
    /// Its angle in radians, anticlockwise.
    pub angle: f32 = 0.0
    /// Draws it out along this path, as a streak.
    pub along: math.Vec3 = math.Vec3.ZERO
    /// The way it faces when it lies in the scene instead of facing the camera.
    pub facing: math.Vec3 = math.Vec3.ZERO
}

/// One point of a band that faces the camera: ribbons and trails.
@derive(Copy)
pub struct BandPoint {
    pub pos: math.Vec3
    pub width: f32
    /// Linear light, as in `Card`.
    pub color: Color = Color.WHITE
    /// Whether it continues the band from the point before it.
    pub joins: bool = true
    pub blend: Blend = Blend.Cover
}

/// Fog or smoke at a place: a soft ball, or with `stretch` and `soft` a flat layer or a room full of it.
@derive(Copy)
pub struct Puff {
    pub pos: math.Vec3
    pub radius: f32
    /// How much longer it is along each of its own axes, and how those are turned. `(4.0, 1.0, 4.0)` lies flat.
    pub stretch: math.Vec3 = math.Vec3.ONE
    pub rotation: math.Quat = math.Quat.IDENTITY
    /// At 1 it fades from its middle outward. Toward 0 it is a box, full of fog up to a short edge.
    pub soft: f32 = 1.0
    /// How much light it stops in one metre, in its middle.
    pub density: f32 = 1.0
    /// The light it sends back, linear.
    pub color: Color = Color.WHITE
}

/// One light in the picture. `Scene.light` and `Scene.sun` make it.
@derive(Copy)
pub struct Lamp {
    pub pos: math.Vec3
    /// The way it shines: the `forward` of its transform.
    pub toward: math.Vec3
    /// The `X` of its transform, along which a tube lies and a panel is `width` wide. `Scene.sun` leaves it 0.
    pub right: math.Vec3
    pub light: Light
    // private state
}

/// The entity that has the light, or `.None` when a system drew it by itself.
pub fn Lamp.entity(l: Lamp) -> Option<Id>

/// Where the 3D picture is seen from.
@derive(Copy, Eq)
pub struct Eye3 {
    pub pos: math.Vec3 = math.Vec3 { x: 0.0, y: 2.0, z: 5.0 }
    pub target: math.Vec3 = math.Vec3.ZERO
    /// Vertical field of view in degrees.
    pub fov: f32 = 60.0
    /// Keeps the width framed at this aspect when a picture is narrower. 0 keeps a fixed vertical angle.
    pub frame_aspect: f32 = FRAME_ASPECT
    /// The widest vertical angle automatic window framing may choose. 180 keeps the whole authored width.
    pub frame_limit: f32 = 100.0
}

/// One part of the picture: who looks, from where, and where it lies.
pub struct SceneView {
    /// Who looks. What is `hidden_from` them is not in this part. `.None` hides nothing.
    pub player: Option<Player> = .None
    /// Two corners as shares of the picture: `0, 0` is its top left corner and `1, 1` its bottom right one.
    pub from_: math.Vec2 = math.Vec2.ZERO
    pub to: math.Vec2 = math.Vec2.ONE
    /// For the 2D things, and for the 3D ones.
    pub camera: Camera2 = Camera2 {}
    pub eye: Eye3 = Eye3 {}
    /// Lies over this part alone, seen through its `camera`: what `Debug` shows.
    pub over: Vec<Draw2> = []
}

/// Its place in a picture of this size, in pixels: left, top, width and height. Two parts that share a corner share an edge, without
/// a gap between them.
pub fn SceneView.area(v: SceneView, width: u32, height: u32) -> [u32; 4]

/// Whether this part has the draw in it. Whoever something is `hidden_from` does not see it.
pub fn SceneView.shows(v: SceneView, d: Draw3) -> bool

/// The parts of the picture, for a tool that works for one who looks and for several. A picture without parts is one part, and the first
/// player looks at it. `over` is empty in all of them.
pub fn Scene.parts(s: Scene) -> Vec<SceneView>

/// Everything one frame shows. Systems write it through the methods. A renderer, a test or a
/// screenshot tool reads the fields.
///
/// To see what your code thinks, `scene.line3(a, b)` draws a line in 3D over everything. `debug.line(a, b)` does it in 2D and in
/// 3D, from any system that takes `mut debug: sack.Debug`, and `Debug` has arrows, boxes, balls and words too. Neither is in a
/// packed game.
pub struct Scene {
    pub background: Color = Color.BLACK
    /// The light on flat things where no lamp shines. White is as bright as day, and then a picture looks as if there were no lamps.
    /// It counts for the background too, and not for text, `ui` and what adds light.
    pub ambient: Color = Color.WHITE
    /// How many units of a flat world are a metre, for the `range` and the `intensity` of its lamps. In `draw` it is `cx.unit` already. A
    /// tool without a game sets it itself.
    pub unit: f32 = 1.0
    /// Shows sprites as pixel art: whole pixels with sharp sides, however large they are, and one light on each. Without it, a sprite
    /// that is shown larger than it is gets smooth. In the light of lamps a shape and the background have squares as large as the pixels of
    /// the art: those of the scale that most images of the scene have.
    pub pixel_art: bool = false
    /// Lets the light of flat lamps bounce once from what casts. It costs an extra transport pass. See `light2`.
    pub bounce2: bool = false
    /// The share that casting surfaces reflect with `bounce2`, from 0 to 1. Its default is one diffuse reflection at 60%.
    pub reflects2: f32 = 0.6
    pub ui: Ui = Ui {}
    pub camera: Camera2 = Camera2 {}
    pub eye: Eye3 = Eye3 {}
    /// What the player wishes. It is here in `draw` and nowhere else: see `Wishes`.
    pub wishes: Wishes = Wishes {}
    /// The parts of the picture, for several who look. Empty, `camera` and `eye` have all of it.
    pub views: Vec<SceneView> = []
    pub draws2: Vec<Draw2> = []
    /// Optional per-entity sprite functions. Ordinary draws keep their original layout.
    pub glazes: Vec<SpriteGlaze> = []
    pub draws3: Vec<Draw3> = []
    /// An active resource has particles for the graphics card. A renderer names a missing effect layer or loan.
    pub card_effects: bool = false
    pub lights: Vec<Lamp> = []
    /// Lamps of a flat picture. See `light2`.
    pub lamps2: Vec<Lamp2> = []
    pub images: Vec<Image> = []
    pub models: Vec<Model> = []
    /// Text that `Look2.Text` shows.
    pub texts: Vec<WorldText> = []
    pub sky: Sky = Sky {}
    /// Simulated seconds since the start, at the moment that it shows. Clouds and smoke drift by them, so they stand still in a pause
    /// and in a photo mode, and a replay shows them again. In `draw` it is set already. A tool without a game counts it on itself.
    pub now: f64 = 0.0
    /// Multiplies all light in the 3D picture. 2 is one stop brighter.
    pub exposure: f32 = 1.0
    /// How much of the last step the picture shows: see `Time.share`. What is drawn here is there already. A renderer that
    /// moves something by itself, such as particles on the graphics card, needs it to go along.
    pub share: f32 = 1.0
    /// The camera adapts to the light at the place that it looks at, as an eye does. Off, `exposure` alone counts.
    pub adapts: bool = true
    /// Three rows for each joint of every bent model.
    pub joints: Vec<math.Vec4> = []
    /// Weights of shape-bearing draws, filled by `reshape`.
    pub shapes: Vec<f32> = []
    pub cards: Vec<Card> = []
    pub bands: Vec<BandPoint> = []
    pub puffs: Vec<Puff> = []
    /// How the plane of a game that moves in 2D lies in a 3D picture, for tools. Nothing is drawn differently.
    pub plane: Option<Plane> = .None
    // private state
}

/// An empty picture, for a tool or a test that draws without a game.
pub fn Scene.new() -> Scene

/// Puts a shape over one of `Scene.parts`, for a tool: above all that the game draws, and seen through the camera of that part alone.
pub fn Scene.shape_over(mut s: Scene, part: u64, shape: Shape2, color: Color)

/// A filled shape: debug views, and art before there is art.
pub fn Scene.shape(mut s: Scene, shape: Shape2, how: ShapeStyle = ShapeStyle {})

/// Called by tile-map drawing: solid cells share the sharp raster edges of picture tiles.
pub fn Scene.tile_rectangle(mut s: Scene, shape: Shape2, how: ShapeStyle = ShapeStyle {})

/// Called by the renderer and inspector: only tile-map draws use shared sharp rectangle edges.
pub fn Draw2.has_tile_edges(d: Draw2) -> bool

@derive(Copy)
pub struct TextStyle {
    /// Its height in world units.
    pub size: f32 = 20.0
    pub color: Color = Color.WHITE
    pub layer: i32 = 0
    pub rotation: f32 = 0.0
}

/// Writes a line of text into the 2D world, with its middle at `pos`.
/// For a score fixed on the screen, use `cx.scene.ui.text` instead of world text.
pub fn Scene.text(mut s: Scene, text: str, pos: math.Vec2, how: TextStyle = TextStyle {})

/// How a model is drawn.
@derive(Copy)
pub struct ModelStyle {
    pub color: Color = Color.WHITE
    /// See `Mesh.stretch`: `scene.model(sack.BOX, place, stretch: DOOR)`. A number below 0 mirrors.
    pub stretch: math.Vec3 = math.Vec3.ONE
    /// See `Draw3.key`.
    pub key: u64 = 0
    /// See `Mesh.hidden_from`.
    pub hidden_from: Option<Player> = .None
}

/// Draws a model: `scene.model(FOX, sack.Transform3 {})`.
/// Try: cx.scene.model(sack.BOX, sack.Transform3 {})
pub fn Scene.model(mut s: Scene, model: Model, place: Transform3, how: ModelStyle = ModelStyle {})

/// Bends the model that was drawn last: three rows for each of its joints, as `anim` makes them. `of` is what
/// `Joints.of` says.
pub fn Scene.bend(mut s: Scene, rows: [math.Vec4], of: u64 = 0)

/// Gives the last drawn model its shape weights, before its joints bend it. An empty list keeps the model's rest weights.
/// Values below 0 and above 1 are kept. Give every weight; the renderer reports a short list or a non-finite value.
pub fn Scene.reshape(mut s: Scene, weights: [f32])

/// Adds a light at a place. A sun, a spot and a panel shine the way the place faces, so `place.look_at(goal)` aims them.
/// Try: cx.scene.light(sack.Light.lamp(1000.0), sack.Transform3 {})
pub fn Scene.light(mut s: Scene, light: Light, place: Transform3)

/// Adds a sun that shines this way: `scene.sun(math.Vec3.new(-0.5, -1.0, -0.6))`. The brightest one casts shadows.
pub fn Scene.sun(mut s: Scene, toward: math.Vec3, light: Light = Light { intensity: 3.0 })

/// Puts the 3D camera at `from_`, looking at `target`. One that looks straight down has `-Z` at the top of its picture.
pub fn Scene.look(mut s: Scene, from_: math.Vec3, target: math.Vec3)

/// `look` for one player: their part of the window, or the whole picture while nobody has one. For a game without a `sack.Camera3`.
pub fn Scene.look_for(mut s: Scene, p: Player, from_: math.Vec3, target: math.Vec3)

/// Names a mistake found by a drawing helper. The game reports it with its other problems after `draw`.
pub fn Scene.note_trouble(mut s: Scene, line: str)

/// The place of `image` in the scene's table, for a `Card`.
pub fn Scene.image(mut s: Scene, image: Image) -> u32

/// Whether anything shows in 3D, if only the sky of `Scene.day`. A 2D game's picture then skips all of that work.
pub fn Scene.has_space(s: Scene) -> bool

/// How many times `image` is drawn.
pub fn Scene.count(s: Scene, image: Image) -> u64

/// Whether `text` appears in the HUD that `sack.Ui` draws. `t.shows(text)` also asks the buttons and pages of `gui`.
pub fn Scene.shows(s: Scene, text: str) -> bool
@derive(Copy, Eq, Show)
pub enum Anchor { TopLeft, Top, TopRight, Left, Center, Right, BottomLeft, Bottom, BottomRight }

@derive(Copy)
pub struct UiStyle {
    pub at: Anchor = Anchor.TopLeft
    pub size: f32 = 20.0
    pub color: Color = Color.WHITE
}

/// One line of HUD text.
pub struct Label {
    pub text: str
    pub how: UiStyle
}

/// Screen-space UI. Labels that share an anchor stack in the order they were added.
pub struct Ui {
    pub labels: Vec<Label> = []
}

/// `ui.text("Score ${score.points}", at: .TopLeft)`.
/// Try: cx.scene.ui.text("Stars 3")
pub fn Ui.text(mut u: Ui, text: str, how: UiStyle = UiStyle {})
```

## `lights.blood`: Lights by name, and the camera that adapts to them

```blood
/// The sun: `scene.sun(way, sack.Light.sunlight())`. 100,000 lux is a clear noon, 10,000 a low sun, and 400 the
/// moment it sets.
pub fn Light.sunlight(lux: f32 = 100000.0) -> Light

/// The moon. 0.25 lux is a full one on a clear night. Films use 1 or 2, so that more shows.
pub fn Light.moonlight(lux: f32 = 0.25) -> Light

/// A lamp by the number on its box: `Light.lamp(1500.0)`. A dim bulb has 400 lumens, an ordinary one 800, and a
/// bright one 1500.
/// Try: let lamp = sack.Light.lamp(1000.0)
pub fn Light.lamp(lumens: f32 = 800.0, color: Color = WARM) -> Light
pub fn Light.candle() -> Light

/// A torch in a hand.
pub fn Light.torch() -> Light
pub fn Light.campfire() -> Light
pub fn Light.street_lamp() -> Light

/// A lamp that shines one way, `cone` degrees wide: `Light.spot(2000.0, 40.0)`. A narrower one is brighter, as the
/// same light goes to a smaller place.
pub fn Light.spot(lumens: f32 = 1000.0, cone: f32 = 40.0, color: Color = Color.WHITE) -> Light

/// How bright the sky is: `Sky.light`, or what goes with the brightest sun when that is `FROM_SUN`.
pub fn Scene.sky_light(s: Scene) -> f32

/// The light around the place that the camera looks at, in lux: the suns and the sky as far as `Sky.open` lets them in, and the
/// lamps that reach it. `eye` is another camera than the scene's, for a picture with several.
pub fn Scene.light_there(s: Scene, eye: Option<Eye3> = .None) -> f32

/// The part of `light_there` that comes from lamps. It is taken over what the camera sees there, half as wide as the
/// camera is away, so a lamp beside a table fills the eye from a chair and is one spot among others from across the yard.
/// What stands in the way does not count.
pub fn Scene.lamps_there(s: Scene, eye: Option<Eye3> = .None) -> f32

/// What all light in the 3D picture is multiplied by. A white wall in the light of `light_there` then looks almost white.
pub fn Scene.exposed(s: Scene, eye: Option<Eye3> = .None) -> f32

/// The same for a renderer that knows better how much light there is, in lux. `exposure` and `adapts` are the scene's.
pub fn exposure_for(lux: f32, exposure: f32 = 1.0, adapts: bool = true) -> f32

/// How bright a colour is to the eye, from 0 to 1 for the colours of a screen.
pub fn Color.brightness(c: Color) -> f32
```

## `debug.blood`: Drawing for debugging, from any system

```blood
/// Whether this build draws for debugging. `sack pack` builds the game from a copy in which this is false, and then
/// the calls do nothing.
pub const DEBUGS: bool = true // sack pack

/// What says where something is: a place in 2D or in 3D, or a transform, which is also turned.
pub trait Placed {
    fn at(s: Self) -> math.Vec3
    fn turn(s: Self) -> math.Quat { math.Quat.IDENTITY }
    /// The way it faces, 1 long. A place faces nowhere.
    fn front(s: Self) -> math.Vec3 { math.Vec3.ZERO }
    /// Whether it is a place in the plane.
    fn flat(s: Self) -> bool
}

/// How a mark looks, and how long it stays.
@derive(Copy)
pub struct DebugStyle {
    pub color: Color = Color { r: 1.0, g: 0.85, b: 0.25, a: 1.0 }
    /// How long it stays, by the clock of the game. 0 is until the hook that draws it runs again.
    pub seconds: f32 = 0.0
}

/// What a mark is.
pub enum DebugKind {
    Line { to: math.Vec3 }
    Arrow { to: math.Vec3 }
    /// `size` is the whole size.
    Box { size: math.Vec3, turn: math.Quat }
    /// Flat, around the direction `up`.
    Circle { radius: f32, up: math.Vec3 }
    Ball { radius: f32 }
    Text { text: str }
}

/// Something that was drawn for debugging. A game cannot get at these. A host gets them in `FrameOut.marks`, and a test
/// with `t.marks()`.
pub struct DebugMark {
    pub kind: DebugKind
    pub at: math.Vec3
    /// A place in the plane. `at.z` is 0 then.
    pub flat: bool
    pub color: Color
    // private state
}

/// Where systems draw for debugging. It is `cx.debug`.
pub struct Debug {
    // private state
}

/// A line between two places.
pub fn Debug.line<P: Placed>(mut d: Debug, from: P, to: P, how: DebugStyle = DebugStyle {})

/// An arrow from one place to another.
pub fn Debug.arrow<P: Placed>(mut d: Debug, from: P, to: P, how: DebugStyle = DebugStyle {})

/// A box around a place. `size` is its whole size, as wide as `phys3.Shape.box` takes it: a `math.Vec2` in 2D and a
/// `math.Vec3` in 3D. At a transform it is turned like the transform.
pub fn Debug.box<P: Placed, S: Placed>(mut d: Debug, at: P, size: S, how: DebugStyle = DebugStyle {})

/// A circle around a place. In 3D it lies on the ground, and at a transform it lies in the transform's own `x` and `z`.
pub fn Debug.circle<P: Placed>(mut d: Debug, at: P, radius: f32, how: DebugStyle = DebugStyle {})

/// A ball around a place. In 2D it is a circle.
pub fn Debug.ball<P: Placed>(mut d: Debug, at: P, radius: f32, how: DebugStyle = DebugStyle {})

/// Words at a place, always as large on the screen: `debug.text("${h.left}", t.pos)`.
pub fn Debug.text<P: Placed>(mut d: Debug, text: str, at: P, how: DebugStyle = DebugStyle {})

/// How a line in the picture looks.
@derive(Copy)
pub struct LineStyle { pub color: Color = Color { r: 1.0, g: 0.85, b: 0.25, a: 1.0 } }

/// A line in the 3D world, to see what your code thinks: `scene.line3(eye, goal)`. **A packed game does not draw it.** It lies
/// over the whole picture, nothing hides it, and it is there for this one picture.
///
/// `cx.debug` draws more than lines, in 2D and in 3D, from every hook and for as long as you want: see `Debug`. What a player
/// is to see, such as a beam, is a model, a shape or a band.
pub fn Scene.line3(mut s: Scene, from_: math.Vec3, to: math.Vec3, how: LineStyle = LineStyle {})

/// Whether anybody sees something of this size here. A package asks before it draws thousands of things. It is always
/// true in a system of a game, which cannot learn from it what is in the picture.
pub fn Debug.sees<P: Placed>(d: Debug, at: P, radius: f32) -> bool

/// For a package that draws what it knows of `e` from numbers of its own, such as the body of `phys3`: where the picture shows
/// what is at `t`. The picture shows things between the last two steps, up to a step behind those numbers.
pub fn Debug.shown3(d: Debug, e: Id, t: Transform3) -> Transform3

/// `shown3` in 2D.
pub fn Debug.shown2(d: Debug, e: Id, t: Transform2) -> Transform2

/// The part of a package, and what it is called, when the package has something to show.
///
/// Called by derived code.
pub fn debug_part<P: Part>(p: P, name: str, mut d: Debug)

/// The way that each thing with this transform faces: a walker, a car, a lamp, ears, or anything else.
///
/// Called by derived code.
pub fn debug_fronts<T: Placed + Component + std.Storable>(s: Store<T>, mut d: Debug)

/// The views that a game has, for `debug_views`: the engine's own, and one for each package that shows what it knows. A game
/// with a transform has `fronts`.
pub fn debug_names<G: World>(world: G) -> Vec<str>

/// What the engine and the packages know, drawn over `scene`, the picture of the last frame. `views` are names from
/// `debug_names`, and `all` is all of them. It reads the game and changes nothing in it. Call it in `sack.lend_shown`, and it
/// draws everything where the picture shows it.
pub fn debug_views<G: World>(world: G, cx: Ctx, scene: Scene, views: Vec<str>) -> Vec<DebugMark>
```

## `debug_draw.blood`: How that comes into the picture

```blood
/// How the plane of a game lies in space. A game that moves in 2D and draws in 3D says so in `draw`:
///
/// `scene.plane = .Some(sack.Plane { right: math.Vec3.X, up: math.Vec3.NEG_Z })`
///
/// The picture does not change. It tells tools where a place in the plane is, such as `cx.debug` and the inspector.
/// It also works the other way round, for a game that moves on the ground of a 3D space and draws it from above.
@derive(Copy, Eq)
pub struct Plane {
    /// Where the middle of the plane is.
    pub origin: math.Vec3 = math.Vec3.ZERO
    /// Where one unit to the right in the plane leads.
    pub right: math.Vec3 = math.Vec3.X
    /// Where one unit up in the plane leads.
    pub up: math.Vec3 = math.Vec3.Z
}

/// Where a place in the plane is in space.
pub fn Plane.lift(p: Plane, at: math.Vec2) -> math.Vec3

/// The place in the plane that a point in space is above or below.
pub fn Plane.lay(p: Plane, at: math.Vec3) -> math.Vec2

/// The three directions of the eye: ahead, to the right and up. Whatever has to do with the 3D picture asks here: the renderer,
/// marks, labels over things, and a picture without a window.
///
/// An eye that looks at its own place looks along `-Z`. One that looks straight down has the `-Z` of the world at the top of its
/// picture: see `upward`.
pub fn Eye3.axes(e: Eye3) -> (math.Vec3, math.Vec3, math.Vec3)

/// What is up in the world for an eye that looks this way: `+Y`. One that looks straight down or up, to within two and a half
/// degrees, has no sideways of its own. It gets what a camera has that looks along `-Z` and is then tilted until there, so nothing
/// turns around on the way: `-Z` for one that looks down, where a game has "up" on the screen, and `+Z` for one that looks up.
pub fn upward(ahead: math.Vec3) -> math.Vec3

/// The authored vertical angle in radians. `fov` counts from 1 to 170 degrees.
pub fn Eye3.angle(e: Eye3) -> f32

/// The vertical angle at this picture's aspect, widened below `frame_aspect` to keep the authored width too.
/// `frame_aspect: 0.0` keeps the authored angle at every window shape.
pub fn Eye3.angle_for(e: Eye3, aspect: f32) -> f32

/// Centres a box, given by opposite corners, and moves back until it fits this window with a five-percent margin.
/// Keeps the viewing direction and field of view. Either corner may come first.
pub fn Eye3.fit(mut e: Eye3, corner: math.Vec3, opposite: math.Vec3, aspect: f32)

/// Where a point of the 3D picture is, in pixels from the top left. `.None` when it is behind the eye. A picture of several players has
/// a place for each of them: see `SceneView.pixel_of`.
pub fn Scene.pixel_of(s: Scene, at: math.Vec3) -> Option<math.Vec2>

/// Where a point in 3D is in this part, in pixels from the top left of the part. `.None` when it is behind the eye.
pub fn SceneView.pixel_of(v: SceneView, at: math.Vec3) -> Option<math.Vec2>

/// Draws marks over a picture, and over each part of it for the one who looks there. `platform` calls it with `FrameOut.marks`.
pub fn draw_marks(marks: [DebugMark], mut scene: Scene)
```

## `devices.blood`: Assets, sound, saves, window, and camera

```blood
/// A file of a known kind. Declare assets as constants: a misspelled name does not compile, and a
/// sound does not fit where an image goes.
/// A picture from a file is `sack.Image { path: "hero.png" }`; drawing its sprite loads it through the host.
/// `Image.load` belongs to saved-state decoding. File names need the struct above.
/// Try: let hero = sack.Image { path: "hero.png" }
@derive(Eq, Show, Dump)
pub struct Image { pub path: str }

/// A sound file, or one of `sack.CLICK`, `COIN`, `JUMP`, `HIT`, `BOOM` and `CHIME`.
/// Name a file with `Sound { path: "catch.wav" }` and play it through `cx.audio`, rather than calling `Sound.load`.
/// Try: cx.audio.play(sack.COIN)
@derive(Eq, Show, Dump)
pub struct Sound {
    pub path: str
    /// A short description, or a key in the menus' texts. Empty keeps the sound as it was. For sound captions, never dialogue that changes.
    pub caption: str = ""
}

/// A glTF file, with its materials.
/// Name it with a `path`; the host loads the file when `scene.model` or `sack.draw_meshes` draws it.
/// Try: let hero = sack.Model { path: "models/hero.glb" }
@derive(Eq, Show, Dump)
pub struct Model { pub path: str }

/// Any other file, such as a level, a table or a text: `const LEVEL: sack.Asset = sack.Asset { path: "first.level" }`.
/// `cx.files.read(LEVEL)` brings it, and `sack check` looks whether it is there.
/// Try: let level = sack.Asset { path: "first.level" }
@derive(Eq, Show, Dump)
pub struct Asset {
    pub path: str
    /// The game can do without it, such as a list of mods. Otherwise `cx.problems` names a file that is not there.
    pub optional: bool = false
}

/// One sound a system asked for this frame.
pub struct Cue {
    pub sound: Sound
    pub volume: f32
    /// From -1, all left, to 1, all right.
    pub pan: f32 = 0.0
    pub pitch: f32 = 1.0
}

/// How to play a sound.
@derive(Copy)
pub struct CueHow {
    pub volume: f32 = 1.0
    pub pan: f32 = 0.0
    /// How fast it plays: 2 is an octave higher and half as long, and 0.5 an octave lower. 0, less or no number plays nothing, and
    /// `cx.problems` says so.
    pub pitch: f32 = 1.0
}

/// Frames per second of `Audio.push`. One fixed step is 800 of them.
pub const SAMPLE_RATE: u32 = 48000

/// What the player hears. `play` needs nothing else. A game with a mixer of its own hands over the
/// samples of each fixed step with `push`, and both are heard together.
pub struct Audio {
    // private state
}

/// Plays a short WAV or FLAC file of the asset folder once: `cx.audio.play(HIT, volume: 0.5)`. Music is for `engine/sound`:
/// `w.sound.mixer.load(mut cx, SONG)`. Without a file there are six sounds that every
/// game has: `cx.audio.play(sack.COIN)`, and `CLICK`, `JUMP`, `HIT`, `BOOM` and `CHIME`.
/// Try: cx.audio.play(sack.COIN)
pub fn Audio.play(mut a: Audio, sound: Sound, how: CueHow = CueHow {})

/// Adds the finished sound of one fixed step: 800 frames of interleaved stereo, left first. Call it
/// once from `fixed_update`. While the game is paused it is not called, and the sound fades out.
pub fn Audio.push(mut a: Audio, samples: [f32])

/// `push`, and what of it is music and speech, so that a player can have each as loud as they wish: `cx.wish(..)`. Both are parts of
/// `all`, as long as it or empty. The rest are effects. `engine/sound` does it.
pub fn Audio.push_apart(mut a: Audio, all: [f32], music: [f32], speech: [f32])

/// Shakes the gamepads, or that of one player: `cx.haptics.rumble(high: 0.5, player: p)`.
@derive(Copy, Eq, Show)
pub struct Rumble {
    /// The slow, strong motor, 0 to 1.
    pub low: f32 = 0.0
    /// The fast, light motor, 0 to 1.
    pub high: f32 = 0.0
    pub seconds: f32 = 0.2
    /// Whose gamepad. Without a player all of them shake.
    pub player: Player = EVERYBODY
    /// The number of that gamepad, which the engine fills in, or 0 for all.
    pub pad: u8 = 0
}

/// What the game sends to the player's hands.
pub struct Haptics {
    // private state
}

/// `cx.haptics.rumble(low: 0.6, seconds: 0.1)`. A new rumble replaces the one that runs. Without a
/// gamepad nothing happens.
pub fn Haptics.rumble(mut h: Haptics, how: Rumble = Rumble {})

@derive(Eq, Show, std.Json)
pub struct SaveEntry {
    pub key: str
    pub text: str
}

/// Save data by key. Reads come from memory. The host writes changes after the frame.
pub struct Save {
    // private state
}

/// The saved value, or `.None` when the key is missing: `cx.save.read<Profile>("profile") ?? Profile {}`.
/// Try: let best = cx.save.read<u64>("best") ?? 0
///
/// A save from an older version of the game is read as far as the type goes. A field that is new gets its default, a
/// field that is gone is passed over, and a number may have grown. A value that does not fit, such as a variant that is
/// gone or a number that is too large, costs its own field and no more: that one gets its default, and an entry of a list
/// or of a map is left out. A field with another name reads the old one with `@std.Json(alias: "wins")`.
///
/// A field without a default is needed whole. So leave the defaults out where parts must fit together, as the width and
/// the cells of a grid do: when one of them does not fit, all of that struct is not read. `.None` comes when the type
/// itself has such a field.
///
/// A menu may read in every frame. A save that fits takes as long as plain JSON, and one that does not a few times as long,
/// until the game writes it anew.
pub fn Save.read<T: std.Json>(s: Save, key: str) -> Option<T>

/// Saves a value. The host stores it after the frame.
/// Try: cx.save.write("points", points)
///
/// When the save that is there has something that `T` does not read, a copy of it stays as `profile/old`, and the next one
/// as `profile/old2`, up to five. `read` reads them like any other key. The first one stays for ever, and of the others the
/// newest four. So the names from `profile/old` to `profile/old5` belong to the engine. What did not fit is in
/// `cx.problems`. `old_save` finds all of it in a test, before a player does.
pub fn Save.write<T: std.Json>(mut s: Save, key: str, value: T)

/// Keeps the smaller typed value, or the first value when the key is absent. Returns true only for a new record.
/// Try: let record = cx.save.keep_min("best-seconds", seconds)
/// Equal or worse values write nothing. Uses the same old-save handling as `read` and `write`; call outside `draw`.
pub fn Save.keep_min<T: std.Json + std.Ord>(mut s: Save, key: str, value: T) -> bool

/// Keeps the larger typed value, or the first value when the key is absent. Returns true only for a new record.
/// A high score is kept across runs and versions in the save data.
/// Try: let record = cx.save.keep_max("best-points", points)
/// Equal or worse values write nothing. Uses the same old-save handling as `read` and `write`; call outside `draw`.
pub fn Save.keep_max<T: std.Json + std.Ord>(mut s: Save, key: str, value: T) -> bool

/// The key under which a host tells how long the game was away. It is with the saves, so a recording has it too.
pub const AWAY_KEY: str = "sack/away"

/// Seconds since the save data was last written, as the host found it at the start. 0 in the first run. A game reads no
/// clock, so this is how an idle game knows what grew while nobody looked. Write something as the window closes, or it
/// counts from the save before. In a test: `sack.headless(saves: [sack.SaveEntry { key: sack.AWAY_KEY, text: "3600" }])`.
pub fn Save.away(s: Save) -> f64

/// What was wrong with the file of the saves at this start, in words, and where a copy of it is. Empty when it was whole.
/// The rest of the file is read all the same. A game that its author does not watch can tell its player.
pub fn Save.damage(s: Save) -> str

/// Saves the whole run under `key`, as it is after this frame: `save.keep_run("slot 1")`. The host stores it
/// with the other save data. When it cannot be saved, `run_trouble` says why. A run that `resume_run` goes on with in
/// the same frame is not saved over.
///
/// It is for going on where the player stopped, and not for progress: a new version of the game with another
/// component cannot read it. What has to outlive a version goes into `write`, where a field that an old save lacks gets
/// its default value. When something else is saved under `key`, a copy of that stays, as with `write`.
pub fn Save.keep_run(mut s: Save, key: str)

/// Goes on with the run that `keep_run` saved under `key`, after this frame: in `start`, or when a menu asks. The save
/// data itself stays as it is, and so do the player's keys, the volume and full screen. Without such a run, or with one
/// of another version of the game, nothing happens but that `run_trouble` says why.
pub fn Save.resume_run(mut s: Save, key: str)

/// Whether there is a run under `key` that this version of the game can go on with. A menu shows "continue"
/// then, and `start` may ask too. A run from before a component was changed does not count. `run_trouble` names it, and
/// `resume_run` would say what changed.
pub fn Save.has_run(s: Save, key: str) -> bool

/// Whether there is a run under `key` that another version of the game saved, so that this one cannot go on with it:
/// `if save.has_old_run("slot 1") { v.text("Your last run is from an older version.") }`.
pub fn Save.has_old_run(s: Save, key: str) -> bool

/// Why the last `keep_run` or `resume_run` did not work, or that there is a run which another version of the game
/// saved. Empty when all is well.
pub fn Save.run_trouble(s: Save) -> str

/// What a host has to store, so that its file is as it was at this moment, when it has already stored what `later` has. An
/// entry that was not there yet becomes an empty one, which reads as nothing. For a tool that goes back in time.
pub fn Save.instead_of(s: Save, later: Save) -> Vec<SaveEntry>

/// What the mouse cursor does.
@derive(Copy, Eq, Show)
pub enum Cursor {
    Shown
    Hidden
    /// Hidden and held in place, for looking around. `input.pointer_delta()` says how the mouse moved.
    Captured
}

/// The window the game wants. Assign a field and the host follows.
pub struct Window {
    /// Host-drawn touch controls. Automatic stick defaults come from the web build's reachable input calls.
    /// Set `touch.enabled = false` to draw controls yourself. Explicit stick choices override those defaults.
    pub touch: TouchControls = TouchControls {}
    /// The host asks pages for touch bindings. Native hosts leave it off and build no touch button list.
    pub touch_host: bool = false
    /// The game supplies its own pause button. Pages keep this; a browser then hides its extra menu during play.
    pub game_menu: bool = false
    /// A one-shot request to copy text to the system clipboard. A tool clears it after handing it to the host.
    pub clipboard: Option<str> = .None
    pub title: str = "Bloodsack"
    /// In points, the unit of the system's own windows. When the player resizes the window, this is
    /// the new size. `cx.camera.view` is the size in pixels.
    pub size: math.Vec2 = math.Vec2 { x: 1280.0, y: 720.0 }
    /// The player's choice, so an older run that goes on leaves it as it is.
    pub fullscreen: bool = false
    pub cursor: Cursor = Cursor.Shown
    /// Turn it on while the player edits text. `input.type_into` then gets what they type.
    pub typing: bool = false
    /// Stops the fixed steps while the window does not have the focus.
    pub pause_unfocused: bool = false
    /// Whether the window has the focus. The engine keeps it.
    pub focused: bool = true
    /// Shows what moves in `fixed_update` on its way between the last two steps, so that it moves evenly on every display. The
    /// picture is up to 17 ms late for that. Turn it off when that counts for more, or for pixel art that should move in
    /// whole steps: then every picture shows the last step as it is, and a fast display shows the same one several times.
    pub smooth: bool = true
    /// Pixels in one point: 1 on a plain display, 2 on many laptops. The engine keeps it. Multiply
    /// sizes on screen by it, so that text is as large everywhere.
    pub scale: f32 = 1.0
    // private state
}

/// What a touch host offers. `None` uses the build's detected stick; buttons send the actual bound input.
@derive(Eq)
pub struct TouchControls {
    pub enabled: bool = true
    pub left: Option<bool> = .None
    pub right: Option<bool> = .None
    pub buttons: Vec<TouchButton> = []
}

/// One round touch button, with a sign or a name already translated by the game.
@derive(Eq)
pub struct TouchButton { pub button: Button, pub label: str }

/// The window as it opens, before a game changes it.
pub fn Window.new() -> Window

/// Ends the game with the next frame, which is the last one. `is_closing` says so to every hook in it, as it does when
/// the player closes the window.
pub fn Window.close(mut w: Window)

/// Whether this is the last frame, whoever ends the game: the player with the button of the window, or `close` in the
/// frame before. Each hook hears it once. `fixed_update` hears it too, unless the game is paused. What the game saves now
/// is stored: `if cx.window.is_closing() { cx.save.keep_run("run") }`.
pub fn Window.is_closing(w: Window) -> bool

/// The 2D camera. Aim `target`, and the engine moves `pos` after `update`.
@derive(Copy, Eq, Dump)
pub struct Camera2 {
    pub target: math.Vec2 = math.Vec2.ZERO
    /// Seconds to close about two thirds of the distance. 0 follows exactly.
    pub smoothing: f32 = 0.0
    /// Pixels per world unit.
    pub zoom: f32 = 1.0
    /// Where it is now. Assign it to cut instead of glide.
    pub pos: math.Vec2 = math.Vec2.ZERO
    /// The whole window's aspect for automatic 3D framing. Hosts keep it; exact and offscreen pictures leave it 0.
    pub window_aspect: f32 = 0.0
    /// The view in pixels, kept by the engine. For the camera of a part of the window it is the size of that part.
    pub view: math.Vec2 = math.Vec2 { x: 1280.0, y: 720.0 }
    /// Where the view begins in the window, kept by the engine: zero, or the upper left corner of a part. So `to_world` takes a pixel of the
    /// window for every camera.
    pub corner: math.Vec2 = math.Vec2.ZERO
    /// What `fit` shows, kept by the engine. Zero for a game that sets `zoom` itself.
    pub fits: math.Vec2 = math.Vec2.ZERO
    /// What `hold` and `stay_in` know, kept by the engine.
    pub held: Held = Held {}
    /// What lies on top of the next picture alone, such as a shake.
    pub nudge: Nudge = Nudge {}
}

/// Shows an area of this size, in units of the world, as large as it can be with all of it in the picture. `target` is in
/// its middle. Once is enough: when the window gets another size the engine fits it anew, until the game sets `zoom`
/// itself. A call in each frame does the same. A size that is not above 0 changes nothing.
///
/// `cx.camera.fit(math.Vec2.new(32.0, 18.0))`
pub fn Camera2.fit(mut c: Camera2, size: math.Vec2)

/// From pixels of the window (`+Y` down) to the world (`+Y` up).
pub fn Camera2.to_world(c: Camera2, pixel: math.Vec2) -> math.Vec2

/// From the world to pixels of the window.
pub fn Camera2.to_view(c: Camera2, world: math.Vec2) -> math.Vec2

/// Predicts the next frame's camera movement, including smoothing, hold and stay_in, without changing it.
/// Page readers use this alongside the current camera to reserve everything the next picture can show.
pub fn Camera2.ahead(c: Camera2, seconds: f32 = TICK) -> Camera2
```

## `files.blood`: Files read while the game runs

```blood
/// The answer to a request for a file.
pub struct File {
    /// The path the game asked for.
    pub path: str
    /// What the file holds. Empty when `why` is not.
    pub bytes: Vec<u8> = []
    /// Why it cannot be read, and what to do about it. Empty when all is well.
    pub why: str = ""
    /// The baked form the game would rather have. It is part of what names the request.
    pub baked: str = ""
    /// `sum_of` the bytes, when whoever read them has taken it: see `checksum`. In the answer to `Files.look` it stands in
    /// place of the bytes, and is 0 when the file cannot be read.
    pub sum: Option<u64> = .None
}

/// Whether the file could be read.
pub fn File.ok(f: File) -> bool

/// `sum_of` the bytes as they were read. The host's thread that read them took it already, so asking costs nothing.
pub fn File.checksum(f: File) -> u64

/// The contents as text. Empty when the file could not be read or is not UTF-8.
pub fn File.text(f: File) -> str

/// The checksum by which files are compared: XXH64.
pub fn sum_of(bytes: [u8]) -> u64

/// A file the host is to read: `baked` when there is such a file, else `path`.
@derive(Eq, Show)
pub struct FileWant {
    pub path: str
    pub baked: str = ""
    /// Only the checksum is asked for. The host answers with what `answer_to` makes of the file.
    pub look: bool = false
    /// A positive bound refuses the file before allocating its body. Zero keeps ordinary unbounded reads.
    pub max_bytes: u64 = 0
    /// A bounded immutable-store packet, for the save root rather than the asset folder. Empty for an ordinary read.
    @sack.Saved(skip: "the owning source saves its bounded transaction and reissues it after checking its immutable root")
    pub overlay: Vec<u8> = []
}

/// The answer to a request from the file that the host has read for it. It takes the checksum, so call it on the thread that
/// read the file.
pub fn answer_to(want: FileWant, move file: File) -> File

/// How to ask for a file.
pub struct FileHow {
    /// A second path to try first, such as the baked form of an asset.
    pub baked: str = ""
    /// A positive maximum for a bounded loader, such as terrain pages. The host enforces it before reading.
    pub max_bytes: u64 = 0
}

/// The files a game asked for. Paths use `/` and start at the game's asset folder.
pub struct Files {
    // private state
}

/// A fresh store-request generation. It stays outside snapshots, and is used only by an opted-in source.
pub fn Files.overlay_generation(mut f: Files) -> Option<u64>

/// For a page that covers the game while it loads. Call it in each `update` in which the page is open: with `.Files` while
/// the game's own files come, and then with `.Picture`. The host takes note of what the picture of the first such frame names
/// and brings all of it. The answer says how far it was when this frame began. A page that closes says `.Nobody`.
///
/// `.None` from a host that shows no pictures, such as a test. Then there is nothing to wait for. `engine/pages` does all of
/// this.
pub fn Files.await_picture(mut f: Files, awaits: Awaits) -> Option<Arriving>

/// Whether the program was started to show files in their new form when they change, as `--watch` does. A package that loads
/// files then looks at them with `look`.
pub fn Files.is_watched(f: Files) -> bool

/// Whether there is an asset folder at all. False in a test that gave `sack.headless` no files. A file that is
/// missing there is no mistake of the game, so a package that loads files keeps it out of `cx.problems`.
pub fn Files.has_folder(f: Files) -> bool

/// The file that a constant names, or `.None` while it is on its way: `cx.files.read(LEVEL)`. The first call asks for it. It
/// stays here until `forget`, so later calls read nothing again. One that cannot be read is named in `cx.problems`, unless
/// it is `optional`. Text and data come this way, because Blood has no `include`.
pub fn Files.read(mut f: Files, asset: Asset) -> Option<view File> from

/// Says that a file is there and makes no sense, such as a level with a mistake. From then on `read` answers with `why`, as
/// for one that is not there, `missing` names it, and `cx.problems` says why. When somebody corrects the file, `read` brings
/// it again.
pub fn Files.refuse(mut f: Files, asset: Asset, why: str)

/// The files that `read` was asked for and that are of no use: they are not there, or `refuse` was called for them. Those that are
/// `optional` are not among them. The loading page of `engine/pages` names them.
pub fn Files.missing(f: Files) -> Vec<str>

/// The files that `read` was asked for and that are still on their way. The loading page of `engine/pages` waits for them. What a
/// package loads is not among them, because a game may let sounds come while it is played.
pub fn Files.coming(f: Files) -> Vec<str>

/// Like `read`, and hands the file over when it is there. A call after that reads it again. It is for packages that load
/// files, which say themselves what they lack.
pub fn Files.take(mut f: Files, path: str, how: FileHow = FileHow {}) -> Option<File>

/// Exchanges an immutable-store packet through the same recorded input as a file. The caller reserves the request,
/// reply and checkpoint copies, and uses a distinct checksum-bearing path for each request.
pub fn Files.overlay(mut f: Files, path: str, packet: [u8], max_reply: u64) -> Option<File>

/// Cancels a restored source's obsolete store request, including an unsent frame packet. A dispatched host job may
/// finish, but its checksum-bearing reply has no slot left to enter.
pub fn Files.cancel_overlay(mut f: Files, path: str)

/// What the file at `path` holds now, as `sum_of` its bytes, or `.None` while the host reads it. 0 when it cannot be read.
/// The next call after an answer looks again. It takes nothing away from `read` and `take`. A recording has a short line for
/// it when the answer is another one than before.
pub fn Files.look(mut f: Files, path: str) -> Option<u64>

/// Drops a file, so the next `read` asks for it again.
pub fn Files.forget(mut f: Files, asset: Asset)

/// How many files are still on their way. A loading screen waits for 0.
pub fn Files.waiting(f: Files) -> u64

/// Why `path` cannot name a file in the asset folder, or `.None` when it can. A host asks this before
/// it touches the disk. It must also refuse a link that leads out of the folder.
pub fn path_fault(path: str) -> Option<str>

/// What to tell someone who asked for a file that is not there. `names` are the paths that are.
pub fn missing_file(path: str, names: Vec<str>) -> str

/// Answers a request from a map of paths to bytes, which stands in for the disk in a headless run.
pub fn file_from(files: Map<str, Vec<u8>>, want: FileWant) -> File
```

## `sim.blood`: Headless runs

```blood
pub struct Headless {
    pub seed: u64 = 1
    pub saves: Vec<SaveEntry> = []
    /// The asset folder: what the game's file requests find, by path.
    pub files: Map<str, Vec<u8>> = Map.new()
}

/// A running game with no window. Read `world`, `cx` and `scene` directly.
pub struct Sim<G> {
    pub world: G
    pub cx: Ctx
    /// The picture from the last frame.
    pub scene: Scene
    /// Every sound so far.
    pub heard: Vec<Cue>
    /// The samples the game pushed in the last frame.
    pub samples: Vec<f32>
    /// Every rumble so far.
    pub rumbles: Vec<Rumble>
    /// The asset folder. A test may change it between steps.
    pub files: Map<str, Vec<u8>>
    /// The voice of this test: whether a screen reader runs, and the languages that it speaks. Empty is all of them.
    pub screen_reader: bool = false
    pub tongues: Vec<str> = []
    // private state
}

/// `let t = sack.headless<Swarm>()`.
pub fn headless<G: Game + World>(how: Headless = Headless {}) -> Sim<G>

/// Whether the game has ended: the window was closed, or the game asked for it with `cx.window.close()`. Then `step` and
/// `frame` do nothing more, and `relaunch` starts the game again.
pub fn Sim.is_over<G>(t: Sim<G>) -> bool

/// Runs `n` frames of exactly one fixed step each. The picture shows the last step exactly.
pub fn Sim.step<G: Game + World>(mut t: Sim<G>, n: u64)

/// Runs one frame of any length as a display would, for testing what depends on its rate.
pub fn Sim.frame<G: Game + World>(mut t: Sim<G>, elapsed_ns: u64)

/// The player closes the window: one last frame, in which `cx.window.is_closing()` says yes.
pub fn Sim.close<G: Game + World>(mut t: Sim<G>)

/// What was read aloud since the last call, for a player who wants that: `t.cx.wish(sack.Wishes { aloud: .Always })`. A line that was
/// cut off before its end has ` (cut off)` behind it.
pub fn Sim.said<G>(mut t: Sim<G>) -> Vec<str>

/// Runs a recording to its end. The answer can be stepped further. `files` stands in for the asset
/// folder. A recording of a real run also says when each file arrived, and what was in it.
///
/// `sack.replay<Swarm>(sack.Recording.parse(text)?, files)?.dump()`
pub fn replay<G: Game + World>(r: Recording, files: Map<str, Vec<u8>> = Map.new()) -> Sim<G> fails { BadRecording }

/// Writes down from now on what is done in this run, for `recording`. Call it before the first step, because a run can only be
/// built from its beginning.
pub fn Sim.record<G>(mut t: Sim<G>)

/// The run so far as the text of a recording: what a bot in a test does, for `sack profile --replay FILE` and `sack run --replay
/// FILE`. File arrivals keep their original frames. Playback needs the same file bytes and refuses incompatible
/// alternatives before the game starts. Empty without `record`.
pub fn Sim.recording<G: World>(t: Sim<G>) -> str

/// Which made-up device a test plays on: `t.tap(.PadSouth, pad: 2)`. Without it a button of a gamepad is one of the
/// first pad, and everything else comes from the first keyboard.
@derive(Copy)
pub struct Hand {
    pub pad: u8 = 0
    pub keys: u8 = 0
}

/// Input arrives at the start of the next frame. What no window would send now does not arrive, and `t.problems()` says why.
pub fn Sim.send<G>(mut t: Sim<G>, e: InputEvent, by: Hand = Hand {})
pub fn Sim.hold<G>(mut t: Sim<G>, b: Button, by: Hand = Hand {})
pub fn Sim.release<G>(mut t: Sim<G>, b: Button, by: Hand = Hand {})
pub fn Sim.tap<G>(mut t: Sim<G>, b: Button, by: Hand = Hand {})

/// Points at a place in the 2D world, as one sees it now: through `cx.camera`, or through a film that shows.
pub fn Sim.point_at<G>(mut t: Sim<G>, world: math.Vec2)

/// How many times this sound's path was played, with or without a caption.
pub fn Sim.heard<G>(t: Sim<G>, sound: Sound) -> u64

/// What went wrong so far, one line each with the package that says so: refused calls, stale ids, things that
/// lack what they need. A good game has none.
pub fn Sim.problems<G>(t: Sim<G>) -> Vec<str>

/// What the systems have drawn with `cx.debug` and what still shows, in the order they drew it.
pub fn Sim.marks<G>(t: Sim<G>) -> Vec<DebugMark>

/// `problems` as one text, for a test: a failing `assert` shows text, and shows nothing of a list.
///
/// `assert t.problem_text() == ""`
pub fn Sim.problem_text<G>(t: Sim<G>) -> str

/// The live state dump as JSON. Compare two runs with `a.dump() == b.dump()`.
pub fn Sim.dump<G: World>(t: Sim<G>) -> str

/// Quits and starts again with the same save data.
pub fn Sim.relaunch<G: Game + World>(t: Sim<G>) -> Sim<G>

/// The dump of a fresh headless run after `steps` fixed steps: the design tool's third output.
pub fn dump_at<G: Game + World>(steps: u64, how: Headless = Headless {}) -> str
```

## `record.blood`: Recordings of a run, as text

```blood
/// What is wrong with a recording, and in which line.
@derive(Eq, Show)
pub struct BadRecording { pub line: u64, pub why: str }

/// The whole message: `line 7: ..`, or without a line when it is about the recording as a whole.
pub fn BadRecording.text(e: BadRecording) -> str

/// Everything a run needs to happen again: the seed, the saves, and what each frame brought.
///
/// A good moment of a run is a recording too. It holds everything from the start, because a run can
/// only be built from its start, and `skip` says how much of it only leads up to the moment.
pub struct Recording {
    pub seed: u64 = 1
    pub saves: Vec<SaveEntry> = []
    pub frames: Vec<FrameIn> = []
    /// Whether it says when each file arrived. One written by hand does not, and then every file
    /// arrives one frame after the game asks.
    pub own_files: bool = false
    /// How many frames only lead up to what it shows.
    pub skip: u64 = 0
    /// What `world_shape` gave for the world it was made with, or 0 when it does not say.
    pub shape: u64 = 0
    /// Opening-page order: 1 holds the first step, 0 is an older recording or a game without an opening page.
    pub opening: u64 = 0
    /// Movement respects the player's action overrides from version 1. Zero is an older recording.
    pub movement: u64 = 0
    // private state
}

/// A recording of these frames, whose files are in them.
pub fn Recording.of(seed: u64, move frames: Vec<FrameIn>) -> Recording

/// Seconds from its first frame to its last, with the ones that only lead up to what it shows.
pub fn Recording.seconds(r: Recording) -> f64

/// How many frames have run after so many seconds.
pub fn Recording.frame_at(r: Recording, seconds: f64) -> u64

/// The part between two moments, in seconds from the start of the run. What comes after it is left out.
pub fn Recording.cut(r: Recording, from: f64, to: f64) -> Recording

/// Its text, which `parse` reads again. Files are in it by size and checksum, not by content.
pub fn Recording.text(r: Recording) -> str

/// Turns frames into the text of a recording while a run goes on. The text can be stored after every
/// frame, so a crash loses nothing that matters.
pub struct RecordingWriter {
    // private state
}

/// A writer that has seen no frame yet.
pub fn RecordingWriter.new() -> RecordingWriter

/// The start of a recording. `shape` is what `world_shape` gives for the game's world, or 0 to leave it out.
pub fn RecordingWriter.begin(_w: RecordingWriter, boot: Boot, shape: u64 = 0, opening: u64 = 0) -> str

/// Adds one frame to `out`. Quiet frames are held back until something happens or `flush` is called.
pub fn RecordingWriter.add(mut w: RecordingWriter, f: FrameIn, mut out: str)

/// Refuses a field that no recording would keep, so that none is lost in silence.
pub fn derive_recorded(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }

/// Writes the frames that `add` held back.
pub fn RecordingWriter.flush(mut w: RecordingWriter, mut out: str)

/// A whole run in memory, for a game that keeps its last seconds when something good or bad happened.
/// An hour of play takes 5 to 16 MB.
pub struct Tape {
    // private state
}

/// A tape of a run that has not begun.
pub fn Tape.new(boot: Boot, shape: u64 = 0, opening: u64 = 0) -> Tape

/// Adds one frame.
pub fn Tape.add(mut t: Tape, f: FrameIn)

/// The text of a recording that shows the last `seconds` of the run, and up to one second more.
pub fn Tape.last(mut t: Tape, seconds: f32) -> str

/// A number for the shape of a world: the fields of every type in it, and in the types that those hold. A
/// saved run or a recording that names another one was made with another version of the game.
pub fn world_shape<W: World>() -> u64

/// What to tell someone who runs a recording of another version of the game.
pub const OTHER_VERSION: str = "this was recorded with another version of the game, so it may end differently"

/// Refuses an old recording only when an action override changes ordinary movement. Hosts call it
/// before running and after each recorded frame, so a later rebind is named at that frame too.
pub fn check_recorded_movement(version: Option<u64>, input: Input, frame: u64 = 0) fails { BadRecording }

/// Checks this recording against the action overrides currently chosen by its players.
pub fn Recording.check_movement(r: Recording, input: Input, frame: u64 = 0) fails { BadRecording }

/// Refuses a recording made with the earlier opening-page order. Ordinary games keep reading their recordings unchanged.
pub fn Recording.check_opening(r: Recording, opening: u64) fails { BadRecording }

/// Reads a recording. The bytes of its files are not in it: whoever runs it takes them from the asset
/// folder.
pub fn Recording.parse(text: str) -> Recording fails { BadRecording }

/// The files that must be in the map given to `sack.replay` or `replay.open`, each once.
/// With `frame`, only that frame's files, bounded by their recorded sizes, for `frame_with`.
pub fn Recording.files_needed(r: Recording, frame: Option<u64> = .None) -> Vec<FileWant>

/// Its frames, with the bytes of every file in place. A file that is gone or changed is refused,
/// because the run would end differently. When both source and baked forms exist, the recorded bytes win.
pub fn Recording.frames_with(r: Recording, files: Map<str, Vec<u8>>) -> Vec<FrameIn> fails { BadRecording }

/// One frame with its recorded files checked and filled in. Read `files_needed(.Some(n))`
/// and release each frame after advancing to replay large immutable sources in bounded memory.
/// Unlike `frames_with`, this checks only this frame; it may refuse a changed file later in the run.
pub fn Recording.frame_with(r: Recording, frame: u64, files: Map<str, Vec<u8>> = Map.new()) -> FrameIn fails { BadRecording }
```

## `host.blood`: The platform boundary

```blood
@derive(Show)
pub struct HostError { pub why: str }

/// The whole message.
pub fn HostError.text(e: HostError) -> str

/// What the platform knows before the first frame.
pub struct Boot {
    pub seed: u64 = 1
    pub saves: Vec<SaveEntry> = []
    /// Asks for `FrameOut.snapshot` in the last frame, whoever ends the run.
    pub snapshot_last: bool = false
    /// The movement version of a recording being played, or None for a live run. Never snapshot state.
    pub recorded_movement: Option<u64> = .None
}

/// Everything a platform supplies. A port implements `boot`, `next_frame`, `present` and `log`.
pub service Host default Host.Desktop {
    /// Called before boot only for a world with an opening hold. Recorders keep this order and shape, and refuse
    /// recordings of the earlier order before running a frame. Hosts that do not record need no implementation.
    fn opening(order: u64, shape: u64) fails { HostError } {}
    fn boot() -> Boot fails { HostError };
    /// Makes the window match `window`, waits for the display, and reports what happened.
    fn next_frame(window: Window) -> FrameIn fails { HostError };
    /// Draws the scene, starts the sounds, stores the saves and writes the state dump when asked.
    fn present(out: FrameOut) fails { HostError };
    fn log(line: str);
    /// The run is over, and a thread is still at work on a job, which nobody can stop. A host with a program of its own stores what it has
    /// to and ends the program here. `why` is what `HostError.why` says when the run stopped by a fault, and empty otherwise. When this
    /// returns, the run waits for the job. A host that has no `leave` does nothing here.
    fn leave(why: str) {}
}

/// The core has no window of its own, so a `run` without a platform fails with this message.
pub layer Host.Desktop: Host

/// Runs a game until the player closes it. This is a game's whole `main`.
pub fn run<G: Game + World + std.Portable + std.Shareable + std.Storable>() needs { Host, std.tasks.Tasks } fails { HostError }

/// `run`, and lends the world to `each` before every picture is drawn. There a game hands what the engine's
/// scene cannot hold, such as its menus or its effects, to the package that draws it. `each` reads the world and
/// cannot change it, so a run stays a function of its seed and its input.
pub fn run_with<G: Game + World + std.Portable + std.Shareable + std.Storable>(each: (G) -> ()) needs { Host, std.tasks.Tasks } fails { HostError }
```

## `heavy.blood`: Work that several threads share

```blood
/// Marks the part of a module that has work to share: `pub crew: sack.Crew = sack.Crew.new()`. The module
/// implements `sack.Heavy` for that part. A dump and a snapshot leave it out, because no work is on its
/// way between two hooks.
@derive(Copy)
pub struct Crew {
    // private state
}

/// The default value of the field.
pub fn Crew.new() -> Crew

/// A module calls these three at the start of its `step`, `begin_step` and `end_step`. `module` is its
/// namespace. They notice when a game does a step twice, or one half without the other, and tell
/// `cx.problems` what to do.
///
/// A function that takes the seconds from the game, such as `step_for`, passes them on as `seconds`. Then a game may
/// call it as often as it wants to.
pub fn Crew.step(mut c: Crew, module: str, mut cx: Ctx, seconds: Option<f32> = .None)

/// See `Crew.step`.
pub fn Crew.begin_step(mut c: Crew, module: str, mut cx: Ctx, seconds: Option<f32> = .None)

/// See `Crew.step`. False when there was no first half. Then the module leaves the second half out.
pub fn Crew.end_step(mut c: Crew, module: str, mut cx: Ctx) -> bool

/// What a module with work to share implements for its part. Nobody else calls these.
pub trait Heavy {
    /// The part's `sack.Crew`: `p.crew`. By that field the engine finds the part.
    fn crew(p: Self) -> Crew
    /// Goes on with the work until there are pieces to hand out, and returns how many. 0 when the work is
    /// done, or when there is none.
    fn share(mut p: Self) -> u64
    /// Swaps piece `at` with what lies on the desk, which is an empty part. It is called before the piece
    /// is done and once more after it.
    fn trade(mut p: Self, mut desk: Self, at: u64)
    /// Does the piece on the desk. Others are done at the same time, so it can only read the part.
    fn work(p: Self, mut desk: Self)
}

/// A world that is written by hand and has no `World.desk`.
pub struct NoDesk {}

/// Does the work that waits in the world, on every thread that `std.tasks.Tasks` gives. It returns how many threads could
/// work on it at once, which is 1 when there was nothing to hand out.
///
/// `desks` is memory for the next time, one for each thread that can work at once. `sack.run` puts the first one in before the
/// first frame, and calls this where a game says `heavy(mut w)`.
pub fn work_together<G: World + std.Portable + std.Shareable + std.Storable>(mut w: G, mut desks: Vec<G>) -> u64 needs { std.tasks.Tasks }
```

## `vec.blood`: Colour and vector helpers

```blood
/// The angle `v` points at.
pub fn angle_of(v: math.Vec2) -> f32

/// The unit vector that points at `radians`.
pub fn from_angle(radians: f32) -> math.Vec2

/// `v`, shortened to `max` when it is longer.
pub fn clamp_length(v: math.Vec2, max: f32) -> math.Vec2

@derive(Copy, Eq, Show, Dump)
pub struct Color {
    pub r: f32 = 1.0
    pub g: f32 = 1.0
    pub b: f32 = 1.0
    pub a: f32 = 1.0
}

pub const Color.WHITE: Color = Color { r: 1.0, g: 1.0, b: 1.0, a: 1.0 }
pub const Color.BLACK: Color = Color { r: 0.0, g: 0.0, b: 0.0, a: 1.0 }
pub const Color.GRAY: Color = Color { r: 0.5, g: 0.5, b: 0.5, a: 1.0 }
pub const Color.RED: Color = Color { r: 0.9, g: 0.2, b: 0.2, a: 1.0 }
pub const Color.ORANGE: Color = Color { r: 0.95, g: 0.55, b: 0.15, a: 1.0 }
pub const Color.YELLOW: Color = Color { r: 0.95, g: 0.85, b: 0.2, a: 1.0 }
pub const Color.GREEN: Color = Color { r: 0.25, g: 0.75, b: 0.3, a: 1.0 }
pub const Color.BLUE: Color = Color { r: 0.2, g: 0.4, b: 0.9, a: 1.0 }
pub fn Color.rgb(r: f32, g: f32, b: f32) -> Color
```

## `aloud.blood`: Menus that are read aloud, for somebody who cannot see them or cannot read them well

```blood
/// When the menus are read aloud.
@derive(Copy, Eq, Show, std.Json)
pub enum Aloud {
    /// While the computer says that a screen reader runs.
    WithScreenReader
    Always
    Never
}

/// The slowest and the fastest voice that a player can ask for.
pub const SLOWEST_VOICE: f32 = 0.5
pub const FASTEST_VOICE: f32 = 3.0

/// Sentences of the voice itself, in the language of the menus. `engine/pages` says them.
@derive(Eq)
pub struct Phrases {
    /// What is read first of all once the voice is on: how to turn it off again.
    pub opening: str = ""
    /// How a line begins that is for one of several players.
    pub player: str = "Player {n}"
}

/// `cx.speech`: what the game wants to be read aloud. See the top of this file.
pub struct Speech {
    // private state
}

/// For whom a line is.
@derive(Copy)
pub struct SayHow { pub player: Option<Player> = .None }

/// Lets a line be read when the voice has nothing better to do. Without a player who wants that, nothing happens. Say it once, at the
/// moment when it becomes true, and not in each frame.
pub fn Speech.say(mut s: Speech, text: str, how: SayHow = SayHow {})

/// Reads all that is on the screen, with the texts that changed by themselves. The pages have a key for it.
pub fn Speech.read_again(mut s: Speech)

/// Says how the menus speak. The pages do it. Calling it with the same phrases in each frame costs nothing.
pub fn Speech.use_phrases(mut s: Speech, p: Phrases)

/// What a frame gives a host to read aloud.
pub struct Spoken {
    pub lines: Vec<str> = []
    pub again: bool = false
    /// They are here when they are new.
    pub phrases: Option<Phrases> = .None
}

/// What a host knows when it asks a `Reader` what to do.
@derive(Copy)
pub struct Listening {
    /// The player wants it, and there is a voice for the language.
    pub on: bool = true
    /// Seconds since the last frame.
    pub dt: f32 = 0.0
    /// The voice still reads the last line.
    pub busy: bool = false
    /// The game itself speaks, on `sound.Bus.SPEECH`.
    pub game_speaks: bool = false
    /// The window does not have the focus.
    pub away: bool = false
}

/// What the voice does now.
@derive(Eq, Show)
pub struct Reads {
    /// Cut off what is being read.
    pub stop: bool = false
    pub begin: Option<str> = .None
}

/// Decides what is read aloud, by what two frames show. A host keeps one, calls `hear` once for each frame, and lets its voice do what the
/// answer says.
pub struct Reader {
    // private state
}

/// For a host that begins.
pub fn Reader.new() -> Reader

/// The language in which it reads: that of the menus, such as `nl` or `pt-PT`.
pub fn Reader.language(r: Reader) -> str

/// One frame: what the game said, what is on the screen, and how things stand. Call it also while nobody listens, with an empty
/// `OnScreen`, or the phrases are lost.
pub fn Reader.hear(mut r: Reader, said: Spoken, shown: OnScreen, now: Listening) -> Reads
```

## `arrangement.blood`: Atomic recorded entity arrangements, with an exact before-state guard and part ownership checks

```blood
/// A version-one recorded arrangement. The optional editor data never enters the world's shape.
@derive(std.Json)
pub struct Arrangement {
    pub shape: u64
    pub before: str
    pub after: str
    pub editor: str = ""
}

/// Encodes one saved value for a tool. Reading it requires the same type and all of its bytes.
pub fn saved_text<T: Saved>(value: T) -> str fails { BadSnapshot }

/// Reads a value written by saved_text, refusing trailing bytes or malformed text.
pub fn saved_value<T: Saved>(text: str) -> T fails { BadSnapshot }

/// A part's answer about data it owns outside component stores.
pub struct ArrangementCheck { pub handled: bool, pub why: str = "" }

/// Entity identities before and after a structural gesture, with a part's ownership answer.
pub struct ArrangementLife { pub before: Vec<Id>, pub after: Vec<Id>, pub handled: bool = false, pub why: str = "" }

/// Called by derived worlds for a part's arrangement lifecycle.
pub fn part_arranged<P: Part>(mut p: P, before: Vec<Id>, after: Vec<Id>) -> ArrangementCheck

/// Whether an arrangement removes an entity, including replacement at the same slot.
pub fn arrangement_removed(before: Vec<Id>, after: Vec<Id>) -> bool

/// A resource without entity references needs no retirement hook. Unknown ownership refuses the change by its resource name.
pub fn arrangement_resource_ok<T: Dump>(value: T) -> bool

/// A guarded edit of an entity arrangement. Unrelated resources, context, clock, files and host state stay live.
pub fn arrangement<W: World>(before: W, after: W, editor: str = "") -> Edit fails { BadSnapshot }

/// Applies a recorded arrangement atomically. An incompatible or diverged world stays exactly as it was.
pub fn apply_arrangement<W: World>(mut world: W, text: str) -> str
```

## `arriving.blood`: How a loading page waits for the first picture of a game

```blood
/// What a page that covers the game waits for: see `Files.await_picture`.
@derive(Copy, Eq, Show)
pub enum Awaits {
    /// No page is open.
    Nobody
    /// The game's own files. The host brings what the pictures name, and holds up no frame for it.
    Files
    /// Everything that the picture of the first such frame names.
    Picture
}

/// How far the host is with the files and graphics programs of the picture that a page waits for.
@derive(Eq, Show)
pub struct Arriving {
    /// The host knows what the picture names. False until a page waits for one and it has been drawn.
    pub noted: bool = false
    /// How many files and graphics programs it names, and how many can be shown. A file that cannot be loaded counts too,
    /// because nobody has to wait for it. `programs` and `prepared` identify the graphics part of these totals.
    pub named: u64 = 0
    pub there: u64 = 0
    /// How many of `named` are graphics programs, and how many of those are ready.
    pub programs: u64 = 0
    pub prepared: u64 = 0
    /// The names of the first few that are on their way.
    pub waits: Vec<str> = []
}

/// Whether the picture has everything that it names.
pub fn Arriving.is_whole(a: Arriving) -> bool

/// Adds a host's graphics preparation to the picture totals without disguising it as file loading.
pub fn Arriving.add_programs(mut a: Arriving, prepared: u64, programs: u64)

/// What a host remembers of the picture that a page waits for. After each picture:
/// `if s.awaited.wants(out.awaits) { s.awaited.note(names) }`.
pub struct Awaited {
    // private state
}

/// Waits for no picture.
pub fn Awaited.new() -> Awaited

/// Whether the names of the picture that was just drawn have to be noted. `awaits` came with it.
pub fn Awaited.wants(mut a: Awaited, awaits: Awaits) -> bool

/// The models and images that the picture names. One that is there twice counts once.
pub fn Awaited.note(mut a: Awaited, names: Vec<str>)

/// The answer for `FrameIn.picture`. `is_coming` says whether something is on its way and cannot be shown yet.
pub fn Awaited.answer(a: Awaited, is_coming: (str) -> bool) -> Arriving
```

## `asset_inputs.blood`: Authored data takes ordinary file replies before gameplay sees it

```blood
/// A marked resource or component accepts authored assets before a fixed step.
/// Its type says `@sack.World(loads: true)`. Waiting returns false; no clock or host service is available here.
pub trait Loads {
    fn load_assets(mut value: Self, mut cx: Ctx) -> bool
}

/// Called by derived worlds for marked resources.
pub fn load_assets<T: Loads>(mut value: T, mut cx: Ctx) -> bool

/// Called by derived worlds for marked component stores. Every independent request gets its turn.
pub fn load_asset_store<T: Loads + std.Storable>(mut store: Store<T>, mut cx: Ctx) -> bool

/// Called by derived worlds: marked components can also answer bounded ordinary recorded edits.
pub fn inspect_asset_store<T: Loads + Dump + std.Storable>(mut store: Store<T>, path: str, mut q: Inspection)
```

## `bodies.blood`: The small part of a physics package that another module needs to read and push a body

```blood
/// A body's current motion, in world axes. Mass is kilograms, velocity metres a second and spin radians a second.
@derive(Copy, Eq, Dump)
pub struct BodyMotion {
    pub mass: f32
    pub velocity: math.Vec3 = math.Vec3.ZERO
    pub spin: math.Vec3 = math.Vec3.ZERO
}

/// Physics that another module can use without depending on its solver. A 2D adapter maps its plane into world axes.
pub trait Bodies {
    /// Takes in new entities and edits, without advancing time. False when a step already runs or preparation failed.
    fn prepare(mut b: Self, transform: Store<Transform3>, mut cx: Ctx) -> bool;
    /// An enabled dynamic body's actual mass and motion. None for a missing, fixed, kinematic or disabled body.
    fn motion(b: Self, entity: Id) -> Option<BodyMotion>;
    /// Adds a continuous force in newtons at a world point. The next physics step consumes it.
    fn push(mut b: Self, entity: Id, force: math.Vec3, at: math.Vec3);
}
```

## `camera_hold.blood`: One picture for several: the camera shows everybody, and comes as close as that allows

```blood
/// How `Camera2.hold` shows them. What is 0 it finds by itself.
@derive(Copy)
pub struct HoldHow {
    /// Room around the outermost ones, in units of the world. By itself it is an eighth of the height of `least`.
    pub margin: f32 = 0.0
    /// The smallest area that it shows, so that one alone does not fill the picture. By itself it is what the camera showed before.
    pub least: math.Vec2 = math.Vec2.ZERO
    /// The largest one. Whoever is so far from the others that this does not hold them is left out. By itself it is three times as wide and
    /// as high as `least`.
    pub most: math.Vec2 = math.Vec2.ZERO
}

/// What `Camera2.hold` and `Camera2.stay_in` remember. The engine keeps it.
@derive(Copy, Eq, Dump)
pub struct Held {
    // private state
}

/// Shows all of these places in one picture. See the top of this file. Places that are no numbers do not count, and without a single one the
/// picture stays where it is. Of two that are too far apart for one picture the first one counts, and of several those who are together.
/// `shows` says who is in it.
pub fn Camera2.hold(mut c: Camera2, places: [math.Vec2], how: HoldHow = HoldHow {})

/// Whether a place in the world is in the picture. For an arrow at the edge that points at somebody, or to bring back who was left behind.
pub fn Camera2.shows(c: Camera2, place: math.Vec2) -> bool

/// The edges of the level, from its lower left corner to its upper right one. The picture shows nothing outside of them, whatever the zoom
/// is, and a level that is smaller than the picture stands in the middle of it. Once is enough. Two corners without an area between them
/// take the edges away again.
///
/// `cx.camera.stay_in(math.Vec2.ZERO, math.Vec2.new(80.0, 20.0))`
pub fn Camera2.stay_in(mut c: Camera2, low: math.Vec2, high: math.Vec2)
```

## `captions.blood`: Words for sounds on a temporary plate, or in an optional reserved band

```blood
/// Where a sound is, relative to whoever hears it. A flat pan has left, centre and right.
@derive(Copy, Eq, Show, Saved)
pub enum SoundSide { Center, Left, Right, Ahead, Behind, Above, Below }

/// A sound of a mixer, for the host's captions. `cx.audio.play` already has this in its cue.
@derive(Saved)
pub struct SoundCaption {
    /// A short line, or a key in the menus' texts.
    pub text: str
    pub side: SoundSide = .Center
    /// The named sound was heard through a wall. It is a fact for the host, not part of the text key.
    pub muffled: bool = false
}

/// Hands a mixer's description to the host without knowing whether the player wants captions. Empty descriptions cost nothing.
pub fn Audio.caption(mut a: Audio, text: str, side: SoundSide = SoundSide.Center, muffled: bool = false)

/// The side of a sound that has only a stereo pan.
pub fn caption_side(pan: f32) -> SoundSide

/// Captions outside the game. Off keeps no lines, translates nothing and asks for no drawing.
pub struct Captions {
    // private state
}

/// A host's empty caption list, with no allocated room until a sound is named.
pub fn Captions.new() -> Captions

/// Updates the captions of a frame. The master and bus volumes do not remove them: somebody who muted the sound still needs them.
pub fn Captions.hear(mut c: Captions, out: FrameOut, dt: f32)

/// The text keys needed for the visible lines. Empty while off. A UI layer translates just these.
pub fn Captions.keys(c: Captions) -> Vec<str>

/// What is shown now, in the menus' language. `words` contains the keys that the UI translated, and a line with no key stays as written.
pub fn Captions.text(c: Captions, language: str, words: [(str, str)] = [], wait_for_words: bool = false) -> Vec<str>

/// The game picture and the available caption area in physical pixels. A plate keeps the game full-sized.
@derive(Copy, Eq)
pub struct CaptionFit {
    /// Whether the player chose the permanent band below a fitted game picture.
    pub reserved: bool = false
    /// Host controls below the reserved caption text, in physical pixels.
    pub controls: f32 = 0.0
    pub game: [f32; 4]
    pub band: [f32; 4]
    pub font: f32
    pub row: f32
    pub unit: f32
    pub scale: f32
}

/// Keeps the full picture for a temporary plate, or fits it above the player's reserved band. Up to three rows keep the requested letter size.
pub fn caption_fit(size: math.Vec2, wishes: Wishes, density: f32 = 1.0, bottom: f32 = 0.0) -> CaptionFit

/// Whether a physical pointer is inside the game picture. A reserved band or its margins take no presses; a temporary plate keeps the original coordinates.
pub fn CaptionFit.holds(f: CaptionFit, at: math.Vec2) -> bool

/// Maps into the game's coordinates, clamping outside positions to its nearest edge, as at the edge of a window. `holds` decides presses.
pub fn CaptionFit.point(f: CaptionFit, at: math.Vec2) -> math.Vec2

/// The translated captions currently shown by a silent test. Off is empty. This reads the host's output, not the game's settings.
pub fn Sim.captions<G>(t: Sim<G>) -> Vec<str>

/// Keys needed by a UI's text table in a headless test. Real hosts ask through their renderer instead.
pub fn Ctx.caption_keys(cx: Ctx) -> Vec<str>

/// What a declaration lacks for sound captions. Calling this is optional, so a game that names none keeps its usual checks.
pub fn Sound.problems(s: Sound) -> Vec<str>

/// Keeps the last pointer fit without creating motion when a gamepad player has not moved the mouse.
pub struct CaptionPointer { pub fit: Option<CaptionFit> = .None }

/// Maps live input into the unchanged game coordinates. Recorded and scripted events are already in those coordinates.
pub fn CaptionPointer.map(mut pointer: CaptionPointer, fit: Option<CaptionFit>, mouse: math.Vec2, events: Vec<InputEvent>, captured: bool = false) -> Vec<InputEvent>
```

## `eyes.blood`: Colours for people who do not see all of them

```blood
/// Eight colours for who is who: blue, gold, cyan and red, and then pink, sky blue, olive and pale green. The first four are far apart for
/// everybody, whichever cones they have, and all eight still well. Each has a contrast of 3 to 1 on a dark ground. A game for fewer takes them
/// from the front.
///
/// **On a middle ground such as grass, put a dark edge around them.** Some of them are as bright as grass is, and to somebody without the cones for
/// green the red one looks just like it. `examples/geese` draws a dark disc a little larger behind each mark.
pub const PLAYER_COLORS: [Color; 8]

/// Who sees fewer colours: without the cones for red, for green or for blue.
@derive(Copy, Eq, Show)
pub enum Without { Red, Green, Blue }

/// The colour as somebody sees it who lacks one kind of cone, to look at a picture through their eyes.
pub fn Color.seen(c: Color, who: Without) -> Color

/// For whom two colours look alike, or `.None` when everybody tells them apart.
pub fn Color.alike_to(a: Color, b: Color) -> Option<Without>

/// Says which players nobody could tell apart by their colour, or nothing. The first two that look alike are enough.
pub fn colors_that_look_alike(colors: [Color], count: u64) -> str
```

## `flat_light.blood`: Light in flat pictures: lamps with a `Transform2`, and how dark it is where none of them shines

```blood
/// One lamp in a flat picture. `Scene.light2` and `draw_lights2` make it.
@derive(Copy)
pub struct Lamp2 {
    pub pos: math.Vec2
    /// The way a spot shines: `+X` of its transform.
    pub toward: math.Vec2
    pub light: Light
    // private state
}

/// The entity that has the light, or `.None` when a system drew it by itself.
pub fn Lamp2.entity(l: Lamp2) -> Option<Id>

/// Adds a lamp to a flat picture: `scene.light2(sack.Light.torch(), t)`. A spot shines along the `+X` of the place.
pub fn Scene.light2(mut s: Scene, light: Light, place: Transform2)

/// Puts every light of a flat game in the picture. How dark it is without them says `Scene.ambient`.
pub fn draw_lights2(mut cx: Ctx, transform: Store<Transform2>, light: Store<Light>)

/// Whether the flat things of the picture are lit by anything but even white light. Without that a renderer has nothing to work out.
pub fn Scene.is_dusky(s: Scene) -> bool

/// For a package that has a number of its own for `cx.unit`: `cx.expect_unit("phys2", "space.config.unit", 32.0)`. When the two differ
/// in a flat game with lamps, `cx.problems` has a line, because one of them is wrong then.
pub fn Ctx.expect_unit(mut cx: Ctx, package: str, name: str, unit: f32)
```

## `framing.blood`: The rules by which a camera shows several at once

```blood
/// How high the picture is going to be, or in 3D how far away the camera. Any number will do that is larger when more shows.
///
/// It grows as soon as it has to. It shrinks only after nobody has needed so much for a second.
@derive(Copy, Eq, Show, Dump)
pub struct Calm {
    pub goal: f32 = 0.0
    /// For so many seconds it has been more than it has to be.
    pub seconds: f32 = 0.0
}

/// At rest on `x`.
pub fn Calm.rest(x: f32) -> Calm

/// Moves on by `dt` seconds. The goal stays where it is while that lies between the two.
pub fn Calm.follow(mut c: Calm, least: f32, most: f32, dt: f32)

/// The range in which a picture rests. `needs` is what it has to show, and `least` the closest that it may come. Where nobody needs more than
/// `least` it goes all the way there.
pub fn rest_between(needs: f32, least: f32, most: f32) -> (f32, f32)

/// Leaves out whoever is too far from the others for one picture, and says whether somebody was. `fits` says whether these are near enough,
/// for a largest picture that is `share` as large as usual. `few` is the last answer, so that nobody goes in and out at the edge.
///
/// The one farthest from the middle of the others goes first. Of two the first one stays.
pub fn keep_together<T>(mut all: Vec<T>, few: bool, place: T -> math.Vec3, fits: (Vec<T>, f32) -> bool) -> bool

/// The shape of a picture in 2D, and the edges of the level that it shows.
@derive(Copy)
pub struct Framing {
    /// The size of the picture. Only its shape counts.
    pub view: math.Vec2
    /// The lower left and the upper right corner of the level. The same place twice is no level.
    pub low: math.Vec2 = math.Vec2.ZERO
    pub high: math.Vec2 = math.Vec2.ZERO
}

pub fn Framing.has_edges(f: Framing) -> bool

/// How high a picture is that has all between two corners in it. What lies outside of the level needs no room.
pub fn Framing.tall(f: Framing, low: math.Vec2, high: math.Vec2) -> f32

/// From the middle of a picture to its edges.
pub fn Framing.half(f: Framing, tall: f32) -> math.Vec2

/// `rest_between` for a picture in this level. More than it has to show is no reason to show what lies outside.
pub fn Framing.rest(f: Framing, needs: f32, least: f32, most: f32) -> (f32, f32)

/// The place nearest to `at` from which the picture shows nothing outside of the level. It is the middle of a level that is smaller.
pub fn Framing.place(f: Framing, at: math.Vec2, tall: f32) -> math.Vec2
```

## `glaze.blood`: The optional data of a sprite function

```blood
/// A sprite function attached to an entity or to a draw. `engine/glazes` makes these from generated components.
pub struct SpriteGlaze {
    pub program: u64
    pub values: [f32; 16] = [0.0; 16]
    pub images: [u32; 2] = [std.u32.MAX; 2]
    pub entity: u64 = 0
    pub draw: u64 = std.u64.MAX
}

/// Draws one sprite, as `draw_sprites` does for a store. A generated sprite function uses this same path for an immediate draw.
pub fn Scene.sprite(mut s: Scene, sprite: Sprite, place: Transform2)

/// Adds a sprite function for an entity before `draw_sprites`. Two functions on the same entity are named rather than silently mixed.
pub fn Scene.glaze_entity(mut s: Scene, move g: SpriteGlaze)

/// Binds a complete component store in linear time, naming entities that were bound twice.
pub fn Scene.glaze_store(mut s: Scene, bound: Vec<SpriteGlaze>)

/// Attaches a sprite function to the sprite just drawn.
pub fn Scene.glaze_last(mut s: Scene, move g: SpriteGlaze)
```

## `ground.blood`: Height ground shared by terrain authors and physics, without a dependency on either package

```blood
/// A square of upward-facing triangles, with 32-cell chunks. Its origin is the first height at X=0, Z=0.
/// Every cell uses the diagonal from (x,z) to (x+1,z+1). A placed Transform3 moves and scales that same origin.
pub trait HeightGround {
    /// Cells on each side. At least 32 and a multiple of 32.
    fn cells(g: Self) -> u32;
    /// World units between adjacent heights before the entity's scale.
    fn spacing(g: Self) -> f32;
    /// Height at a grid point, including the last row and column.
    fn height_at(g: Self, x: u32, z: u32) -> f32;
    /// True for a missing cell. No triangle belongs there.
    fn is_open(g: Self, x: u32, z: u32) -> bool;
    /// A mark of a chunk's geometry, including its one-cell neighbours. Different geometry needs a different mark,
    /// also after replacing a component. An unchanged mark avoids reading or rebuilding its triangles.
    fn stamp(g: Self, chunk_x: u32, chunk_z: u32) -> u64;
}
```

## `ground_pages.blood`: The small contract between a paged source and physics

```blood
/// A 32-cell collision chunk in the global fine grid.
@derive(Copy, Eq, Hash, Saved, Dump)
pub struct GroundChunkKey { pub x: u32 = 0, pub z: u32 = 0 }

/// Source geometry and the collision room left after source and drawing reservations.
/// Zero cells means its index has not arrived. `followed` names the last update frame, even then.
@derive(Copy)
pub struct PagedGroundInfo {
    pub cells: u32 = 0
    pub spacing: f32 = 0.0
    pub revision: u64 = 0
    pub followed: Option<u64> = .None
    pub room: u64 = 0
    pub failed: bool = false
}

/// One fine chunk and its one-cell halo, in global coordinates. It is temporary builder input.
/// Heights have `width` entries a row; open cells have `width - 1`. Unused array entries are zero.
@derive(Copy)
pub struct GroundChunk {
    pub key: GroundChunkKey
    pub cells: u32
    pub spacing: f32
    pub stamp: u64
    pub from_x: u32
    pub from_z: u32
    pub width: u32
    pub deep: u32
    pub heights: [f32; 1225] = [0.0; 1225]
    pub open: [u8; 1156] = [0; 1156]
}

/// Waiting and failed fine data are never an empty chunk or a height of zero.
pub enum GroundChunkRead { Ready(GroundChunk), Waiting, Outside, Failed }

/// A source lends only fine collision chunks and reserves pins and bytes before physics allocates.
pub trait PagedGround {
    /// Commits ready queued changes before any collision reads. Immutable sources have nothing to do.
    fn commit_ground(mut g: Self) {}
    /// A cheap geometry-only mark for an edited chunk. None keeps revision-only immutable sources unchanged.
    fn ground_stamp(g: Self, key: GroundChunkKey) -> Option<u64> { .None }
    /// Geometry, last follow frame and available collision room. This never starts I/O.
    fn ground_info(g: Self) -> PagedGroundInfo;
    /// Last followed player places in source-local metres, for collision admission priority.
    fn ground_places(g: Self) -> [math.Vec3];
    /// Atomically replaces this source's collision pins and byte reservation. False keeps the old ones.
    /// Requests leave through the author's existing `follow` in update, never through this call.
    fn pin_ground(mut g: Self, chunks: [GroundChunkKey], bytes: u64) -> bool;
    /// A fine chunk with its own immutable halo. A resident ancestor cannot answer Ready.
    fn ground_chunk(g: Self, key: GroundChunkKey) -> GroundChunkRead;
}
```

## `inspection.blood`: A tool can ask a resource for its editor without the engine knowing the package that owns it

```blood
/// A resource that has something to show in the inspector. `data` belongs to the package named by `kind`.
pub struct ResourceView { pub path: str, pub kind: str, pub data: str }

/// A query or a recorded change for a resource's editor. An empty `resource` asks every resource to describe itself.
pub struct Inspection {
    pub resource: str = ""
    pub what: str = "show"
    pub value: str = ""
    pub kind: str = ""
    pub data: str = ""
    pub why: str = ""
    pub handled: bool = false
    pub found: Vec<ResourceView> = []
}

/// The resources that have an editor in this build. Queries leave their gameplay state alone.
pub fn inspect_resources<W: World>(mut w: W) -> Vec<ResourceView>
```

## `jobs.blood`: Work that takes longer than a frame has: digging a cave, finding a long way, unpacking a picture

```blood
/// What can go on in the background. It gets no world and no `cx`, and cannot ask for a clock, for chance or for a file. So give it all
/// that it needs, chance as a seed. What it made stays in its own fields.
pub trait Job {
    fn run(mut job: Self)
}

/// The jobs of one kind that are on their way, as a field of the world or of a part. See the top of this file.
///
/// Looking for `Thread`, `Task`, `async`, `await` or a background worker? This is it.
pub struct Jobs<T> {
    // private state
}

/// The default value of the field.
pub fn Jobs.new<T>() -> Jobs<T>

/// How `Jobs.send` sends a job.
@derive(Copy)
pub struct JobHow {
    /// How much later it comes back, at the earliest in the next step or frame.
    pub seconds: f32 = 1.0
    /// False for a job that holds so much that nobody wants a second one, such as the bytes of a picture. It is not in a saved game
    /// then. After loading one nothing is away, and whoever sent it has to send it anew.
    pub saved: bool = true
}

/// Sends a job away, and `back` brings it: `digs.send(Dig { seed: 7 }, time, seconds: 0.5)`.
pub fn Jobs.send<T: Job>(mut j: Jobs<T>, move job: T, time: Time, how: JobHow = JobHow {})

/// The jobs that are due, in the order in which they left. Call it in each step or frame, in the hook that sends.
pub fn Jobs.back<T: Job + std.Storable>(mut j: Jobs<T>, time: Time) -> Vec<T>

/// How many jobs are away.
pub fn Jobs.len<T>(j: Jobs<T>) -> u64

/// Whether none is away.
pub fn Jobs.is_empty<T>(j: Jobs<T>) -> bool

/// Frees a job that came back and that nobody wants any more, on a thread. For one that holds much memory that is worth it.
pub fn Jobs.drop<T>(mut j: Jobs<T>, move job: T)
```

## `local_frame.blood`: Draws appended in a local coordinate frame

```blood
/// Draws in `place`: `scene.at(t) { mut local => local.model(sack.BOX, sack.Transform3 {}) }`.
/// Frames nest. Positions, rotations and uniform scale compose with `Transform3`; per-model stretch stays local.
/// Non-finite places are refused by name. Camera, sky, UI and 2D draws remain in their own coordinates.
/// Only appended 3D draws are transformed, also if the callback fails. No allocation or persistent frame state is needed.
pub fn Scene.at(mut s: Scene, place: Transform3, draw: (mut Scene) -> () fails E) fails E
```

## `old_saves.blood`: Save data that another version of the game wrote, and save data that is damaged

```blood
/// The save data as the text of a `saves.json`: for a test of the next version, see `old_save`.
pub fn Save.file(s: Save) -> str

/// What `old_save` may pass over.
pub struct OldSave {
    /// Fields that the type no longer has on purpose: `gone: ["combo", "bag[].weight"]`. `[]` stands for every entry of a
    /// list or of a map.
    pub gone: Vec<str> = []
}

/// Whether a `saves.json` from an older version of the game can still be read, for a test:
///
/// ```
/// test "a player of 1.0 keeps their progress" { assert sack.old_save<Profile>(V1_0, "profile") == "" }
/// ```
///
/// `V1_0` is the text of the file, as a constant in the tests. It is empty when all of the value under `key` is read.
/// Otherwise it has a line for each value that does not fit, and for each that the type does not know. So a field that
/// was renamed is found here, and a player would only see that their progress is gone.
pub fn old_save<T: std.Json>(saves: str, key: str, how: OldSave = OldSave {}) -> str

/// The names and kinds of all that a `saves.json` holds, one line for each and in order: `profile.bag[].name: text`. Two
/// versions of a game that save the same have the same form, whatever the values are.
pub fn save_form(saves: str) -> str

/// The key under which a host tells that the file with the saves was damaged. `cx.problems` shows it in the first frame.
pub const DAMAGE_KEY: str = "sack/damage"

/// What could be read of a file with saves.
pub struct Salvage {
    pub entries: Vec<SaveEntry> = []
    /// What is wrong with the rest, in words. Empty when the file is whole.
    pub broken: Vec<str> = []
}

/// Reads the bytes of a `saves.json`, for a host. When the file is cut off or has broken characters, each entry that is
/// whole is still read. One in which only characters are broken is read with `U+FFFD` in their place.
///
/// A key that is there twice gives one entry. A whole one counts before one with broken characters. Of two whole ones in one
/// list the later one counts. What stands behind the end of the list only fills in what is missing: a shorter file over a
/// longer one leaves the end of the old one there. The host keeps a copy of such a file before it writes a new one.
pub fn salvage(bytes: [u8]) -> Salvage
```

## `on_screen.blood`: What a player reads and presses, for a test

```blood
/// One thing on the screen, as the UI describes it that shows it.
pub struct Widget {
    /// `Button`, `Text` or `Toast`, as in the lines of `t.outline()`.
    pub kind: str
    /// What it is called, in the language in use.
    pub label: str
    /// `on`, `70%`, or what a button says besides its name.
    pub value: str = ""
    pub focused: bool = false
    /// Its middle, in pixels.
    pub at: math.Vec2 = math.Vec2.ZERO
    /// The painted caret of an open field: x, y, width and height in view pixels.
    /// Hosts use this presentation detail to position input-method candidates.
    pub caret: Option<math.Vec4> = .None
    pub reach: Reach = Reach.Here
    /// For a voice that reads it: `slider`, `70%`, `2 of 6` and an explanation, in the language in use. See `aloud.blood`.
    pub role: str = ""
    pub said: str = ""
    pub place: str = ""
    pub hint: str = ""
    /// The title of a page or of a dialog.
    pub heading: bool = false
    /// It stays the same from frame to frame, and is 0 for a text.
    pub id: u64 = 0
}

/// Whether a click gets there.
@derive(Copy, Eq)
pub enum Reach {
    Here
    /// Nobody presses it: a text, a meter.
    Never
    /// It is pale now.
    Off
    /// A dialog is open above it.
    Below
    /// It is scrolled out of sight. With the pointer on `over`, a wheel that turns by `way` brings it into sight.
    Away { over: math.Vec2, way: f32 }
}

/// What the UIs of one frame have shown.
pub struct OnScreen {
    /// Somebody will ask. A UI looks at this first, because the answer costs time.
    pub wanted: bool = false
    pub widgets: Vec<Widget> = []
    /// Translations used by the captions of a silent test.
    pub caption_words: Vec<(str, str)> = []
    pub caption_keys: Vec<str> = []
    /// The page that is open, for a game with pages.
    pub page: str = ""
    /// What the mouse has pressed in this frame.
    pub clicked: Vec<str> = []
    /// There is a long list, which builds only the rows near what is in sight.
    pub lists: bool = false
    /// Another number for each dialog, and 0 for the main screen.
    pub layer: u64 = 0
    /// The language of its texts, such as `nl`. Empty for a UI without languages.
    pub language: str = ""
}

/// Which one of several with the same label.
@derive(Copy)
pub struct Which {
    /// Counted from 1, from top to bottom. 0 says that there is only one.
    pub nth: u64 = 0
}

/// Clicks on what has this label, on any UI, and runs the few frames that a hand needs. What is scrolled out of sight is
/// scrolled into it first. When there is nothing to click on, the test fails and says why.
///
/// `t.click("Delete", nth: 2)` is the second of several.
pub fn Sim.click<G: Game + World>(mut t: Sim<G>, label: str, which: Which = Which {}) needs { std.test.Asserts }

/// `click` for a bot: it answers why nothing was clicked on, or nothing when all went well.
pub fn Sim.try_click<G: Game + World>(mut t: Sim<G>, label: str, which: Which = Which {}) -> str

/// Whether the player can read this anywhere: in a text, on a button or in a toast of any UI, in the HUD, or in a text that lies in
/// the world. What is scrolled out of sight counts too. `t.outline()` shows all of it.
pub fn Sim.shows<G>(t: Sim<G>, text: str) -> bool

/// Everything on the screen that can be read or pressed, one line each: `Button "Play" (focus)`. The HUD of the engine comes first, and
/// then what is written in the world.
/// `assert t.outline() == ""` prints it.
pub fn Sim.outline<G>(t: Sim<G>) -> str
```

## `overlay.blood`: Bounded immutable page storage

```blood
/// Maximum changed objects in one group commit, independent of how many strokes it contains.
pub const OVERLAY_OBJECTS: u64 = 64

/// A checked terrain page is the largest object in the first overlay format.
pub const OVERLAY_OBJECT_BYTES: u64 = 187008

/// The largest supported terrain directory, including its parents.
pub const OVERLAY_ENTRIES: u64 = 21845
pub const OVERLAY_ROOT_BYTES: u64 = 40 + OVERLAY_ENTRIES * 40
pub const OVERLAY_PACKET_BYTES: u64 = OVERLAY_ROOT_BYTES + OVERLAY_OBJECTS * (OVERLAY_OBJECT_BYTES + 32) + 2048

/// Two full source branches, retained group differences and one transaction awaiting cleanup.
pub const OVERLAY_OWNED: u64 = 2 * OVERLAY_ENTRIES + OVERLAY_OBJECTS * 66

/// An immutable object's name is the checksum of its complete bytes.
pub struct OverlayBlob { pub id: u64, pub bytes: Vec<u8> = [] }

/// One page's canonical object and the identity and bounds of its reconstructed complete page.
@derive(Copy, Eq, Saved)
pub struct OverlayEntry {
    pub key: u64
    pub blob: u64
    pub sum: u64
    pub low: f32
    pub high: f32
    pub error: f32
}

/// A complete bounded directory. Its source checksum binds it to the immutable asset index.
@derive(Saved)
pub struct OverlayRoot { pub binding: u64, pub through: u64 = 0, pub entries: Vec<OverlayEntry> = [] }

/// A malformed request, damaged object, expired root or exhausted storage allowance.
@derive(Show)
pub struct BadOverlay { pub why: str }

/// The complete storage failure, including what the author or player can change.
pub fn BadOverlay.text(e: BadOverlay) -> str

/// Encodes a sorted directory without its name. No resident page bytes belong in a root.
pub fn OverlayRoot.bytes(r: OverlayRoot) -> Vec<u8> fails { BadOverlay }

/// Validates lengths and counts before allocating directory entries.
pub fn OverlayRoot.read(bytes: [u8], binding: u64) -> OverlayRoot fails { BadOverlay }

/// Finds page metadata without building another directory.
pub fn OverlayRoot.entry(r: OverlayRoot, key: u64) -> Option<OverlayEntry>

/// Replaces one entry while preserving its sorted order and bounded size.
pub fn OverlayRoot.put(mut r: OverlayRoot, e: OverlayEntry) -> bool

/// Operations: 0 opens a head or old root, 1 reads canonical objects, 2 commits, 3 deletes a slot,
/// 4 copies a root to a new slot, and 5 holds one run's root against history pruning.
pub struct OverlayJob {
    pub op: u8
    pub path: str
    pub slot: str
    pub target: str = ""
    pub binding: u64
    pub root: u64 = 0
    pub expected: u64 = 0
    pub limit: u64 = 0
    pub manifest: Vec<u8> = []
    pub blobs: Vec<OverlayBlob> = []
}

/// Slot names are single portable folder names. They can never address an asset or another slot.
pub fn overlay_slot_ok(slot: str) -> bool

/// Encodes one bounded exchange. Checksums in the request name separate stale replies after restore.
pub fn OverlayJob.bytes(j: OverlayJob) -> Vec<u8> fails { BadOverlay }

/// Reads a packet with bounded strings, counts and bodies before the host does any I/O.
pub fn OverlayJob.read(move bytes: Vec<u8>) -> OverlayJob fails { BadOverlay }

/// Encodes an object batch reply without text or base64 expansion.
pub fn overlay_objects(blobs: [OverlayBlob]) -> Vec<u8>

/// Decodes a batch, refusing oversized bodies before it can enter source residency.
pub fn read_overlay_objects(move bytes: Vec<u8>) -> Vec<OverlayBlob> fails { BadOverlay }
```

## `paint.blood`: Effects on a sprite that nearly every flat game wants: a flash for a hit, an outline for what can be picked up

```blood
@derive(Eq, Show, Dump)
pub enum Paint {
    Plain
    /// `much` of the picture has this colour, from 0 to 1.
    Flash { color: Color, much: f32 }
    /// A line around what the picture covers, `wide` pixels of the image, at most 4. It lies outside of the picture, also around one part
    /// of a sheet: its neighbours there are not seen.
    Outline { color: Color, wide: f32 }
    /// The picture falls apart, from 0 where all of it is there to 1 where nothing is. What goes next has the colour `edge`.
    Dissolve { gone: f32, edge: Color }
    /// Rows of the picture swing to the left and right: `high` pixels far, with `long` pixels from one swing to the next, `speed` times a
    /// second.
    Wave { high: f32, long: f32, speed: f32 }
    /// Takes other colours. The first row of `image` has the colours of the picture, at most 32, and each row below it has those of one
    /// variant in the same order. `row: 0` changes nothing. It shows whole pixels, as pixel art does.
    Palette { image: Image, row: u32 }
}

/// A `Paint` in a `Draw2`, where images are numbers in the table of the scene.
@derive(Copy, Eq)
pub enum Painted {
    Plain
    Flash { color: Color, much: f32 }
    Outline { color: Color, wide: f32 }
    Dissolve { gone: f32, edge: Color }
    Wave { high: f32, long: f32, speed: f32 }
    Palette { image: u32, row: u32 }
}

/// A paint for a `Draw2` of this scene.
pub fn Scene.painted(mut s: Scene, p: Paint) -> Painted

/// The widest line of an outline and the farthest swing of a wave, in pixels of the image.
pub const WIDEST_LINE: f32 = 4.0
pub const FARTHEST_SWING: f32 = 64.0
```

## `presents.blood`: Resources that hand their fixed steps to a picture without advancing the simulation

```blood
/// A resource marks its type `@sack.World(presents: true)` and implements this trait. A derived world calls it once
/// after late_update and before draw. Ordinary resources need no implementation and generate no call.
pub trait Presents {
    fn picture(mut value: Self, mut scene: Scene)
}

/// Called by the world's derive for resources that opt into picture preparation.
pub fn prepare_picture<T: Presents>(mut value: T, mut scene: Scene)
```

## `seats.blood`: Several players at one computer: who sits where, and the input of each one

```blood
/// What somebody holds in their hands. Both kinds count from 1.
@derive(Copy, Eq, Show, Dump)
pub enum Device {
    /// A keyboard with its mouse, and the screen for fingers.
    Keys(u8)
    /// A gamepad. One that comes back after it was unplugged has its old number, and no other one gets that. Where the computer
    /// cannot tell two of them apart, each has a new number when it comes back.
    Pad(u8)
}

/// One of the people who play at this computer. A component can hold it. The first one has the number 0, so
/// `COLORS[bird.player.number]` is the colour of each.
@derive(Copy, Eq, Show, Dump)
pub struct Player { pub number: u64 = 0 }

/// All players together: `input.of(sack.EVERYBODY)` is `input`. What takes a player as an option begins with it.
pub const EVERYBODY: Player = Player { number: 0xffff_ffff_ffff_ffff }

/// The most players at one computer.
pub const MOST_PLAYERS: u64 = 8

/// What one player does, as an `Input` of its own: `JUMP.pressed(input.of(p))`. It has the buttons that this player chose.
/// For a player who does not sit here it is the input of nobody. While no seat is taken it is everybody's.
pub fn Input.of(i: Input, p: Player) -> view Input from

/// Who plays, in the order in which they sat down. Empty while no seat is taken.
pub fn Input.players(i: Input) -> Vec<Player>

/// What a player holds in their hands, or `.None` for one who does not sit here.
pub fn Input.device(i: Input, p: Player) -> Option<Device>

/// Whether the gamepad of a player is gone. The player keeps the seat.
pub fn Input.is_away(i: Input, p: Player) -> bool

/// Who sat down in this frame, also on a seat that waited. A page passes over the press with which they did.
pub fn Input.arrived(i: Input) -> Vec<Player>

/// The devices on which a button went down in this frame, or one of the mouse came up. So a game knows who pressed `Play`.
pub fn Input.who_pressed(i: Input) -> Vec<Device>

/// The numbers of the gamepads that are there.
pub fn Input.gamepads(i: Input) -> view Vec<u8> from

/// Changes the input of one player, such as their buttons: `cx.input.edit(p) { mut x => x.rebind(JUMP, [.K]) }`. Says whether
/// that player sits here.
pub fn Input.edit(mut i: Input, p: Player, change: (mut Input) -> ()) -> bool

/// Lets a device sit down, as a button on it would: on its own seat, or on a new one while there are fewer than `seats`. Says
/// whether it sits now. For the one who pressed `Play`: see `who_pressed`.
pub fn Input.sit_down(mut i: Input, d: Device) -> bool

/// Lets a device without a seat play for somebody whose gamepad is gone. Says whether it does. For a tap on the name of that player.
pub fn Input.stand_in(mut i: Input, p: Player, d: Device) -> bool

/// Takes a player's seat away. Those who sat down later move up, so do it before the game begins.
pub fn Input.stand_up(mut i: Input, p: Player)

/// Takes all seats away. The game is one for everybody together again.
pub fn Input.clear_seats(mut i: Input)

/// Whose events these are when nobody says so.
pub fn InputEvent.usual_device(e: InputEvent) -> Device

/// Adds an event of a device to those of a frame, with `InputEvent.From` in front of it where it would not be clear whose
/// it is. For a host, and for a test.
pub fn add_event(mut events: Vec<InputEvent>, device: Device, e: InputEvent)

/// Adds the events of another frame, each still from its own device.
pub fn add_events(mut events: Vec<InputEvent>, more: Vec<InputEvent>)
```

## `sheets.blood`: The same image rectangles for native drawing and a CPU picture

```blood
/// Adds an image draw whose pixel rectangle comes from the loaded image. `cell.size` is its size in world units.
/// The scene keeps the metadata separately, so ordinary sprites carry only the usual small draw record.
pub fn Scene.sheet(mut s: Scene, move draw: Draw2, cell: SheetCell)

/// Whether a host needs to resolve sheet cells. Scenes without them take their old rendering path.
pub fn Scene.has_sheets(s: Scene) -> bool

/// A sheet cell's world size and atlas layout, for tools that inspect a scene before its images arrive.
pub fn Scene.sheet_cell(s: Scene, cell: u32) -> Option<SheetCell>

/// Resolves sheet cells in an owned scene. Only 2D draws and per-view overlays change; no scene arrays are copied.
pub fn Scene.resolve_sheets(mut s: Scene, sizes: [(u32, u32)])

/// The flat part of a borrowed scene, with resolved sheets. Hosts need not copy models, 3D lights, joints or particles.
/// Its spatial flag preserves how overlays cover a 3D picture; it contains no 3D geometry itself.
pub fn Scene.resolved_flat(s: Scene, sizes: [(u32,u32)]) -> Scene
```

## `sky.blood`: The sky of the 3D picture, and the time of day

```blood
/// `Sky.light` for a sky that goes with the scene's sun.
pub const FROM_SUN: f32 = -1.0

/// The sky of a 3D picture: what is behind everything, and the light it sheds on it.
@derive(Copy, Eq, Dump)
pub struct Sky {
    /// Straight up.
    pub top: Color = Color { r: 0.46, g: 0.6, b: 0.82, a: 1.0 }
    /// At the horizon.
    pub side: Color = Color { r: 0.8, g: 0.87, b: 0.94, a: 1.0 }
    /// The colour of the land below the horizon. The sun and the sky light it, and it sends light back up.
    pub ground: Color = Color { r: 0.55, g: 0.53, b: 0.5, a: 1.0 }
    /// How bright a white part of it is, in candela for each square metre. A clear day has 23,000, dusk 1, and a night
    /// 0.02. `FROM_SUN` takes what goes with the scene's sun, so a moon makes a night. A scene without a sun has 0.7.
    pub light: f32 = FROM_SUN
    /// How much of the light of the sky gets to where the camera is, 0 to 1. A renderer lets it shine from all around and through
    /// walls, so a cellar at noon is as bright as the street: set it to 0.02 while the camera is inside. The camera then adapts
    /// to the lamps in there, and no longer to the sun and the sky outside. With the layer `light.Dynamic` walls keep the sky out by
    /// themselves, and this only tells the camera.
    pub open: f32 = 1.0
    /// The hour that `Scene.day` showed. Without one the sky goes by the scene's own sun.
    pub hour: Option<f32> = .None
    pub almanac: Almanac = Almanac {}

    // What `air.Outdoors` shows, and the small sky does not.
    /// The part of the sky that clouds cover, 0 to 1.
    pub clouds: f32 = 0.35
    /// From fair weather at 0 to thunderclouds at 1.
    pub storm: f32 = 0.0
    /// How hazy the air is, from 0 for the clearest there is to 1, where hills a few kilometres away fade. Less haze makes a
    /// deeper blue.
    pub haze: f32 = 0.05
    /// Fog on the ground, from 0 for none to 1. One sees about 2,000 metres through 0.3, 400 through 0.5, 80 through 0.7 and 8
    /// through 1.
    pub fog: f32 = 0.0
    /// The height in metres over which the fog thins out. 5 lies in the hollows, and 40 hides houses.
    pub fog_height: f32 = 40.0
    /// The height of the ground that the fog lies on.
    pub fog_base: f32 = 0.0
    /// How fast the clouds drift, in metres a second along `X` and `Z`. They go by `Scene.now` and stand still in a pause.
    pub wind: math.Vec2 = math.Vec2 { x: 9.0, y: 4.0 }
}

/// Where on Earth, on which day and under which moon, for `Scene.day`. The date and the moon are those of the hours from 0 to 24, and
/// both go on with the hour: 30 is six in the morning of the next date. So a clock that counts on past 24 needs no more than
/// that. One that begins at 0 again at midnight adds 1 to `date` and 1.0 / 29.53 to `moon`, or the stars and the moon jump back by a day.
@derive(Copy, Eq, Show, Dump)
pub struct Almanac {
    /// Degrees north of the equator, or south when negative.
    pub latitude: f32 = 45.0
    /// The day of the year, 1 to 365. 172 is the longest in the north, and 355 the shortest. After 365 the year begins anew.
    pub date: f32 = 172.0
    /// The age of the moon at noon of that day: 0 is new, 0.5 is full and 1 is new again. A full moon rises when the sun sets.
    pub moon: f32 = 0.5
    /// How bright a night is shown. 1 is a night in a film, where one finds the way by the moon, and by the stars alone too. 0.17
    /// has the moon as it really is, and 0 is black.
    pub night: f32 = 1.0
}

/// Where the sun, the moon and the stars are. East is `+X`, up is `+Y` and north is `-Z`.
@derive(Copy)
pub struct Heavens {
    /// Unit vectors to the sun and the moon.
    pub sun: math.Vec3
    pub moon: math.Vec3
    /// How bright the moon is, as a share of the full moon.
    pub moon_share: f32
    /// Turns a direction in the world to one among the stars: one row for each axis.
    pub stars: [math.Vec3; 3]
}

/// The heavens at an `hour` of sun time, so the sun is highest at 12. An hour past 24 is on the next day, so a game may count
/// on: `hour: 30.0` is six in the morning after. A number that is none counts as the default.
pub fn Almanac.heavens(a: Almanac, hour: f32) -> Heavens

/// Shows the sky at an hour from 0 to 24, with the sun or the moon in its place: `scene.day(6.5)` is a morning. For rooms see `Sky.open`.
///
/// Call it first, and set single fields of the sky after it: `scene.sky.fog = 0.3`. A whole new `Sky` would take the hour away
/// again. It takes the place of a sun that the scene has, and a sun that comes after it is a second one. Both are lines in
/// `Renderer.problems`.
pub fn Scene.day(mut s: Scene, hour: f32, how: Almanac = Almanac {})

/// What the scene did to its own `day` afterwards, for a renderer to tell. `.None` when all is well.
pub fn Scene.day_trouble(s: Scene) -> Option<str>
```

## `small_sounds.blood`: Six sounds that every game has, so that something is heard before there is a file

```blood
/// A button, or a step in a menu.
pub const CLICK: Sound = Sound { path: "sack/click" }

/// Something was picked up.
pub const COIN: Sound = Sound { path: "sack/coin" }

/// Up it goes.
pub const JUMP: Sound = Sound { path: "sack/jump" }

/// Somebody was hit, or something fell on the ground.
pub const HIT: Sound = Sound { path: "sack/hit" }

/// Something big broke.
pub const BOOM: Sound = Sound { path: "sack/boom" }

/// A round is won, or somebody is at the door.
pub const CHIME: Sound = Sound { path: "sack/chime" }

/// All six.
pub const SMALL_SOUNDS: [Sound; 6] = [CLICK, COIN, JUMP, HIT, BOOM, CHIME]

/// How a small sound is to be. 0 is what the sound has by itself.
@derive(Copy)
pub struct SmallHow {
    /// In hertz. Twice as much is an octave higher.
    pub pitch: f32 = 0.0
    pub seconds: f32 = 0.0
}

/// One tone that slides from a pitch to another one and dies away.
@derive(Copy)
pub struct SlideHow {
    /// In hertz.
    pub from: f32
    pub to: f32
    pub seconds: f32 = 0.2
    /// From 0 to 1. It makes the tone rough.
    pub noise: f32 = 0.0
}

/// The samples of one of the six: one channel at `SAMPLE_RATE`, the same on every computer. `.None` for any other sound. For a host and
/// for a mixer.
pub fn make_sound(s: Sound, how: SmallHow = SmallHow {}) -> Option<Vec<f32>>

/// The samples of a tone that slides: one channel at `SAMPLE_RATE`. It begins and ends in silence, and is as loud as each of the six.
pub fn make_slide(how: SlideHow) -> Vec<f32>
```

## `tile_ground.blood`: Tile collision shared by map authors and physics, without a dependency on either package

```blood
/// A 32-cell chunk in a tile map, including negative cells.
@derive(Copy, Eq, Hash, Saved, Dump)
pub struct TileChunkKey { pub x: i32 = 0, pub y: i32 = 0 }

/// One boundary edge. Its open side is on the left from a to b. Before and after are ghost
/// neighbours, including across chunk ends; they guide contact normals and never collide themselves.
@derive(Copy)
pub struct TileEdge {
    pub before: math.Vec2
    pub a: math.Vec2
    pub b: math.Vec2
    pub after: math.Vec2
    /// Movers may drop through this edge, as through a one-way collider.
    pub one_way: bool = false
}

/// An unread chunk is distinct from a ready empty chunk.
pub enum TileChunkRead { Ready(Vec<TileEdge>), Waiting, Outside, Failed(str) }

/// Optional paging facts. Bounds are inclusive fine cell coordinates; an inverted bound is empty.
pub struct TilePagingInfo {
    pub cell: math.Vec2 = math.Vec2.ONE
    pub offset: math.Vec2 = math.Vec2.ZERO
    pub bounds: (i32, i32, i32, i32)
    pub followed: Option<u64> = .None
    /// Optional drawing placement, checked against the map entity's Transform2 by the physics adapter.
    pub place: Option<Transform2> = .None
    /// Complete source allowance, including collision and body/group workspace reservations.
    pub room: u64 = 0
    /// Source-declared upper bound for one chunk's retained collision and builder input.
    /// Zero means pin_tiles computes its own per-chunk bound before permitting geometry.
    pub chunk_bytes: u64 = 0
    /// An invalid layer or source placement prevents collision admission and names the repair.
    pub fault: str = ""
}

/// Resident fine tile collision. A streaming source can supply the same chunks without exposing its storage.
pub trait TileGround {
    /// Stable component type name for cache ownership. Distinct TileGround stores in one part use distinct names.
    fn tile_source(probe: Option<Self>) -> str { "" }
    /// Commits queued source edits at the fixed tick, before any marks or edges are read.
    fn commit_tiles(mut g: Self) {}
    /// Paging sources provide this before returning Waiting or Failed. Ordinary maps need no metadata.
    /// A missing paging contract holds all moving bodies and names the missing implementation.
    fn tile_info(g: Self, layer: u64) -> Option<TilePagingInfo> { .None }
    /// Reserves source pins, collision and body/group workspace before geometry is built. False retains old collision.
    fn pin_tiles(mut g: Self, layer: u64, keys: [TileChunkKey], collision_bytes: u64) -> bool { true }
    /// Every available ordinary chunk, or requested stream chunk, with its one-cell-halo geometry mark.
    /// A stream changes the mark while requested data is waiting or failed, even with cached old geometry.
    /// Replacing a component with different geometry must change the mark too. This call allocates nothing.
    fn tile_chunks(g: Self, layer: u64, each: (TileChunkKey, u64) -> ());
    /// Only this chunk's boundary edges, in source-local units. Its one-cell halo supplies ghost neighbours.
    /// No artificial side is added at a chunk border. Empty chunks return no edges.
    fn tile_edges(g: Self, layer: u64, chunk: TileChunkKey) -> TileChunkRead;
}
```

## `views.blood`: Several players in one window: who has which part of it, and the camera of each

```blood
/// The most parts in a game that shows something in 3D. In 2D there are as many as players.
pub const MOST_VIEWS_3D: u64 = 4

/// Who has which part of the window. See the top of this file.
pub struct Views {
    /// Shows the whole window through `cx.camera` and `scene.eye` for a while, such as for a map. The parts keep their cameras and are there again
    /// afterwards. A film of `engine/cine` does this by itself.
    pub whole: bool = false
    // private state
}

/// How `Views.split` divides the window.
@derive(Copy)
pub struct SplitHow {
    /// Puts two parts one above the other in a wide window too. Each then shows as much from left to right as the whole window would, and
    /// half as much from top to bottom. For a race, and in 3D with a smaller `fov`.
    pub rows: bool = false
}

/// Gives each of these players a part of the window, all of the same size: see `part_of_window`. Those who had one keep their camera. A call
/// with the same players changes nothing. With fewer than two the window is one picture again.
///
/// A part stays when somebody leaves, until the next call. Another number of parts gives each another size, so it belongs between two
/// rounds and not into the middle of one.
pub fn Views.split(mut v: Views, players: [Player], how: SplitHow = SplitHow {})

/// Makes one picture of the window again, through `cx.camera`.
pub fn Views.join(mut v: Views)

/// Gives the whole window to a film for so many steps, of which the running one is the first. `engine/cine` says it anew in each step, so a game
/// does not. It runs out by itself, and never while the time stands still. So the parts are back after a film however it ended, and between two
/// films that follow each other they do not flash up. 0 takes the window and the picture back at once, such as for a new game. What the game says
/// itself with `whole` stays as it is.
pub fn Views.give_to_film(mut v: Views, steps: u64)

/// The next picture is that of `cx.camera` again, and `cx.seen_camera()` knows it from now on. The window stays with a film as long as it was
/// given. `cine.show2` says it.
pub fn Views.end_film(mut v: Views)

/// Called by tools: a draw-only copy of these cameras, without changing the run or a film.
pub fn Views.for_picture(v: Views, shown: [SceneView]) -> Views

/// Shows the next picture from here, in the whole window. `cx.camera` stays as the game has it, and it goes on meanwhile. Only `draw` finds this
/// view there. `nudge` is a shake of the film, and one that the game says of `cx.camera` comes on top. `cine.show2` says it for each picture of a
/// film, so a game with films of `engine/cine` does not. Call it in `update` or `late_update`.
pub fn Views.show_film(mut v: Views, pos: math.Vec2, zoom: f32, nudge: Nudge)

/// The 2D camera through which one looks: that of a film while one shows, and otherwise `cx.camera`. For a label that lies over a thing, and for
/// what lies under the pointer.
///
/// Ask it in `update`, `late_update` and `draw`. Before `late_update` has shown the next picture of a film it is that of the last one. How long ago
/// that was depends on the screen, so a step does not ask it: in a network session two computers would hear two answers.
pub fn Ctx.seen_camera(cx: Ctx) -> Camera2

/// Whether one picture has the whole window for a while although players have parts, for a film or because the game set `whole`.
pub fn Views.is_whole(v: Views) -> bool

/// Whether players have parts of their own.
pub fn Views.is_split(v: Views) -> bool

/// Who has a part, in the order of the parts. Empty while the window is one picture.
pub fn Views.players(v: Views) -> Vec<Player>

/// The 2D camera of a player: `views.of(p).to_world(input.of(p).pointer)`. `cx.camera` while nobody has a part, for `sack.EVERYBODY`, and for
/// somebody who has none.
pub fn Views.of(v: Views, p: Player) -> view Camera2 from

/// Changes the 2D camera of a player: `views.edit(p) { mut c => c.target = t.pos }`. While nobody has a part it is `cx.camera`, and for
/// `sack.EVERYBODY` it is that one and those of all parts.
pub fn Views.edit(mut v: Views, p: Player, change: (mut Camera2) -> ())

/// Changes `cx.camera` alone, and no part, from a system that takes `sack.Views`: `views.edit_window { mut c => c.target = t.pos }`.
pub fn Views.edit_window(mut v: Views, change: (mut Camera2) -> ())

/// Where the part of a player lies in the window, in pixels: left, top, width and height. The whole window for somebody without one.
pub fn Views.area(v: Views, p: Player) -> [u32; 4]

/// The part of the window that nobody has, in pixels: left, top, width and height. For a map or the score. With three players it is the lower
/// right quarter, and with five or seven the last place. `.None` when nothing is free.
pub fn Views.free_area(v: Views) -> Option<[u32; 4]>

/// In whose part a pixel of the window lies, such as the pointer. `.None` while the window is one picture, and beside all parts.
pub fn Views.at(v: Views, pixel: math.Vec2) -> Option<Player>

/// Where part `i` of `count` lies in a window of this size: its upper left corner and its lower right one, as shares of the window.
///
/// All parts have the same size. Two lie side by side in a wide window, because `fov` counts from top to bottom: beside each other
/// both still see enough to the left and right, and one above the other everything at the edges would be pulled apart. In a tall window, or with
/// `rows`, they lie one above the other. Three and four are two by two. Up to eight lie in two rows, and in a tall window in two columns. What
/// is left over with three, five or seven is free, for a map or the score.
pub fn part_of_window(i: u64, count: u64, window: math.Vec2, how: SplitHow = SplitHow {}) -> (math.Vec2, math.Vec2)

/// Makes `cx.camera` and what `cx.views` has of it the same. What was changed on either side since the last call stands. The engine calls it
/// around each hook, and derived code around each system that takes `sack.Views`. So a game needs it only when it changes one of the two in a
/// hook and reads the other one in the same hook.
pub fn share_camera(mut cx: Ctx)

/// The cameras of a run, to put them back after a step that runs a second time. For a network session.
pub struct Cameras {
    // private state
}

pub fn Ctx.keep_cameras(cx: Ctx) -> Cameras
pub fn Ctx.put_cameras(mut cx: Ctx, move c: Cameras)

/// The cameras of all parts as JSON, for a dump: `[{"player":0,"camera":{..}}]`. Empty while the window is one picture.
pub fn Views.to_json(v: Views) -> str
```

## `wishes.blood`: What a player wishes of the picture and the sound: larger letters, less motion, quieter effects

```blood
/// See the top of this file.
@derive(Copy, Eq, Show)
pub struct Wishes {
    /// How large the letters are. 1 is as the game made them, and 2 twice as large.
    pub letters: f32 = 1.0
    /// Strong contrast.
    pub contrast: bool = false
    /// Nothing shakes, blurs or slides that does not have to.
    pub less_motion: bool = false
    /// How loud everything is, from 0 to 1, and how loud each kind of sound is in it.
    pub volume: f32 = 1.0
    pub music: f32 = 1.0
    pub effects: f32 = 1.0
    pub speech: f32 = 1.0
    /// The same on both sides, for somebody who hears with one ear.
    pub mono: bool = false
    /// Short descriptions and directions for sounds, on a dark plate only while words are visible.
    pub captions: bool = false
    /// Fits the whole picture above a permanent caption band instead of covering its lower edge.
    pub caption_band: bool = false
    /// Whether the menus are read aloud, and how fast: 1 is as the voice speaks by itself. See `aloud.blood`.
    pub aloud: Aloud = Aloud.WithScreenReader
    pub pace: f32 = 1.0
}

/// What the player wishes now. Nobody can look into it: it comes out as `cx.scene.wishes`, in `draw`.
@derive(Copy)
pub struct Wished {
    // private state
}

/// The smallest and the largest letters that a player can ask for.
pub const LEAST_LETTERS: f32 = 0.75
pub const MOST_LETTERS: f32 = 2.0

/// Says what the player wishes from now on. Nothing gives it back but `cx.scene.wishes` in `draw`: see the top of `wishes.blood`. A number that is none counts as
/// the usual one.
pub fn Ctx.wish(mut cx: Ctx, w: Wishes)

/// What lies on top of a 2D camera for one picture, such as a shake: `cx.camera.nudge = sack.Nudge { by: math.Vec2.new(0.01, 0.0) }`.
///
/// Set it in `update` or `late_update`, for each picture anew. In `fixed_update` it is empty, and one that is set there is a line in
/// `cx.problems`. The game does not see it: `to_world` answers as if it were not there. For a player who wishes less motion it does not show.
@derive(Copy, Eq, Dump)
pub struct Nudge {
    /// How far the picture goes to the right and up, as a share of its height.
    pub by: math.Vec2 = math.Vec2.ZERO
    /// How much closer it is.
    pub zoom: f32 = 1.0
}

/// Makes the sound of a game as loud as its player wishes, on the way to the device. A host keeps one, and asks three things of it in each
/// frame, in this order: `hear` for the samples of the game, `effects_at` for the sounds that it mixes itself, and `finish` for all together. The
/// mixer of a game knows nothing of it: a quieter bus there changes which sounds are dropped in a crowd, and so when they end.
///
/// A change glides over one frame, so nothing clicks, and a game begins as loud as the player left it.
pub struct HeardAs {
    // private state
}

/// For a host that begins.
pub fn HeardAs.new() -> HeardAs

/// The samples of a frame, with each kind of sound as loud as it should be. The volume comes with `finish`.
pub fn HeardAs.hear(mut h: HeardAs, out: FrameOut) -> Vec<f32>

/// How loud a sound of `cx.audio.play` is at the part `k` of this frame, from 0 to 1.
pub fn HeardAs.effects_at(h: HeardAs, k: f32) -> f32

/// The last step before the device, for everything together: how loud it is, and on which side.
pub fn HeardAs.finish(h: HeardAs, mut samples: [f32])

/// How loud the host's reading voice is during this frame. It follows the speech volume before `finish` applies master and mono.
pub fn HeardAs.speech_at(h: HeardAs, k: f32) -> f32
```
