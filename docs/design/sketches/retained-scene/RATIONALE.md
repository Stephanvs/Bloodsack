# Rationale for the `retained-scene` sketch

> The designer's own argument for this sketch, written for the design comparison on 2026-12-28. It is edited only for the renames listed in [`../README.md`](../README.md) and for file paths. Its code samples are not checked by `verify.sh`. The comparison of the two designs is decision 2 in [`engine-design.md`](../../engine-design.md).

## Problem

Bloodsack must let a coding agent build a world once and write bulk gameplay rules,
while the engine owns scheduling and devices. Blood 0.0.22 has no imports or trait
objects, cannot store effectful/capturing callbacks, and cannot retain function
pointers in reload state. Mutable enum payload iteration also copies. A conventional
script hierarchy would put the language's weakest mechanisms on the hot path.

## Usage (caller's view)

The quickstart and Swarm were written before the engine definitions. They use
`impl sack.Game for State`, `w.scene.disc(..)`, and `sack.headless<State>(script)`.
Actual call sites are `set_velocity2(player, input.movement().scale(4.0))`,
`audio.play(hit)`, and `ui.label("Score ${g.score}")`. Compilation exposed the
need for literal field defaults, explicit trait qualification under multiple bounds,
and positional scalar arguments. Replacing Swarm's initial enemy/projectile
cross-product with a spatial query was the only structural usage revision.

## Shape

**Gameplay model and data.** One owned `Session<S>` contains `S`, `World`, clock
credit and output recording. A static `Game` trait supplies five hooks, with defaults
for every hook except creation. There is no runtime scheduler object. Homogeneous
game-owned vectors hold a handle plus gameplay-only fields; scene slots hold the
only transform, velocity and shape. This follows single-source-of-truth and
model-the-domain. To add a kind, add a struct, a vector in State, a collision group,
and a bulk loop in `fixed_update`; no component registry or object callback follows.

For 10,000 entities, the dominant update is a linear array walk plus O(1) handle
lookups. The scene reuses generational slots and walks its high-water slot array for
integration and drawing. The implemented uniform grid maps signed 2-unit cells to
reusable ID buckets. A first query after a transform change rebuilds it in O(N);
subsequent projectile queries touch cells covering both radii and filter by group.
Removed handles are skipped immediately, so removals need no rebuild. Cell then
slot order defines deterministic tie-breaking. Highly crowded cells still approach
O(projectiles * enemies), large-radius queries are expensive, and the snapshot
renderer copies the live scene. The 10,000-body test proves correctness, not a frame
budget. The data structure and query are present, rather than deferred to a cache.

**Subsystem access and depth.** A helper chain is
`fixed_update(mut State, mut sack.World)` ->
`resolve_hits(mut State, mut sack.World)` -> `Audio.play(mut Audio, Sound)`.
No `needs` propagates through game helpers. The world is an exclusive local borrow,
so gameplay requires no shared mutex. Only `run<S>() needs { sack.Platform }` touches
devices. The small public surface hides scheduling, generational reuse, spatial
invalidation, input edges, camera smoothing, sound draining and save-change
coalescing. Collision policy and game-owned-array compaction stay explicit.
This concentrates knowledge per boundary-discipline and interface-depth, at the
cost of giving helpers broad world authority. Public time values are conventionally
read-only snapshots; the prototype does not enforce that immutability.

**Hot reload.** `S: Storable` is required at construction; a test also proves the
entire `Session<swarm.State>` is structurally Storable. `swarm.ReloadState` owns one
session and `swarm.tick(mut ReloadState, move sack.Frame)` is the compiled monomorphic
entry. No closures, borrowed asset data, locks, GPU handles or native audio voices
are inside it. A compatible-image handoff can preserve scene identities, simulation
credit, input history, camera smoothing, game arrays and saves. Device resources
stay in the host and are re-resolved by logical asset path. This is a mapping to
Blood's low-level reload ABI, not a working reload coordinator. A host needs
`--export-rt`, reloadable image/state ABI checking, quiescence and schema policy.
Windows' reported dylib-link failure makes versioned serialize/restart/restore the
baseline. Storage's JSON codec is real; generic Session checkpoint serialization,
including math fields and generational slots, is still unimplemented. Merely marking
state Storable does not provide migration or serialization. No reload is claimed.

