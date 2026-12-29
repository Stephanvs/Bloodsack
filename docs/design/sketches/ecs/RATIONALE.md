# Rationale for the `ecs` sketch

> The designer's own argument for this sketch, written on 2026-12-28 for the three-way comparison in decision 2 of [`engine-design.md`](../../engine-design.md). The designer ran on Claude Fable 5.2. Every number and every compiler message below was observed with Blood 0.0.25 on the development machine. The code samples are copied from the sketch. `verify.sh` does not check them.
>
> The sketch has since become the engine. Its code moved to `engine/sack`, `examples/swarm`, `examples/viewer`, `tools/design`, and `engine/refusals`. Other paths and numbers below describe the sketch as it was at commit `72b74e1`.
>
> Two statements below no longer hold for the engine. Spawning no longer takes one line per component, because the engine has kinds. And a deriver can see the world when the game declares the trait and names its world there, so a hook no longer repeats a system's parameters. [`engine-design.md`](../../engine-design.md) describes both under decision 2.

## Problem

The owner chose an entity component system over both existing sketches. Entities are ids. A game defines its components and adds and removes them at run time. Systems query by component set and change components in place. The owner also asked for a tool that answers questions about the design from the code.

Nobody knew whether Blood could express that. Blood has no trait objects, cannot store a closure that captures, and has no imports. This sketch answers the question with the compiler.

The answer is yes, with three derives. Plain Blood expresses the storage, the ids and the queries. It cannot keep a list in step with the world struct, and it cannot say what a function reads and writes. A derive does both.

### What plain Blood could express

- A typed store per component, `sack.Store<C>`, as a sparse set over generational ids.
- Adding and removing a component of a living entity at any time.
- A query over two, three or four stores that hands a closure each matching entity and lets it change a component in place. The first probe was about 80 lines. Its first compile was refused, and one bound on the query fixed it.
- Borrowing sibling fields of the world separately in one call, as in `chase(mut w.velocity, w.transform, w.enemy, w.player)`.
- An engine trait implemented for `math.Vec2`, `math.Vec3` and `math.Quat`, which lives in the engine package.

### What plain Blood could not express

Each row but the last is a measured refusal. The first seven are fixtures under [`engine/refusals/`](../../../../engine/refusals/). That folder also holds three refusals that the derives raise themselves. `sh engine/refusals.sh` checks them, together with the cases added since.

| What was tried | What the compiler said | What the sketch does instead |
|---|---|---|
| A closure in a query over `w.velocity` that also touches `w.score` | `call_aliases`, "call mutably borrows `w` while another argument also uses it" | A system takes stores as parameters, never the world and a query on it |
| Removing from a store inside a query over that store | `call_aliases`, "call mutably borrows `speed`" | `Entities.kill` marks the entity dead, and the engine drops its components after the hook |
| Writing through a store a system took by read borrow | `cannot_mutate_immutable_borrow` | Nothing. This refusal is what makes the design table true |
| A system that reads the clock, called from a hook | `service_wiring`, "this call needs `std.sys.Clock`, which the enclosing definition does not hold" | Nothing. This refusal is the guarantee |
| A short name for a store type, `type Places = sack.Store<sack.Transform2>` | `unsupported_type`, "`type Places` needs a rule after `where`" | The long type is written out in every system signature |
| A query over stores of any type, with no bound on the type | `view_escapes` in the query itself, once the entity id is a struct of two fields | The queries say `A: Storable`, so a component cannot hold a view |
| A method call on a spliced value inside `quote` in a deriver | "a quoted method call's receiver must be a `$` splice of a `std.meta.Def`" | Derived code calls engine functions by path, such as `sack.Store.purge(..)` |
| A component's doc comment, read by the world's deriver | No refusal. The deriver sees an empty `doc` for any definition but its target | The component's own derive carries its doc |

Three things have no refusal to show, because Blood has no syntax to try them with.

