# API of the `sack` engine package

This file is generated. Do not edit it. Run `sh docs/design/verify.sh --write` to rebuild it from
`engine/sack`.

It lists every public type and signature of the engine package. Everything is in the
namespace `sack`. The package has 68 types and 164 functions. Platform backends are stubs.

| Module | What it holds |
|---|---|
| `marks` | The derives that say what a type is |
| `world` | The world struct and its derive |
| `entity` | Entities |
| `store` | Component storage and joins |
| `spawns` | Kinds of entity and their queues |
| `events` | Events between systems and modules |
| `state` | Game states and the gates that run systems by state |
| `system` | Systems |
| `components` | Components and systems the engine brings |
| `collide` | Shapes and collision queries |
| `game` | The contract, the context, and the frame |
| `design` | The design tool |
| `dump` | State as JSON |
| `time` | Time, timers, and chance |
| `input` | Keyboard, pointer, and gamepad |
| `scene` | The picture and the UI |
| `devices` | Assets, sound, saves, window, and camera |
| `sim` | Headless runs |
| `host` | The platform boundary |
| `vec` | Colour and vector helpers |

## `marks.blood`: The derives that say what a type is

```blood
/// Data that an entity carries: `@derive(sack.Component)` on a struct or on an enum without payloads.
/// It writes `sack.Dump` for the type too. A world is refused when a `sack.Store` in it holds
/// anything else.
@deriver(sack.derive_component, outputs: ["default", "impl sack.Dump for {T}"], uses: [sack.Dump])
pub trait Component {}

/// A kind of entity: `@derive(sack.Entity)` on a struct whose fields are the components an entity of
/// the kind starts with. It writes `sack.Dump` for the type too. A world is refused when a
/// `sack.Spawns` in it holds anything else.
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
@deriver(sack.derive_part)
pub trait Part {
    /// Nothing calls it. Its derived body names every resource, so the compiler refuses a part with a
    /// resource that has no `sack.Dump`.
    fn check(p: Self) {}
}

/// Called by derived code, so the compiler refuses a kind with a field that is not a component.
pub fn one_component<T: Component>(_x: T) -> u64

/// Called by derived code, so the compiler refuses a store of something that is not a component.
pub fn Store.holds_components<T: Component>(_s: Store<T>)

/// Called by derived code, so the compiler refuses a queue of something that is not a kind of entity.
pub fn Spawns.holds_entities<K: Entity>(_q: Spawns<K>)

/// Called by derived code, so the compiler refuses a part with a resource that has no `sack.Dump`.
pub fn holds_resource<T: Dump>(_x: T)

/// Called by derived code, so the compiler refuses a struct that holds stores, queues, events or
/// states and is not a part.
pub fn holds_stores<P: Part>(_p: P)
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
/// `sack.State<S>` field if it has game states, one `sack.Part` per module it uses, and any other
/// field as a resource, which is a single value every system can be handed.
///
/// `C` derives `sack.Component`, `K` derives `sack.Entity`, and `T`, `S` and a resource derive
/// `sack.Dump`. What a part holds counts as the world's own, so a world has one store per component
/// type in all. Two modules may each have a component named `Health`: the namespace tells them apart.
@deriver(sack.derive_world, uses: [sack.Id])
pub trait World {
    /// Marks `e` dead. `flush` drops its components.
    fn kill(mut w: Self, e: Id)
    /// Creates the entities that wait in every `sack.Spawns` queue. Then drops the components of
    /// every killed entity from every store. The engine calls it after each hook.
    fn flush(mut w: Self)
    /// The engine calls it before each hook. It sets out the events the hook has not seen, and begins
    /// the states that systems asked for.
    fn begin(mut w: Self, stage: Stage) {}
    /// Every living entity.
    fn live(w: Self) -> Vec<Id>
    /// The names of the components `e` has, in the order the world declares them.
    fn names(w: Self, e: Id, mut out: Vec<str>)
    /// Writes `e`'s components as JSON members, each with a leading comma.
    fn dump_entity(w: Self, e: Id, mut out: str)
    /// Writes the resources as JSON members.
    fn dump_resources(w: Self, mut out: str)
    /// Lists the component types, the kinds, the events and the resources, with their docs and fields.
    fn layout(w: Self, mut out: Layout)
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

/// Called by derived code. `name` is the type with its namespace.
pub fn Layout.component(mut l: Layout, name: str, field: str, doc: str, fields: str)

/// Called by derived code. `name` is the type with its namespace. So are the comma-separated types
/// in `components` and `given`.
pub fn Layout.kind(mut l: Layout, name: str, field: str, doc: str, components: str, given: str)

/// Called by derived code. `name` is the event's type with its namespace.
pub fn Layout.event(mut l: Layout, name: str, field: str, doc: str, fields: str)

/// Called by derived code. `name` is the type with its namespace. The doc on the world's field wins
/// over the doc on the type.
pub fn Layout.resource(mut l: Layout, name: str, field: str, doc: str, type_doc: str, fields: str)

/// Called by derived code. `world` is the type with its namespace.
pub fn Layout.named(mut l: Layout, world: str)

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
pub fn derive_world(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `entity.blood`: Entities

```blood
/// Names one entity. It goes stale when the entity dies, and never names a later one.
@derive(Copy, Eq, Show)
pub struct Id {
    // private state
}

