# Last light after the first-ground repair

The next wait is water. In a new first-visit diagnostic, the usable title
appears at **6.002 s** normally and **7.944 s** with Edge's CPU throttled four
times. Both actual Play clicks produce complete game pictures. The earlier
three-pair median remains **4.562 s**; these two instrumented single visits
explain dependencies, and do not replace that startup comparison.

## Where this visit spends its time

All times start at navigation. These consecutive wall-clock intervals add up;
the overlapping pipeline durations below must not be added together.

| Interval | Normal | CPU ×4 simulation |
| --- | ---: | ---: |
| Document, device, WASM and host ready | 1.332 s | 2.130 s |
| Submit First through the horizon request | 0.222 s | 1.009 s |
| Horizon request outstanding | 4.125 s | 3.669 s |
| Last First completion to first complete game picture | 0.248 s | 1.064 s |
| First game picture to usable-title observation | 0.074 s | 0.073 s |
| **Usable title** | **6.002 s** | **7.944 s** |

Normal adapter/device creation occupies 0.072–0.865 s. The host then fetches
the 10,633,462-byte WASM at 0.867–0.999 s, instantiates it in 24 ms and opens
the game in 86 ms. Fetch currently follows device creation. Images are an
empty manifest. This is a local HTTP transfer, not a mobile network estimate.

The initial inventory starts 46 asynchronous pipelines, plus the small
synchronous loading-picture pipeline. Its last request is the sea horizon
at 1.554 s. The loading canvas arrives at 1.522 s and remains until the
complete game picture at 5.927 s. The first successful game frame starts
immediately after the last First completion and takes 178 ms synchronously.
That is separate from the preceding compiler wait.

| Initial pipeline | Normal request → completion | Outstanding duration |
| --- | --- | ---: |
| Sea horizon, `liquid_sea_horizon_fs` | 1.554 → 5.679 s | 4.125 s |
| Near sea, `liquid_sea_fs` | 1.553 → 4.403 s | 2.850 s |
| Pool surface, `liquid_fs`, first variant | 1.543 → 4.115 s | 2.572 s |
| Pool surface, second variant | 1.544 → 3.977 s | 2.433 s |
| Solid models, `solid_fs` | 1.391 → 3.119 s | 1.728 s |
| Mean ground, last variant | 1.540 → 2.293 s | 0.753 s |

The sea is in the first title picture, and both its near and horizon programs
are First. The mean ground has already finished. Full terrain, detailed sky
and effects continue later; this diagnostic stops at the usable title and
clicks Play without waiting for their catalogue. The old 17.915 s milestone
also required atmosphere, dynamic lighting, sea and effects, so it measured
more than the current usable-title milestone.

## What stands before three seconds

With this visit's 322 ms from the last First completion through title
observation, required programs would need to finish by about 2.678 s.
Removing only the horizon wait leaves the near sea finishing at 4.403 s,
then pool surfaces and solid models. They are overlapping work, not four
sequential delays. Water's browser compiler cost is the first investigation;
a faster horizon alone cannot establish a three-second title.

Device/WASM overlap and the first complete frame's CPU work are smaller
opportunities. Neither is measured here as an implemented speedup. Any
first-surface fallback must preserve the water silhouette, fog, shore and
transition, and belong in the engine rather than Last light.

## CPU simulation and input

The simulation calls CDP `Emulation.setCPUThrottlingRate({rate:4})` before
navigation. It retains the desktop GPU, driver caches, memory and local
network. Compiler/driver work is not uniformly slowed. Its shorter horizon
duration is ordinary single-visit variation, not a CPU-throttling speedup.
The first successful frame grows from 178 to 883 ms; game opening grows from
86 to 505 ms. This suggests longer loading and input stalls on slower CPUs,
but is **not a physical-phone measurement**.

The probe screenshots the title before clicking, so absolute click times
include that pause. Measured from the actual click: acceptance takes
170/399 ms, and GPU completion of that specific Play frame takes
240/742 ms, normal/simulated. Both have zero game, GPU or browser exceptions.
The [title](last-light-after-ground/cpu4-title.png) and
[Play picture](last-light-after-ground/cpu4.png) retain the simulated visit.

## Evidence and reproduction

[timeline.jsonl](last-light-after-ground/timeline.jsonl) retains each span,
picture, resource, CPU sample and long task as one event per line, plus
source/delivery/probe hashes and disjoint phase records. Both visits use
`57d7c4e4`, 1280×720/native quality and fresh muted hidden Edge profiles.
One `card.py 2` turn runs normal then simulated sequentially; system/driver
caches remain intact. Widget inspection every 100 ms adds diagnostic work.

Run `node tools/web/last-light-startup.mjs DELIVERY REGISTRY REPORT.json
--cold-only --title-only --click-play --cpu-throttle RATE` with RATE 1 and 4
inside that shared turn. Preserve each report before another run.

Handover checks passed: whole root `blood check`, all 196 render tests,
`python docs/api.py --check` and the shader stamp check. Full cross-platform
verification remains pending CI. This change adds diagnostics and evidence;
the sea repair follows separately.