- **A world the engine owns.** Without trait objects the engine cannot store a component type it has never seen. The game therefore declares the world struct, with one store field per component type. The set of component types is fixed at compile time. Which entity has which component is free at run time.
- **One query for any number of stores.** Blood has no variadic generics. The engine has nine query functions, named by how many stores they take and how many they change.
- **A deriver on a system cannot name the world type.** It sees the system's own signature and nothing else. So the hook passes each store to each system by hand.

### What a derive solved

All three derives belong to the engine package and are used from game packages. The `Dump` deriver was refused once, for the `quote` rule above. The other two compiled as first written.

| Derive | Written on | What it generates | What it prevents |
|---|---|---|---|
| `sack.World` | The world struct | Kill and flush across every store, the names of an entity's components, the JSON of an entity and of the resources, and the list of component types with their fields | A despawn that forgets one store. A dump that forgets one component |
| `sack.Dump` | A component or resource | Its JSON, and its doc comment for the design table | Hand-written JSON. It is also why `math` vectors work in components |
| `sack.System` | A system function | A twin, `System_for_<name>`, that either runs the system or records its name, doc, reads and writes | A design table that differs from the code |

The derives are small. The three derivers and their helpers are about 220 lines. Each declares a budget of 4,000,000 steps and runs within it.

## Usage (caller's view)

A component is a struct. Its doc comment becomes a row of the design table.

```blood
/// Whoever has it cannot be hurt. Added when the player is hit and taken away when the timer ends.
@derive(sack.Dump)
pub struct Safe {
    pub timer: sack.Timer
}
```

The world is a struct with one `sack.Entities`, one store per component type, and any other field as a resource.

```blood
@derive(sack.World)
pub struct Swarm {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub velocity: sack.Store<sack.Velocity2> = sack.Store.new()
    pub enemy: sack.Store<Enemy> = sack.Store.new()
    pub safe: sack.Store<Safe> = sack.Store.new()
    /// The wave, the points of this game and the best of all games.
    pub score: Score = Score {}
}
```

A system is a function. A parameter taken by `mut` is a write. Any other parameter is a read.

```blood
/// Points every enemy at the player.
@derive(sack.System)
fn chase(
    mut velocity: sack.Store<sack.Velocity2>,
    transform: sack.Store<sack.Transform2>, enemy: sack.Store<Enemy>, player: sack.Store<Player>,
) {
    let target = math.Vec2.ZERO
    sack.read2(player, transform) { _, _, t => target = t.pos }
    sack.each3(mut velocity, transform, enemy) { _, mut v, t, _ =>
        v.linear = target.sub(t.pos).normalize_or_zero().scale(ENEMY_SPEED)
    }
}
```

A hook is the schedule. It names the systems top to bottom in the order they run.

```blood
fn update(mut w: Swarm, mut cx: sack.Ctx) {
    System_for_pause(mut cx.run, mut cx.time, cx.input, w.player)
    System_for_restart(mut cx.run, mut w, cx.input)
    System_for_tint(mut cx.run, mut w.sprite, w.player, w.safe)
}
```

Adding and removing a component at run time is one call each.

```blood
safe.add(hero, Safe { timer: sack.Timer.lasting(time, SAFE_SECONDS) })
safe.remove(hero)
```

## Shape

### Gameplay model

An entity is a `sack.Entity`, a slot and a generation. A component is a value in the store of its type. A store is a packed `Vec` of components, the entity that owns each, and a sparse index by entity slot. A query walks the smallest store and looks the entity up in the others.

Behaviour is a system. Swarm has 15 of its own and uses 2 of the engine's. `sack.motion` moves everything that has a `Transform2` and a `Velocity2`. It was written once and moves the player, the enemies and the shots. A test takes the velocity away from one enemy and shows that the same call leaves it where it is.

The game uses a run-time component for a rule the other sketches keep in a field. A hit adds `Safe` to the player. `enemies_hit_player` leaves a `Safe` player alone. `tint` shows it in red. `wear_off` takes `Safe` away when its timer ends. No system holds a flag for another.