/// Its place in `Entities.at`, for tools that pick an entity by number.
pub fn Id.index(e: Id) -> u64

/// How a dump names it: index, `v`, generation.
pub fn Id.label(e: Id) -> str

/// Hands out entity ids and knows which are alive. A world has exactly one.
pub struct Entities {
    // private state
}

pub fn Entities.new() -> Entities

/// A new entity with no components. Give it some with `Store.add`.
pub fn Entities.spawn(mut es: Entities) -> Id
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

/// How many requests are waiting.
pub fn Kills.len(k: Kills) -> u64

/// Every living entity, oldest slot first.
pub fn Entities.all(es: Entities) -> Vec<Id>

/// The living entity with this index, for tools that pick one by number.
pub fn Entities.at(es: Entities, index: u64) -> Option<Id>

/// Called by derived code once every store has dropped the dead: their ids can be used again.
pub fn Entities.retire(mut es: Entities)
```

## `store.blood`: Component storage and joins

```blood
/// Every component of one type, packed in one `Vec`, with the entity that owns each.
/// A world has one store per component type.
pub struct Store<T> {
    // private state
}

pub fn Store.new<T>() -> Store<T>
pub fn Store.len<T>(s: Store<T>) -> u64
pub fn Store.is_empty<T>(s: Store<T>) -> bool
pub fn Store.has<T>(s: Store<T>, e: Id) -> bool

/// Gives `e` this component, or replaces the one it has. Does nothing when a newer entity has taken the
/// place of `e` and has this component.
pub fn Store.add<T>(mut s: Store<T>, e: Id, move x: T)

/// Takes this component away from `e`. Does nothing when it has none.
pub fn Store.remove<T>(mut s: Store<T>, e: Id)

/// `remove`, handing the component over.
pub fn Store.take<T>(mut s: Store<T>, e: Id) -> Option<T>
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

/// Called by derived code: drops the components of entities that were killed.
pub fn Store.purge<T>(mut s: Store<T>, es: Entities)

/// Called by derived code: the component type's doc comment.
pub fn Store.about<T: Dump>(_s: Store<T>) -> str

/// Called by derived code: adds `name` when `e` has this component.
pub fn Store.name_if<T>(s: Store<T>, e: Id, name: str, mut out: Vec<str>)

/// Called by derived code: writes `,"name":value` when `e` has this component.
pub fn Store.dump_if<T: Dump>(s: Store<T>, e: Id, name: str, mut out: str)

/// Every entity that has an `A`, which the closure may change.
pub fn each<A: Storable>(mut a: Store<A>, f: (Id, mut A) -> ())

/// Every entity that has an `A` and a `B`. The closure may change the `A`.
pub fn each2<A: Storable, B: Storable>(mut a: Store<A>, b: Store<B>, f: (Id, mut A, B) -> ())

