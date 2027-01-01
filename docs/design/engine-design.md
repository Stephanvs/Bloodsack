# Bloodsack engine design

This is a proposal, dated 2026-12-28. The owner decided the open questions on the same day, and each numbered section ends with that decision. The engine's core now exists in [`engine/sack`](../../engine/sack/), grown from the `ecs` sketch. Nothing else in this document is implemented yet.

Bloodsack is a 2D and 3D game engine written in [Blood](https://blood-lang.org), for games that a coding agent writes as code. This document picks the shape of the engine. It was written before any engine code existed. Each decision lists the options, what speaks for and against each one, and a recommendation.

## What the research changed

Four findings moved the starting assumptions.

**Blood decides more of this design than ClayEngine does.** Blood cannot store a closure that captures anything, and it has no trait objects, no operator overloading, and no imports. An API copied from a TypeScript engine cannot be written in it. The compiler, or its own guide, confirmed each limit on this machine (see [Evidence](#evidence)).

**Blood ships less platform than its package list suggests.** Its `ui` package has native windows and real GPU renderers, but they are fixed 2D pipelines. An application cannot add its own pipelines through them, apart from a native C hook on macOS. Its `gpu` package is a contract with only a simulator behind it. Nothing in Blood reads a gamepad, locks the pointer, or opens an audio device.

**ClayEngine's licence restricts building a competitor from its documentation.** The [ClayEngine terms](https://clayengine.com/terms) list "documentation" as part of the "Clay Software" and bar using it, or knowledge gained from it, to build a competing product. Whether that binds this project is a legal question for the owner. The design below does not depend on the answer (see [decision 1](#1-how-close-the-api-stays-to-clayengine)).

**Two independent designs split on one question, and so did their reviewers.** Both designs made the game one owned state struct with static hooks and an explicit context. They disagree on who owns the objects in the world. The reference game is too simple to settle that (see [decision 2](#2-how-a-game-is-structured)).

## Decisions at a glance

| # | Decision | Recommended | Decided on 2026-12-28 |
|---|---|---|---|
| 1 | How close the API stays to ClayEngine | Same experience, own API | As recommended |
| 2 | How a game is structured | Start from the `rebuilt-scene` sketch and test a retained scene before 3D | An entity component system with run-time components. The `ecs` sketch shows that Blood can express it |
| 3 | How game code reaches the engine | One explicit context parameter | Stands |
| 4 | What "fully in Blood" means | Blood engine, C libraries behind a boundary, replaceable later | As recommended |
| 5 | Which libraries do the platform work | SDL3 with a WebGPU library | SDL3 with SDL's GPU API |
| 6 | How rendering is organised | An engine-owned GPU contract, WGSL shaders, 2D first | An engine-owned GPU contract, Slang shaders with HLSL as the fallback, 2D and 3D in the first milestone |
| 7 | Where physics comes from | A solver in Blood for 2D. Decide 3D when 3D starts | Solvers in Blood for 2D and for 3D |
| 8 | How in-game UI is built | An engine UI kit drawn by the engine renderer | As recommended |
| 9 | How audio reaches the speakers | Mix in Blood, push to the platform's audio stream | As recommended |
| 10 | How hot reload works | Snapshot and restart everywhere, native reload where it is proven | Restart only for now |
| 11 | How games are tested | Headless fixed-step runs inside `blood test` | As recommended, plus a tool that answers questions about the design |
| 12 | Which platforms, in which order | Desktop first, web and mobile second, consoles when Blood can target them | As recommended |
| 13 | How the monorepo is laid out | Role-named folders, one pinned toolchain | Not asked. The root is set up this way |
| 14 | What the website is built with | A static site generator now, Blood later | No website yet |
| 15 | What game code types on every call | The namespace `sack`, with the engine's own vector types | `sack`, with Blood's `math` types if the engine can dump them |

## Goals

- A person or an agent writes a small game as Blood source and assets, with no editor.
- The engine owns the frame loop. The game supplies state and update functions.
- Names are guessable by someone who knows Three.js, Rapier, Unity, or Godot.
- The same game code runs in a window and in a headless test.
- Mistakes fail at compile time where Blood can express the rule.
- Windows, Linux (including SteamOS), and macOS work first.

These are not goals for the first milestones: an editor, visual scripting, and console builds. Multiplayer was on this list until 2026-12-30, when the owner asked for it.

## What Blood gives the engine and what it does not

Every workspace pins Blood 0.0.27. The research was done with 0.0.25. The source that it read is the [Blood repository](https://github.com/anomalyco/blood) at commit `a272ce95`. That commit also reports version 0.0.25, but it is a later development commit and not the release, which was built from commit `427981f4`. File paths below are relative to that repository.

### Language limits that shape the API

| Limit | What it means for the engine | How it was checked |
|---|---|---|
| No imports | Game code writes the engine's namespace on every call. | `blood guide language` |
| No trait objects | No `Vec` of mixed behaviours. Use one `Vec<T>` per kind, an enum, or static generics. | `blood guide language`, and `dispatch_tests.blood` |
| A closure that captures anything cannot be stored | No "register a callback" API that remembers game state. Events are polled or drained. | The compiler refused it. `stored_fns_tests.blood` shows what is allowed, a plain function with no captures |
| A closure passed straight to a call may use services | A `run(state, update)` entry point works, and tests can swap the services. | `callbacks_tests.blood` |
| No `match mut` | Updating a mixed enum of entities needs a move and a rebuild. | The compiler refused it. `dispatch_tests.blood` shows the rebuild |
| No arithmetic operator overloading | Vector math is `pos.add(vel.scale(dt))`. Only built-in SIMD vectors accept `+` and `*`. | `vectors_tests.blood` |
| Stored function pointers cannot use `needs` | A list of systems cannot call engine services. | `blood guide language` |
| Views cannot outlive their lender | A game cannot keep a reference into engine storage. It keeps a handle. | `blood guide ownership` |
| One type cannot implement a generic trait twice | The world cannot answer for any component type, so a system cannot be generic over the world. | The compiler refused it. The fixture is `generic_trait_twice` |
| Generic code cannot change a value that it made, unless the type is `std.Storable`, and that refuses a type that holds a function | Whatever starts a game for a type that it does not know does so inside `World.hold`, which the derive writes for the type. So a test asks nothing of a game. `sack.run` does ask for `std.Storable`, because of its threads, and a world meets that because it holds no functions. | The compiler refuses it since 0.0.26 or 0.0.27. `hold_tests.blood` shows what still works |
| A package that another member depends on is no program | A program that others take code from is two packages, such as `anim_check` and `anim_check.cli`. `blood check` refuses a `main` with a `provide`, and misses one that only has `needs`. | `blood run` refused both |
| A derive takes no type argument | A game cannot name its world where it declares a system. It declares one trait that names the world. | The compiler refused it. The fixture is `derive_with_type_argument` |

### What the engine can reuse

All of these are pure Blood with no host capabilities (traced in the package READMEs and sources).

- `math` has `Vec2`, `Vec3`, `Vec4`, `Mat3`, `Mat4`, `Quat`, `Transform`, `Aabb`, and `Ray`. It is right-handed with Y up and uses radians. Its cross product and `Quat.mul_vec3` calculate in 64 bits. Where a shader or SIMD lanes must get the same bits, a package has a `cross32` of its own, as `fx` and `phys3` do.
- `gpu` has a `service Gpu` contract with linear handles, plus frame-ring, lease, and cache bookkeeping, and an in-memory simulator for tests.
- `image` decodes raster images. `audio` has voices, a block mixer, DSP, and WAV and FLAC decoding.
- `noise`, `color`, and `motion` (springs and easing) cover common gameplay helpers.
- `std.SoA` generates a struct-of-arrays container from a struct. Packages can write their own derives.
- `verify` and `std.Tape` give property tests with shrinking and model checking.

### What the engine has to build

| Gap | Evidence |
|---|---|
| A hardware GPU backend. Only `Gpu.Sim` implements `gpu.Gpu`, and `begin_render` takes no depth attachment. | `pkg/gpu/service.blood:1-12` and `:56` |
| A game window and frame loop. The `ui` hosts draw fixed 2D UI pipelines and are written in C, Objective-C, and JavaScript. | `pkg/ui/package.blood:25-55`, `pkg/ui/win/d3d12_win.c:352-359` |
| Gamepads, relative mouse motion, pointer lock, and multi-touch. | A repository-wide search found Android key mapping only |
| Audio device output and OGG or MP3 decoding. | No device API appears in `pkg/audio` or `pkg/flac` |
| A fixed-step game loop, a renderer, a UI kit, physics, an asset pipeline. | None exists in the repository |
| A hot-reload coordinator. `std.hot` and `--emit dylib` are the low-level parts only. | `std/hot.blood`, `docs/targets.md` |
| Console targets. `TargetSpec` is a closed list of Darwin, Linux, Windows, Android, and Wasm32. | `compiler/codegen/target_profile.blood:565-571` |

The two research reports with file and line pointers are in [`research/`](research/).

## 1. How close the API stays to ClayEngine

The request was an API similar to ClayEngine's. The licence clause above and the language both limit how literal that can be. ClayEngine's shape relies on module-level exported hooks, classes, live object views, and stored signal callbacks. Blood has none of those.

ClayEngine's own documentation says its names are borrowed. Scene code uses Three.js names, physics uses Rapier names, and navigation uses Recast names. Those libraries are open source, and their vocabularies are free to adopt directly.

| Option | For | Against |
|---|---|---|
| A. Mirror ClayEngine's modules and function names | An agent that knows ClayEngine can guess the API | Licence exposure. Much of it cannot be expressed in Blood |
| B. Same experience, own API | Fits the language. Uses open-source vocabularies and the frame order that most engines share | Knowledge of ClayEngine's docs does not transfer one to one |
| C. No reference to ClayEngine at all | No licence question | Loses a useful statement of the target experience |

**Recommendation.** Option B. The engine keeps the experience. It owns the loop, the game loops over its own data in one update function, events are polled, and an agent can check, run, and test from the command line. The names come from Three.js, Rapier, and Blood's own packages.

**What would change this.** Written permission from ClayEngine's authors, or legal advice that the clause does not apply, would make option A's naming available. It would not remove the language limits.

The repository `README.md` tagline is word for word ClayEngine's landing-page headline. The owner should choose a different one.

**Decision, 2026-12-28.** Option B, an own API. The owner wants the ease of writing 2D and 3D games that ClayEngine offers, in Blood, and not a copy of ClayEngine. Resemblance to ClayEngine is therefore not an argument in any other decision.

## 2. How a game is structured

Two designers each designed the gameplay API from the same brief, without seeing the other's work, and each wrote the same small game against it. The game is Swarm, a top-down arena shooter with waves, projectiles, a HUD, pause, and a saved high score. One designer ran on Claude Opus and one on `gpt-6.1-sol`. A third run judged the results, and two more reviewed this document. The owner has since chosen a third shape, an entity component system, which neither design is. The decision is at the end of this section. Both designs are in this repository as workspaces that type-check and pass their tests:

- [`sketches/rebuilt-scene`](sketches/rebuilt-scene/) has 26 passing tests, and its Swarm is 177 lines. Its API is listed in [`api-rebuilt-scene.md`](api-rebuilt-scene.md).
- [`sketches/retained-scene`](sketches/retained-scene/) has 15 passing tests, and its Swarm is 125 lines. Its API is listed in [`api-retained-scene.md`](api-retained-scene.md). Part of that brevity comes from an engine that knows this one game's actions, such as `fire_held` and `restart_pressed`.

### What the brief required and what the designers chose

The brief fixed part of the shape. It required that the engine own the loop, that gameplay loop over its own data with no script per object, that events be polled, that runs be testable without a window, and that state be one owned value that a restart can restore. Agreement on those points shows only that both designers followed the brief.

Four choices were the designers' own, and both made them the same way. That agreement is real evidence.

- **A `Game` trait with static hooks.** A game writes `impl sack.Game for Swarm` and fills in a start hook, a fixed update, an update, and a late update. Hooks have defaults. Neither designer used the closure-passing runner that the brief showed as a working shape.
- **An explicit context parameter** for every engine subsystem (decision 3).
- **One typed collection per entity kind,** owned by the game.
- **No entity component system.**

The hook names `fixed_update` and `late_update` and the namespace `sack` were made the same when the sketches were copied here. They are not evidence of agreement.

These shapes lost.

| Rejected shape | Rejected by | Why |
|---|---|---|
| An entity component system with queries and systems | Both designers | It makes the author learn queries, filters, and command buffers to say "loop over the enemies". A stored list of systems cannot use services and cannot live in reload state. It pays off with dozens of freely combined kinds, which small games do not have |
| Every subsystem as a service | Both designers | See decision 3 |
| One enum of scripted objects | The `retained-scene` designer | Blood has no `match mut`, so every update moves the value out and rebuilds it. Unrelated kinds share one traversal |
| A callback per object | The language | Blood cannot store a capturing closure |

### They differ on who owns what is in the world

In `rebuilt-scene`, the game owns every position and describes the picture again each frame. Entities sit in a `sack.Pool<Kind>`, and collision queries between pools return typed ids.

<!-- include: docs/design/sketches/rebuilt-scene/games/swarm/swarm.blood item="fn move_all" -->
```blood
fn move_all(mut g: Swarm, dt: f32) {
    let target = g.player.pos
    for e in mut g.enemies.items {
        e.vel = target.sub(e.pos).normalize_or(sack.Vec2.ZERO).scale(ENEMY_SPEED)
        e.pos = e.pos.add_scaled(e.vel, dt)
    }
    for s in mut g.shots.items { s.pos = s.pos.add_scaled(s.vel, dt) }
    g.shots.retain { s => s.pos.x.abs() < ARENA && s.pos.y.abs() < ARENA }
}
```
<!-- /include -->

<!-- include: docs/design/sketches/rebuilt-scene/games/swarm/swarm.blood item="fn shots_hit_enemies" -->
```blood
fn shots_hit_enemies(mut g: Swarm, mut cx: sack.Ctx) {
    for hit in g.shots.overlaps(g.enemies) {
        if !g.shots.has(hit.a) || !g.enemies.has(hit.b) { continue }
        g.shots.remove(hit.a)
        g.enemies.remove(hit.b)
        g.score += 10
        cx.audio.play(HIT)
    }
    if g.score > g.best {
        g.best = g.score
        cx.save.write("best", g.best)
    }
}
```
<!-- /include -->

<!-- include: docs/design/sketches/rebuilt-scene/games/swarm/swarm.blood item="fn draw" -->
```blood
fn draw(g: Swarm, cx: sack.Ctx, mut scene: sack.Scene) {
    let half = sack.Vec2.new(ARENA, ARENA)
    scene.shape(sack.Shape2.rect(sack.Vec2.ZERO, half), color: sack.Color.rgb(0.1, 0.1, 0.14), layer: -1)
    for e in g.enemies.items { scene.sprite(ENEMY, pos: e.pos, vel: e.vel) }
    for s in g.shots.items { scene.sprite(SHOT, pos: s.pos, vel: s.vel, rotation: s.vel.angle()) }
    let p = g.player
    let tint = if p.safe.running(cx.time) { sack.Color.RED } else { sack.Color.WHITE }
    scene.sprite(PLAYER, pos: p.pos, vel: p.vel, rotation: p.aim.angle(), color: tint)

    scene.ui.text("Score ${g.score}", at: .TopLeft)
    scene.ui.text("Best ${g.best}", at: .TopLeft)
    scene.ui.text("Health ${p.health}", at: .TopRight)
    scene.ui.text("Wave ${g.wave}", at: .TopRight)
    if cx.time.paused { scene.ui.text("Paused", at: .Center, size: 48.0) }
    if p.health == 0 {
        scene.ui.text("Game over", at: .Center, size: 48.0)
        scene.ui.text("Press Enter", at: .Center)
    }
}
```
<!-- /include -->

In `retained-scene`, the engine owns a scene that persists. The game creates objects once, keeps typed handles, and sets velocities. The engine moves and draws the objects.

<!-- include: docs/design/sketches/retained-scene/swarm/swarm.blood item="fn fixed_update" -->
```blood
fn fixed_update(mut g: Self, mut w: sack.World) {
    w.scene.set_velocity2(g.player, w.input.movement().scale(4.0))
    let player = g.player_position(w)
    let direction = w.input.aim_from(player)
    if direction.length_sq() > 0.0 { g.aim = direction }
    if w.input.fire_held() && w.time.tick >= g.next_shot {
        let object = w.scene.disc(player.add(g.aim.scale(0.45)), 0.1, .Gold)
        w.scene.set_velocity2(object, g.aim.scale(12.0))
        g.projectiles.push(Projectile { object, expires: w.time.tick + 120 })
        g.next_shot = w.time.tick + 9
    }
    for e in g.enemies {
        let delta = player.sub(w.scene.position2(e.object))
        w.scene.set_velocity2(e.object, delta.normalize_or_zero().scale(1.4))
    }
    resolve_hits(mut g, mut w)
    for e in g.enemies {
        if w.physics2.intersects(w.scene, e.object, g.player) {
            w.scene.remove2(e.object)
            if w.time.tick >= g.invulnerable_until && g.health > 0 {
                g.health -= 1
                g.invulnerable_until = w.time.tick + 60
            }
        }
    }
    for b in g.projectiles {
        if w.time.tick >= b.expires { w.scene.remove2(b.object) }
    }
    g.enemies.retain { e => w.scene.contains2(e.object) }
    g.projectiles.retain { b => w.scene.contains2(b.object) }
    if g.score > g.high_score {
        g.high_score = g.score
        w.storage.put_u64("high_score", g.high_score)
    }
    if g.health == 0 { w.paused = true }
    else if g.enemies.is_empty() { spawn_wave(mut g, mut w) }
}
```
<!-- /include -->

<!-- include: docs/design/sketches/retained-scene/swarm/swarm.blood item="fn resolve_hits" -->
```blood
priv fn resolve_hits(mut g: State, mut w: sack.World) {
    for b in g.projectiles {
        for target in w.physics2.intersections(mut w.scene, b.object, ENEMIES) {
            w.scene.remove2(b.object)
            w.scene.remove2(target)
            g.score += 10
            w.audio.play(g.hit)
            break
        }
    }
}
```
<!-- /include -->

A headless test reads much the same in both. This is the `rebuilt-scene` version:

<!-- include: docs/design/sketches/rebuilt-scene/games/swarm/swarm_tests.blood item='test "a hit removes both' -->
```blood
test "a hit removes both, scores 10 and plays the hit sound" {
    let t = duel(sack.Vec2.new(200.0, 0.0))
    t.point_at(sack.Vec2.new(200.0, 0.0))
    t.tap(.MouseLeft)
    t.step(1)
    assert t.game.score == 0 && t.game.shots.is_empty()
    t.hold(.MouseLeft)
    t.step(1)
    t.release(.MouseLeft)
    t.step(30)
    assert t.game.score == 10
    assert t.game.shots.is_empty()
    assert t.heard(HIT) == 1
    assert t.scene.shows("Score 10")
}
```
<!-- /include -->

| Option | For | Against |
|---|---|---|
| A. The game owns the world and rebuilds the picture each frame (`rebuilt-scene`) | Every position has one copy, in a plain game struct. A collision query between two pools returns typed ids, so a hit says which `Enemy` it is. `draw` receives the state by read borrow, so only state inside an interior-mutability cell can change while drawing. There are no handles to release. The whole state derives `std.Json`, and a test reloads in the middle of a run and ends equal to a run that never reloaded | The engine holds no object between frames. Smooth motion needs the game to pass each sprite's velocity. Rigid bodies are copied out and written back through a `bodies` hook that must list them in the same order twice. Attachments and joints have no home yet. Its `Pool` exposes `items`, because Blood's `for x in mut` needs a field, and reordering that field changes which entity an id names (measured with Blood 0.0.22). Hiding the field turns each such loop into a closure call |
| B. The engine owns the world in a retained scene and the game holds typed handles (`retained-scene`) | The world is built once, as in Three.js, Unity, and Godot. Each transform has one owner behind private storage. The engine can integrate, interpolate, index, and animate without game code. Attachments, lights, emitters, and jointed bodies have a home | Every position read is a call through a handle. A collision query returns a scene handle, which does not say which `Enemy` it is. Removing an entity takes two steps, the scene object and the game's own list. A stale handle traps at run time, not at compile time. The sketch cannot save its state, because its scene holds `math` vectors and a map keyed by a tuple, and neither derives `std.Json`. Its input type hard-codes this game's actions |
| C. Split by need, reached from option A. The engine takes ownership only of what it must simulate across frames, rigid bodies and joints first, then animated models and emitters. Game state holds a typed id for each | Small 2D games stay as plain as option A. Each step away from A is additive and can be tested against the working sketch | Two ownership rules. Not built. If 3D turns out to need a retained scene for everything visible, sprites and 3D objects end up under different models |

**What the reviews said.** The judge scored the designs level, 23 points each out of 30. It preferred option B's ownership as the base, because private scene storage keeps identity rules inside the engine. It rated `rebuilt-scene` higher on fit with Blood and on testing, and `retained-scene` higher on honesty about its limits.

Two reviewers then attacked an earlier version of this section, which recommended option B's ownership combined with parts of `rebuilt-scene`. They showed that the combination is not a merge. The pools' collision queries need positions inside the entity, which a retained scene moves out. The retained scene's storage cannot be saved as built. Both also rejected the argument that the public `items` field speaks against game-owned positions. It comes from a Blood iteration rule.

The judge and one reviewer ran on the same model as the `retained-scene` designer. The other reviewer and this document's author run on the same model family as the `rebuilt-scene` designer. The reviewer that shares a model with the `retained-scene` designer rejected that argument too.

**Recommendation.** Start from option A and move toward option C.

- Keep `rebuilt-scene` as the base for the first milestone, which is 2D. It is the only sketch whose core promises are tested today: whole-state restore, hooks that cannot reach the outside world, typed collision results, and general input.
- Repair its two known defects first. Hide `Pool.items` behind a call that mutates each element. Replace the `bodies` hook with bodies that the engine owns inside the context, addressed by typed ids (decision 7).
- Decide on a retained scene before 3D work starts, with the experiment below.

The first milestone is 2D, where the two designs differ least. Every step from A toward C is additive. Starting from B means rebuilding the tested parts of A on storage that cannot be saved yet.

**How sure this is.** Moderately for the 2D milestone, and not at all for 3D. The judge disagrees with it. Option B is also closer to what was asked for, because ClayEngine keeps a retained scene. An owner who weighs that resemblance heavily should pick B and accept the rebuild.

**The experiment that settles 3D.** Before 3D work starts, write a second game in both sketches. It needs a parent and child hierarchy, an animated character, two jointed bodies, enemies with hit points that a projectile must look up, many short-lived entities, and a restore in the middle of a run that is followed by the same collisions. The first three test what a retained scene is good at. The last three test what game-owned data is good at. Neither sketch has hierarchy, animation, or joints today, so this is design work and not a quick test.

### What neither design solved

- **A small platform port.** Both hand the platform backend a finished draw list, which would make every port write a renderer. Decision 6 puts the renderer in the engine, above a GPU contract.
- **Contacts after physics.** Gameplay queries run before the solver or the integrator. Neither design defines contact events or handles fast projectiles.
- **Interpolation.** One design rebuilds the previous position from the velocity. The other does not interpolate. Rotation and teleports are open. [The picture between two steps](#the-picture-between-two-steps) is the answer.
- **Ids scoped to their owner.** An id from one pool or scene can silently address an object in another.
- **State that changes shape.** A new field with a default loads. A renamed or retyped field has no migration path yet.

### The owner chose an entity component system

**Decision, 2026-12-28.** None of the options above. The engine is an entity component system. Entities are ids. Components are added and removed at run time. Systems query by component set.

The owner gave two reasons. Larger games have behaviour that overlaps between kinds, and composition handles that where a loop per kind does not. And systems that declare what they read and write let an agent query the design and load one system, where one large state value would fill its context with things it does not need.

An ECS also changes the ownership question above. The engine owns identity and storage. The game owns the component types and the systems. Hierarchy, animation, and physics bodies become components.

Both designers rejected an ECS. The brief had framed gameplay as one loop over a few entity kinds, so that rejection is weak evidence.

Whether Blood can express this was not known when the owner decided. A third sketch, `ecs`, was built to find out, with the same reference game and the same tests. Its result is below.

The owner also asked for a tool that answers questions about the design. Its first version has three outputs:

- a design table of every component and every system, with what each system reads and writes and the order systems run in,
- an entity view that lists the components of one entity and every system that touches it,
- a live state dump that writes the entities and their component values as JSON at a chosen step.

### What the `ecs` sketch showed

Blood 0.0.27 can express it. The `ecs` sketch has the same game, 34 passing tests, and the design tool. Its designer's reasoning is in [`sketches/ecs/RATIONALE.md`](sketches/ecs/RATIONALE.md).

The sketch has since become the engine. Its engine package is [`engine/sack`](../../engine/sack/), its game is [`examples/swarm`](../../examples/swarm/), and its API is listed in [`docs/api.md`](../api.md). The code below is quoted from there, so it shows the engine as it is now. The numbers in this section were measured on the sketch, at commit `72b74e1`.

The game declares its world as one struct with a store per component type. A derive on that struct generates the component list, the state dump, and the removal of a dead entity from every store. The three `sack.Spawns` fields are spawn queues, which the end of this section describes.

<!-- include: examples/swarm/swarm.blood item="struct Swarm" -->
```blood
pub struct Swarm {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub velocity: sack.Store<sack.Velocity2> = sack.Store.new()
    pub collider: sack.Store<sack.Collider2> = sack.Store.new()
    pub sprite: sack.Store<sack.Sprite> = sack.Store.new()
    pub player: sack.Store<Player> = sack.Store.new()
    pub enemy: sack.Store<Enemy> = sack.Store.new()
    pub shot: sack.Store<Shot> = sack.Store.new()
    pub safe: sack.Store<Safe> = sack.Store.new()
    pub new_player: sack.Spawns<PlayerKind> = sack.Spawns.new()
    pub new_enemies: sack.Spawns<EnemyKind> = sack.Spawns.new()
    pub new_shots: sack.Spawns<ShotKind> = sack.Spawns.new()
    /// The wave, the points of this game and the best of all games.
    pub score: Score = Score {}
}
```
<!-- /include -->

A system is a plain function that carries a derive. Its parameters say what it reads and what it writes, and the compiler enforces that. A join such as `sack.each3` visits every entity that has all the listed components.

<!-- include: examples/swarm/swarm.blood item="fn chase" -->
```blood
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
<!-- /include -->

The hook is the schedule. Systems run in the order of the calls.

<!-- include: examples/swarm/swarm.blood item="fn fixed_update" -->
```blood
fn fixed_update(mut w: Swarm, mut cx: sack.Ctx) {
    if cx.run.when(!game_over(w.player)) {
        System_for_next_wave(mut w, mut cx)
        System_for_steer(mut w, mut cx)
        System_for_chase(mut w, mut cx)
        sack.Unbound_for_motion(mut cx.run, mut w.transform, w.velocity, cx.time)
        System_for_stay_in_arena(mut w, mut cx)
        System_for_fire(mut w, mut cx)
        System_for_cull_shots(mut w, mut cx)
        System_for_shots_hit_enemies(mut w, mut cx)
        System_for_wear_off(mut w, mut cx)
        System_for_enemies_hit_player(mut w, mut cx)
        System_for_follow(w, mut cx)
    }
}
```
<!-- /include -->

In the sketch, every line of the hook also passed the system its arguments. The engine's hook names the system only, as [a later section](#what-the-engine-took-from-bevy) describes.

Three things work as the owner asked.

- **Components come and go at run time.** `Safe` is added to the player on a hit and removed when its timer ends. A test shows a system treating the player differently while the component is there.
- **One system serves several kinds.** The engine's `motion` system moves the player, the enemies, and the shots, because all three have a transform and a velocity.
- **The design can be queried.** `blood run design.main -- 30 0` prints the components, every system with what it reads and writes, the order, one entity's view, and the state as JSON. The tables come from the world struct and the system signatures, so they cannot drift from the code.

The sketch also showed that two of the designers' objections do not hold. It needed no command buffer and no stored list of systems.

It has costs.

| | `ecs` | `rebuilt-scene` | `retained-scene` |
|---|---|---|---|
| Lines of Swarm | 306 | 177 | 125 |
| Passing tests | 34 | 26 | 15 |
| One frame with 10,000 enemies | 2.09 ms | 1.64 ms | not measured |

- **The set of component types is fixed at compile time.** Blood has no type-erased storage, so the game declares the world struct. An entity gains and loses components at run time. A game cannot invent a new component type while it runs.
- **Signatures are long, and the hook repeated them.** A system names every store it touches, and in the sketch so did its call in the hook. Blood refuses a plain type alias, so a signature has no shorthand today. The call no longer repeats it, as described below.
- **A system that takes the whole world writes everything.** Three of the sketch's fifteen systems did, mostly to spawn. The design table listed them as writing every component, which tells an agent less. Kinds, described below, cut that to one.
- **Spawning took one line per component.** An enemy was five lines in a helper function. A kind, described below, replaces the helper.
- **The derives depend on `std.meta`.** That is about 220 lines against a part of Blood that may change before 1.0.

The decision stands. The two scene sketches stay in the repository as baselines until the owner removes them.

### What changed once the sketch became the engine

Two of the costs above came from spawning. Creating an entity took one line per component and needed the whole world. The engine now has kinds.

A kind is a struct the game declares. Each field is one component that an entity of the kind starts with, and a field may have a default.

<!-- include: examples/swarm/swarm.blood item="struct EnemyKind" -->
```blood
pub struct EnemyKind {
    pub transform: sack.Transform2
    pub velocity: sack.Velocity2 = sack.Velocity2 {}
    pub collider: sack.Collider2 = sack.Collider2.circle(14.0)
    pub sprite: sack.Sprite = sack.Sprite { image: ENEMY }
    pub enemy: Enemy = Enemy {}
}
```
<!-- /include -->

The world has one queue per kind. `new_enemies` in the world struct above is the queue for this one. A system takes the queue and names only what varies.

<!-- include: examples/swarm/swarm.blood item="fn next_wave" -->
```blood
fn next_wave(mut new_enemies: sack.Spawns<EnemyKind>, mut score: Score, mut rng: sack.Rng, enemy: sack.Store<Enemy>) {
    if !enemy.is_empty() { return }
    score.wave += 1
    for _ in 0..(4 + 2 * score.wave) {
        let along = rng.range(-ARENA, ARENA)
        let at = match rng.below(4) {
            0 => math.Vec2.new(along, ARENA)
            1 => math.Vec2.new(along, -ARENA)
            2 => math.Vec2.new(ARENA, along)
            _ => math.Vec2.new(-ARENA, along)
        }
        new_enemies.add(EnemyKind { transform: sack.Transform2.at(at) })
    }
}
```
<!-- /include -->

The entity arrives when the running hook returns, which is also when a killed entity's components go. `Spawns.spawn` hands out the id at once, for a component that links to the new entity.

| | The sketch | With kinds |
|---|---|---|
| Swarm systems that take the whole world | 3 | 1, `restart` |
| Lines of Swarm | 306 | 321 |
| Lines of the viewer | 87 | 108 |
| Passing tests | 34 | 39 |
| Must-fail cases | 10 | 14 |

- **The design table says what spawns what.** It gained a Kinds section and a Spawns column. `fire` is listed as writing `Player` and spawning `ShotKind`, where it used to write every component.
- **The queues are typed, one per kind.** A queue holds one struct type, which Blood can store. The general command buffer that the designers ruled out is still not expressible.
- **Four other shapes were tried and rejected.** A derive on the kind that spawns at once compiles, but its system takes every store by `mut`. A trait the world implements once per kind is refused as `overlapping_impl`. A generic method on the world trait is refused as `not_built_yet`. A buffer of stored closures is refused because a stored closure cannot capture. These are the implementer's probes and were not rerun.

It has costs of its own.

- **A spawned entity arrives one hook late.** A new enemy starts to move one step later than in the sketch, and a shot can first hit one step later. Swarm's tests pass with their original values. An engine test pins when queued entities arrive.
- **A kind costs a struct and a world field.** That is why Swarm and the viewer grew. Each of the viewer's four entities is spawned once, so a kind buys it only the row in the design table. A hook that holds the whole world may still call `ids.spawn()` and `Store.add`.
- **The table does not show default values.** The derive sees that a field has a default and not what it is.
- **The world's derive grew by about 80 lines**, counted from the diff.
- **Frame time is not settled.** Three benchmark runs before the change gave 2.18, 2.09, and 1.87 ms, and three after gave 2.24, 1.98, and 2.21 ms. The ranges overlap. Single runs on this machine ranged from 1.3 to 4.4 ms.

### What the engine took from Bevy

The owner asked whether the API of [Bevy](https://github.com/bevyengine/bevy) could be adapted. Bevy is an ECS game engine in Rust, under the MIT or the Apache-2.0 licence. The research read its source at release 0.20.1 and tried each idea against the Blood compiler. Paths in this section that start with `crates/`, `examples/showcase/`, or `examples/movement/` are in the Bevy repository at tag `v0.20.1`.

A Bevy game is a set of plain functions. Each function names the data it wants as parameters, and the engine finds that data and calls the function (`examples/showcase/breakout.rs`, `fn apply_velocity`). The engine already had the first half. Its systems were plain functions with typed parameters. But every hook passed each system its arguments by hand, which was the second cost of the sketch.

**A system is now handed what its parameters name.** The game declares one trait that names its world.

<!-- include: examples/swarm/swarm.blood item="@deriver(sack.derive_wired)" -->
```blood
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Swarm, mut cx: sack.Ctx)
}
```
<!-- /include -->

A function that carries `@derive(System)` gains a twin, `System_for_<name>`, that takes the world and the context. The derive fills each parameter from the field of the world or of `sack.Ctx` that has the parameter's type. The hook quoted earlier in this section is the result. A line of it names a system and nothing else.

The derive chooses a field by these rules.

- When one field has the type, the derive takes it.
- When several fields have the type, the parameter's name picks one. If the name is not the name of exactly one of them, the derive refuses and lists the fields.
- A world field and a context field of one type are both candidates. Neither hides the other.
- Two parameters that mean the same value are refused. So are a whole and one of its parts, such as the world and one of its stores.
- A system that takes no world field by `mut` gets the world as a read borrow, so `draw` can call it. The compiler refuses a system that writes the world there.

The derive for explicit arguments stays, and its name is now `@derive(sack.Unbound)`. The engine's own systems carry it, and a game calls them with explicit arguments, as the `sack.Unbound_for_motion` line in the hook shows. A library does not know the game's world. Its systems work the same way, unless they stay inside [the library's own part](#one-derive-per-concept-and-modules-as-parts).

**A hook can gate systems without hiding them from the design tool.** `sack.design` lists the systems by running each hook once on a fresh world. A system behind a plain `if` that is false on a fresh world was missing from the design table. `cx.run.when(cond)` is true whenever `cond` is, and always while the tool lists. An engine test shows both cases.

**A store answers for the one entity that has its component.** `Store.one` returns the component of the first entity that has one. Swarm's `game_over` needed a join and a captured variable before.

<!-- include: examples/swarm/swarm.blood item="fn game_over" -->
```blood
pub fn game_over(player: sack.Store<Player>) -> bool {
    if player.one() is .Some(p) { p.health == 0 } else { false }
}
```
<!-- /include -->

| | With kinds | With wired systems |
|---|---|---|
| Text that schedules Swarm's systems | 1,694 characters | 1,212, of which 181 are the trait |
| Text that schedules the viewer's systems | 599 characters | 708, of which 182 are the trait |
| Longest line of a Swarm hook | 116 characters | 97 |
| Lines of Swarm | 321 | 322 |
| Lines of the viewer | 108 | 114 |
| Passing tests | 39 | 42 |
| Must-fail cases | 14 | 23 |

The text that schedules a game's systems is its hooks and, afterwards, the trait. The counts date from when the trait was still named `Sys` and the engine's derive `sack.System`. Swarm's three test files did not change. The design tool prints the same 7,494 bytes before and after. So the systems, their order, what each reads and writes, and the state after 30 steps are the same.

Blood refused the forms that Bevy itself uses, and each refusal shaped the result.

| Bevy's form | What Blood 0.0.25 does | Consequence |
|---|---|---|
| The world answers for any component type | One type cannot implement a generic trait twice: `overlapping_impl` | A system cannot be generic over the world. The derive must see one concrete world |
| The world is named where the system is declared | `@derive(System<Swarm>)` is refused: "`@derive` arguments must be trait paths" | The game declares one trait that names its world |
| The schedule is a stored list of systems (`add_systems`) | A `Vec` of plain functions works. But a read-only system does not fit a list of writing ones, and the list cannot be a constant | Not adopted. The hook stays the schedule |
| A game adds a library's system without naming its parameters | A detached derive on an engine function produces nothing that a game can call | A game calls a library system with explicit arguments |

The first two refusals are fixtures under [`sketches/refusals/`](sketches/refusals/). The other two were measured in scratch probes and are not in the repository.

Three parts of Bevy's experience do not carry over.

- **An open world.** In Bevy any type becomes a component on first use (`crates/bevy_ecs/src/component/register.rs`, `register_component`). Here the world is a struct that the game writes. That struct is also what makes the design table complete.
- **`Query<D, F>` as one type.** It puts access, data, and filter in one parameter. In Blood that needs associated types or generic trait methods, and `blood guide traps` says Blood has neither. Systems keep one parameter per store. Nobody compiled an attempt.
- **Plugins that register themselves, and closures attached to an entity.** A library exports components and systems, and the game lists them. A stored closure cannot capture.

The comparison also went the other way. The engine's form was kept where it gives the author more.

- **Spawning.** `mut new_shots: sack.Spawns<ShotKind>` says what a system spawns. A Bevy system that takes `Commands` can spawn anything.
- **Order.** A hook is a total order. Bevy's check for ambiguous order is off unless the game turns it on (`crates/bevy_ecs/src/schedule/schedule.rs`, `ambiguity_detection: LogLevel::Ignore`).
- **Input in the fixed step.** `Input.pressed` is right in `fixed_update`. Bevy's example for a fixed step collects input by hand in a component (`examples/movement/physics_in_fixed_timestep.rs`, `AccumulatedInput`).
- **Setup.** `start` returns a whole world. Bevy runs the first state transition before its startup systems (`crates/bevy_state/src/app.rs`, `insert_startup_before(PreStartup, StateTransition)`).

It has costs.

- **One trait per game.** A game with few systems of its own pays more for the trait than it saves. The viewer has two, and its text grew.
- **The call no longer shows what a system touches.** The signature and the design table still do.
- **The call shows whether a system writes the world.** It is `System_for_follow(w, mut cx)` but `System_for_chase(mut w, mut cx)`. Giving a system its first `mut` parameter from the world changes its call.
- **Engine and library systems still spell out their arguments.** The viewer's four draw calls are unchanged.
- **Every wired system is derived again when the world struct changes.** On a generated game with 120 stores and 400 systems, `blood check` after adding one world field took 2.6 s with wired systems and 1.3 s with explicit calls. With 40 stores and 100 systems it took 1.4 s and 1.1 s. Each number is one run.
- **`system.blood` grew from 125 to 299 lines.** The implementer counted 111 lines of new derive code, all against `std.meta`.
- **Frame time did not change measurably.** Three alternating benchmark runs gave 2.28, 2.17, and 2.21 ms before and 2.12, 2.32, and 2.18 ms after.

The research also named later candidates. Three are built since. A `sack.State<S>` field gives screens enter and exit steps, and a `sack.Events<T>` field carries buffered events: see [what systems hand each other](#what-systems-hand-each-other). A `sack.Links` field links parts to a parent: see [what a run is made of](#what-a-run-is-made-of). One is not built. The world derive could call the engine's draw systems itself.

### One derive per concept, and modules as parts

The owner wanted every concept in a game to carry one derive that says what it is, and wanted the compiler to refuse a mix-up. They also wanted a game to list its modules instead of every component. The engine now does both.

| What it is | What it carries | What the derive writes |
|---|---|---|
| Data that an entity carries | `@derive(sack.Component)` | The state dump and the marker `sack.Component` |
| A kind of entity | `@derive(sack.Entity)` | The state dump and the marker `sack.Entity` |
| A module's storage | `@derive(sack.Part)` | The marker `sack.Part`, after it has checked every field |
| A resource, an event or a game state | `@derive(sack.Dump)` | The state dump |
| The world | `@derive(sack.World)` | What the engine does with every store, queue, event, state, and resource |
| A system of a game or a module | `@derive(System)`, a trait of its own package | A twin that takes the world or the part, what the game lends to a module, and the context |
| A system that no world is named for | `@derive(sack.Unbound)` | A twin that takes the schedule and the system's own parameters |

Three names changed for this. The id of an entity is now `sack.Id`, because `sack.Entity` is the derive. A game calls its system trait `System`, where it was `Sys`. The engine's derive for explicit arguments is `sack.Unbound`, where it was `sack.System`.

A component says that it is one.

<!-- include: examples/swarm/swarm.blood item="@derive(sack.Component)" -->
```blood
@derive(sack.Component)
pub struct Player {
    pub aim: math.Vec2 = math.Vec2.X
    pub health: u64 = MAX_HEALTH
    pub reload: sack.Timer = sack.Timer.new()
}
```
<!-- /include -->

A module is a library package that owns its storage. It puts its stores, its queues, its events, and its resources in one struct.

<!-- include: examples/moving/moving.blood item="@derive(sack.Part)" -->
```blood
@derive(sack.Part)
pub struct Part {
    pub position: sack.Store<Position> = sack.Store.new()
    pub velocity: sack.Store<Velocity> = sack.Store.new()
}
```
<!-- /include -->

The module's systems are wired like a game's. Its trait names the part where a game's trait names the world.

<!-- include: examples/moving/moving.blood item="@deriver(sack.derive_wired)" -->
```blood
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}
```
<!-- /include -->

A kind of entity takes its components from any module.

<!-- include: examples/rocks/rocks.blood item="@derive(sack.Entity)" -->
```blood
@derive(sack.Entity)
pub struct Rock {
    pub position: moving.Position = moving.Position {}
    pub velocity: moving.Velocity
    pub health: harm.Health = harm.Health {}
    pub damage: harm.Damage = harm.Damage {}
}
```
<!-- /include -->

The game's world lists the modules and names none of their stores.

<!-- include: examples/rocks/rocks.blood item="@derive(sack.World)" -->
```blood
@derive(sack.World)
pub struct Rocks {
    pub ids: sack.Entities = sack.Entities.new()
    pub moving: moving.Part = moving.Part {}
    pub harm: harm.Part = harm.Part {}
    pub new_rocks: sack.Spawns<Rock> = sack.Spawns.new()
    pub score: Score = Score {}
}
```
<!-- /include -->

The world's derive walks into each part. A killed entity loses its components in every part, and a queued entity gains them there. The state dump and the design tool cover them too. A system of the game finds a store in a part by its type, so this rule writes one module and reads the other.

<!-- include: examples/rocks/rocks.blood item="fn burn" -->
```blood
fn burn(mut damage: sack.Store<harm.Damage>, position: sack.Store<moving.Position>, mut score: Score) {
    sack.each2(mut damage, position) { _, mut d, p =>
        if p.x > 1.5 {
            d.amount = 1
            score.hot += 1
        }
    }
}
```
<!-- /include -->

The hook calls a module's system with the module's part.

<!-- include: examples/rocks/rocks.blood item="fn fixed_update" -->
```blood
fn fixed_update(mut w: Rocks, mut cx: sack.Ctx) {
    moving.System_for_drift(mut w.moving, mut cx)
    System_for_burn(mut w, mut cx)
    harm.System_for_apply(mut w.harm, mut cx)
}
```
<!-- /include -->

The world alone has the `sack.Entities`. A module that kills asks through `cx.kills` instead, which [the next section](#what-systems-hand-each-other) describes.

**A type is known by its full path.** Two modules may each have a component named `Health`. The state dump and the design table write the short name while it is unique in the world, and `harm.Health` and `shield.Health` when it is not. One function decides the names for both, so they agree. Systems get the same treatment. Two modules may each have a system named `step`, and the table then lists `harm.step` and `shield.step`.

**A part checks itself.** The derive refuses a store of something that is not a component, a queue of something that is not a kind of entity, and an event or a state that cannot be dumped. The compiler refuses a resource that cannot be dumped, at the part. A module's author sees all of that without a game.

The compiler refuses these mix-ups. Each one is a case under [`engine/refusals/`](../../engine/refusals/).

| Mix-up | What the compiler says |
|---|---|
| A store of a type that is not a component | "no impl of `sack.Component` for `refusal.Speed`" |
| A kind with a field that is not a component | "no impl of `sack.Component` for `refusal.Label`" |
| A queue of a struct that is not a kind of entity | "no impl of `sack.Entity` for `refusal.Car`" |
| A struct of stores in the world that is not a part | "no impl of `sack.Part` for `refusal.Moving`" |
| `@derive(sack.Entity)` on an enum | "`sack.Entity` derives for a struct whose fields are components" |
| `@derive(sack.Part)` on an enum | "`sack.Part` derives for a struct of stores, queues and resources" |
| A part with a private field | "the world's derive reaches into a part, so `speed` must be `pub`" |
| A part with a `sack.Entities` field | "the world has the entities, so a part has no `sack.Entities` field" |
| A part that holds a part | "a part holds no other part, so put `Moving` in the world itself" |
| A store in a part, of a type that is not a component | "a store holds a component, and `refusal.Speed` is not one: add `@derive(sack.Component)` to `Speed`" |
| A queue in a part, of a type that is not a kind of entity | "a queue holds a kind of entity, and `refusal.Car` is not one: add `@derive(sack.Entity)` to `Car`" |
| A resource in a part that cannot be dumped | "no impl of `sack.Dump` for `refusal.Tally`" |
| Two stores of one type in a part | "a world has one store per component type, and `speed` already stores `refusal.Speed`" |
| A part of resources with a name of its own | "a part that holds only resources must be named `Part`, because a world tells it from a resource by that name: rename `Sky`" |
| A store of a number | "a store holds a component, and `u64` is not one: put it in a struct with `@derive(sack.Component)`" |
| A kind with a component of the wrong module | "the world has no `sack.Store<refusal.right.Health>`" |
| A system that asks for a component of the wrong module | "The nearest is `w.left.health`, a `sack.Store<refusal.left.Health>`" |
| A parameter that two parts could mean | "the parameter's name must be the name of exactly one of them, or its path, such as `left_total` or `right_total`" |
| A store or events inside a `Vec` | "no impl of `sack.Dump` for `sack.Store<refusal.Speed>`" |

It has limits.

- **A derive labels and checks. It cannot register.** `@derive(sack.Component)` does not give the world a store. A deriver reaches only the definitions that its own target names (`std/meta.blood`, lines 5 and 6), so it cannot add a field to another struct. The author of a module adds each new component to the part by hand.
- **Each package declares `System` once.** A derive takes no type argument, so a package cannot say `@derive(sack.System<Rocks>)`. The trait is where it names its world or its part.
- **Parts nest one level.** The world's derive and the lookup for wired systems both look one level into the world. The rule against a part in a part keeps the two in agreement.
- **A part that holds only resources must be named `Part`.** The world's derive cannot see which derives a type carries. It tells a part by its stores, queues, events and states, and else by that name. A resource named `Part` is therefore taken for a part, and the compiler refuses it with "no impl of `sack.Part`".
- **A world's own stores and an entity's fields get the compiler's words.** They still say "no impl of `sack.Component` for `refusal.Speed`", with a hint to write the impl by hand. The right fix is `@derive(sack.Component)`. A derive can ask whether a type implements a trait only for the trait it derives (`std.meta.has_impl`). The part's derive asks through `impl<T: Component> Part for Store<T>`. The same trick on the world would make every store pass as a world, so `sack.despawn(mut w.enemy, e)` would compile. On an entity it would need an impl for every type, which overlaps with the derived ones.
- **A resource without a dump gets the compiler's words, and a name that says what to do.** The message reads "no impl of `sack.Dump` for `refusal.Tally` (refusal.Game_resources_need_derive_sack_Dump)". The hint below it still proposes to write the impl by hand. A derive cannot ask whether a type implements another trait, and Blood allows no impl for every type. But the message names the function in which it failed, and a derive chooses the name of a function that it writes.
- **A dump key changes when a clash arrives.** A game that adds a second `Health` finds the first one under `harm.Health` in its dumps from then on. A test that compares dump text has to follow.
- **The table does not see into a whole part.** A system that takes `mut w: Part` is listed as writing `Part`, and not each component in it.

| | With wired systems | With markers and parts |
|---|---|---|
| Passing tests | 42 | 51 |
| Must-fail cases | 23 | 32 |
| Lines of `world.blood` | 272 | 326 |
| Lines of `marks.blood` | not there yet | 91 |
| Lines of Swarm | 322 | 322 |

The table above dates from when parts arrived. The design tool prints the same 7,494 bytes for Swarm as before the change. The checks for the markers run in `World.layout`, which the design tool calls and a frame does not.

### What systems hand each other

**An opening page holds the first step.** A resource or part can mark its type with `@sack.World(opens_paused: true)`. The world's derive reads that mark on its fields and on resources in its parts, without reaching private fields or making `Dump` a lifecycle trait. It names one owner of the hold. `pages.Front` carries the mark; its `show` reports the opening page through `cx.opening_shown` and releases the hold when Play begins. Hook order stays the same, and a resource that is never shown is named after a second. A hand-written world passes on `World.opening`.

The opening hold is saved only for worlds that have one, and their shape gains a named opening entry. Other worlds retain their shape and snapshot bytes. Their recordings retain the old header too. Recordings of page worlds carry `opening 1`, including ones made by a test or the inspector; a replay with the earlier order is refused with a request to record it again. The current generator and example input scripts choose the new order explicitly.

A game of many modules needs three things that a store does not give. A module must be able to kill. It must be able to say that something happened, without knowing who cares. And the game must be able to say what runs in the menu and what runs in play. All three follow one rule, which queued spawns already followed.

> What a system queues takes effect when the running hook returns.

**Kills.** `harm` used to be an unbound system behind a function `step` that took the world's `sack.Entities`, because no part has them. Now its system takes `mut kills: sack.Kills`.

<!-- include: examples/harm/harm.blood item="fn apply" -->
```blood
pub fn apply(
    mut health: sack.Store<Health>, mut damage: sack.Store<Damage>,
    mut kills: sack.Kills, mut died: sack.Events<Died>,
) {
    sack.both2(mut health, mut damage) { e, mut h, mut d =>
        h.left = if d.amount >= h.left { 0 } else { h.left - d.amount }
        d.amount = 0
        if h.left == 0 {
            kills.add(e)
            died.send(Died { who: e })
        }
    }
}
```
<!-- /include -->

Three designs were compared.

| Design | For | Against |
|---|---|---|
| A. One queue in the context, `cx.kills`, which the engine drains through `World.kill` | A module declares nothing. There is one queue, so a parameter of type `sack.Kills` always means one value. The world stays the one owner of the ids | An entity stays alive until the hook returns. A test that calls `World.flush` by hand does not drain it |
| B. A queue in each part that kills, which the world's derive drains at the flush | It works without a context | Each module repeats the field. With two such modules every field has the same type, so a system of the game that kills has to spell a path |
| C. The world's `sack.Entities` reachable from the context | A kill is seen at once | The ids need two owners, or they move out of the world around each hook. Then `w.ids.spawn()` in a hook finds nothing |

Option A is built. It is the smallest, and it keeps one owner of the ids. A system that must know at once who is dead still takes `mut ids: sack.Entities`, as `shots_hit_enemies` in Swarm does. A system called from `draw` that adds to `cx.kills` changes nothing, because a picture must not change the game. `Kills.problems` names the request, and so does `sack.try_game`.

**Events.** A module declares what it announces as a field of its part, and nothing is registered. `harm` has `pub died: sack.Events<Died>`. A system that takes the events by `mut` sends, and one that takes them without `mut` listens. This rule of a game listens to `harm`.

<!-- include: examples/rounds/rounds.blood item="fn count_broken" -->
```blood
fn count_broken(died: sack.Events<harm.Died>, mut score: Score, mut screen: sack.State<Screen>) {
    score.broken += died.read().len()
    if score.broken == ROCKS { screen.set(.Result) }
}
```
<!-- /include -->

An event can be read once the hook that sent it has returned. Every hook then sees it in exactly one run, its next one. A listener never misses an event and never sees it twice, however many fixed steps a frame has and whichever system the hook names first. When all four hooks have had their run, the event is gone. The design tool shows a table of events with who sends and who reads each one.

**Game states.** `pub screen: sack.State<Screen> = sack.State.new(.Menu)` is a field like any other, and `Screen` is an enum. A system asks for a change with `screen.set(.Round)`. The hook stays the list of what runs, and three gates read the state.

<!-- include: examples/rounds/rounds.blood item="fn fixed_update" -->
```blood
fn fixed_update(mut w: Rounds, mut cx: sack.Ctx) {
    if cx.run.on_enter(w.screen, .Round) { System_for_drop_rocks(mut w, mut cx) }
    if cx.run.while_in(w.screen, .Round) {
        moving.System_for_drift(mut w.moving, mut cx)
        System_for_burn(mut w, mut cx)
        harm.System_for_apply(mut w.harm, mut cx)
        System_for_count_broken(mut w, mut cx)
    }
}
```
<!-- /include -->

`on_enter` is true in the first run of the hook in that state. `on_exit` is true in its first run after it. Each hook compares with its own last run, so `fixed_update` enters a state once also when a frame had no fixed step, or had five. The systems behind a gate stay in the design table, as with `cx.run.when`.

| Mix-up | What the compiler says |
|---|---|
| An event in a part that cannot be dumped | "an event can be dumped, and `refusal.Died` cannot: add `@derive(sack.Dump)` to `Died`" |
| A component with a tuple in it, also in a variant of an enum | "Aimed.at: a tuple has no dump, because its parts have no names: give it a struct with `@derive(sack.Dump)`" |
| A dumped type with a plain struct in it | "Held.by: `refusal.Hand` has no dump: add `@derive(sack.Dump)` to `Hand`" |
| A state that cannot be compared or dumped | "a state can be compared and dumped, and `refusal.Screen` cannot: add `@derive(Eq, sack.Dump)` to `Screen`" |
| A state that cannot be copied | "a type not declared `@derive(Copy)`, which moves" |
| A listener that sends, or a reader that changes the state | "cannot_mutate_immutable_borrow" |
| Events in a struct that is not a part | "no impl of `sack.Part` for `refusal.Harm`" |

It has limits.

- **An event is heard one hook late.** `fixed_update` hears what `fixed_update` sent one step later, which is 1/60 s. In return the order of the systems does not matter.
- **An event can outlive its entity.** `Died` arrives after the flush, so the dead entity's components are gone. An event carries what a listener needs to know.
- **Events wait while the game is paused.** `fixed_update` does not run then, so what `update` sends in a long pause piles up until the game resumes.
- **A closed gate misses events.** A listener behind `while_in` does not see what its hook was shown in a run where the gate was closed.
- **A state that comes and goes between two runs of a hook is not entered there.** That can happen to `fixed_update` on a display faster than 60 Hz.
- **The table does not say behind which gate a system runs.** The hook does.
- **A kill in `draw` is found when a test plays the game.** The compiler cannot see which hook a system runs in.

| | With markers and parts | With kills, events and states |
|---|---|---|
| Passing tests | 51 | 67 |
| Must-fail cases | 32 | 50 |
| Lines of `harm.blood` | 35 | 44 |
| Lines of `world.blood` | 326 | 459 |
| Lines of `system.blood` | 307 | 364 |
| Lines of `marks.blood` | 91 | 151 |
| Lines of `events.blood` and `state.blood` | not there yet | 157 |
| One frame with 10,000 enemies | 2.40 ms | 2.64 ms |

`harm` also gained its `Died` event in that count. The design tool prints the same 7,494 bytes for Swarm.

**The frame costs 1 to 3 % more, and no added line explains it.** The frame times are medians of seven alternating benchmark runs on a machine that other work kept busy. The runs ranged from 2.05 to 3.57 ms before and from 2.42 to 4.22 ms after, so they settle little. CPU cycles are steadier. A program that runs 200 of these frames took a median of 4.45 million cycles a frame before and 4.54 million after, over 12 alternating runs of each. Three variants that each left out one added step (the kill queue, the call before each hook, and the check after `draw`) took 4.58 to 4.67 million. Leaving work out did not make the frame faster, so the difference is most likely how the compiler lays out the program (inferred).

### What a run is made of

An independent review scored the core on 2026-12-30 and found four holes. A hook could read a clock. An id of one world worked in another. A component given to a dead entity stayed for ever. And removing the generation check from `Entities.alive` broke no test. This section says what holds now, and which command shows it.

**A run is a function of its seed, its saves and its input.** The same build gives the same state, byte for byte, on the same kind of processor. That needs every hook to be pure, and three things see to it.

| A way out of the input | What stops it |
|---|---|
| The clock service, files, the network, the environment, chance, tasks | A trait hook cannot declare `needs`, so the call does not compile: `service_wiring` |
| A variable that outlives the run | Blood has none. A `const` cannot hold something that changes: `invalid_const_expression` |
| The order of a `Map` or a `Set` | Their hash has no seed. The order follows from what was inserted and removed |
| `std.perf.now_ns`, `heap_allocs`, `heap_bytes`, `buffer_copies`, `steps` and `thread_id`, and `std.tasks.job_id` | They compile in a hook. `sack check` finds them |
| `Vec.cap`, which shows what the allocator did, and the unstable sorts, which may order equal items differently in another build | They compile in a hook. `sack check` finds them |

`sack check` does not compare two runs to find that out. The compiler sorts every test into a tier by what its code can reach on any path, and only a test that reaches nothing outside its arguments is `Pure`. A test that runs a game with `sack.headless` reaches all its hooks. So one pure test proves the game, also for a branch that no test takes. When a test is not pure, the tool walks the callers from each known leak to the hook and prints the function, the line and what to use instead. A leak that it does not know still fails the check, without a line. `python3 tools/core/prove.py` runs it on six games that each leak in another way, and it must name exactly the marked lines.

What is not promised: the same floating point results on another kind of processor, or from another version of the compiler.

**A world holds data and no functions.** Data can be saved, compared, replayed, shown and given to threads. A function can do none of that: Blood cannot write it down, and it does not let a value with one cross to a thread, because a function may reach a service. So the derive refuses a function in a component, in a part and in a world, wherever it hides. It reads the types down to their private fields, through lists, buffers and types with a rule, also in another package, and names the way there, such as `minds.plan.steps`. When the type belongs to another package, the author of the game cannot change it, so the message names that package and says what to keep in its place. A game that has to pick a function keeps an enum in its world and answers it in one function with a `match`, which the compiler checks for completeness.

The state machines of `engine/anim` broke this rule at first. Each way out of a state held a function that said whether it was open. Such a game compiled and all its tests passed, but it could not be saved, and `sack.run` refused it as soon as threads came in. Now a way out names questions from an enum of the game, and the game answers them:

```blood
let _ = graph.step(mut machine, mut animator.player, time.dt) { ask =>
    match ask { .Jumps => input.pressed(.Space), .Walks => speed > 0.1, .Stops => speed <= 0.1 }
}
```

A comparison such as "speed above 0.1" is not data of its own, because the game would then have two ways to say one thing. A dump and a message name the question. A snapshot leaves the graph out, because `start` builds it from the same code. It keeps the names of the states, and it is refused when the game's graph lacks one of them.

**A game that cannot be started is found.** `sack.headless` asks less of a game than `sack.run`, `platform.play` and `replay.film` do, so a game can pass all its tests and still not start. `python3 tools/core/starts.py` finds every `impl sack.Game` under `examples/` by itself. It runs five pictures of each with `sack.run` and a host without a window, and compiles the other two. It does the same for the games of the engine that hold a game, such as `net.Solo<G>`. `--prove` gives it three games that cannot be started, and it must name each.

**Ids.** `Entities.new()` is a pure function, so two calls give two equal values, and their ids are equal too. No engine code can tell them apart. Blood 0.0.25 does not let a function see where it was called from either (`std.dbg_site` is refused outside `dbg`). This is also what one wants for a clone, a restored snapshot, a replay, or a client beside its server, which must agree on what an id names. A program with two different worlds gives them numbers, `sack.Entities.numbered(1)`. The number is in the id, in 8 bits that the generation does not need, so it costs nothing. An id of another number is never alive, and no store has it. A slot whose 16,777,215 generations are used up is not used again.

**Mistakes are safe, and they are named.** A component given to an entity that is not alive is dropped when the running hook returns. `Entities.problems` says what was given to whom and why it was dropped. An entity that dies in the same hook is no mistake.

**One place collects what every package refused.** `cx.problems` keeps each line once, with the package that says so and the step in which it came up first. The engine puts its own lines there: something given to an entity that is not alive, a parent that is gone or that would close a circle, and a kill in `draw`. A package passes on its list at the end of its step function, with one call, and the game writes nothing. Something that is missing is no mistake at once, because what a hook spawns exists only when the hook has returned. A cutscene may spawn the camera that its first shot shows. So a package keeps a `sack.Missing`, and says so only when the thing is still missing the next time it looks, in a later hook. The physics, the cloth, the cameras and the animation do. The other packages name nothing that can still come: their numbers are answers of an `add` that has happened. A test that gave no files has no asset folder, so there a missing file is no mistake: `cx.files.has_folder()` says so. The desktop host prints a new line once. A packed game is silent, because its player can do nothing about it, unless it is started with `--problems`. Nothing in a game can read the lines, so no game depends on them. They are in no snapshot, and a run that goes back in time does not say them again. A network client that runs a step again notes what is new in it, because the first run had not seen the input of the other players yet.

**`sack.try_game<Game>()` is the one test that every game has.** It plays random input twice, and once more from a snapshot in the middle, and answers with text that is empty when all is well. A failing test prints the start of that text, and nothing of a list. So the gravest line comes first, and the lines are short. Now and then the window loses the focus for five frames. A game that waits meanwhile, as every game of `sack new` does, is still played to the end. It has a verb for a name because it plays. In every package, `x.problems()` is a list that is there already.

**Snapshots.** `sack.snapshot` writes the world with its queues, events and states, and the part of the context that belongs to the game. The derive of `sack.Dump` writes `save`, `load` and `shape` beside `dump`. The stores keep their order, because joins visit it. A test cuts a run of 120 frames at 14 places for 8 seeds, reads each snapshot into a game with another seed, and compares the bytes at the end.

A snapshot holds the game, and not the world around it. [`engine/sack/kept.blood`](../../engine/sack/kept.blood) gives every field of the context one of three fates:

| Fate | Fields | After a restore |
|---|---|---|
| It is the game's | What systems write, what the game was told and has not looked at, and what it asked for and has not gone out | As it was |
| It is outside | Held keys, the pointer, gamepads, sizes, the focus, and the save data. The keys that the player chose, the volume, and full screen | As it is now |
| It is gone | A picture that was shown, the wish to close | Empty |

The settings are outside because a player who goes on with last week's run has not taken back what they chose since. `gui.Ui` keeps its language and its options for the same reason, and `sound.Mixer` its output and how loud each bus is. `sack.try_game` compares two runs of one player, so it takes these from the snapshot. A type finds out with `Loader.same_player`. A button that was down in the snapshot and is up now is let go, as when the window loses the focus: the game sees `released` once, and `input.interrupted()` says that nobody let go of it. A fixed step hears of it after a pause too, for every button that the last step saw down.

A sound or a rumble that went out does not come back. A file whose answer had not come is asked for again. A new field in the context does not compile until it has a fate, and `tools/core/mutations.py` tries that.

Assets are outside too. A mixer, a store of files, a set of rigs, learned effects and a behaviour tree keep what the running game loaded, and take only their state from the snapshot. When an asset of the snapshot is missing, the restore changes nothing and names it. A sound of `Mixer.load` is the exception: the mixer knows its path and reads it again, and its voices go on when it is there. `load_over` in `sack.Dump` is that rule for one type.

`@derive(sack.Saved)` saves private fields, enums with payloads, maps and arrays. A resource that writes its dump by hand uses it, so a field that is added later is saved too. Working memory is left out with `@sack.Saved(skip: "why")`.

A game calls `save.keep_run("slot 1")` and `save.resume_run("slot 1")`. What outlives a run, such as records, belongs in `cx.save`. In the world it would go back with the run.

| Design | For | Against |
|---|---|---|
| A. Read the JSON dump back | One format for people and for the engine | A dump leaves out what is not finite, the order of the stores and what waits. Ten packages write dumps by hand that say less than the state |
| B. Bytes, with the shape of every type in front | Exact, small and fast. A changed field is found before anything is read, and the message shows both shapes | Not readable. A new field makes old snapshots useless |
| C. Bytes, with a name before every value | A game could read older snapshots | Every entity pays for the names, and a default would have to stand in for what is missing without a word |

Option B is built. The shape of a type with arguments names them, because `Bar<u32>` and `Bar<f32>` have different bytes. A type that writes `sack.Dump` by hand still compiles without `save`, `load` and `shape`, and refuses the snapshot with the path of its field. A missing `shape` alone is refused too. The next version of the game could not tell that the type has changed. The two physics packages write the whole memory of their solver, so a stack of crates goes on without a jolt. `engine/soft` writes the cells of a piece and what one step hands to the next, and works out the rest again, so a cape in a storm goes on bit for bit as well. `save.has_run` says no to a run of another version, because the number of its shape stands in front of it. One machine of a match over a network has no snapshot, because the others would not go back with it. `net.Solo` has one.

**What a snapshot costs is what is in it.** `cx.save.keep_run` was the longest frame of Saltglass. Its world has 43 entities, and its snapshot had 799 KB. 676 KB of those were the delay lines of a room in the mixer, and no sound of the game ever went into that room. Each line had 8,192 places and read back at most 3,881 of them. Now each ring is as long as its delay, grows when a game makes the room larger, and is given back when the room has fallen silent. The sound is the same to the last bit while a room keeps its size. An echo has the same rings. A ring that has grown knows from when on it holds every sound, and until that is enough for the new delay, the old one goes on. At first the new part of a ring was silence: an echo that went from 0.1 to 0.5 seconds while it sounded was silent for 0.3 seconds, and came back with a click. An echo or a room that is switched off gives its memory back.

Four smaller things came after that. A type can write a whole list at once with `save_all`, and `f32` does, eight numbers at a time and with the same bytes. The checksum is `xxh64`, because the one before took 0.7 ms for one byte after the other. This changed the format to 4. The bytes are made in one piece, and the text for the save data too. Building the shape takes 0.1 ms and stayed as it was.

| Saltglass, medians | Before | After | After, while a room sounds |
|---|---|---|---|
| Size of the snapshot | 799 KB | 89 KB | 292 KB |
| `sack.snapshot` | 4.0 ms | 0.5 ms | 0.4 ms |
| A frame with `keep_run` | 5.0 ms | 0.5 ms | 0.6 ms |
| `sack.restore` | 4.5 ms | 1.1 ms | not measured |
| A clone of the world | 0.6 ms | 0.3 ms | not measured |

These are the middle ones of three runs of 150 to 200 each, old and new in turn, on a computer that other work kept busy, so a difference of 0.2 ms says nothing. A rollback and a replay make no snapshots. They clone the world, and nine tenths of the time for that go to the samples of the sound clips, which never change. Blood has no shared memory that a value with `Clone` could hold, so a session that goes back would need a copy that leaves such assets where they are.

**Links.** `sack.Links` holds who hangs on whom, with every child after its parent. One pass in that order moves children and their children, and one pass kills them. `attach` refuses a circle and says so. A child or a parent that is dead or of another world is found at the flush, and named. The world has one `sack.Links`, and the derive refuses a second. A component `ChildOf` was the other design. It would need a second store for the children, and nothing would refuse a circle. A level of `engine/worlds` uses the same links: a placement inside another one hangs on it, and dies with it.

**Speed.** The old benchmark lost enemies while it ran. [`examples/steady`](../../examples/steady/) has the same number of entities in every step, replaces 1 in 100, and joins two, three and four stores. `tools/core/cycles.py` counts the processor cycles of the program, which other work on the computer disturbs less than time.

| 10,000 entities | Before | After |
|---|---|---|
| Cycles for a step | 6.48 million | 2.00 million |
| The same from single pairs of runs | 6.26 to 6.91 million | 2.00 to 2.92 million |
| Allocations in a warm step | 65 | 0 |
| Time for a step, medians of three runs | not measured | 0.64, 0.69 and 0.72 ms |
| Slowest 5 % of the steps in the same runs | not measured | from 0.81, 0.71 and 1.10 ms |

A step of 100,000 entities took 101.1 million cycles before and 54.2 million after, and the whole program held 34 MiB at most. Other work kept the computer busy during all of these runs.

Six ways to join three stores were measured in a lab copy, in cycles for each entity.

| Design | Same order in all stores | Random order | Every second entity |
|---|---|---|---|
| Look every entity up in every store, as before | 19.3 | 45.2 | 10.5 |
| Do not look it up in the leading store | 18.1 | 40.5 | 10.1 |
| Guess that it is one place after the last | 18.5 | 46.1 | 12.5 |
| Stores that are kept in one order | 3.9 | does not apply | does not apply |
| Compare 64 owners at once, and look up only where they differ | 6.0 | 47.7 | 10.7 |
| The generation beside the place, so that a lookup does not read the owners | 12.6 | 26.0 | 6.7 |

The last two are built together. A join visits the same entities in the same order as before, and the design tool prints the same bytes for Swarm. Stores that are kept in one order would be faster still, but every add and remove would need all of them. Most of the gain came from somewhere else. `sack.touching` sorted all cells and every answer. It now counts the shapes into buckets, and `sack.TouchFinder` keeps the memory. `Ctx.recycle` takes the last picture back, so that the next one is drawn into its memory.

**Heavy work goes to all threads, and a hook does not know.** Blood lets only `main` and a test provide threads, and a hook has no `needs`. `engine/refusals/hook_provides_threads.blood` and `hook_needs_threads.blood` try both. So the engine calls the module, and not the other way round. A module cuts its work into rounds: what has to happen in order, then pieces that can be done in any order. Its part has a `sack.Crew`, and it implements the pure functions of `sack.Heavy`. `share` goes on to the next round and says how many pieces there are, `trade` puts a piece on a desk, and `work` does it. A desk is an empty world, because that is the one type that both the engine and the game's derive know. `sack.run` hands the desks to the threads, and makes no more of them than can work at once. Without threads the same rounds run one piece after the other, on one empty part. So all the work is done when `heavy(mut w)` returns, and both ways end in the same bits.

```blood
fn heavy_update(mut w: Town, mut cx: sack.Ctx, heavy: (mut Town) -> ()) {
    phys3.begin_step(mut w.phys, w.transform, mut cx)
    heavy(mut w)
    phys3.end_step(mut w.phys, mut w.transform, mut cx)
}
```

`heavy_update` runs right after `fixed_update` in every step, and the two are one hook in two parts: the events and states are set out once before both, and what they queued takes effect once after both. At first `heavy_update` stood in the place of `fixed_update`. A game that had one and added the other would have lost the first without a word. When a step runs twice in one hook, in one call or in two halves, or one half runs without the other, `cx.problems` says so. `sack.Crew` does that for every module. It adds up the seconds that a module moved on in one hook, so parts of a step, a step of no time in a pause and a game that runs three times as fast on purpose are no mistakes.

Between the two halves a game may use the space of the physics and nothing else, because `end_step` writes over the transforms and bodies. `cx.problems` names whoever writes there. For a short time such a write counted: `end_step` compared each value with what the first half had read, and left alone what was no longer the same. That cannot work. A system that adds to `velocity.x` leaves the old `y` beside it, so a box that is steered hangs in the air. One that writes the same place in every step writes what was read in every second one, so a pinned body jumps. A write to a body that slept went on counting for a while longer, without a line, because `end_step` looked only at bodies that move. A game that sets back a crate in the wrong place then works in a test, where the crate lies still, and fails in play. So `end_step` compares every body before it writes back, which takes 0.04 ms for 5,000 of them. Nothing in the values says who wrote them. Only an order without a gap would, in which `heavy` itself writes back, and for that the derive of the world would have to hand the transforms to the module.

Nothing else changes in a game. Its `main` is the same, because `platform.Native` brings the threads. A test and a network session do the work on one thread. `sack.same_on_threads<Town>()` plays a game both ways and compares the states, and says so when nothing was shared out. At first `heavy` did nothing in a test, and `end_step` did the work. A ray between the two then saw another world in a test than in a window, and a recording ended differently from the run it was made of.

| Design | For | Against |
|---|---|---|
| A. The engine calls pure functions of the module, on empty worlds | `main` names no thread, and nothing can be forgotten that changes the result | The step of a module must be able to stop at each round. Each thread needs an empty world. A field without a default value is copied into it, from the world as `start` left it |
| B. A service of the engine that takes the piece as a closure | A module would write a loop | Refused: `worker_violation`. A closure that came in as an argument does not cross to a thread, and a service cannot say that it may (`fn_type_from`) |
| C. A service with a generic function | One service for all modules | Refused in 0.0.25 and in 0.0.27: `not_built_yet` |
| D. A trait with the type of the worker as a parameter | No empty worlds | `play<Town>("town")` would have to name that type too |
| E. `main` hands the work of each module to `play` | Built first, about 70 lines | A second way to start a game, and `main` names every module with heavy work |
| F. Each worker behind a lock in the world | Pieces stay where they are | A lock is linear, so the world would be too |

| Boxes that rain on a floor | One thread | 32 threads |
|---|---|---|
| 300 | 0.30 ms | 0.33 ms |
| 600 | 0.82 ms | 0.93 ms |
| 1,000 | 1.75 ms | 1.67 ms |
| 1,500 | 3.36 ms | 2.52 ms |
| 3,000 | 9.55 ms | 5.37 ms |

These are whole frames of `phys3_check.crowd`, the medians of three runs. They were taken with the work shared out from 600 bodies on. `phys3` now does that from 1,000 awake bodies on, where it begins to pay, so a small game pays nothing.

**Work that takes longer than a frame goes beside the frames, and the run says when it is back.** `heavy_update` has to be through within its step. Digging a cave or unpacking a picture does not, and in `update` there were no threads at all: loading 24 pictures took 88 frames of 12 ms. Now a field `sack.Jobs<Dig>` takes a job with a number of seconds, and `back` gives it back that much later on the clock of the run. In a step that clock counts steps, and in `update` it adds up the lengths of the frames, which a recording has anyway. No thread has a say in it. When one is late, the frame waits, and the terminal says so.

The other way was to hand a job over as soon as it is done, and to write that into the recording, as with files. No frame would ever wait. But no step could use such a job, because two players would get it in different steps, and no test could say when it comes.

An entry keeps the job as it left, and a thread has a copy. So a dump, a saved game and the comparison of two runs never see how far a thread is. Whoever has no threads needs nothing else either: `back` does a job that nobody has done. A job of many megabytes, such as a file of the asset store, says `saved: false`. Then there is one of it, and it is not in a saved game.

A job lies on a desk on its way, as a piece of physics does, because the empty world is the one type that both sides know. A field without a default value is copied into the first desk, before the first frame, and the others are copies of that one. `sack.run` gives half of the threads to jobs. In a trial with all but one of them, the physics of a frame waited, and with more jobs away than threads Blood let the main thread do one while it waited for something else.

Nobody can stop a thread that is at a job. So after the last picture no job begins any more, and the threads get a quarter of a second to end theirs. If one does not, the loop calls `Host.leave`. The host of a window writes what is left to write, and ends the program. A trap in a job ends the program like a trap in a system, with the job and the line.

**Threads inside a join.** A join over 100,000 entities was split into 16 parts on Blood's task pool in a lab program, with the same sum as on one thread.

| Work for each entity | One thread | 16 parts |
|---|---|---|
| Two additions | 65 µs | 21 µs |
| An angle, a sine, a cosine and a root | 3,461 µs | 571 µs |

Unlike the heavy work of a module, this is not built, for three reasons. Blood calls traits "strictly pure", so a hook cannot ask for the pool, and the engine cannot hand it over in a value. Every test of every game would need a `provide`. And the compiler counts a task as not deterministic, so no game could be proved pure any more. Two systems side by side are further away. Blood refuses a task that changes what its caller holds, and one that takes it along (`worker_violation`). A step of the fixed crowd needs less than 1 ms, so nothing waits for this.

**The tests notice when the engine breaks.** `python3 tools/core/mutations.py` breaks it in 327 places, one at a time, and each must fail a test. The first run found that the touch finder could mix up two cells unnoticed, which only a long thin shape shows. The script first makes sure that the tests pass without a break.

### What a larger game asked for

Saltglass is a game of 2,909 lines with 59 stores and 67 systems, written to find out whether the engine holds at that size. Its author could go on, and named what has to change.

**The world's derive ran out of steps.** For every field of every kind it copied the names of all components, and needed them only for a message. The cost was kinds times fields times components. It is now in proportion to the world.

| Stores | Kinds | Steps before | Steps now |
|---|---|---|---|
| 53 | 17 | 11 to 12 million | not measured |
| 59 | 11 | 6 to 7 million | 0.6 million |
| 75 | 30 | not measured | 1.2 million |
| 150 | 60 | not measured | 2.4 million, and 3.0 million since the threads and the search for functions |

The first two rows of the column "before" are from the game's author, and the other numbers are from generated worlds. The budget is 60 million. A world that would not fit is refused before the derive begins, with its number of stores and three things that a game's author can do.

**Adding a store takes seconds, and most of that is the compiler's.** Every system is derived and checked again, because each names the world. With 150 stores and 75 systems a check took 5.0 s after one more store, 2.7 s after every system had changed, and 0.9 s when nothing had. The computer was fairly quiet. Finding the field of a parameter now takes a quarter fewer steps, which that time does not show.

**The design table follows every gate both ways.** The tool used to open every gate, so whatever stood behind an `else` after `on_enter` was missing: 41 of 67 systems, without a word. It now calls the hook again with each gate shut, and stops where the two ways come together again. All 67 systems are there. A hook with more than 2,000 ways through it is listed in part, and the table says so. A system behind a plain `if` is still invisible to the listing. `sack.try_game` watches which systems run, and names one that the table lacks.

**A system that nobody calls is found from outside.** The author asked for `sack.design<G>().never_called()`. That cannot be written. The design tool learns of a system when a hook calls it, and Blood gives neither a program nor a derive a list of functions. The compiler knows all callers, so `sack check` asks it, follows them up to a game, and names the file, the line and the call that is missing. It does not matter behind which condition a call is.

**Kinds can share a kind.** A field of a kind may be another kind. The world's derive takes it for one when the world has no store for its type and has one for something in it. The design table shows the components as if they were written out.

**A dump to read.** `sack.brief` writes one line for each entity and leaves out every field that has its default value. The derive builds the value with all its defaults and compares. `sack.dump` stays whole, because it compares runs.

**The time of each system** comes from `sack profile` and `sack run --profile`. A game that could reach a clock would no longer be proved pure, so the engine has none, also not in a function that nobody calls. The derive that writes `System_for_x` looks at the constant `sack.MEASURES` while it runs. It is false, and then the derive writes what it always did. `sack` copies the packages that a game needs into `build/.profile`, changes two lines of `engine/sack/costs.blood` there, and builds that. Only this build measures around each system, each hook and `heavy(mut w)`, which is most of a step with a thousand bodies. Its state has no place for the numbers, and `tools/core/prove.py` compares a measured run with one that is not.

| Design | For | Against |
|---|---|---|
| A. A clock in the context, as a function | One build for everything | Blood refused two correct tests of `nav`, because it could no longer tell what a run holds on to |
| B. Play a frame again and again from a copy, each time with one system more. The engine did this first | No second build. The clock is an argument | Every number is the difference of two large ones, so a few microseconds are noise. No memory, and nothing to show while the game runs |
| C. Let Blood's own profiler sample the program | Sees every function | It knows no systems, runs from outside, and counts no memory for each |
| D. A build from a copy in which the derive measures | Exact counts of memory, each run of a system, live numbers, and no cost in any other build | The first profile of a game is a whole release build. The copy takes 2 to 7 MB in `build` |

Option D is built. What the measuring takes itself is measured too, and left out.

**Looking into a running game.** `sack run --inspect` starts from the question of a newcomer: why does this thing not do what I think? Somebody clicks on it, and for each component the panel says which system changed it in the last step, which ran and left it alone, and which did not run. Four properties of the engine make that possible.

- **A run is a function of its input.** So the last frame can be run again from a copy, first without any system, then with the first one, then with two. What changes from one to the next is the work of one system, also what it did through a queue. Going back is the same: a copy every half second, and the frames after it once more.
- **A picture is a function of the world.** So the inspector finds out whose a draw is by leaving entities out: the game draws copies of its world again, and with the owner the draw is gone. Half of the entities at a time, that takes about 20 pictures for 10,000. At first a draw belonged to the entity that stood where it was drawn, and in `examples/harbour`, which moves in the plane and is drawn in 3D, no click found anything.
- **A build that measures knows each run of a system.** The inspector uses the build of the profiler, and no other build has anything of either. A new entity is followed by its place among the new ones of its kind, because its number depends on what else is new.
- **A change from outside is input.** `FrameIn.edits` holds the entity, the field and the value, as the panel shows them. The engine makes the change before the first hook, and a recording has a line for it, such as `edit 3v1 Health.left 5`. So a run in which somebody changed values can be played again by any build of the game, and somebody can write such a line by hand.

| Design for a changed value | For | Against |
|---|---|---|
| A. The inspector writes into the world | Seen at once | No recording knows of it, and a replay ends differently without a word |
| B. A function in the derive of every component that sets a field from text | Readable in the recording | Code for every component in every game |
| C. The bytes of the component as a part of the frame, and the inspector finds the field in them by the shape that a snapshot has anyway. Built first | One line for each store. The recording is exact | Nobody can read or write the line in the recording, and an old one does not fit a component that has changed |
| D. As C, but the frame has the name of the field and its value as text, and the engine finds the field in the bytes | One line for each store. The line can be read and written, and still fits a component that has got another field | A value that does not fit is found when the frame runs. `cx.problems` says why |

Option D is built. At first the engine worked out from the types where a field lies. Behind an enum of a certain form it counted no byte for it, and changed the field beside. Now whoever writes a component also says where each field begins and ends, because the derive passes the names along anyway. What was written is read back and compared before it counts. `sack.try_edits` changes every field of every kind of component once. `examples/edit_check` asks it about all 49 components of the engine, and there nothing may go another way than meant.

**Blood says which packages a game is made of.** The tool once read the manifests itself, and each reader of it found one more way to write one that it overlooked: a `Dep` over several lines, a member at any depth, a name with room before its colon. Then `sack check` said that all was well about a package that it had not seen. Now it asks `blood pkg info`, which takes 5 ms. A reader is left where the tool has to write, as `sack add` does, and there Blood is asked afterwards.

**No game's own test fails because of a tool.** At first `sack.try_game` asked `try_edits` too. Then a game went red whose bubble refuses a radius below 0, and one whose dump leaves something out on purpose, although both were in order. So `try_game` no longer asks. `sack check` plays the game for a second and notes in plain words what the panel cannot change in the game's own components and why, and a note never changes how the check ends. A dump that is written by hand is not even a note, because `sack.Saved` says when to write one.

**A recording and a person at the same time.** With `--inspect --replay` the game gets the frames of the recording and nothing else, and the live input works the inspector. The recording waits while the game stands still, and it goes on where the run is, so going back needs nothing more. At first the host put the recorded events in the place of the live ones. The inspector then took every recorded click for one of its own, and the run ended elsewhere.

**The word of the inspector is tested by chance.** In `engine/inspect/chance_tests.blood` somebody does everything that one can do with it, for 10,000 frames, with a host that is not kind. The game keeps a diary of which system changed what. The rules are few: the recording is the run to the last byte, a recording ends as it does without the inspector, the systems that the panel names are those in the diary, and what the host said once is not lost. The test found three faults that two readers had missed, one of them in a repair of what they had found.

**Drawing what the engine thinks.** `debug.arrow(t.pos, f.goal)` in any system draws over the picture, in 2D and in 3D. Before, only `nav` had a drawing of its own, each game had to put it on the screen itself, and in 3D there was not even a line.

| Design | For | Against |
|---|---|---|
| A. Lines in `cx.scene` | Nothing new | Only in `draw`, and a picture is what a test compares and a player sees |
| B. A resource of the game | The game decides | Every game wires it, and it is in the dump and in the snapshot |
| C. `cx.debug`, which everybody can write to and nobody can read, as `cx.problems` | One call from any hook, module and package. No game can depend on it | A line in `Ctx`, and code that a packed game must not have |

[`show-phys3.png`](../pictures/show-phys3.png) and [`show-nav.png`](../pictures/show-nav.png) are from the graphics card: `phys3_check.shown.main -- --show phys3` and `nav_check.yard.main -- --show nav`.

Option C is built. That nobody reads it is the compiler's word: the fields are private to the engine, and `engine/refusals/debug_is_read.blood` tries it. A mark without `seconds` stays until its hook runs again. So a slow step is seen on a fast screen, it stays while the game is paused, and a step that a network runs twice draws once. `DEBUGS` is a constant of the engine, and `sack pack` builds from a copy in which it is false. The compiler then drops every body. `sack pack` tells which calls are left, and does not refuse them, because they do no harm.

**The shortest call is in the scene.** What newcomers type first in 3D is `scene.line3(a, b)`, so that exists. It is no option A: when `draw` returns, the engine takes the lines out of the picture and puts them to the other marks. So a test that compares pictures sees none, the inspector shows them while the game stands still, and `sack pack` names the call.

**A package shows what it knows when somebody asks**, and only then does it cost anything. The part names a function, `@sack.Part(debug: draw_debug)`, which gets the part to read. So a view cannot change the game, and works on a world that stands still. `Debug.sees` tells a package what is in the picture, so that a level of 100,000 triangles draws the near ones. A system of a game gets no answer from it, because what is seen must not decide what happens.

**A view knows no field of its package.** `engine/phys2` and `engine/phys3` have a file `seen.blood` with a few small functions: every solid, every push, every joint. What pushes comes from the same function that `Space.pushes` uses. Before, the view read the fields. A new version of the physics then kept the impulse of a whole step where one substep had been, and the view would have drawn arrows four times too long, without a word from anybody.

**Which way does it face?** The view `fronts` puts an arrow along `t.forward()` at everything with a transform. A package cannot do that by itself: the walkers of `nav` have a speed, and the transform is in the world.

**Filters on joins are not built.** The wish was `sack.both3(mut drive, mut shooter, transform, with: awake, without: stunned)`. A filter that is left out would still have a type parameter, and Blood cannot infer one that nothing mentions, so every join would need a second name. `if !awake.has(e) { return }` says the same in one line.

### What the first hour of four newcomers changed

Four agents who had never seen the engine each wrote a game with nothing but the guide, the lists of functions and the messages. Each had a tested game of 400 to 535 lines after a quarter of an hour, and they stopped 92 times. Almost none of the stops was in the core. They were on the way in.

- **One list for every package.** `docs/api.md` promised every public signature and had those of `sack`. Four scripts wrote eight more lists, and twenty packages had none. `python3 docs/api.py` now writes all of them, with a table that names every package. It reads what the files say about themselves, so a new package needs no entry anywhere. `verify.sh` fails when a list is out of date, when the README does not link one, and when a public function fails with a type that has no `text()`.
- **A run goes on from `start`.** `has_run` said no there, because the shape of the world was known only once there was a world. A game then began anew, and its first autosave wrote over the run of yesterday. The shape comes from the type alone now, so it is there before `start`. A run that goes on in a frame is not saved over in the same frame, and one that another version saved is named.
- **A click that is over before the step begins still fires.** `held` is true in the step that sees the press. Whoever wrote `if held && reload.every(..)`, as the comment showed it, lost quick clicks.
- **A box that is not a cube.** `stretch` of a `sack.Mesh` is a length for each axis. `Transform3.scale` stays one number, so physics, cameras and links see no change. The name is not `size`, because on a tree of 3 metres a size of 2 would read like metres.
- **An idle game knows how long it was away.** The host measures the time since the save data was written and hands it over with the saves, so a recording has it, and no game reads a clock. `window.is_closing()` is true in the last frame, and what is saved then is stored.
- **`sack.try_game` can have the asset folder.** Without it a trial never gets past the loading screen of a game.

A fifth reader then had only `docs/api.md`, wrote five small games in 3D, and noted each name that they guessed and did not find. Where a guess could work as it was written, it does now: `Transform3.at`, `look_at`, `forward`, `right`, `up`, `to_world` and `to_local`, `rng.chance` and `rng.pick`, `Timer.left`, and the usual colours. `Velocity3` with `motion3` moves a thing through 3D as shortly as in 2D, for a game that needs no physics. A `Collider3` does not exist, because `phys3` does that, and `Collider2` says so. Blood has no operators for vectors, so the list begins with the lines that take their place. `forward` is `+Z`, the way a model from a glTF file faces. At first it was `-Z`, as for a camera, and the first character of everybody would have walked backwards. It is the front of everything else that has a transform too: walkers, cars, lamps, ears, voices, and what a camera follows. Six packages had each chosen `-Z` for themselves, so a character with a torch had two fronts, and one with ears heard left and right the wrong way round. No package knows the others, so `examples/front_check` holds them to it: each is told to `look_at` the same goal, and has to face it. `-Z` stays inside of a camera and in the nodes of a glTF file, where the format says so.

### A save outlives the version that wrote it

A player who gets an update still has the save of the version before. Blood's JSON does the greater part already: a new field gets its default, a field that is gone is passed over, a number may have grown, and `alias` reads an old name. What it does not do is lose little. One value that did not fit, such as a variant that is gone, made the whole save unreadable. The usual `read(..) ?? Profile {}` then began anew, and the next `write` deleted the rest without a word.

- **A misfit costs its own field.** `read` leaves the smallest thing out that the type can do without, a field with a default or an entry of a list or a map. It never cuts off or wraps a number. That holds in a variant and behind `flatten` as well.
- **A field without a default is needed whole.** So a struct whose parts must fit together, such as a grid and its width, leaves the defaults out, and is read whole or not at all. That is the rule that Blood has for a missing field, and there is nothing else to learn. A list with an index into it is safe the same way, because an entry that is left out would move the others.
- **Nothing is saved over unread.** The first `write` of a run compares what is there with what the type reads. When something is left, a copy goes to `profile/old`, or to the next free number, and leaves the frame together with the new value. `keep_run` does the same when something else is under its key. That covers the field that somebody renamed without `alias` too, which no check could tell from one that is gone on purpose. A `null` in a field with a default has nothing to lose. Blood writes an infinite number like that, so a game with one took its own save for an older one at every start.
- **At most five copies of one key stay.** A player who goes back and forth between two versions makes one each time. The first copy is from before the first change and stays for ever, and of the others the newest four.
- **A test finds it first.** `sack.old_save<Profile>(V1_0, "profile")` names every value of an old file that is not read. A test needs the text as a constant, because Blood cannot embed a file.
- **A damaged file is another case.** The host used to refuse it, and the game did not start. Now it is copied first, and each entry that is whole is read. A key that is there twice gives one entry, or the game would show the one and the disk keep the other. A whole one counts before a broken one. The host never writes a key twice, so this takes a shorter file that lies over a longer one, where the newest stands first, or somebody with an editor. What stands behind the end of the list therefore only fills in what is missing, and in one list the later one counts.

A run that `keep_run` saved stays strict, because half a world is worse than none.

**Reading takes a few times the length of the save, however many values do not fit.** Only the type knows what fits, and Blood reads from the outside in. The first version tried a value behind all that stands before it, so the work was the number of misfits times the length of the text. Lists had a way around that, and maps did not. A building game that keeps its land as a map of 256 pieces, 2.5 MB in all, stood still for 6 to 11 s when one kind of tile was gone. Now a value is tried behind a short text that leads to its place, such as `{"land":{"3,0":[`, and lists, maps and structs are gone through in the same way: in pieces that double while they fit and halve when they do not.

**Such a short text has to be complete.** For the variant of an enum, and for a struct with `flatten`, Blood asks for the fields without a default before it looks at any value. The first version did not know that. There it took "`track` is missing" for a word about its own short text, so one bad value cost the whole quest, and a list without a default lost an entry without the rest of its variant. Now each object on the way also has the fields that it cannot do without, in the shortest form that fits. They stand behind the value that is tried, so that the first misfit that Blood finds is that of the value.

**A test makes saves by chance and knows what has to be left of each.** `old_saves_chance_tests.blood` writes saves of types with variants, tags, `flatten`, `alias`, maps in maps and a type that reads its own text, and puts faults into them. What has to be left, told and copied it works out while it writes, so it never asks the code that it tests. An ordinary run reads 320 saves, and `--seeds 400` reads 16,000 in half a minute. A reader of the first version wrote the first one of these, and it found 214 wrong values in 4,000 saves that 33 tests by hand had not found.

| A save with | Before | Now |
|---|---|---|
| that land, and one kind of tile gone: a `read` | 6 to 11 s | 0.21 s |
| that land, and one field of the tiles gone: the first `write` | 2.7 to 4.8 s | 0.08 s |
| a map of 4,000 entries, half of them unfit | 2.0 s | 0.004 s |
| two lists of 4,000, the second with 2,000 misfits | 0.41 s | 0.004 s |

A test counts it in bytes and not in seconds: each byte of a save is given to Blood's reader at most seven times for each level that the values lie deep.

### The picture between two steps

A step covers 1/60 s, and a display shows 50 pictures a second or 144. Without more, a hero stands still in some pictures and goes a whole step in others. Sprites with a `Velocity2` were drawn a little back along their speed, and `cine` blended its own views. Nothing else was smooth, so a hero whom `cine` followed in 3D wandered 5.8 pixels from one picture to the next at 144 pictures a second, 6.9 at most. A body of `phys2` in 2D wandered 2.2, and 2.6 at most. `examples/cine_check/steady.blood` measures it. Now it is less than 0.001 pixels in 3D and 0 in 2D.

| Design | For | Against |
|---|---|---|
| A. The draw systems blend, each for itself | No cost for what is not drawn | Every system of a game that draws, every package, the UI and the camera would have to do the same, and one that forgets shakes |
| B. Only `draw` finds the places in between | `update` sees the truth | A camera that follows the hero in `update`, and a name over a head, stand where the hero will be. They shake against the picture |
| C. The world holds the places in between in `update`, `late_update` and `draw`, and the true ones come back after the frame. This is what the engine does | Everything that a frame does fits together, without a word from the game | What `update` reads is up to a step late, and a snapshot has to remember the step before |

- **What `update` writes stands,** number by number, and what it leaves alone keeps its true value. A write that only counted by its difference would put a hero who fell out of the world 0.8 m below the place that the game wrote.
- **What is lost is said.** A thing that both the step and `update` move goes too slowly. A wall and a mouse that drags lose the step's way as well, and rightly. They are told apart over 30 steps: wind writes the same distance from the place that it finds, and a wall or a mouse the same place whatever it finds. A limit that moves on by itself can be named too, and its place is in the step as well.
- **A jump does not slide.** It is a way that is more than four times as long as the last ones, and longer than a metre, or than an 18th of the picture in 2D. Of the last two ways the longer one counts, so a ball that meets the floor in the middle of a step still bounces smoothly. A way back is a jump when it is more than a tenth longer than that, from 2 cm on, or from a pixel on in 2D. The first version did not have that, and a floor that scrolls by one tile and begins anew ran backwards across the tile each time. The second one asked for twice as long, and floors faster than a third of a tile in a step still did. Now it holds up to 0.47 of a tile. The price is small: who is hit back faster than they came is shown a step early in the moment of the hit, and so is one step in eight of a camera that shakes at random. The same way again is motion, so a rocket is smooth from its second step on. A scale that changes its sign is a jump, and one that changes by more than half in a step begins anew.
- **A child is judged by how it goes on its parent,** and shown on that way. The end of a barrel goes far when the turret aims, and has not moved on the turret, so it goes round with it and not straight, also while it kicks back. A child jumps when its parent does. One that jumps alone lands on its parent where the picture shows that. A link alone does not say that a child is carried: a shot may hang on whoever fired it only to die with them. It goes less far over the ground than against a shooter who turns, and then the ground counts.
- **A number that a hook has set has no way.** The next step starts from it, and how far that carried it says nothing about the thing. So a 2D camera that `update` holds at the edge of a level goes on evenly up and down. x and y are not judged apart, because a portal that lies almost level would then slide along y while x jumps.
- **What draws from numbers of its own takes part,** without a word from the game. A package names two functions with `@sack.Part(between: .., keep: ..)`. The first hears before a step that it comes, and how much of it a picture shows. `soft` keeps the points of the step before. Each point goes with the one that holds the piece and against whom it moved least, or over the ground, so a rope from a post to somebody who turns is on both. What decides the game goes by the true points: a rope that `update` grips where the picture showed it would be another game on every display. `fx` draws a particle back along its speed. What belongs to an entity is carried from its true place to its shown one with `Between.follow3` and `Between.carry3`, or with those of the plane, so a flame is on its torch after a turn, a portal, a respawn in `update` and a shift of the origin. What a game does not step, behind a gate or in a hit-stop, stands still: `sack.Stepped` knows whether a package was stepped since the last step began. A net session shows a copy of the world, and `keep` hands over to the next copy what was noted. The derive refuses a part that has the first function and not the second. `sack run --show` draws an outline where the picture has the thing.
- **What rests is given back as it is,** to the bit. The renderer collects light over many pictures while nothing moves.
- **The true state never knows of it.** A dump, the save data and the next step find what a game without it has. A test compares the two after every frame of random lengths. Both physics packages end in the same bits, on one thread and on many.
- **A recording ends in the same state,** because the places in between follow from the lengths of the frames. A snapshot remembers where each moving thing was one step ago, or a run that goes on from it would show `update` another place than the one that was not interrupted.

| 10,000 things on one core of the server | In each picture at 144 a second |
|---|---|
| All of them move and turn | 0.3 to 0.5 ms |
| 5,000 of them turn, and each carries one of the others | 0.8 ms |
| One in ten moves | 0.04 to 0.09 ms |
| None moves | 0.01 to 0.03 ms |
| 200 characters with 60 bones instead | 0.06 to 0.09 ms |

None of it takes memory in a warm frame. A snapshot of 10,000 moving things has 1,112 KB, and 522 KB without what the pictures need. One of things at rest is a few hundred bytes longer.

### Several players in one window

`cx.views` says who has which part of the window, and has a 2D camera for each. It stands to `cx.camera` as `cx.input.of(p)` stands to `cx.input`. The world is drawn once, and several cameras look at it.

| Design | For | Against |
|---|---|---|
| A. `draw` runs once for each player | The easiest to explain | It collects the world up to four times, and the renderer can share nothing |
| B. Each player has a `Ctx` of their own | A game for one needs no new word | Time, chance and sound would be there four times, and only one of each is right |
| C. One scene with a list of who looks. This is what the engine does | A game for one pays nothing: the list is empty | A camera needs the player it is for |

- **`cx.camera` and `cx.views` are one thing while nobody has a part.** So a system with `views.edit(p)` serves one player and four. They are two fields of the context, and the engine makes them the same around each hook and around each system that takes `sack.Views`. A system cannot take both, because then nobody could say which one counts.
- **A part begins with what `cx.camera` is:** what it fits, its smoothing and the edges of the level. Then it goes its own way, with a `hold`, a `stay_in` and a way between two steps of its own.
- **All parts have the same size.** That is fair, and the renderer keeps textures of one size. Two lie side by side in a wide window, because `fov` counts from top to bottom. `part_of_window` is a plain function, so a tool and a test can ask it too.
- **A part stays when somebody leaves,** until the game divides anew. Another size throws away what the renderer has gathered over many pictures.
- **Places in a scene are shares, and those of the pointer are pixels.** A picture may be saved in another size than the window has. `Camera2.corner` says where a part begins in the window, so `views.of(p).to_world(pointer)` is right in each.
- **A tool sees no difference between one player and four.** `scene.parts()` gives the parts of a picture, and one picture is one part. `part.pixel_of(at)` says where a place is in it, `part.shows(draw)` whether its player sees a draw, and `scene.shape_over(n, ..)` draws over it alone. The inspector picks and frames with these, and the profiler puts its plate down once for the window.
- **`Mesh.hidden_from` leaves out what a player must not see of themselves,** in their own view alone. Shadows and mirror images keep it. In one picture that several share the engine hides nothing, or everybody's head would be missing.
- **An interface has a part too.** `v.part(p)` builds what one player sees, and goes by `cx.views`. For a game with one picture it is the whole window, so the same lines serve both. Pages, dialogs and toasts lie over everything, and there is one focus: a menu is for all.
- **A sound is played once, as the best placed ears hear it.** One pair of loudspeakers stands in the room, however many players sit in front of it. A sound for each pair of ears would be twice as loud when two stand together, and a sound for the first player alone would leave out the others. Whoever has a sound keeps it until somebody else hears it a quarter louder, so it does not jump from side to side.
- **A film borrows the window and the camera, and owns neither.** `engine/cine` asks for the window anew in each step, and what it asked for ends with the first step that finds no film. When a game leaves the cameras out for a moment, as in a hit stop, it runs out a quarter of a second later, and never while the time stands still. The view of the film stands in `cx.views` and not in the camera. The engine puts it into `cx.camera` for `draw` alone, and takes it out again. So every line of a game about its own camera counts during a film too, and nothing has to be repaired at the end, whether a film came to its end, was skipped, lost its cameras or was cut off by a new world. Two other ways were tried. A copy of the camera from before the film, put back at the end, needs somebody who notices each end. A mark in the camera that says "this is borrowed" is lost as soon as the game writes that field. `engine/pages/film_tests.blood` lets a game say all that it can say of its cameras at chance places, and compares it with the same game without a film.
- **What does not fit is said:** a camera for a player without a part, a part without a camera, several who pull at the one `cx.camera`, and more than four parts in 3D.
- **A dump of a game for one is as it was.** Three new fields, such as `Camera3.player`, are in it only when they are not as they begin.

## 3. How game code reaches the engine

Blood offers two mechanisms, and both designers picked the same one.

| Option | For | Against |
|---|---|---|
| A. Services everywhere, as in `fn fire(mut g: Swarm) needs { sack.Input, sack.Audio }` | Short calls. No context parameter | A trait method cannot declare `needs`, so every hook would become a closure passed to a runner. Engine state would move into layers behind a mutex, outside the one value a reload carries. Nothing stops a helper from adding `std.sys.Clock` to its row |
| B. An explicit context, as in `fn fire(mut g: Swarm, cx: sack.Ctx)` | The context is plain data, so it dumps and restores with the game. Blood lets a call borrow one field, such as `mut cx.rng`, so a helper receives only what it needs. A hook that reads the clock does not compile (measured) | One more parameter on every helper |
| C. A context for per-frame data and services for devices | Devices get swappable layers | Two mechanisms in game code |

**Recommendation.** Option B. Services appear once, below the game, at the platform boundary (decision 5). Blood's effect system pays off here. The game cannot ask for the clock, the disk, or the network. A few functions read a clock or a counter without asking, and [a check finds those](#what-a-run-is-made-of). With both, every run is a function of its seed, its saves, and its input.

**Decision, 2026-12-28.** Stands. In the `ecs` sketch a system receives the stores and the engine resources it uses as explicit parameters, and those parameters are what the design table reads. Services stay at the platform boundary.

## 4. What "fully in Blood" means

Blood's own `ui` package is not fully Blood. It links C, Objective-C, and JavaScript hosts and the system graphics libraries. Every native engine calls the operating system somewhere. The decision is where the non-Blood code may sit.

| Option | For | Against |
|---|---|---|
| A. Strict. Blood only, calling OS APIs directly through `extern service` | One language. The smallest supply chain. The clearest demonstration of Blood | Windowing, input, GPU, and audio are written once per OS. D3D12 and WASAPI need COM vtable calls through `std.Unsafe`. Months pass before the first sprite |
| B. Pragmatic. Engine and game logic in Blood, a short named list of C libraries for platform work | The first frame in weeks. Gamepad databases, rumble, hot-plug, and audio devices are solved problems | C dependencies to build and ship per platform. The claim needs a footnote |
| C. Staged. Option B now, behind a boundary that an option A backend can replace one platform at a time | Ships early and keeps the strict path open | The boundary must describe what the engine needs, not what one library offers. Two backends need testing during any transition |

**Recommendation.** Option C. The boundary is a small set of Blood services in one package. The C libraries live behind it and nowhere else. Game code and the rest of the engine never see a C type.

**What would change this.** If the owner reads "fully implemented in Blood" as option A, the platform work in decision 5 becomes the first several months of the project.

**Decision, 2026-12-28.** Option C, staged.

## 5. Which libraries do the platform work

This decision assumes option B or C above. The platform layer needs four things: a window with a frame loop, game input, a GPU device, and an audio device.

SDL3 covers three of the four on every desktop target. Its platform list includes Windows, Linux, SteamOS, macOS, iOS, Android, and the Windows GDK, and it lists Nintendo Switch and PlayStation as "Separate NDA-only fork" ([SDL3 platforms](https://wiki.libsdl.org/SDL3/README-platforms)). SDL3 also has its own GPU API with Vulkan, Direct3D 12, and Metal backends, and its header names Nintendo Switch and Xbox among the supported systems ([`SDL_gpu.h`](https://github.com/libsdl-org/SDL/blob/main/include/SDL3/SDL_gpu.h)).

| Option | For | Against |
|---|---|---|
| A. SDL3 for window, input, and audio, with SDL's GPU API | One dependency. A console path exists under NDA | Shaders ship in a different format per backend (SPIR-V, DXIL, MSL), so the build needs a cross-compiler such as SDL's own SDL_shadercross. No WebGPU backend for the web target |
| B. SDL3 for window, input, and audio, with a WebGPU library behind `webgpu.h` for the GPU | One shader language, WGSL, on every backend. The API has the same shape as Blood's `gpu.Gpu` contract and as browser WebGPU. Two libraries implement the header, wgpu-native and Dawn, so the bindings do not tie the engine to one of them. Blood's Linux UI host already links wgpu-native | Two dependencies, each shipped as a prebuilt binary. wgpu-native does not implement the stable version of the header yet. No console backend was found for either |
| C. Extend Blood's `ui` hosts and add `gpu.Gpu` providers to them | Windows, text, and IME already work. No new dependency | The hosts are fixed UI pipelines. Blood takes no outside pull requests, so this is a permanent fork of a large C and Objective-C codebase. Gamepad and audio are still missing |
| D. Native backends written in Blood per OS | See option A of decision 4 | See option A of decision 4 |

`webgpu.h` is the C header for WebGPU. Its repository lists Dawn, the implementation in Chromium, wgpu-native, the bindings to the implementation in Firefox, and Emdawnwebgpu, which maps the same calls to browser WebGPU for WebAssembly builds ([webgpu-headers](https://github.com/webgpu-native/webgpu-headers)).

**Recommendation.** Option B, behind the boundary from decision 4. The engine's GPU contract and its shader language are the long-lived choices. The library behind them is replaceable, and a console port can add an SDL GPU backend to the same contract without touching game code.

**The spike that settles it.** Before committing, build both A and B on Windows for one week. Each must open a window, draw a textured quad with a depth buffer, read a gamepad, and play a tone. Compare the size of the Blood bindings, the shader workflow, and the build friction. The spike should also choose between wgpu-native and Dawn. The claim that neither has a console backend rests on one web search that found none. Check it again during the spike.

**A known limit.** Only a local package may hold `std.Unsafe`. Blood refuses it to every external dependency, even with `allow_ffi` (`std/ffi/ptr.blood`). Inside this repository the bindings are local. A game in its own repository that fetches the engine makes them external, and they would be refused. There are three ways out. The bindings can use typed `extern service` signatures that need no `std.Unsafe`. Each game can vendor the platform package as local source. Or games can live in a checkout of the engine. The spike should find out whether the first way works for SDL3 and for the GPU library.

**Decision, 2026-12-28.** Option A, SDL3 with SDL's GPU API. The owner prefers one dependency and the console path over one shader language. Two consequences follow. Shaders are compiled per backend (decision 6). And a later web target needs a second backend behind the engine's GPU contract, because SDL's GPU API has no WebGPU backend. Platform work still starts with the smallest end-to-end program, which opens a window, draws a textured quad with depth, reads a gamepad, and plays a tone.

## 6. How rendering is organised

Four choices are worth making now. The rest can wait for the first working renderer.

**One GPU contract, owned by the engine.** The engine defines its own `service` for the GPU, shaped like Blood's `gpu.Gpu` (buffers, textures, pipelines, bind groups, render and compute passes, fences) and extended with what that contract lacks: a depth attachment on the render pass, a resolve target for multisampling, and samplers. The engine still reuses `gpu`'s bookkeeping modules. Tests get a simulator layer in the style of `Gpu.Sim`.

| Option for the GPU contract | For | Against |
|---|---|---|
| A. The engine's own contract, shaped like `gpu.Gpu` | Under the engine's control while Blood is pre-alpha. It can add what `gpu.Gpu` lacks | A second contract beside Blood's own. A future Blood backend needs an adapter |
| B. Blood's `gpu.Gpu` as it is, with providers written by the engine | No second contract. Reuses Blood's simulator | Its handles cannot be built outside the `gpu` package, and the bridge for native backends does not exist yet. The missing depth attachment cannot be added from outside |
| C. No contract. The renderer calls the GPU library directly | The least code now | Every port rewrites the renderer. Tests have no simulator |

**WGSL as the one shader language.** Game authors write WGSL. On a WebGPU-shaped backend it is used directly. For any other backend it is compiled offline.

| Option for the shader language | For | Against |
|---|---|---|
| A. WGSL | One language on every backend when the GPU library has the WebGPU shape. The web target takes it as is. Blood's `shader` package parses a WGSL subset and evaluates it on the CPU, which helps tests | Any other backend needs an offline translation step |
| B. HLSL, cross-compiled per backend | The usual partner of SDL's GPU API, with mature tools | A cross-compiler in every build. The web target needs a translation too |
| C. Shaders written in Blood | One language for everything | Needs new compiler work. Blood's `abi.Metal` derive generates data layouts, not shader code |

**2D first, with 3D in the same model.** A sprite is a textured quad in a scene with an orthographic camera. A mesh is geometry and a material in the same scene with a perspective camera. Decision 2 covers who owns the scene.

**The renderer belongs to the engine, not to the platform backend.** Both sketches hand the backend a finished description of the frame, which would make every port write its own renderer. The engine should own one renderer that turns the frame description into calls on the GPU contract. A port then supplies the contract and the window. It does not supply a renderer. Neither sketch proves that a port can be that small, so the spike in decision 5 should.

**Decision, 2026-12-28.** The engine owns its GPU contract (option A in the contract table). Shaders are written in Slang, with HLSL as the fallback if Slang does not fit a target. Slang is a shading language hosted by Khronos. Its site lists Direct3D 12, Vulkan, Metal, and WebGPU as targets, names DXIL, SPIR-V, and MSL as outputs, and says it compiles most existing HLSL as is ([shader-slang.org](https://shader-slang.org)). Whether Slang's output feeds SDL's GPU API directly or through SDL_shadercross is for the first platform program to find out. The first milestone covers 2D and 3D together, so the contract needs a depth attachment from the start.

**Built, 2026-12-30.** The contract is the package `engine/gpu`, and the renderer is `engine/render`. `engine/platform` supplies the contract through SDL, for Direct3D 12 and Vulkan on Windows. A test draws every scene of `examples/gallery` on both and compares each with the same stored picture.

A port can be as small as this decision hoped. It supplies one service, `gpu.Driver`, and a window. SDL's side of that service is about 600 lines of Blood, above the bindings. A second one, `engine/vulkan`, calls Vulkan without SDL. A game adds it as a package and names it in `main`, and `engine/platform` does not know it.

What was built differs from the text above in these points.

| The text above says | What exists | Why |
|---|---|---|
| Bind groups | Numbered slots for each shader stage | SDL's GPU API binds by slot |
| The engine reuses the bookkeeping of Blood's `gpu` | It uses none of it | Its handles cannot be built outside that package. SDL already frees a thing only after the GPU is done with it |
| A simulator in the style of `Gpu.Sim` | Two layers. `gpu.Memory` keeps the bytes of buffers and draws nothing. `gpu.Checked` finds mistakes and says what to do | The checker also works over a real GPU, with `provide { platform.Native, gpu.Checked }` |
| HLSL as the fallback | Slang alone | Its compiler writes DXIL and SPIR-V, and SDL takes both. SDL_shadercross is not needed |
| Shaders compiled per backend | `tools/shaders` does it ahead of time, and writes the result into each package as constants | Building a game needs no shader compiler |
| One renderer | One renderer that runs a list of passes. Each pass is a layer of the service `render.Passes` | A game or another package adds, replaces or drops a pass without a change to the engine |

**One downward service per wrapping layer, 2027-01-01.** Frame layers keep `list`, `run`, `prepare` and `draw_loading` in `render.Passes`. Separate drawing, inventory and loading services made Blood 0.0.27's provider evidence grow with every layer: a small three-service chain becomes expensive while the same operations in one service stay cheap. Drawing-only layers use `..`; layers that also lend a Shelf or Easel forward missing operations explicitly. `docs/design/layer_edges.py` guards the rule, including bundles, and records four fixed backend exceptions below the author's stack. An exception that stops matching must be removed. No compatibility service adds the second edge back.
| The frame description holds all that is drawn | A game also lends data from its world to a pass, with `platform.play_with` and one function beside `draw` | Menus and effects need more than the scene holds, and `sack` need not know them |

**Light in real units, 2026-12-30.** `Light.intensity` is lux for a sun and candela for a lamp, and `Sky.light` is candela for each square metre. The numbers that games wrote before keep their picture, because the renderer always added light this way. Three rules make real numbers usable.

- **The camera adapts.** Up to the light of a plain scene, 3.87 lux, it is wide open. Above that it halves its exposure for each doubling. So noon with 100,000 lux and the plain sun with 3 make the same picture, and a night stays dark. `Scene.light_there` is what it goes by, and `scene.adapts = false` turns it off.
- **The sky goes with the sun** unless the game says how bright it is. A game that sets a moon gets a night.
- **What glows is as bright as it says in the picture**, by day and by night. A glow of 1 is white paper. A sign that glows in real units would vanish at noon and blind at night, and each game would have to correct that by hand.

`Scene.sun` without a light stays at 3 lux and not at 100,000. A lamp of a few candela beside it shows, as a newcomer expects. At noon it would not.

**What a pass can rely on.** A pass names what it reads, writes and makes, and a place in the frame such as `.Opaque` or `.Lens`. The renderer orders the passes and owns the textures. Solid things fill five targets: `hdr`, `ambient`, `surface`, `albedo` and `motion`. Light from the surroundings stays apart in `ambient` until the place `.Combine`, so that occlusion can dim it alone. Depth is 0.05 metres divided by the distance. It is 1 close to the camera and 0 where nothing is, and it has no far end. 2D things and text are drawn on the finished picture.

**What SDL's GPU API leaves out.** It has no GPU clocks, so a pass is timed by repeating it between two waits. It has no mesh shaders, ray tracing, 64-bit atomics or one large table of textures. A shader stage gets 8 storage buffers, 8 storage textures and 16 samplers. A shader cannot read one level of a texture while it writes the next, and cannot sample a texture of whole numbers. `gpu.Caps` lists what a backend can do, so a later one can offer more.

**What is missing.** Virtual geometry, air and GPU effects use the contract, but not yet the list of passes. Only the sun casts shadows. Every lamp is computed for every pixel. Edges are not smoothed.

## 7. Where physics comes from

Three other decisions constrain this one. A hook cannot declare `needs` (decision 3), so a hook cannot call a solver that sits behind a service. The frame is one function with no `needs`, which is what lets a test run with nothing to provide (decision 11). And all state must live in the one value that a snapshot carries (decision 10).

| Option | For | Against |
|---|---|---|
| A. A solver written in Blood, inside the engine | Its state lives in the context, so snapshots, replays, and headless tests keep working. It is deterministic under the engine's control and runs on the web target unchanged. The `rebuilt-scene` sketch already has a small 2D solver, and a test stacks crates with it | A solver with stable stacking, joints, and continuous collision is a specialty that takes months. Quality will trail mature engines for a long time |
| B. A C or C++ solver that the frame function calls through a service | A mature solver from the first day | The frame function gains a `needs` row, so every test must provide a layer. Solver state such as contacts and sleeping lives in C memory, outside the snapshot, so restore and replay stop being exact for physics games |
| C. A C or C++ solver treated as a platform device. The frame returns body commands, the host steps the solver, and the next frame receives the transforms as input | The frame function stays free of `needs`. Tests can feed recorded transforms | Gameplay sees physics one step late. A hook cannot ask the solver for a ray cast or an overlap, so those queries need a second implementation in Blood. Solver state is still outside the snapshot |

**Recommendation.** Option A for 2D, starting from the sketch's solver, with Rapier's vocabulary (`RigidBodyDesc`, `ColliderDesc`, `cast_ray`) adapted to Blood's naming rules. Shapes, queries, triggers, and character movement are written in Blood under every option, and most 2D and arcade games need nothing more.

For 3D rigid bodies, choose between options A and C when 3D work starts. Candidate libraries for option C are Box2D version 3, which is written in C, and Jolt through a C wrapper. Both statements about those libraries are from memory and were not checked in this session.

The engine steps physics after each fixed update. Collision events are drained by the game, never delivered to callbacks.

**Decision, 2026-12-28.** Option A for 2D and for 3D. Both solvers are written in Blood, so all physics state stays in the world and every run stays reproducible. The owner accepts that a 3D solver with stable stacking and joints is months of specialist work.

## 8. How in-game UI is built

| Option | For | Against |
|---|---|---|
| A. Blood's `ui` package | A complete toolkit with layout, text, IME, accessibility, and animation | It owns its window and renderer. On Windows it exposes only the window handle, and on Linux its render hook works only headless, so it cannot draw over a game frame there today. macOS alone has native C hooks for a post-pass and an external texture |
| B. An engine UI kit drawn by the engine renderer | Draws over the game on every backend. Gamepad focus navigation is designed in from the start | The engine owns text layout. Complex scripts, IME, and accessibility come later or not at all |
| C. An embedded browser engine | Web skills transfer | A very large dependency, against the point of the project |

**Recommendation.** Option B. The builder API follows the style of `ui.View` (`v.col(..) { mut v => .. }` with messages as enum values), so authors who know Blood's `ui` feel at home and a later move to option A stays cheap.

Text needs glyphs. The choices are a TrueType rasterizer written in Blood, a C rasterizer through FFI, or font atlases baked offline by a tool. The spike in decision 5 should include drawing one line of text so this choice gets a measured answer.

**Decision, 2026-12-28.** Option B, an engine UI kit.

## 9. How audio reaches the speakers

Blood's `audio` package mixes and processes sound in pure Blood but cannot open a device. The platform library can open a device.

| Option | For | Against |
|---|---|---|
| A. Mix in Blood and push finished blocks into the platform's audio stream | No Blood code runs on a thread the platform owns. The mixer runs in headless tests | The ring buffer adds latency, and the game thread must keep it fed |
| B. Mix in Blood inside the platform's audio callback | The lowest latency | Blood runs on a foreign thread, so mixer state must be shared through atomics or locks |
| C. A C mixing library behind the boundary | Mixing, decoding, and devices arrive finished, with more codecs | Mixing leaves Blood, so tests cannot inspect it. One more dependency |

**Recommendation.** Option A. The engine mixes with `audio` on the game side and pushes finished blocks through a ring buffer, which keeps the FFI boundary one-directional. The first formats are WAV and FLAC, because Blood already decodes them. An OGG Vorbis decoder is the next addition.

**What would change this.** If measured latency through the ring buffer is too high for rhythm games, option B becomes necessary.

**Decision, 2026-12-28.** Option A, mix in Blood and push.

## 10. How hot reload works

Blood can build a reloadable image (`blood build game.tick --dev --emit dylib --state-type game.State`) for a host built with `--export-rt`. The state must be one owned type with no borrows and no function pointers. No coordinator exists, so the engine would write the file watch, the build call, the load, and the swap at a frame boundary.

On this Windows machine the reloadable image does not link. The linker reports 20 undefined runtime symbols, such as `__blood_rt_trap`, and then stops at its error limit, so the full count is at least 20 (measured with Blood 0.0.25). The host build succeeds, but that shows little, because Blood's link policy exports the runtime from a host only on ELF and Mach-O (traced in the runtime research, section 2). The designer of `rebuilt-scene` tried independently with the full game state under Blood 0.0.22 and got the same kind of link failure. The compiler's own help text describes `--export-rt` as working "On ELF and Mach-O".

Snapshot and restart already works in the `rebuilt-scene` sketch. Its test "a reload in the middle of a run changes nothing" writes the whole state to JSON, reads it back, keeps playing, and ends equal to a run that never reloaded. `std.Json` fills a missing field from its default and skips a field the type no longer has, so a snapshot survives adding and removing fields.

| Option | For | Against |
|---|---|---|
| A. Native reload of the code image | The fastest loop. State survives when its layout is unchanged | Does not link on Windows today. The engine must write the coordinator. A layout change still forces a restart |
| B. Snapshot and restart. Serialize the game state, rebuild, restart, restore | Works on every platform. The same snapshot gives save games, replays, and test fixtures | Slower. A build of a trivial program from an empty cache took 1.8 s here with Blood 0.0.25. Build time after an edit is not measured yet |
| C. Restart only | Nothing to build | State is lost on every edit |

**Recommendation.** Option B as the baseline on every platform, and option A as an accelerator on Linux and macOS once a spike proves it end to end. Both rest on the same rule for game code. All game state lives in one owned, serializable value. Decision 2 makes that rule the natural way to write a game.

Assets reload in place. Blood's `watch` package can report file changes, and the engine swaps textures and sounds by path.

**Decision, 2026-12-28.** Option C, restart only for now. No reload machinery is built yet. The live state dump from decision 2 still writes the world as JSON, so restoring from a dump can be added later without changing game code.

## 11. How games are tested

This is where Blood gives Bloodsack something other engines lack. A game is one state value plus hooks that are kept from the outside world (decision 3), so a test is ordinary code with no window and no fakes to wire.

- **Headless runs.** A test steps the game at a fixed 1/60 s with scripted input and asserts on the state. It runs under `blood test` with no window and no GPU. Both sketches do this today.
- **Determinism.** The same build, the same input script, the same saves and the same seed give the same state on the same kind of processor. `sack check` proves for each example game that no hook can reach anything else, and `sack.try_game` compares two runs. Bit-identical floating point across different CPUs is not promised (traced in the runtime research, section 6).
- **Property tests.** `std.Tape` generates random input and shrinks a failure to a minimal one. The `rebuilt-scene` sketch has such a test, "no input breaks the rules", which asserts that health, score, and position stay legal under random button presses.
- **State dumps.** Game state derives `std.Json`, so a test or a tool can write the state at any step. `t.dump()` does this in the `rebuilt-scene` sketch.
- **Screenshots.** A real offscreen GPU target and readback are a backend feature. They arrive with the first backend, and a golden-image comparison follows.

| Option for the command line | For | Against |
|---|---|---|
| A. Plain `blood` commands (`blood check`, `blood test`, `blood run`) with engine entry points | Nothing to build. `blood --json check` already gives machine-readable errors | No single place for asset baking, capture, and packaging |
| B. A `sack` tool written in Blood that wraps those and adds `new`, `capture`, and `build` | One front door for agents, with stable exit codes | A tool to maintain before there is an engine |

**Recommendation.** Option A now. Add option B when asset baking and packaging need a home.

**Decision, 2026-12-28.** Headless runs under `blood test` stand. The design tool from decision 2 needs no separate program. The `ecs` sketch reads the design by running the game's own hooks in a listing mode, so the tool is an engine call plus a small `main` in the game's workspace. Option A, plain `blood` commands, therefore stands for now. The owner was not asked about the command line directly.

## 12. Which platforms, in which order

| Option | For | Against |
|---|---|---|
| A. Desktop first | Blood targets Windows, Linux, and macOS today. The development machine runs Windows. Steam is the first shop | Blood marks its Windows target experimental |
| B. Web first | A link is the fastest way to show a game. One platform to support at the start | The wasm32 target is single-threaded and needs a JavaScript host. Native hot reload does not exist there |
| C. Consoles in scope from the start | Matches the full wish list | Not possible today, for the reasons below |

**Recommendation.** Option A, in these tiers.

| Tier | Platforms | What it takes |
|---|---|---|
| 1 | Windows x64, Linux x64 including SteamOS, macOS arm64 | Blood targets all three today. Windows support in Blood is marked experimental |
| 2 | Web (wasm32), iOS, Android | Blood compiles to all three. The web target is single-threaded and needs a JavaScript host. Mobile embeds Blood in a native app project |
| 3 | Xbox, PlayStation, Nintendo Switch | Not possible today |

**SteamOS** is a Linux x64 build with gamepad input and Vulkan. One detail matters for distribution: Blood targets x86-64-v3 (AVX2) by default, and `BLOOD_CPU=generic` builds for older processors.

**Consoles** need three things that do not exist yet. Blood's compiler has no console target, and its target list is closed in the compiler source. Blood takes no outside pull requests, so a console target depends on the Blood authors or on a private fork of the compiler. Each console also needs a licensed SDK under NDA, which means the port lives in a private repository.

What the design does about consoles now is limited and deliberate. Platform code stays behind the boundary from decision 4. The engine core holds no OS assumptions and no global state. SDL3, the recommended first backend, has console forks for licensed developers. That keeps a port possible. It does not make one likely soon, and the roadmap should not promise it.

**Decision, 2026-12-28.** Option A, desktop first. Consoles wait until Blood can target them.

## 13. How the monorepo is laid out

Blood workspaces tolerate non-Blood folders, and a workspace lists its members by glob (traced in the runtime research, section 4).

```text
workspace.blood     the Blood workspace root, with the pinned compiler version
engine/             engine packages
examples/           one package per example game, each with its own main
tools/              command-line tools written in Blood
website/            the public site, outside the workspace members
docs/               design documents and research
```

| Option | For | Against |
|---|---|---|
| A. Role-named folders, as above | Readable without knowing Blood's conventions | Differs from Blood's own repository |
| B. Blood's own layout (`pkg/`, `apps/`, `examples/`, `site/`) | Familiar to Blood contributors | `pkg` and `apps` say less than `engine` and `tools` |

**Recommendation.** Option A. The workspace root pins `toolchain: "0.0.27"`. Its members are `engine/*`, `examples/*`, and `tools/*`. The first packages are `engine/sack`, `examples/swarm`, `examples/viewer`, and `tools/design`.

Three rules keep the workspace healthy:

- **Pin the compiler.** Blood promises no backward compatibility before 1.0. The pin moves on purpose, in its own change, with the sketches and tests rerun.
- **Start with few packages.** A package is the unit of capabilities and FFI. One pure package with `caps: []` for the engine and one package for the platform backends is enough to start. Split when a boundary earns it.
- **Keep the website out of the member globs.** A broad glob would walk `node_modules`.
- **Mind the ignore rules when vendoring.** `.gitignore` skips `*.dll` and `*.lib` everywhere, as `blood new` sets it up. A prebuilt library that the repository must carry needs an exception.

## 14. What the website is built with

| Option | For | Against |
|---|---|---|
| A. A static site generator such as Astro Starlight or VitePress | Documentation, search, and navigation work on day one | A Node toolchain in a Blood repository |
| B. Blood, with the `blood-web` framework that builds blood-lang.org | One toolchain. Live WebAssembly demos of the example games on the page | A young framework. Its README names Blood 0.0.23, and nobody has tried it here with the pinned 0.0.27. Search and navigation are ours to write |
| C. Option A now, with demos embedded once the web target exists. Revisit B later | A site soon, and the demos still arrive | Two site technologies over the project's life if B wins later |

**Recommendation.** Option C. The documentation's first reader is an agent, so the docs are Markdown in the repository and ship inside every project. The site renders the same files.

**Decision, 2026-12-28.** None of the options above. There is no website until the first playable milestone exists. The documents stay as Markdown in the repository.

## 15. What game code types on every call

Blood has no imports, so the engine's namespace appears on every engine call in every game.

| Option | For | Against |
|---|---|---|
| `sack` | Four letters. Comes from the engine's name. Unlikely to collide | Not self-explanatory on first sight |
| `bloodsack` | Unambiguous | Nine letters on every call |
| `game` | Reads naturally | Collides with the name most games give their own namespace |
| `bs` | Two letters | Reads badly |

**Recommendation.** `sack`. The `rebuilt-scene` designer counted it 66 times in the 177 lines of Swarm, which is the argument for four letters.

**Decision, 2026-12-28.** `sack`.

### The vector types

The first draft of this document said game code should use Blood's `math.Vec2`. The compiler says otherwise for any state that must be saved. `@derive(std.Json)` on a struct that holds a `math.Vec2` is refused, because `math` types have no `Json` impl. Writing that impl in the engine's package is refused too, as `orphan_impl` (both measured).

| Option | For | Against |
|---|---|---|
| A. The engine's own `sack.Vec2`, `sack.Vec3`, and `sack.Quat`, which derive `std.Json` | Game state derives `std.Json` with no ceremony. One namespace. Works today in the `rebuilt-scene` sketch | Duplicates a tested first-party package. Values need converting at the edge of any Blood package that takes `math` types |
| B. Blood's `math` types, with an engine-owned snapshot trait and derive that the engine implements for them | Reuses `math`. The snapshot format is the engine's to version | A derive to write and maintain. Authors derive an engine trait where they would expect `std.Json` |

**Recommendation.** Option A now. Revisit option B when snapshots need versioning or a binary format.

**Decision, 2026-12-28.** Option B, if it works. Game code uses Blood's `math` types, and the engine's component derive writes state dumps through an engine trait that the engine implements for them. The `ecs` sketch confirms it. Its `sack.Dump` trait is implemented for `math` vectors, and the state dump shows them.

## Suggested order of work

This is a sequence, not a plan. Each step ends in something that runs.

1. **Turn the `ecs` sketch into the engine's core.** Started. The sketch's code now lives in `engine/sack`, `examples/`, and `tools/`, inside the root workspace. Spawning goes through kinds, and a hook names its systems without their arguments. Still to do: write one larger game to see how signatures read with dozens of component types, and remove the two scene sketches when the owner says so.
2. **The first platform program.** On Windows, with SDL3 and SDL's GPU API, open a window, draw a textured quad with depth using one Slang shader, read a gamepad, play a tone, and draw one line of text.
3. **The first milestone.** A 2D game and a 3D viewer together. Swarm runs in a window with sprites, keyboard and gamepad input, sound, and a HUD. A glTF mesh is shown with a perspective camera, a light, and depth. Both pass their headless tests.
4. **Three desktops.** Linux including a Steam Deck, and macOS. A CI job per OS runs `blood check`, `blood test`, and `blood lint`.
5. **Physics.** The 2D solver, then the 3D solver, both in Blood.
6. **The web.** The wasm32 target, which needs a second GPU backend behind the engine's contract.

## What is still open

The owner's decisions leave these questions to experiments.

1. **How does the ECS read at scale?** Swarm has 8 component types. [`examples/town`](../../examples/town/) has 40 from three modules, two of them called `Health`, and 12 systems of its own and its modules. Its longest signature names six values. Nobody has built a full game of that size yet. The derives also depend on `std.meta`, which may change before 1.0.
2. **How does Slang feed SDL's GPU API?** The first platform program answers it.
3. **How does a game outside this repository use the FFI bindings?** Blood refuses `std.Unsafe` to external dependencies (decision 5).
4. **When does Blood link reload images on Windows?** Nothing depends on it now.
5. **When does Blood gain a console target?** Nothing can be promised before it does.

## Evidence

Everything below was run on the development machine (Windows 11) between 2026-12-28 and 2026-12-30. Every row was run with Blood 0.0.25, except the two pool probes, which were run with Blood 0.0.22 and not repeated. After the move to 0.0.27, `verify.sh` was run again and passes. Runs with `cine`, `worlds` or the springs of `anim` end a little differently since then, because Blood's `math` and `motion` calculate with more digits: `Vec3.cross`, `Quat.mul_vec3` and the spring.

| What | Command | Result |
|---|---|---|
| The toolchain works | `blood new hello`, then `blood check` and `blood test` | Check took 0.5 s. One test passed |
| Language limits | `blood test` in [`sketches/limits/`](sketches/limits/) | 8 tests pass |
| `match mut` | The same tests, with `match mut a { .. }` | Refused: "`match` and `is` can't change what they look at" |
| Mutating a `match` binding | The same tests, with `.Spin(s) => update(mut s, t)` | Refused: "pattern binding in `match` holds a copy of the scrutinee" |
| Storing a capturing closure | A struct field `f: fn(u64) -> u64` given `{ x => x + k }` | Refused: "a closure or function can be stored or returned only as a `fn(T) -> R`, and only if it captures nothing" |
| First-party packages fetch | `blood pkg add math`, then a test using `math.Vec2` | Fetched `math 0.1.0`. The test passed |
| Native build | `blood build hot.main -o hot.exe` | Built in 1.8 s from an empty cache. The program ran and exited 0 |
| Hot-reload host | `blood build hot.main --export-rt -o host.exe` | Built, which does not show that it exports the runtime |
| Hot-reload image | `blood build hot.tick --dev --emit dylib --state-type hot.State -o tick.dll` | Link failed. The linker listed 20 undefined runtime symbols, such as `__blood_rt_trap`, and stopped at its error limit |
| The engine and the examples | `blood check` and `blood test` at the repository root | Check passes. 3,912 tests pass |
| The design tool | `blood run design.main -- 30 0` at the repository root | Prints 8 components, 3 kinds, 1 resource, 17 systems with reads, writes, and spawns, one entity's view, and the state as JSON |
| What the engine's shape forbids | `sh engine/refusals.sh` | All 78 cases are refused as expected |
| The `rebuilt-scene` sketch | `blood check` and `blood test` in [`sketches/rebuilt-scene/`](sketches/rebuilt-scene/) | Check passes. 26 tests pass |
| The `retained-scene` sketch | `blood check` and `blood test` in [`sketches/retained-scene/`](sketches/retained-scene/) | Check passes. 15 tests pass |
| A hook that reads the clock | A `Game` impl whose `update` calls `std.sys.Clock.now()` | Refused: `service_wiring` |
| A trait method with `needs` | `fn now(x: Self) -> u64 needs { std.sys.Clock }` in a trait | Refused: "traits are strictly pure" |
| Pool ids after `items.reverse()` | A probe test on `sack.Pool` in `rebuilt-scene`, with Blood 0.0.22 | The id now names the other entity |
| Pool ids after `items.clear()` | A probe test on `sack.Pool` in `rebuilt-scene`, with Blood 0.0.22 | `has(old_id)` is still true |
| `math.Vec2` in saved state | `@derive(std.Json)` on a struct with a `math.Vec2` field | Refused: "`Vec2` has no `Json` impl" |
| A `Json` impl for `math.Vec2` | `impl std.Json for math.Vec2` in another package | Refused: `orphan_impl` |
| One generic trait, implemented twice by one type | `impl Has<Enemy> for World` and `impl Has<Shot> for World` | Refused: `overlapping_impl` |
| A derive with a type argument | `@derive(System<World>)` on a function | Refused: "`@derive` arguments must be trait paths" |
| Wired systems change nothing a player or a tool sees | `blood run design.main -- 30 0` at commit `f84011e` and after the change, compared with `cmp` | The two outputs are identical, 7,494 bytes |
| Markers and parts change nothing the design tool prints for Swarm | The same command at commit `fee1c12` and after the change, compared with `cmp` | The two outputs are identical, 7,494 bytes |
| Kills, events and states change nothing the design tool prints for Swarm | The same command at commit `97584e7` and after the change, compared with `cmp` | The two outputs are identical, 7,494 bytes |
| A declared output that a derive leaves out | A probe with `outputs: ["default", "impl sack.Dump for {T}"]` on `sack.Part` | Refused: "missing declared @deriver output" |
| A kill in `draw` | An engine test with a hook that adds to `cx.kills` in `draw` | Nothing dies, and `Kills.problems` names the entity and the hooks that may kill |
| The example games depend on their input only, and hooks call all their systems | `sack check --quick examples/*` | 40 of 44 games are pure. The harbour and the three games of `asset_check` cannot be proven, because Blood's image decoder looks at the capacity of its buffer. Hooks reach all 177 systems of 25 packages |
| The check finds what it should | `python3 tools/core/prove.py SACK` | Six games that leak and two forgotten systems are named at their marked lines, and nothing else is. A new game passes, and five mistakes in it are answered. A game that is split into packages is checked as a whole |
| The first steps of a newcomer work | `python3 tools/core/prove.py SACK newcomer` | `sack new` in the root of the repository, `sack add`, a game that loads its assets itself, a missing file, and `sack design` and `sack run` without a window |
| A game plays itself until it is won | `python3 tools/core/prove.py SACK player` | The lines that `sack play` prints work as they are. It wins the game of `sack new`, plays the same run first the next time, a test keeps it, and when no star can be caught any more it says so |
| The profiler blames the right system | `python3 tools/core/prove.py SACK` | Two planted systems lead the table. Three times the work reads as 2.9 to 3.1 times, 1,001 requests for memory count as 1,001, and the state at the end is the same byte for byte |
| The inspector blames the right system, and changes nothing | `python3 tools/core/prove.py SACK` | In a build that measures, the tests of `engine/inspect` find each change of a frame and its system. 24 sessions and 16 recordings by chance keep all rules |
| Drawing for debugging changes nothing, and is gone from a packed game | `engine/sack/debug_tests.blood`, `marked_tests.blood`, and `prove.py` | A game that draws ends in the same dump as its twin that does not. 3,600 frames by chance have exactly the marks that they should. A program built for measuring has none of the code |
| The views show what the physics answers | `debug_tests.blood` in `engine/phys2` and `engine/phys3` | In four piles by chance each body is drawn once. At each point that `Space.pushes` names stands an arrow, awake and asleep, and nowhere else |
| Those tests notice a broken inspector | `python3 tools/core/mutations.py` | 61 planted faults, among them every one that a review found, are noticed |
| A game that nobody profiles pays nothing for it | `steady.main` built for release with the engine before and after, compared with `objdump` and `tools/core/cycles.py` | The program has 0.3 % more instructions and none of them in a system. A step took 385 microseconds before and 379 after, which is noise |
| Every example game can be started | `python3 tools/core/starts.py` | 44 games in 25 packages and 4 games of `engine/net` around one of them run with `sack.run`, and compile with `platform.play` and `replay.film` |
| A game that cannot be started is found | `python3 tools/core/starts.py --prove` | Three broken games are named |
| The guide's programs work | `python3 docs/guide.py` | 14 programs pass with 26 tests, and 5 mistakes are refused with the text on the page |
| The tests notice a broken engine | `python3 tools/core/mutations.py` | All 327 breaks fail a test, and 2 changes that a test could not notice do not compile |
| A step of 10,000 entities | `blood build steady.main -o steady.exe`, then `python3 tools/core/cycles.py steady.exe` | 2.00 million cycles for a step, and no allocation |
| The work of this section changes nothing the design tool prints for Swarm | `blood run design.main -- 30 0` before and after, compared with `cmp` | The two outputs are identical, 7,494 bytes |

One frame of Swarm with 10,000 enemies took 2.09 ms median in the `ecs` sketch and 1.64 ms in the `rebuilt-scene` sketch. Each number is one `blood bench -k ten_thousand` run, optimized, on one thread, with no GPU work.

Run [`verify.sh`](verify.sh) to repeat every check that lives in this repository. Nine of the refusals above are fixtures under [`sketches/refusals/`](sketches/refusals/), and the script checks that the compiler still refuses each one. The two pool probes, the probe on declared outputs, the join and thread measurements, and the hot-reload builds were run in scratch copies and are not in the repository.

Sources read for the platform options are the [SDL3 platform list](https://wiki.libsdl.org/SDL3/README-platforms) and the [`SDL_gpu.h` header](https://github.com/libsdl-org/SDL/blob/main/include/SDL3/SDL_gpu.h). Blood facts come from the [Blood repository](https://github.com/anomalyco/blood) at commit `a272ce95` and from `blood guide` on the installed compiler. Bevy facts come from the [Bevy repository](https://github.com/bevyengine/bevy) at tag `v0.20.1`.