A system that changes the set of entities has two ways to do it. A system that lists its stores calls `ids.kill(e)`. The entity is dead at once and its components go when the hook returns. A system that takes `mut w: Swarm` may spawn and may call `sack.despawn(mut w, e)`, which acts at once. The design table shows the second kind as writing every component.

One frame of Swarm with 10,000 enemies and 200 shots took 2.10 ms in this sketch and 1.78 ms in `rebuilt-scene`. Each number is the median of the medians of five runs of `blood bench -k ten_thousand`, alternating between the two sketches, at `-O3` on one thread with no GPU work. The runs ranged from 1.84 to 2.53 ms here and from 1.64 to 1.95 ms there, and this sketch was the slower one in four of the five pairs. So the ECS shape costs about a fifth more on this workload. An earlier batch of five pairs, taken before the last small engine change, gave 1.89 ms against 1.70 ms. The extra cost is the lookup by entity in every store a query does not walk.

### Subsystem access

A system receives exactly what its signature names. The engine's resources are fields of `sack.Ctx`, and a hook hands a system `cx.time` or `mut cx.rng` as it hands it a store.

Gameplay cannot read the clock, the disk or the network. Three facts make that so, and each was checked.

- A hook is a method of the trait `sack.Game`, and a trait method cannot declare `needs`.
- A system that declares `needs { std.sys.Clock }` gets a twin that needs it too. The hook's call to that twin is refused with `service_wiring`. The fixture `refusals/system_reads_clock.blood` shows it, and the same file without the clock passes.
- The game package declares `caps: []`, so it cannot provide a host layer of its own.

### The design tool

The first version has three outputs, each a function a test can call.

| Output | Call | Where it comes from |
|---|---|---|
| The design table | `sack.design<Swarm>().table()` | The world's derive lists components and resources. Each hook is called once on a fresh world with the schedule set to listing, so every twin records its system and runs nothing |
| The entity view | `sack.inspect(world, entity, design)` | The world's derive names the entity's components. The table says which systems name them |
| The live state dump | `t.dump()` and `sack.dump_at<Swarm>(steps)` | The world's derive writes every entity, and `sack.Dump` writes each component |

`blood run design.main -- 30 0` prints all three for Swarm, stopped at step 30, with entity 0 in view. The package `tools/design` may print and read its arguments. The game package may do neither.

The table cannot drift, because nothing in it is written by hand. The component list is the world struct. The reads and writes are the parameter conventions, which the compiler enforces. The order is the order of the calls in the hooks, and the same call runs the system and lists it.

It has three limits. A system that a hook does not reach on a fresh world is not listed, so a hook should not put a system behind a condition. Code a hook runs outside a twin is not listed. And the entity view says what a system may reach. `cull_shots` reads `Transform2`, so the view names it for the player, although its query also asks for `Shot`.

### Hot reload

Restart only, by decision 10. The dump exists and a restore does not. `sack.Dump` writes JSON and cannot read it. A restore needs a reading half of that derive and a derived loader on the world. Nothing in game code would change.

### Testing

Setup is one line, and no `provide` is needed.

```blood
let t = sack.headless<Swarm>()
t.hold(.D)
t.step(30)
assert t.world.shot.len() == 4
```

A test can also call one system alone, with a `dt` of its choosing.

```blood
t.cx.time.dt = 0.5
sack.System_for_motion(mut t.cx.run, mut t.world.transform, t.world.velocity, t.cx.time)
assert pos(t.world, foe) == math.Vec2.new(40.0, 0.0)
```

The workspace has 34 passing tests. The engine has 16, Swarm has 16 and the samples have 2. Nine of the ten Swarm tests from `rebuilt-scene` were ported with the same input scripts and the same expected values. The tenth reloads the state in the middle of a run. This sketch has no restore, so its place is taken by a test that takes a dump in the middle of a run and shows the run is unchanged. Six more tests cover what an ECS is for.

### Platform seam