/// Every entity that has an `A`, a `B` and a `C`. The closure may change the `A`.
pub fn each3<A: Storable, B: Storable, C: Storable>(mut a: Store<A>, b: Store<B>, c: Store<C>, f: (Id, mut A, B, C) -> ())

/// Every entity that has all four. The closure may change the `A`.
pub fn each4<A: Storable, B: Storable, C: Storable, D: Storable>(mut a: Store<A>, b: Store<B>, c: Store<C>, d: Store<D>, f: (Id, mut A, B, C, D) -> ())

/// Every entity that has an `A` and a `B`. The closure may change both.
pub fn both<A: Storable, B: Storable>(mut a: Store<A>, mut b: Store<B>, f: (Id, mut A, mut B) -> ())

/// Every entity that has an `A`, a `B` and a `C`. The closure may change the `A` and the `B`.
pub fn both3<A: Storable, B: Storable, C: Storable>(mut a: Store<A>, mut b: Store<B>, c: Store<C>, f: (Id, mut A, mut B, C) -> ())

/// Every entity that has an `A`, to look at.
pub fn read<A: Storable>(a: Store<A>, f: (Id, A) -> ())

/// Every entity that has an `A` and a `B`, to look at.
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

/// Called by derived code: empties the queue and gives every entity in it an id.
pub fn Spawns.land<K: Storable>(mut q: Spawns<K>, mut ids: Entities) -> Vec<(Id, K)>

/// Called by derived code: the kind's doc comment.
pub fn Spawns.about<K: Dump>(_q: Spawns<K>) -> str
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

/// Called by derived code before the hook `stage` runs: sets out what the hook has not seen yet, and
/// drops what every hook has.
pub fn Events.begin<T>(mut q: Events<T>, stage: Stage)

/// Called by derived code: writes the events that some hook has yet to see, as a list.
///
/// `Events` has no `sack.Dump` of its own. If it had one, a world would accept it inside a `Vec`,
/// where no hook would ever set the events out.
pub fn Events.dump_waiting<T: Dump>(q: Events<T>, key: str, mut out: str)

/// Called by derived code: the event type's doc comment.
pub fn Events.about<T: Dump>(_q: Events<T>) -> str
```

## `state.blood`: Game states and the gates that run systems by state

```blood
/// Which of a few situations the game is in. `S` is an enum with `@derive(Copy, Eq, sack.Dump)`, and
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
pub fn State.new<S: std.Copy>(first: S) -> State<S>

/// The state the game is in.
pub fn State.now<S: std.Copy>(s: State<S>) -> S

/// Asks for the state `to`. It begins when the running hook returns. When systems of one hook ask for
/// different states, the last one wins. Asking for the state the game is already in changes nothing.
pub fn State.set<S: std.Copy>(mut s: State<S>, to: S)

/// Called by derived code before the hook `stage` runs: begins the state that was asked for.
pub fn State.begin<S: std.Copy>(mut s: State<S>, stage: Stage)

/// Called by derived code: writes the state the game is in. `State` has no `sack.Dump` of its own, for
/// the reason that `Events.dump_waiting` gives.
pub fn State.dump_now<S: Dump>(s: State<S>, key: str, mut out: str)

/// True in the first run of the hook that is in the state `x`. Always true while the design tool is
/// listing, as `when` is.
///
/// Each hook compares with its own last run, so each hook that asks enters once. A state that begins
/// and ends between two runs of a hook is one that the hook never enters.
pub fn Schedule.on_enter<S: std.Copy + Eq>(s: Schedule, state: State<S>, x: S) -> bool

/// True in every run of the hook that is in the state `x`. Always true while the design tool is listing.
pub fn Schedule.while_in<S: std.Copy + Eq>(s: Schedule, state: State<S>, x: S) -> bool

/// True in the first run of the hook after the state `x` has ended. Always true while the design tool
/// is listing.
pub fn Schedule.on_exit<S: std.Copy + Eq>(s: Schedule, state: State<S>, x: S) -> bool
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

/// Called by derived code: true while the design tool is listing systems.
pub fn Schedule.listing(s: Schedule) -> bool

