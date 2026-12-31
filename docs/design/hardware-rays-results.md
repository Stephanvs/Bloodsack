# Native hardware rays: path tracer gate

After rebasing onto `93e47c1d`, the RTX 3090 passed the final path gate on `street` at 1920 by 1080. The native Vulkan backend ran six software/hardware pairs, reversing their order in each pair. A sample is one whole fixed path per pixel, with 32 bounces and no camera jitter, after four warmup frames per process. The shared GPU lock covered the run. [Raw final samples](hardware-rays-street-final.json) retain the measured revision and order. The timing copy records `6f6bd898`; its production sources are identical to `630f5e2c`, which removes one test-only assertion change outside the program.

| Median GPU milliseconds | Software trees | Hardware queries |
|---|---:|---:|
| Path pass | 6.766080 | 2.797568 |
| Required steady scene update | 0.000080 | 0.000080 |
| Ray work, measured together | 6.766160 | 2.797648 |
| Whole frame | 17.980768 | 15.022512 |

Ray work gains **2.42x** and the whole frame gains **1.20x**, a 16.5% time reduction. First-frame wall time, including uploads and initial builds, was 138.372 versus 131.589 ms. The GPU clock API keeps the newest completed list alone, so the hardware build's separate earlier list is absent from the reported first scene time. Its recorded zero means unavailable, not free; new captures use `null` for that case. The [earlier prototype gate](hardware-rays-street.json) measured a 2.84x ray gain before the rebase and isolated submissions.

The paired 320 by 180 pictures use 64 measured fixed samples after the warmup. Relative RGB L1 differs by 0.00002488 and mean light by 0.00000444, within the existing 0.005 and 0.004 limits. A separate small Cornell comparison was also within those bounds. Native probes compare 900 rays against every triangle in three scenes with moving, bent, mirrored and removed things. A separate mixed solid/glass test checks material masks and an empty scene. Vulkan's validation layer was unavailable.

[Memory was captured separately](hardware-rays-memory.json) from clean `630f5e2c`, with tracing enabled and no timing claim. Shared corner and fact capacities are equal in both modes: 6,742,960 and 12,922,864 bytes. Software trees remain alongside hardware queries.

| Added hardware resources | Peak bytes |
|---|---:|
| 113 bottom-level structures | 6,864,256 |
| Top-level structure, capacity 8,192 | 2,471,040 |
| Structures together | 9,335,296 |
| Scratch buffers, including overlap while growing | 1,707,776 |
| Instance records, 110 placed things | 7,040 |

The largest individual build scratch requirement is 897,408 bytes. Peak Vulkan allocations, including host-visible memory and allocator slack, rise from 448 to 512 MiB: one extra 64 MiB block. The trace ledger closes every allocation. These are resource sizes and process allocation peaks, not the card's total memory use.

The adapter retains software trees for comparison and fallback. Injected scratch-allocation and build-submission failures on the simulated Vulkan backend leave the same picture's software scene usable, report one line, and release every resource. Tests deliberately putting builds back into the picture list fail both cases. Unchanged software frames keep the old capability-query fast path.

To repeat the gate, prepare a clean revision, then compare while holding the machine's exclusive GPU timing lock:

```sh
python engine/vulkan/hardware_paths.py prepare .scratch/native-paths
python engine/vulkan/hardware_paths.py compare .scratch/native-paths --out .scratch/path-results
```

For memory, prepare another copy with `--trace`, then run `python engine/vulkan/ray_memory.py .scratch/native-paths-traced --out .scratch/path-memory.json`. This accounts for driver-reported structures, scratch and instance buffers, and peak Vulkan allocations including allocator blocks and host-visible memory. Traced runs are refused for timing.

`light.Dynamic` still has its older scene and ray policy. The [separate shadow-scene experiment](hardware-shadows.md) passed its picture checks but failed both speed gates, so it remains on software.