**Testing.** A movement test is a Script plus `headless<State>` and ordinary
assertions. A collision fixture uses `Session.new`, positions one actual enemy,
and plays eight frames. Exact session equality tests the state and recordings,
including the scheduler remainder and spatial buckets. The runner is serial, so
there is no task schedule to replay. A future state dump reads the owned session;
a screenshot renderer consumes the already-recorded `DrawFrame`. Snapshot codecs
and rasterization are separate future work, not presumed test tools. Fixed ticks
are exact rational time; float motion is only same-platform deterministic.

**Platform and dimensions.** A private console backend implements the public
`Platform` service's frame polling, draw submission, sound sink, save restore/store
and typed failures, then wires its layer at the root. Native GPU/audio/input handles
and SDK glue stay in that package, even when its stateful layer needs internal
synchronization. Game source has no OS branches. Assets use logical typed paths;
model decode/upload may be cached privately by the backend. 2D and 3D share scene
storage, session and lifecycle; distinct Object2/Object3 prevent cross-dimensional
calls. The prototype's 3D collision is a bounding-sphere query, not a solver.

**Namespace.** Game code types `sack` on engine calls, because Blood has no imports.
The package is named `sack` too, eliminating an aliasing trick. `math.Vec2` and
`math.Vec3` retain the first-party package's familiar names and implementation.

## Synthesis decision

See decision 2 in [`engine-design.md`](../../engine-design.md).

## Tradeoffs accepted

- We accept a static lifecycle trait and a root platform layer in exchange for
  compile-time dispatch, no stored callback graph and reloadable state.
- We accept explicit array compaction in exchange for game-owned homogeneous data.
  This is ugly spot one: `g.enemies.retain { e => w.scene.contains2(e.object) }`.
  A forgotten cleanup after gameplay removal becomes a loud stale-handle assertion.
- We accept a mutable scene borrow for a logically read-only spatial query in
  exchange for owning index invalidation inside the engine. Ugly spot two:
  `w.physics2.intersections(mut w.scene, b.object, ENEMIES)`.
- We accept a positional group number in exchange for a tiny shape constructor on
  this compiler. Ugly spot three: `w.scene.disc(position, 0.3, .Red, ENEMIES)`.
  The named constant avoids magic values, but groups lack a distinct nominal type.
- We accept a reference implementation with kinematic shapes and recording devices
  in exchange for executable API evidence before platform engineering. No native
  renderer, decoder, reload coordinator or persistence durability is claimed.

## Alternatives considered

**Ambient services everywhere.** Swarm could call `Scene.position2`,
`Physics.intersections`, and `Audio.play` without a World parameter, while
`resolve_hits(mut State) needs { Scene, Physics, Audio }` carries requirements down
its call tree. It hides parameter plumbing but exposes service provisioning and
cross-service state ownership. A stateful layer cannot capture local mutable scene
borrows; shared ownership would pull mutexes and lifetime wiring into an otherwise
serial game. Service dispatch itself is cheap, but that storage shape is not.

**Generic archetype ECS plus system registration.** Swarm could query
`(Enemy, Transform, Velocity)` and `(Projectile, Transform)` and enqueue removals
through a command buffer. It hides storage layouts and compaction but exposes
query borrowing rules, structural change barriers, scheduling and component
metadata. A credible implementation needs substantial compile-time generation on
the pinned compiler; stored function schedules must also live outside reload
state. Its interface hides less domain complexity per concept than plain arrays
for a few kinds. It may win for many dynamically composed kinds; Swarm does not
need that flexibility.

**One enum of script objects.** `Vec<Actor>` with Player/Enemy/Projectile variants
would match every object each tick. It makes state appear uniform while exposing
move/rebuild bookkeeping for every mutable payload on this compiler. It also mixes
unrelated data in the traversal. Homogeneous arrays avoid both costs.

## Open questions and risks

- Should the broad context eventually expose immutable time/input views, and should
  collision groups become nominal typed tokens before a public release?
- What versioned snapshot format and migration policy should the Windows restart
  fallback use for Session, rather than only for save data?
- What measured frame budget should replace this prototype's full scene snapshots,
  lazy grid rebuilds, and discrete overlaps, especially for dense swarms and 3D?
- Which additional keyboard/gamepad bindings, spatial audio and asset-loading errors
  belong in the first shipping surface rather than its backend implementation?

## Next implementation step

Implement a Windows platform layer that consumes the existing frame and sound
contracts, then build the versioned session checkpoint codec before promising hot reload.