/// True when `cond` is. Always true while the design tool is listing, so the systems behind the
/// gate stay in the design table.
pub fn Schedule.when(s: Schedule, cond: bool) -> bool

/// Called by derived code: records one system. `name` is the function with its namespace. `reads`,
/// `writes` and `spawns` are comma-separated types with their namespaces.
pub fn Schedule.note(mut s: Schedule, name: str, doc: str, reads: str, writes: str, spawns: str)

/// Called by derived code: adds to the system noted last the events it sends, comma-separated.
pub fn Schedule.note_sends(mut s: Schedule, sends: str)

/// A function with `@derive(sack.Unbound)` gains a twin, `Unbound_for_<name>`, that takes a
/// `mut sack.Schedule` and then the function's own parameters. A hook calls the twin:
///
/// `sack.Unbound_for_motion(mut cx.run, mut w.transform, w.velocity, cx.time)`
///
/// This is for a system that no world is named for: the engine's own, or one in a library that takes
/// something only the game's world has, such as `sack.Entities`. To kill, a library needs only
/// `mut kills: sack.Kills`. A game's systems and most of a module's use a trait of their own, and then
/// a hook does not repeat their parameters: see `sack.derive_wired`.
///
/// The twin runs the system. It is also how the design table learns the system exists, which hook
/// runs it, in which order, and what it reads, writes, spawns and sends. A `sack.Spawns` queue taken
/// by `mut` is a spawn, `sack.Events` taken by `mut` are sent, any other parameter taken by `mut` is a
/// write, and the rest are reads, so the table states what the compiler enforces.
@deriver(sack.derive_unbound, uses: [sack.Schedule])
pub trait Unbound {
    fn system(probe: Option<Self>)
}

pub fn derive_unbound(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }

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
/// `moving.System_for_drift(mut w.moving, mut cx)`. A system that needs more than the part and the
/// context uses `sack.Unbound`.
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

/// How fast a 2D thing moves, in units a second. `sack.motion` applies it.
@derive(Copy, Component)
pub struct Velocity2 {
    pub linear: math.Vec2 = math.Vec2.ZERO
}

/// What a 2D thing collides as, centred on its transform.
@derive(Copy, Component)
pub struct Collider2 {
    pub half: math.Vec2
    pub round: bool
}

pub fn Collider2.circle(radius: f32) -> Collider2
pub fn Collider2.rect(half: math.Vec2) -> Collider2

/// The image a 2D thing is drawn with.
@derive(Component)
pub struct Sprite {
    pub image: Image
    pub color: Color = Color.WHITE
    /// Higher draws on top.
    pub layer: i32 = 0
}

/// Where a 3D thing is, how it is turned and how big it is.
@derive(Copy, Component)
pub struct Transform3 {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
    pub scale: f32 = 1.0
}

/// The model a 3D thing is drawn with.
@derive(Component)
pub struct Mesh {
    pub model: Model
    pub color: Color = Color.WHITE
}

/// A light. With `range` 0 it is a sun that shines along its transform's `-Z`. With a range it
/// is a point light at its transform.
@derive(Copy, Component)
pub struct Light {
    pub color: Color = Color.WHITE
    pub intensity: f32 = 1.0
    pub range: f32 = 0.0
}

/// A perspective camera. The picture is seen from its entity's transform, looking at `target`.
@derive(Copy, Component)
pub struct Camera3 {
    pub target: math.Vec3 = math.Vec3.ZERO
    /// Vertical field of view in degrees.
    pub fov: f32 = 60.0
}

/// Moves everything that has a velocity by one step.
pub fn motion(mut transform: Store<Transform2>, velocity: Store<Velocity2>, time: Time)

/// Draws every entity that has a transform and a sprite.
pub fn draw_sprites(transform: Store<Transform2>, velocity: Store<Velocity2>, sprite: Store<Sprite>, mut scene: Scene)

/// Draws every entity that has a 3D transform and a mesh.
pub fn draw_meshes(transform: Store<Transform3>, mesh: Store<Mesh>, mut scene: Scene)

