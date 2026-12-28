# Rationale for the `rebuilt-scene` sketch

> The designer's own argument for this sketch, written for the design comparison on 2026-12-28. It is edited only for the renames listed in [`../README.md`](../README.md) and for file paths. Its code samples are not checked by `verify.sh`. The comparison of the two designs is decision 2 in [`engine-design.md`](../../engine-design.md).


## Problem

Design the API that game authors, mostly coding agents, write against, before any engine exists.
Blood sets the limits: no imports, no trait objects, stored functions cannot capture, no operator
overloading, one writer or many readers. Two findings from the 0.0.22 compiler decided the shape:

- Trait methods cannot declare `needs`: "traits are strictly pure". Behind a trait, gameplay cannot
  reach the clock, a file or the network.
- `std.Json` derives through nested generic state, skips unknown fields and fills missing ones from
  their defaults. Whole-program state can be written out and read back, also across versions.

## Usage (caller's view)

[swarm.blood](games/swarm/swarm.blood) and the samples in `games/samples/` were written
before the engine, which was then built to fit them. Swarm is 177 lines. Three call sites:

```blood
if trigger && g.player.reload.every(cx.time, RELOAD_SECONDS) { g.shots.add(Shot { .. }) }
for hit in g.shots.overlaps(g.enemies) { .. }
let t = sack.headless<Swarm>()
```

## Shape

**The state is the program; the engine is a function over it.** `sack.advance(mut game, mut cx, FrameIn)
-> FrameOut` is the whole engine: one pure function. `cx` is plain data. Anything leaving the frame
(picture, sounds, saves) is a value in `FrameOut`. A thin loop, `sack.run`, joins it to a platform.

What the types enforce: hooks are pure; `draw` cannot change the game; ids are typed by kind; state
must be `std.Json + std.Storable` to run. What the surface hides: step accumulation and catch-up,
input edges for each hook, smoothing between steps, the collision grid, the solver, camera motion, UI
layout and click routing. It leaves out a scene graph, an event bus, entity callbacks and load calls.

### Gameplay model

An entity is the author's own struct in a `sack.Pool<Kind>`: a packed `Vec` plus generational ids.
Behaviour is a loop in `fixed_update`. To add a kind: write the struct, add a pool field, add a loop, draw it,
and implement `Collide2` if it collides.

10,000 entities of a few kinds are a few contiguous arrays. One full frame of Swarm with 10,000
enemies and up to 200 shots (simulation, collision grid, draw list) took 1.98 ms median and 2.32 ms at
p95. That is one `-O3` run on this Windows machine, on one thread, with no GPU work.

### Subsystem access

An explicit context, and no services in game code. Three calls deep, each helper takes less:

```blood
fn fixed_update(mut g: Swarm, mut cx: sack.Ctx)          // the hook
fn next_wave(mut g: Swarm, mut rng: sack.Rng)     // called with `mut cx.rng`
fn edge_point(mut rng: sack.Rng) -> sack.Vec2     // cannot touch anything else
```

Blood lets a call borrow `cx.rng` and `g` separately, so narrowing costs nothing. Services appear once,
below the game, as the platform seam.

### Hot reload

The owned state type is `sack.App<G>` (`game` plus `cx`), and the entry function is `advance`.

| Path | State today |
|---|---|
| Write the state out, restart, read it back | Works. Tested mid-run (the reloaded game stays identical to one never reloaded) and through the platform seam. |
| `--emit dylib --state-type` | Not working here. The compiler accepted a wrapper around `App<Swarm>`, then the Windows link failed on missing runtime symbols, as in the earlier prototype. Untested on Linux and macOS. |

Restart is the baseline everywhere and the dylib is a later speed-up. Restart also survives more: a new
field with a default loads, where a changed layout invalidates a dylib's state.

- **Survives:** the game, time, timers, chance, held buttons, cameras, music choice, level colliders.
- **Does not:** sounds already playing, and GPU and window objects, which the host rebuilds.
- **Incompatible state:** the game starts fresh and the host logs which field did not fit.

### Testing

One line of setup and no `provide`:

```blood
let t = sack.headless<Swarm>(seed: 7)
t.hold(.D)
t.step(30)
assert t.game.player.pos.x > 100.0
```

Because hooks are pure, Blood's property tests can drive a game with random input and shrink failures;
Swarm has one. A state dump exists already: `t.dump()`. A screenshot tool needs only
`FrameOut.scene`, which is plain data: render it offscreen. Neither changes the API.

### Platform seam

One service, `sack.Host`, with four functions: `boot`, `next_frame`, `present`, `log`. A console port is
one layer in a private package, plus its own `main`. [devkit](ports/devkit/devkit.blood) is a
stand-in: a separate package that runs the unmodified Swarm. Game code cannot name the host, so it
cannot depend on one. A real backend should put a shared renderer behind `present`, written against
Blood's `gpu.Gpu` contract, so a port supplies `Gpu` and not a second renderer.

