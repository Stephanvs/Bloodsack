# Why frame layers made the first build slow

This trial used Blood 0.0.27. Its provider evidence becomes expensive when each wrapping layer provides and needs several of the same services. The engine compounded that cost by using separate services for drawing, pipeline inventories and loading pictures.

The repair puts `list`, `run`, `prepare` and `draw_loading` in `render.Passes`. Other operations and game state are unchanged. Drawing-only layers use `..`; layers that also lend a Shelf or Easel explicitly forward missing operations. `docs/design/layer_edges.py` rejects new engine layers with multiple downward service edges, including edges hidden by a bundle. Four fixed backend exceptions are recorded by name and must disappear from the list when their pair disappears from the code.

## The small compiler case

This program has no engine dependency. Put it in a package named `tree_probe`, pinned to 0.0.27. Vary only the count of `Wrap` entries. The one-service control puts all three operations in `A` and changes every `B.b` and `C.c` call to `A.b` and `A.c`.

```blood
namespace tree_probe
pub service A { fn a(x: u64) -> u64; }
pub service B { fn b(x: u64) -> u64; }
pub service C { fn c(x: u64) -> u64; }
pub layer Bottom: A, B, C {
    fn a(x: u64) -> u64 { x + 1 }
    fn b(x: u64) -> u64 { x + 2 }
    fn c(x: u64) -> u64 { x + 3 }
}
pub layer Wrap(tag: u64): A, B, C needs { A, B, C } {
    fn a(x: u64) -> u64 { A.a(x) + tag }
    fn b(x: u64) -> u64 { B.b(x) + tag }
    fn c(x: u64) -> u64 { C.c(x) + tag }
}
fn work(x: u64) -> u64 needs { A, B, C } { A.a(x) + B.b(x) + C.c(x) }
pub fn main() -> u8 {
    provide { Bottom, Wrap(0), Wrap(1), Wrap(2), Wrap(3) } { work(7).to_u8() }
}
```

Fresh query stores and object caches, dev builds, one sample of each depth. CPU is measured for the owned process tree; each run has a two-minute cutoff. These diagnostic observations were made beside other work, with machine load recorded. They are evidence of growth, not a general build-time promise.

| Depth | Three services: instance-check aggregate | One service: instance-check aggregate | Three-service result |
| --- | ---: | ---: | --- |
| 4 | 0.0072 s | 0.0053 s | built |
| 6 | 0.0860 s | 0.0065 s | built |
| 8 | 4.1500 s | 0.0070 s | built |
| 10 | incomplete | 0.0094 s | refused `unsupported generics` after 85.28 Blood CPU seconds |
| 12 | incomplete | 0.0147 s | stopped at 120 s, 112.06 Blood CPU seconds, no clang |

Successful three-service cases use only 17, 23 and 29 instance-check passes. The one-service depth-12 control uses 41. These are compiler counters, not a count of unique specialised functions. The expensive cases spend their time inside Blood before clang starts. No compiler function names are available in these profiles, and this report does not assign names to raw stack addresses. The case has not been sent externally.

## Engine isolation

The unchanged starter with Dynamic and Outdoors, using a fixed dependency set, had a 107.33-second query wave and 145.97 seconds of instance-check aggregate. The mechanical one-service prototype reduced those to 8.97 and 13.88 seconds, with essentially the same counter: 16,504 versus 16,506 passes. Its build completed in 22.78 wall seconds, using existing native objects. Full Last light completed in 27.45 seconds, with an 11.07-second query wave; its original full-render build had stopped after ten minutes inside Blood. These prototype times are not cold-cache or quiet-machine comparisons.

Other experiments narrowed the cause:

- The largest generated shader byte constant, isolated in a package, built in 2.03 seconds. Shader source size did not explain minutes on one compiler core.
- Emptying the full game's draw hook or lending callback separately still reached the three-minute cutoff.
- Plain checking of the combined starter had a 19.39-second query wave; specialised dev building had 107.33 seconds.
- Flattening composite service rows without removing edges did not help. Narrowing unused startup/recovery rows helped somewhat but left the expensive rounds.
- Scalar forwarding probes through four layers stayed cheap. Even eight stateful two-service layers stayed cheap. Those negative results did not test the deeper three-service case.
- Stored callbacks cannot hide the services: 0.0.27 refuses both service-capturing `fn` fields and named `fn` values with `needs`. A pure function plus explicit data is accepted. No host redesign was needed for this repair.

## Validation and timing

The root `blood check` passed in 53.50 seconds (387.58 process-tree CPU seconds) on a warm shared cache, beside another compiler operation.

Current-source dev builds used separate empty caches and stores. Each includes dependency fetching and has a three-minute limit. These single observations were taken under changing shared load, so the wall times are not a paired speed comparison.