One service, `sack.Host`, with four functions, as in `rebuilt-scene`. The desktop layer is a stub. A frame hands the host a `Scene`, the sounds, the saves and, when asked, the state dump.

### 2D and 3D

One world holds both. `games/samples/viewer.blood` has a model, a sun and a perspective camera as three entities, and a 2D sprite as a fourth. A game system turns the model and another moves the camera each frame. The engine's `draw_meshes`, `draw_lights`, `look_through` and `draw_sprites` fill the scene. There is no 3D collision.

### Namespace and vectors

`sack`, as decided. Vectors are Blood's `math` types. Decision 15 asked whether the engine can dump them through a trait it owns, and it can. `sack.Dump` is implemented for `math.Vec2`, `math.Vec3` and `math.Quat` in the engine package, and a derived component that holds one dumps as `{"pos":[198.5,0.0],"rotation":0.0}`. The engine keeps three small helpers that `math` lacks, `angle_of`, `from_angle` and `clamp_length`.

## Synthesis decision

The decision is the owner's. These are the numbers for it.

| | `rebuilt-scene` | `retained-scene` | `ecs` |
|---|---|---|---|
| Lines of Swarm | 177 | 125 | 306 |
| Lines of Swarm without blank lines and comments | 151 | 112 | 245 |
| Times `sack.` is typed in Swarm | 66 | 12 | 156 |
| Passing tests | 26 | 15 | 34 |
| A frame with 10,000 enemies | 1.78 ms | not measured | 2.10 ms |
| Whole-state restore | Tested | Not possible as built | Not built |
| A table of what reads and writes what | No | No | Yes, from the code |

The 29 comment lines in this sketch's Swarm are not optional. Each system's doc comment is a cell of the design table.

**Concepts an author must learn to write Swarm.** This is the designer's count. The lists are here so that a reader can recount.

- `rebuilt-scene` has 7. The `Game` hooks, `Ctx`, `Pool` and `Id`, `Collide2` with `Shape2`, `Scene` with its UI, `Timer`, and the headless `Sim`.
- `retained-scene` has 8. The `Game` hooks, `World`, scene objects and their handles, collision groups, the input snapshot, `Storage`, the HUD labels, and `Session` with `Script`.
- `ecs` has 14. The `Game` hooks, `Ctx`, the world struct and its derive, `Entities` and `Entity`, `Store`, components and their derive, systems with their twins and `cx.run`, the nine queries, `kill` against `despawn`, the engine's components and systems, the collision queries, `Scene` with its UI, `Timer`, and the headless `Sim`.

**What each shape makes hard.**

- `rebuilt-scene` makes overlap hard. A rule that applies to two kinds is a loop per kind. The whole state is one value, and reading any of it means reading all of it.
- `retained-scene` makes ownership hard. Every position read is a handle call, a removal has two steps, and the state cannot be saved.
- `ecs` makes the single thing hard. "The player" is a query. Spawning is a line per component. Every system's parameters are written at the definition and again at the call.

## Tradeoffs accepted

- We accept a world struct the game declares in exchange for typed stores without trait objects. A new component type is a new field, and the derive picks it up.
- We accept that a system's parameters are written twice in exchange for a design table the compiler enforces.
- We accept nine query functions in exchange for in-place mutation with no macro and no generated code per query.
- We accept that a killed entity keeps its components until the hook returns. `alive` says no at once, and the collision queries skip the dead. A plain query still visits it.
- We accept an entity view that over-approximates in exchange for needing no bookkeeping at run time.
- Components are deliberately not `Copy`. `blood lint` advises `Copy` for 14 structs in this workspace and reports nothing else but three hints about parameter order. A copied component takes edits that vanish.

## Alternatives considered

**A schedule as a stored list of systems.** This is the shape both earlier designers rejected. It was not built, and the snippet was not compiled.

```blood
s.fixed(System_for_chase(), { mut w, _ => chase(mut w.velocity, w.transform, w.enemy, w.player) })
```