/// Puts every light in the picture.
pub fn draw_lights(transform: Store<Transform3>, light: Store<Light>, mut scene: Scene)

/// Shows the 3D picture through the first camera.
pub fn look_through(transform: Store<Transform3>, camera: Store<Camera3>, mut scene: Scene)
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
pub fn Shape2.rect(pos: math.Vec2, half: math.Vec2) -> Shape2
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
pub fn touching<A, B>(ids: Entities, transform: Store<Transform2>, collider: Store<Collider2>, a: Store<A>, b: Store<B>) -> Vec<Touch>

/// The first living entity with a `B` that touches `e`.
pub fn first_touching<B>(ids: Entities, transform: Store<Transform2>, collider: Store<Collider2>, e: Id, b: Store<B>) -> Option<Id>
```

## `game.blood`: The contract, the context, and the frame

```blood
/// A game: a world type and the hooks that run its systems.
///
/// A hook is a list of systems, top to bottom in the order they run. The game's own are called as
/// `System_for_chase(mut w, mut cx)`, which `sack.derive_wired` explains. The engine's are called with
/// their arguments: `sack.Unbound_for_motion(mut cx.run, mut w.transform, w.velocity, cx.time)`.
/// Trait hooks cannot declare `needs`, so a system that reads the clock, a file or the network does
/// not compile. Every run is therefore a function of its seed, its saves and its input.
pub trait Game {
    /// Builds the world once.
    fn start(mut cx: Ctx) -> Self

    /// Gameplay. Runs 0 or more times a frame, always covering 1/60 s. Skipped while paused.
    fn fixed_update(mut w: Self, mut cx: Ctx) {}

    /// Once a frame, also while paused: menus and pause.
    fn update(mut w: Self, mut cx: Ctx) {}

    /// Once a frame, after the engine has moved the camera.
    fn late_update(mut w: Self, mut cx: Ctx) {}

    /// Fills `cx.scene`. It gets the world read-only, so drawing cannot change the game. A system here
    /// that adds to `cx.kills` stops the run.
    fn draw(w: Self, mut cx: Ctx) {}
}

/// The engine's resources. A system takes the ones it needs: `time: sack.Time`, `mut rng: sack.Rng`.
pub struct Ctx {
    pub time: Time = Time {}
    pub input: Input = Input {}
    pub audio: Audio = Audio {}
    pub save: Save = Save {}
    pub window: Window = Window {}
    pub camera: Camera2 = Camera2 {}
    pub rng: Rng = Rng {}
    /// What dies when the running hook returns. A module kills through it, because the world alone
    /// has the `sack.Entities`.
    pub kills: Kills = Kills {}
    /// The picture of this frame. Systems in `draw` fill it.
    pub scene: Scene = Scene {}
    /// Runs the systems a hook names. An engine system's twin takes it first. A hook puts systems
    /// behind a condition with `if cx.run.when(..)`.
    pub run: Schedule = Schedule {}
}

/// What the outside world did since the last frame.
pub struct FrameIn {
    pub elapsed_ns: u64 = TICK_NS
    pub events: Vec<InputEvent> = []
    pub view: math.Vec2 = math.Vec2 { x: 1280.0, y: 720.0 }
    pub closed: bool = false
    /// Asks for `FrameOut.snapshot`, the live state dump.
    pub snapshot: bool = false
    /// Shows the last fixed step as it is, instead of blending towards it. Headless runs set it.
    pub exact: bool = false
}

/// What one frame asks of the outside world.
pub struct FrameOut {
    pub scene: Scene
    pub cues: Vec<Cue>
    pub saves: Vec<SaveEntry>
    pub snapshot: Option<str>
}

/// Runs the fixed step `tick` alone: the events and states of the step are set out, `fixed_update` runs,
/// and what it queued takes effect. `advance` calls it for each step of a frame. A network session
/// calls it to run a step again.
pub fn fixed_step<G: Game + World>(mut world: G, mut cx: Ctx, tick: u64)