| Case | Wall | Whole tree CPU | Blood CPU | clang CPU | Linker CPU | Executable bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Untouched 3D starter | 67.24 s | 115.31 s | 76.86 s | 26.02 s | 0.30 s | 15,351,808 |
| Starter with Dynamic and Outdoors | 42.95 s | 144.30 s | 98.13 s | 31.67 s | 0.31 s | 18,610,176 |
| Full Last light | 47.99 s | 173.91 s | 124.17 s | 36.92 s | 0.27 s | 24,359,424 |

The 3D starter browser build completed in 64.92 seconds with cold compiled objects and fetched source receipts. It produced 4,655,973 wasm bytes and a 4,759,024-byte served folder. A genuinely empty cache first exposed a separate tool defect: metadata queries stopped before compiling because an official dependency receipt was missing. `blood pkg fetch` supplied the receipts in 13.27 seconds; it built no objects. A subsequent attempt caught an unmigrated generated caption template, now fixed. Thus the successful browser number is not a clean first-command measurement; automatic fetching needs a separate repair and fresh-cache proof.

The sack tool passed 153 tests, with one Linux-only skip. The ray example passed 18, including its CPU drawing and documentation checks. The new frame-forwarding regression, 12 inventory selections across the changed rendering packages, two desktop-loading tests, four browser-inventory checks, four compiler-free guard tests, and native migration-command checks passed. The migration-command test fails on the previous tool. The broad rendering-package test batch reached its three-minute cap without a final count and is not reported as passing; the coordinator runs the complete package round after joining. The inspector copy proof, 3D starter proof, package quick check, guide example, guide markers and generated API checks passed. The multi-command 3D proof needed a longer verification limit after its first three-minute cutoff. The coordinator declined a quiet interval because the improvement was already clear; exact paired timings remain for CI. Full repository verification remains pending CI; it was not run locally.

## Fixed backend exceptions

Four compile-only copies of the untouched 3D starter used the same dependency set, including Vulkan, fresh query stores and an existing native object cache. Each had a three-minute process-tree limit. One observation of each, in two overlapping pairs, was taken beside other work on a 16-core, 32-thread computer, with recorded machine use around 58 to 67 percent. No diagnostic executable was run.

| Backend stack | Query wave | Blood CPU | Whole tree CPU |
| --- | ---: | ---: | ---: |
| Protected Native | 11.36 s | 74.61 s | 88.78 s |
| Native without Careful and InTurn | 11.82 s | 79.19 s | 106.75 s |
| Protected Native with Vulkan Backend | 11.05 s | 85.39 s | 113.81 s |
| Protected Native with Vulkan Backend and Traced | 11.96 s | 88.20 s | 120.41 s |

These differences include implementation and reachability changes, so they do not isolate evidence-hashing cost. Removing the two protection layers gave no query-phase saving in this diagnostic. Vulkan and tracing added reachable work, without recreating the growing single-task rounds. There is no measured several-second query gain to justify merging `platform.Cards` into `gpu.Driver`. Careful, InTurn, Beside and Traced therefore remain the four exact guard exceptions, each appearing once below the author's layers.

No quiet interval was reserved: other work continues. The useful bound is that the first cold build of full Last light took under a minute beside other work, while its earlier full-render build did not finish within ten minutes. Exact paired timings remain for CI; neither these observations nor the table promise a time on another computer.

## First commands and missing packages

The follow-up repair handles the pinned compiler's structured `workspace_refused` answer for a missing official package receipt. It runs `blood pkg fetch`, using the same compiler, environment and working folder, then retries the original query once. Successful query output stays exact; fetched output does not enter its JSON. Unrelated errors and already-cached answers trigger no fetch. A failed fetch names the one recovery command and does not retry the query.

`tools/sack/first_commands.py` proves each command with its own empty cache and a pristine starter copy. The fixture is made once outside those caches, so making a project is not an earlier command in the tested copy. On Windows, `new`, offscreen `run` for two frames, plain `check`, `build --web`, `pack` and the default-time `shot` all passed as first commands. The web build's log confirms automatic fetching before compilation. A separate empty-cache web case with `BLOOD_OFFLINE=1` exited with 1 and named `blood pkg fetch`; it did not attempt an unbounded retry. Every case ran inside an owned process tree with a ten-minute verification limit, at most two at once.

Four fetch/retry regressions pass, three of which failed against the original no-fetch behavior. The complete sack tool suite now passes 157 tests, with the same Linux-only skip. The inspector copy proof passed in 135.46 seconds, the 3D starter proof in 459.34 seconds under the ten-minute verification limit, and the tool package quick check in 22.60 seconds. Guide markers, generated API and diff checks are clean. This repair changes no engine service or compiler pin. Full repository verification remains pending CI.
