# Plain calls for a game's systems

Proposal only. This page changes no author derive or generated function.

A game declares its own `System` trait so the engine can lend each system just
the stores and resources that it needs. Today, deriving that trait on `drive`
makes `System_for_drive(mut w, mut cx)`. The function records the system, lends
its arguments, and runs it. The generated spelling is an implementation detail
that every author has to learn.

The proposed spelling is `run_drive(mut w, mut cx)`. The original `drive` still
means the function with its individual stores and resources. The prefix avoids
two different functions competing for that name. Nothing about the world's
fields, the borrow modes or the scheduler needs to change.

```blood
@deriver(sack.derive_wired)
pub trait System { fn run(mut w: World, mut cx: sack.Ctx) }

@derive(System)
fn drive(mut transform: sack.Store<sack.Transform2>,
         velocity: sack.Store<sack.Velocity2>, time: sack.Time) {
    sack.each2(mut transform, velocity) { _e, mut at, speed =>
        at.pos = at.pos.add(speed.linear.scale(time.dt))
    }
}

// Proposed generated call in the game's fixed_update:
// run_drive(mut w, mut cx)
```

The call would keep the same record as `System_for_drive`: the raw function's
qualified name and comment, its exact reads, writes, spawns and sent events, its
place in the hook, and its profiling span. The existing wired derive already
does the difficult work of finding those arguments and refusing a missing
store. This proposal changes only how it publishes that result.

Blood 0.0.27 already has `std.meta.DerivePlan.Items` for named definitions, in
addition to `Define`, which chooses `Trait_for_function`. The inspected
0.0.28 through 0.0.30 release notes and 0.0.30 meta sources require no newer naming
facility for this proposal. The derive could publish its existing body as one
named function instead of adding an alias and a second body. The engine's own
plain calls are a separate change and do not enable this proposal.

Before adoption, a small language witness must establish that an emitted
function reports a wrong argument and a missing `mut` at the author's call,
under its plain name. A collision with an existing `run_drive` must be a named
compiler refusal. If two traits derive runners for the same function, they
need distinct, explicit prefixes; one must never silently replace the other.
Private worlds must keep their current visibility, including the 0.0.29 rules
for private declarations in implementation heads.

The tests would compare the old and proposed records, inspector selection,
profiling spans, and refusal of a missing store. Compile time would be compared
on the same starter and warmed dependency cache. A pre-1.0 migration could
replace `System_for_drive` directly with `run_drive`; keeping both is not
necessary. The default name, any prefix option, and that migration need a
separate API decision before implementation.
