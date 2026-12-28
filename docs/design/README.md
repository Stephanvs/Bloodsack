# Design documents

Bloodsack is in its design phase. These documents decide the shape of the engine before engine code exists.

| Document | What it is |
|---|---|
| [`engine-design.md`](engine-design.md) | The decisions, each with its options, what speaks for and against them, and a recommendation |
| [`sketches/`](sketches/) | Blood workspaces that type-check. They hold the compiler prototypes and three designs of the gameplay API, each with the same reference game written against it |
| [`api-ecs.md`](api-ecs.md) | Every public signature of the `ecs` sketch, generated from its source |
| [`api-rebuilt-scene.md`](api-rebuilt-scene.md) | Every public signature of the `rebuilt-scene` sketch, generated from its source |
| [`api-retained-scene.md`](api-retained-scene.md) | Every public signature of the `retained-scene` sketch, generated from its source |
| [`research/`](research/) | Raw research notes on Blood's platform, runtime, and build system, with file and line pointers |

To repeat every check, run `sh docs/design/verify.sh` from the repository root. It needs `blood` and `python3` on your `PATH`.