`limits/stored_fns_tests.blood` shows that a function with no captures can be stored, so this would likely compile. It lost because the description and the call are two things that a hand pairs. In the kept shape one call does both.

**Systems that take the whole world.**

```blood
fn chase(mut w: Swarm) { sack.each3(mut w.velocity, w.transform, w.enemy) { .. } }
```

The hook becomes `chase(mut w)`, which is the shortest form there is. The snippet was not compiled as shown. It lost twice. The signature no longer says what the system touches, so the design table has no source. And the closure cannot use any other field of `w`, which the compiler refuses.

**A world the engine owns, with components behind one enum.** The game would declare `enum Component { Enemy(Enemy), Shot(Shot) }`. Blood has no `match mut`, so every change moves the value out and rebuilds it. This was already measured for the first two sketches and was not tried again.

**Command buffers for spawning.** A buffer of deferred spawns would have to store a component of any type, or a closure that captures one. Blood can do neither. Only `kill` is deferred, because it needs nothing but the id.

## What is ugly

1. **A system's signature, and the call that repeats it.** Blood has no type alias and the deriver cannot see the world, so both are written in full.
   ```blood
   fn enemies_hit_player(
       mut ids: sack.Entities, mut player: sack.Store<Player>, mut safe: sack.Store<Safe>,
       transform: sack.Store<sack.Transform2>, collider: sack.Store<sack.Collider2>, enemy: sack.Store<Enemy>, time: sack.Time,
   ) {
   ```
   ```blood
   System_for_enemies_hit_player(
       mut cx.run, mut w.ids, mut w.player, mut w.safe, w.transform, w.collider, w.enemy, cx.time,
   )
   ```
2. **Spawning.** One line per component, where `rebuilt-scene` writes `g.enemies.add(Enemy { pos })`.
   ```blood
   let e = w.ids.spawn()
   w.transform.add(e, sack.Transform2.at(at))
   w.velocity.add(e, sack.Velocity2 {})
   w.collider.add(e, sack.Collider2.circle(14.0))
   w.sprite.add(e, sack.Sprite { image: ENEMY })
   w.enemy.add(e, Enemy {})
   ```
3. **Asking for the one player, and picking a query by counting.** A value comes out of a query through a captured local. The query's name depends on how many stores it takes and how many it changes.
   ```blood
   let target = math.Vec2.ZERO
   sack.read2(player, transform) { _, _, t => target = t.pos }
   sack.both3(mut velocity, mut player, transform) { _, mut v, mut p, t => .. }
   ```

## Open questions and risks

- Swarm follows the rules of `rebuilt-scene`, with one difference in order inside a step. There the player moves, then fires, then everything else moves. Here one `motion` system moves everything, and the player fires after it. A new shot therefore starts one step behind. The ported tests pass with their original values.
- A restart replaces the world, and the new world starts its ids again. An id kept from the old world can name an entity of the new one. The design spec lists ids scoped to their owner as unsolved, and this sketch does not solve it either.
- A world with 40 component types has 40 store fields, and a system that spawns a rich entity names many of them. Nothing here shows how that reads at that size.
- Should a hook be allowed to hold anything but twin calls? A condition in a hook can hide a system from the design table.
- The entity view could be exact if a query recorded what it visits. That costs time in every frame. Is the exact answer worth it?
- Hierarchy, animation and rigid bodies are components in the plan and absent here. A parent link is an `Entity` in a component, which a restart or a restore must translate.
- The queries walk one store and look up the others. At 10,000 entities this costs about a fifth more than a loop over a pool. Nothing here measures 100,000, or a query that matches few entities in large stores.
- The derives depend on `std.meta`, which Blood may change before 1.0. They are about 220 lines to port.

## Next implementation step

Decide between the three sketches. If this one is kept, write the reading half of `sack.Dump` and port the reload test, so that the three sketches are level on restore. Then write the desktop `sack.Host` layer, so that Swarm runs on screen unchanged.