/// Runs one frame: input, fixed steps, update, the camera, late update, draw.
///
/// What a system queues takes effect when the running hook returns. Entities it spawned arrive, the
/// ones it killed lose their components, its events can be read, and the state it asked for begins.
/// Whatever a test queued between two frames takes effect before the first hook.
pub fn advance<G: Game + World>(mut world: G, mut cx: Ctx, input: FrameIn) -> FrameOut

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
}

/// Reads the design from the code: `sack.design<Swarm>()`.
///
/// The components, kinds, events and resources come from the world's derive. The systems come from calling each
/// hook once on a fresh world with the schedule set to listing, so every call to a system's
/// twin records the system and runs nothing. Nothing in the result is written by hand, so it cannot
/// drift from the code. A system a hook does not reach on a fresh world is not listed, so a hook
/// puts systems behind a condition with `cx.run.when(..)` instead of a plain `if`.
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

## `dump.blood`: State as JSON

```blood
/// Writes a value as JSON. A resource derives it: `@derive(sack.Dump)`. `sack.Component` and
/// `sack.Entity` write it for their types.
///
/// The engine owns this trait, so it can implement it for Blood's `math` types. `std.Json`
/// cannot be derived for a struct that holds a `math.Vec2`, and no other package may implement it.
@deriver(sack.derive_dump)
pub trait Dump {
    fn dump(x: Self, mut out: str)

    /// The type's doc comment, for the design table. Derived with `dump`.
    fn about(probe: Option<Self>) -> str { "" }
}

/// A type's doc comment: `sack.about_of(w.score)`.
pub fn about_of<T: Dump>(_x: T) -> str

/// A value as JSON text.
pub fn to_json<T: Dump>(x: T) -> str

/// Called by derived code: appends text as it is.
pub fn dump_raw(mut out: str, text: str)

/// Called by derived code: writes `"key":value`.
pub fn dump_member<T: Dump>(mut out: str, key: str, x: T)

/// A struct becomes an object of its fields. An enum without payloads becomes its variant's name.
pub fn derive_dump(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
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
    /// Simulated seconds since the start. Stops while paused.
    pub now: f64 = 0.0
    /// Fixed steps so far.
    pub tick: u64 = 0
    /// Frames so far.
    pub frame: u64 = 0
    /// Set it to stop `fixed_update`. `update` and `draw` still run.
    pub paused: bool = false
    // private state
}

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

/// True at most once per `seconds`: `if held && reload.every(time, 0.15) { fire() }`.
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
```

## `input.blood`: Keyboard, pointer, and gamepad

```blood
/// Every digital input on every device, so `held`, `pressed` and `released` cover them all.
/// Keys are physical positions named by their US label. Pad buttons follow `PadSouth` = Xbox A.
@derive(Copy, Eq, Ord, Show)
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

@derive(Copy, Eq, Show)
pub enum Side { Left, Right }

/// What a platform backend or a test script reports. Game code reads `Input` instead.
@derive(Copy, Eq)
pub enum InputEvent {
    Down(Button)
    Up(Button)
    /// Pixels from the top left corner of the view.
    Pointer(math.Vec2)
    Scroll(f32)
    Stick { side: Side, value: math.Vec2 }
    /// The window lost focus: everything held is let go.
    FocusLost
}

pub struct Input {
    /// The pointer in view pixels, `+Y` down. `camera.to_world(input.pointer)` places it.
    pub pointer: math.Vec2 = math.Vec2.ZERO
    // private state
}

pub fn Input.held(i: Input, b: Button) -> bool

/// Went down since this hook last ran. Right in `fixed_update` and in `update`.
pub fn Input.pressed(i: Input, b: Button) -> bool
pub fn Input.released(i: Input, b: Button) -> bool

/// Pointer travel since this hook last ran. Works while the cursor is locked.
pub fn Input.pointer_delta(i: Input) -> math.Vec2
pub fn Input.scroll(i: Input) -> f32

/// A stick with its dead zone removed: `+Y` is up, and the length is at most 1.
pub fn Input.stick(i: Input, side: Side) -> math.Vec2

/// WASD, the arrow keys, the d-pad and the left stick as one direction of length at most 1.
pub fn Input.move_dir(i: Input) -> math.Vec2

/// Four buttons as a direction, for keys the player can rebind.
pub fn Input.vector(i: Input, left: Button, right: Button, down: Button, up: Button) -> math.Vec2

/// -1, 0 or 1 from two buttons.
pub fn Input.axis(i: Input, minus: Button, plus: Button) -> f32

/// True when the last thing touched was a gamepad. Use it for aiming and for button prompts.
pub fn Input.using_pad(i: Input) -> bool
```

