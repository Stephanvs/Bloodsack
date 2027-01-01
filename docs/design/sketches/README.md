# Sketches

Each folder here holds one or more Blood workspaces, except `ecs/`, whose code became the engine. None of it is engine code, and nothing here opens a window. Every platform backend is a stub.

| Sketch | What it is | Result with Blood 0.0.27 |
|---|---|---|
| [`limits/`](limits/) | Compiler prototypes for the language limits that shape the API | 8 tests pass |
| [`refusals/`](refusals/) | Nine small fixtures that the compiler must refuse, each with the expected message in `expect.txt` | All nine are refused as expected |
| [`ecs/`](ecs/) | The design the owner chose. An entity component system with components added and removed at run time, and a tool that prints the design. Its code moved to `engine/sack`, `examples/`, `tools/design`, and `engine/refusals`. The designer's rationale stays here | Its tests and its refusal cases now run from the repository root |
| [`rebuilt-scene/`](rebuilt-scene/) | A gameplay API where the game owns every position and describes the picture again each frame | 26 tests pass |
| [`retained-scene/`](retained-scene/) | A gameplay API where the engine owns a scene that persists and the game holds typed handles | 15 tests pass |

The two `*-scene` sketches are competing designs for the same API. Each contains the same reference game, Swarm, written against it. Decision 2 in [`engine-design.md`](../engine-design.md) compares them. The owner has since chosen an entity component system, which neither of them is. The `ecs` sketch was that design, with the same game, and it is now the engine. The two `*-scene` sketches stay as baselines for comparison.

## Where the two designs came from

Two designers worked from the same brief and did not see each other's work. The `rebuilt-scene` designer ran on Claude Opus 5.6. The `retained-scene` designer ran on `gpt-6.1-sol`. A third run on `gpt-6.1-sol` judged both. A planned third designer on Grok was not available.

The `ecs` sketch was written later by one designer on Claude Fable 5.2, after the owner chose that shape.

Each folder has the designer's own `RATIONALE.md`. It states the alternatives the designer rejected and the places where the designer thinks the API reads worst.

Three changes were made when the designs were copied here:

- In `rebuilt-scene`, the hooks `fixed` and `late` became `fixed_update` and `late_update`.
- In `retained-scene`, the namespace `bs` became `sack`.
- Both workspaces gained a compiler pin. It was `toolchain: "0.0.22"` then and is `toolchain: "0.0.30"` now. The result table records the earlier 0.0.27 verification.

Both sketches passed their tests again after those changes.

## Where the two games differ

The two versions of Swarm read one rule of the brief differently. While the player is invulnerable, `rebuilt-scene` leaves a touching enemy alive and `retained-scene` removes it. Each sketch's tests expect its own reading. Compare the two games for their shape, not line by line.

## Run them

Run one sketch from its folder:

```sh
blood check
blood test
```

Run everything from the repository root:

```sh
sh docs/design/verify.sh
```

The engine can print a game's design. Run `blood run design.main -- 30 0` from the repository root for Swarm's component table, its system table, one entity's view, and the state at step 30.

The engine, the `retained-scene` sketch, and two of the refusal fixtures depend on Blood's `math` package, which `blood` fetches from the Blood repository the first time.