### 2D and 3D

One model. The same hooks, scene, input and pools serve both; the dimension is in the value you add
(`sprite` or `model`, `Body2` or `Body3`). 3D draws first, then 2D, then UI. 3D is thinner here:
`Collide2` has no 3D twin yet, and `Body3` moves but does not collide.

### Namespace

`sack`. It is typed on nearly every line (66 times in Swarm), so it has to be short. It is also unique to
search for and says which engine it is. `engine` and `game` would collide with authors' own names, and
`bloodsack` would add 330 characters to Swarm. There is only one namespace, so there is never a question
of which one holds a name.

## Synthesis decision

See decision 2 in [`engine-design.md`](../../engine-design.md).

## Tradeoffs accepted

- We accept re-describing the scene each frame in exchange for no handles, no leaks and no second copy of
  a position. A static level is one model and one call, so cost follows entities, not triangles.
- We accept that hooks cannot use worker threads (`needs { Tasks }` is refused) in exchange for purity.
- We accept our own `Vec2`, `Vec3` and `Quat` because Blood's `math` types lack `std.Json`.
- We accept array-of-structs pools in exchange for plain loops. `std.SoA` stays open to an author.
- We accept `pub items` on `Pool`, because `for x in mut` needs a field and refuses a call result. The
  pool traps if someone resizes it directly.
- `Rng` and entity structs are deliberately not `Copy`, against a lint hint: a copied generator repeats
  its numbers, and a copied entity takes edits that vanish.

## Alternatives considered

The snippets show the shape; they were not compiled.

**An ECS world with systems and queries.**

```blood
fn chase(mut w: sack.World) {
    let target = w.single<Player, Pos>()
    w.each2<Pos, Vel, With<Enemy>> { mut p, mut v => .. }
}
```

It wins when behaviours combine freely across dozens of kinds. It lost because it exposes queries,
filters and command buffers to say "loop over the enemies". Collisions return untyped entities that must
be asked what they are. The state is also no longer one struct an agent can read.

**A retained scene graph with handles, as in Three.js.**

```blood
let node = cx.scene.add(sack.Sprite { image: ENEMY })
g.enemies.push(Enemy { pos, node })
cx.scene.set_pos(e.node, e.pos)      // every entity, every step
cx.scene.remove(e.node)              // or it stays on screen
```

It is the most familiar shape and suits an editor. In Three.js the mesh is both in the scene and in your
hand; Blood's ownership forbids that, so each access becomes a handle call. Positions exist twice, and a
forgotten `remove` is a bug no compiler sees.

**Every subsystem as a service.**

```blood
fn fire(mut g: Swarm) needs { sack.Time, sack.Input, sack.Audio } { if sack.Input.held(.MouseLeft) { .. } }
```

Calls are shorter and no `cx` is passed. It lost because trait hooks cannot have `needs`, so each hook
becomes a closure handed to a runner. Engine state also moves into layers behind a mutex, outside the one
type a reload carries, and nothing stops a helper from adding `std.sys.Clock` to its row.

## What is ugly

1. **Vector chains and `.items`.** No operators and no custom iteration.
   ```blood
   p.aim = cx.camera.to_world(cx.input.pointer).sub(p.pos).normalize_or(p.aim)
   for s in mut g.shots.items { s.pos = s.pos.add_scaled(s.vel, dt) }
   ```
2. **Asking twice in a collision loop.** Pairs are computed up front, so one shot can appear in two.
   ```blood
   for hit in g.shots.overlaps(g.enemies) {
       if !g.shots.has(hit.a) || !g.enemies.has(hit.b) { continue }
   ```
3. **Passing what the engine already knows.** Timers need the time, sprites need the velocity, and an
   animation has to be cloned into the call.
   ```blood
   g.player.reload.every(cx.time, RELOAD_SECONDS)
   scene.model(FOX, pos: g.pos, rotation: turn, anim: g.anim.clone())
   ```

## Open questions and risks

- Forgetting `vel:` on a sprite is silent: it stutters on fast displays. Should the scene warn when an
  image moves between steps without one?
- How does gameplay read what is inside an asset (sprite size, clip length, colliders from a glTF level)
  in a headless test, where no files are loaded?
- Is one merged gamepad enough? Local multiplayer needs a pad number on `InputEvent` and `Input.pad(n)`.
- Heavy simulations will want threads. Should `Pool` offer parallel loops that the host runs?
- 2D bodies do not rotate and have no joints. A joint must name two bodies, and bodies here are values.
- Replays are exact on one machine. Blood does not promise equal floats across CPUs.

## Next implementation step

Write the desktop `sack.Host` layer: window, input and a sprite renderer that consumes `Scene.draws2`, so
Swarm runs on screen unchanged.