## `scene.blood`: The picture and the UI

```blood
@derive(Copy)
pub struct ShapeStyle {
    pub color: Color = Color.WHITE
    pub layer: i32 = 0
}

/// What a 2D draw shows. Images and text are indices into the scene's tables.
@derive(Copy, Eq)
pub enum Look2 { Image(u32), Shape(Shape2), Text(u32) }

/// One 2D draw, ready for an instance buffer.
pub struct Draw2 {
    pub look: Look2
    pub pos: math.Vec2 = math.Vec2.ZERO
    pub rotation: f32 = 0.0
    pub color: Color = Color.WHITE
    /// Higher draws on top. Equal layers draw in the order they were added.
    pub layer: i32 = 0
}

/// One 3D draw. `model` is an index into the scene's table.
pub struct Draw3 {
    pub model: u32
    pub pos: math.Vec3
    pub rotation: math.Quat
    pub scale: f32
    pub color: Color
}

/// One light in the picture.
@derive(Copy)
pub struct Lamp {
    pub pos: math.Vec3
    /// The way it shines.
    pub toward: math.Vec3
    pub light: Light
}

/// Where the 3D picture is seen from.
@derive(Copy)
pub struct Eye3 {
    pub pos: math.Vec3 = math.Vec3 { x: 0.0, y: 2.0, z: 5.0 }
    pub target: math.Vec3 = math.Vec3.ZERO
    /// Vertical field of view in degrees.
    pub fov: f32 = 60.0
}

/// Everything one frame shows. Systems write it through the methods. A renderer, a test or a
/// screenshot tool reads the fields.
pub struct Scene {
    pub background: Color = Color.BLACK
    pub ui: Ui = Ui {}
    pub camera: Camera2 = Camera2 {}
    pub eye: Eye3 = Eye3 {}
    pub draws2: Vec<Draw2> = []
    pub draws3: Vec<Draw3> = []
    pub lights: Vec<Lamp> = []
    pub images: Vec<Image> = []
    pub models: Vec<Model> = []
    // private state
}

/// A filled shape: debug views, and art before there is art.
pub fn Scene.shape(mut s: Scene, shape: Shape2, how: ShapeStyle = ShapeStyle {})

/// How many times `image` is drawn.
pub fn Scene.count(s: Scene, image: Image) -> u64

/// Whether `text` appears in the HUD.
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
pub fn Ui.text(mut u: Ui, text: str, how: UiStyle = UiStyle {})
```

## `devices.blood`: Assets, sound, saves, window, and camera

```blood
/// A file of a known kind. Declare assets as constants: a misspelled name does not compile, and a
/// sound does not fit where an image goes.
@derive(Eq, Show, Dump)
pub struct Image { pub path: str }
@derive(Eq, Show, Dump)
pub struct Sound { pub path: str }

/// A glTF file, with its materials.
@derive(Eq, Show, Dump)
pub struct Model { pub path: str }

/// One sound a system asked for this frame.
pub struct Cue {
    pub sound: Sound
    pub volume: f32
}

pub struct Audio {
    /// Master volume, 0 to 1.
    pub volume: f32 = 1.0
    // private state
}

/// Plays a sound once.
pub fn Audio.play(mut a: Audio, sound: Sound)

@derive(Eq, Show, std.Json)
pub struct SaveEntry {
    pub key: str
    pub text: str
}

/// Save data by key. Reads come from memory. The host writes changes after the frame.
pub struct Save {
    // private state
}

/// The saved value, or `.None` when the key is missing or holds something else.
pub fn Save.read<T: std.Json>(s: Save, key: str) -> Option<T>
pub fn Save.write<T: std.Json>(mut s: Save, key: str, value: T)

/// The window the game wants. Assign a field and the host follows.
pub struct Window {
    pub title: str = "Bloodsack"
    pub size: math.Vec2 = math.Vec2 { x: 1280.0, y: 720.0 }
    pub fullscreen: bool = false
    // private state
}

/// Ends `run` after this frame.
pub fn Window.close(mut w: Window)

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
    /// The view in pixels, kept by the engine.
    pub view: math.Vec2 = math.Vec2 { x: 1280.0, y: 720.0 }
}

/// From view pixels (`+Y` down) to the world (`+Y` up).
pub fn Camera2.to_world(c: Camera2, pixel: math.Vec2) -> math.Vec2
pub fn Camera2.to_view(c: Camera2, world: math.Vec2) -> math.Vec2
```

