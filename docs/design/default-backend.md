# Default desktop backend: keep SDL for now

**Recommendation: not yet on Windows or Linux, including for 3D.** Keep native Vulkan available to games that ask for hardware rays, shader preparation and exact GPU clocks. The default has not changed. Its pictures on the tested hardware are convincing; universal startup, fallback and desktop behaviour are not established. The owner makes the default decision.

**Evidence.** The drawing matrix passes 487 checks per backend override, plus eight starter gameplay checks. Eight gallery pictures are byte-identical between native and SDL Vulkan on Windows hardware and Linux lavapipe. First-light's maximum same-driver RGB difference is 4 on Windows and 3 on Linux, with no pixels over 6. At 1080p, native and SDL Vulkan are identical for both starters and Harbour; street has 126 of 2,073,600 pixels over 6, maximum 63 and mean error 0.0189. The [evidence and samples](default-backend-evidence.md) report that exception and all limits.

**Cost.** Two ten-second runs per backend and scene on one RTX 3090 give these completed-frame medians, in milliseconds. Values average the two run medians; drawing is offscreen and waits after every frame. This is rendering cost, not displayed FPS or full game update time.

| 1920 by 1080 | SDL D3D12 | SDL Vulkan | Native Vulkan |
|---|---:|---:|---:|
| 2D starter | 0.302 | 0.274 | 0.188 |
| 3D starter | 1.345 | 1.371 | 1.095 |
| Street, 1,000 | 8.159 | 8.151 | 7.658 |
| Harbour | 1.837 | 1.754 | 1.588 |

Native reduces CPU recording, but memory is not neutral: the 2D fixture peaks at 309.0 MiB of WDDM GPU commitment versus 69.9 on SDL D3D12 and 194.6 on SDL Vulkan. That is allocation, not physical VRAM residency. The standalone 2D executable adds 399,872 bytes (4.59%). Startup, exact/estimated GPU times, worst frames and memory are in the evidence.

**Before changing the default, in order of player risk:**

1. Done: a Linux program starts without a Vulkan loader. A check on GitHub's Linux machine removes the library, and the program then says what is missing and ends normally; it passed on `e3f9373f`. SDL draws through Vulkan on Linux too, so nothing draws there without a loader.
2. Check initial graphics fallback on physical cards and visible desktops. Renderer, shader and first-resource failures now get one tested SDL handover; memory-only fixtures preserve the world and final picture. A refused full 64 MiB block retries the resource's aligned size once, but ordinary blocks remain cached and the pool's normal commitment is unchanged. Completed startup seals fallback, so an ordinary later drawing error remains an error. Adapter selection checks every adapter before ranking, tries SDL when only CPU/virtual Vulkan works, and keeps explicit software Vulkan usable in CI.
3. Exercise integrated, AMD and Intel cards and visible Windows, X11 and Wayland desktops: minimise/restore, focus/fullscreen, mixed DPI/refresh monitors, sleep/wake, overlays and capture. Existing evidence is hidden-window resize/vsync, offscreen pictures and injected losses. Output is SDR; an HDR-enabled desktop still needs checking.
4. Choose the public desktop bundle. `vulkan` depends on `platform`; adding the reverse dependency to make `platform.Native` carry it creates a cycle. Put the combined provider above them, or move their common interface below them. Preserve the workspace/FFI packaging route used by `sack add vulkan`.

**What the player sees.** With fallback allowed, a native-open, attachment or initial renderer/shader/resource refusal gives SDL one attempt and records the reason in `gpu_note()`. The initial scene is retried without another game update, save or sound. Memory-only fixtures establish that state and the final picture survive; invisible handover in a visible game still needs physical checking. Device loss retains the world but rebuilds graphics; native receives the first third of the default ten-second recovery budget before SDL, so the picture may pause for seconds. Explicit `--gpu vulkan`, `BLOODSACK_GPU=vulkan` or `or_sdl: false` retains the requested backend.

Linux: tested in CI on a software card, no real card, no window manager. The corrected Linux comparison passed in CI on `d4e2167e`. Detailed methods and lifecycle coverage are in [default-backend-evidence.md](default-backend-evidence.md).