## `sim.blood`: Headless runs

```blood
pub struct Headless {
    pub seed: u64 = 1
    pub saves: Vec<SaveEntry> = []
}

/// A running game with no window. Read `world`, `cx` and `scene` directly.
pub struct Sim<G> {
    pub world: G
    pub cx: Ctx
    /// The picture from the last frame.
    pub scene: Scene
    /// Every sound so far.
    pub heard: Vec<Cue>
    // private state
}

/// `let t = sack.headless<Swarm>()`.
pub fn headless<G: Game + World>(how: Headless = Headless {}) -> Sim<G>

/// Runs `n` frames of exactly one fixed step each. The picture shows the last step exactly.
pub fn Sim.step<G: Game + World>(mut t: Sim<G>, n: u64)

/// Runs one frame of any length as a display would, for testing what depends on its rate.
pub fn Sim.frame<G: Game + World>(mut t: Sim<G>, elapsed_ns: u64)

/// Input arrives at the start of the next frame.
pub fn Sim.send<G>(mut t: Sim<G>, e: InputEvent)
pub fn Sim.hold<G>(mut t: Sim<G>, b: Button)
pub fn Sim.release<G>(mut t: Sim<G>, b: Button)
pub fn Sim.tap<G>(mut t: Sim<G>, b: Button)

/// Points at a place in the 2D world, as the camera sees it now.
pub fn Sim.point_at<G>(mut t: Sim<G>, world: math.Vec2)
pub fn Sim.heard<G>(t: Sim<G>, sound: Sound) -> u64

/// The live state dump as JSON. Compare two runs with `a.dump() == b.dump()`.
pub fn Sim.dump<G: World>(t: Sim<G>) -> str

/// Quits and starts again with the same save data.
pub fn Sim.relaunch<G: Game + World>(t: Sim<G>) -> Sim<G>

/// The dump of a fresh headless run after `steps` fixed steps: the design tool's third output.
pub fn dump_at<G: Game + World>(steps: u64, how: Headless = Headless {}) -> str
```

## `host.blood`: The platform boundary

```blood
@derive(Show)
pub struct HostError { pub why: str }

/// What the platform knows before the first frame.
pub struct Boot {
    pub seed: u64 = 1
    pub saves: Vec<SaveEntry> = []
}

/// Everything a platform supplies. A port is one layer with these four functions.
pub service Host default Host.Desktop {
    fn boot() -> Boot fails { HostError };
    /// Makes the window match `window`, waits for the display, and reports what happened.
    fn next_frame(window: Window) -> FrameIn fails { HostError };
    /// Draws the scene, starts the sounds, stores the saves and writes the state dump when asked.
    fn present(out: FrameOut, audio: Audio) fails { HostError };
    fn log(line: str);
}

/// STUB: the desktop backend does not exist yet, so a real `run` fails with this message.
pub layer Host.Desktop: Host

/// Runs a game until the player closes it. This is a game's whole `main`.
pub fn run<G: Game + World>() needs { Host } fails { HostError }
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
pub const Color.RED: Color = Color { r: 0.9, g: 0.2, b: 0.2, a: 1.0 }
pub fn Color.rgb(r: f32, g: f32, b: f32) -> Color
```
