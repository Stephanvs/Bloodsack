> Raw research notes, written by a research agent on 2026-12-28 from the Blood repository at commit `a272ce95` (the v0.0.25 snapshot). They are unedited apart from removed local paths and replaced dashes. Nine of their claims were spot-checked against the source and held. File paths are relative to the Blood repository root. No builds or tests were run for these notes.

# Blood platform, GPU, and input grounding

Snapshot examined: the requested v0.0.25 source at commit `a272ce95e3f82947d0246e8a9d8460a6ff3cb5f8`, under `the Blood repository`. Date: 2026-12-28. All file pointers below are relative to that clone root, with one-based lines. This is read-only source research: no repository scripts, native builds, UI programs or tests were executed. No repository files were modified; only this output file was written.

Scope: windows, event/frame loops, input, rendering and directly supporting packages. Audio, application hot reload, general FFI/capability mechanisms, package/workspace design and compiler build-target coverage belong to the other explorer. Native boundaries are included only to explain these platform/rendering paths.

**Main finding:** Blood has a substantial retained 2D UI platform and real native GPU renderers, plus useful pure-Blood math/media packages. It does not yet provide an implemented, portable hardware GPU service for a Blood game renderer. `gpu.Gpu` now defines pipelines, buffers, compute and draw commands, but only a non-rasterizing simulator implements it. `ui.WindowHost` is a separate, fixed 2D rendering ABI. Confusing the two overstates the available engine foundation.

## Capability matrix

**exists** = implementation present in this snapshot, not tested here or production-certified. **partial** = restricted coverage, host-private/native extension, embedding requirement or incomplete parity. **missing** = no implemented application feature found. GPU-device cells mean the host creates a real device; none means an available native `gpu.Gpu` provider. Custom 3D/shader cells concern application extensions, not simply the toolkit compiling its own shaders. Offscreen cells include UI/internal targets, not necessarily general game render textures.

Abbreviated paths in cells: **mac** = `pkg/ui/mac/`; **lin** = `pkg/ui/linux/`; **win** = `pkg/ui/win/`; **web** = `pkg/ui/web/`; **ios** = `pkg/ui/ios/`; **and** = `pkg/ui/android/`. These prefixes expand to exact relative file paths.

| Capability | macOS | Linux Wayland/X11 | Windows | web/wasm | iOS | Android |
|---|---|---|---|---|---|---|
| Window / drawable host | exists, mac/shell_mac.m:2591 | exists, lin/shell_linux.c:974 | exists, win/shell_win.c:3780 | partial, DOM/canvas, web/js/host.js:837 | partial, UIKit embedding, ios/BloodViewController.m:224 | exists, NativeActivity/BloodView, and/host/native_activity.c:1015 |
| Continuous frame loop | exists, mac/shell_mac.m:2348 | exists, lin/shell_linux.c:1420 | exists, win/shell_win.c:4303 | exists, RAF, web/js/host.js:1004 | exists, ios/BloodViewController.m:281 | exists, Choreographer, and/host/native_activity.c:374 |
| Keyboard | exists, mac/shell_mac.m:3251 | exists, lin/shell_linux.c:730 | exists, win/shell_win.c:2516 | partial, UI keydown, web/js/host.js:1180 | partial, selected physical keys, ios/BloodViewController.m:476 | partial, UI mappings/text, and/host/native_activity.c:1962 |
| Mouse / absolute pointer | exists, mac/shell_mac.m:3390 | exists, lin/wayland_linux.c:815; x11_linux.c | exists, win/shell_win.c:2382 | partial, primary left pointer, web/js/host.js:1122 | missing dedicated mouse stream, touch host, ios/BloodViewController.m:388 | partial, pointer/scroll, and/host/native_activity.c:1634 |
| Relative mouse / pointer lock | missing, pkg/ui/view.blood:1735 | missing, lin/wayland_linux.c; x11_linux.c | missing, win/shell_win.c:2382 | missing, web/js/host.js:1117 | missing, ios/BloodViewController.m:388 | missing, and/host/native_activity.c:1674 |
| Touch contacts | missing, pkg/ui/window/core.blood:6 | missing dedicated touch stream, lin/wayland_linux.c | missing dedicated touch stream, win/shell_win.c | partial, primary pointer only, web/js/host.js:1122 | partial, one tracked finger, ios/BloodViewController.m:390 | partial, UI pointer/gestures, and/host/native_activity.c:1674 |
| Gamepad / controller | missing, pkg/ui/window/core.blood:6 | missing, pkg/ui/window/core.blood:6 | missing, pkg/ui/window/core.blood:6 | missing, web/js/host.js:1180 | missing, ios/BloodViewController.m:476 | partial, D-pad/A as keys, and/host/native_activity.c:1981 |
| Text input / IME | exists, mac/shell_mac.m:1724; :1824 | partial, compose; missing text-input-v3 bindings, lin/ui_linux.h:49 | exists, IMM32, win/shell_win.c:1630; :2676 | exists, DOM editor, web/js/editor.js:96; :148 | exists, UITextField, ios/BloodViewController.m:299; :460 | exists with native editor integration, and/editor.blood; java/org/bloodlang/ui/BloodEditor.java |
| GPU device, host-private | exists, Metal, mac/metal_mac.m:6003 | exists, wgpu/Vulkan, lin/wgpu_linux.c:811 | exists, D3D12, win/d3d12_win.c:552 | partial, WebGPU/fallback, web/js/render.js:863 | exists, shared Metal, ios/BloodViewController.m:272 | exists when registered, and/host/vulkan_android.c:608; android_renderer.h:92 |
| Custom 2D drawing | exists, pkg/ui/canvas.blood:217 | exists with parity limits, lin/shell_linux.c:2404 | exists, win/shell_win.c:5385 | partial, quads/strokes/labels, web/js/render.js:894 | exists for vector/text; image uploads absent, ios/BloodViewController.m:94 | exists, and/host/vulkan_android.c:2480 |
| Custom 3D pipelines / depth | partial, native C Metal post-pass, mac/ui_abi.h:32 | partial, native headless-only hook, lin/ui_linux.h:219 | missing public application path, depth disabled, win/d3d12_win.c:357 | missing Blood/stock host path, web/js/render.js:1359 | missing application pipeline path, ios/BloodViewController.m:94 | missing stock app pipeline path; renderer replacement only, and/host/android_renderer.h:32 |
| Custom shaders | partial, native hook/MSL generation, mac/ui_abi.h:33; pkg/shader/msl.blood:74 | partial, headless hook, lin/wgpu_linux.c:1549 | partial, replace toolkit HLSL, no new pipeline API, win/d3d12_win.c:2848 | partial, JS compiles fixed UI WGSL, no Blood submission API, web/js/render.js:874 | missing app shader binding, ios/BloodViewController.m:115 | missing app shader binding, fixed SPIR-V, and/host/vulkan_android.c:736 |
| Offscreen targets | exists for UI/readback, mac/metal_mac.m:5470; pkg/ui/window/shell.blood:904 | partial, headless only; windowed ENOSYS, lin/shell_linux.c:1853 | exists for UI target/readback, win/d3d12_win.c:842; pkg/ui/window/run.blood:33 | partial, intermediate canvases only, web/js/render.js:914 | partial, flag accepted, no app texture handle, ios/BloodViewController.m:102 | partial, internal cards; requested offscreen rejected, and/host/vulkan_android.c:1964; :2486 |
| Text rendering | exists, CoreText/Metal, mac/metal_mac.m:1 | exists, HB/FT/Fontconfig, lin/text_linux.c:1 | exists, DirectWrite, win/text_win.c:1 | exists, Canvas/DOM, web/js/host.js:837 | exists, shared Metal/CoreText, ios/BloodViewController.m:78 | exists, JNI shaping/atlases, and/host/text_android.c |
| Image decoding | exists, pkg/image/decode.blood:58 | exists, pkg/image/decode.blood:58 | exists, pkg/image/decode.blood:58 | exists at source level, pkg/image/decode.blood:58 | exists at source level, pkg/image/decode.blood:58 | exists at source level, pkg/image/decode.blood:58 |
| Fullscreen | exists, AppKit, mac/shell_mac.m:3894 | exists, xdg/EWMH, lin/wayland_linux.c:1612; x11_linux.c | exists, borderless monitor, win/shell_win.c:1770 | missing host requestFullscreen API, web/js/host.js | missing toggle, returns 0, ios/BloodViewController.m:92 | missing toggle, returns 0, and/host/native_activity.c:1402 |

Negative cells point to the narrow input/host implementation. Repository-wide searches also covered gamepad, joystick, XInput, GameController, IOHID/HID, DirectInput, SDL/SDL2/SDL3, evdev, /dev/input, navigator.getGamepads, pointer lock, raw input, WM_INPUT, relative-pointer protocols and XI_RawMotion. Matches were false positives, XKB keyboard terminology, shader-control JSON's joystick:false, or Android navigation. No controller device enumeration, analog axes/triggers, rumble, mapping database, hotplug or Steam Input was found. Android is a limited navigation exception.

Image-decoder cells mean pure-Blood source exists, not that every format was executed on every target here. Decoder availability also does not imply iOS/web host upload/display support.

## Components Found

### Platform/application/input

| Component | Definition / entry | Responsibility |
|---|---|---|
| ui.app.run | pkg/ui/app/runner.blood:2650 | Single standard desktop window with state/draw/update callbacks; exit 0 or open failure 2. |
| ui.app.Runner / WindowSlot | pkg/ui/app/runner.blood:2560; :22 | Caller-owned multi-window turn state machine; slots pair native Window with retained Session/Scene. |
| ui.app.Shell | pkg/ui/app/sinks.blood:46 | Per-turn window declarations and change/close/quit/timer/fd/immediate wakes. |
| WindowKind / WindowSpec / QuitPolicy | pkg/ui/app/spec.blood:78; :109; :58 | Logical-point geometry, standard/panel/HUD chrome and lifecycle, not game display modes. |
| ui.Window | pkg/ui/window/shell.blood:22 | Native opaque handle wrapper with UI encoder, presentation/resource state, fonts, images, cursor and polling. |
| ui.WindowHost | pkg/ui/host/abi.blood:390 | Extern blood_ui_* ABI for create/poll/fixed-2D-present; not a device/command encoder. |
| SurfaceMode | pkg/ui/host/abi.blood:45 | Standard, panel, overlay and real persistent GPU headless modes. |
| Scene / Session | pkg/ui/step.blood; app/runner.blood:22 | Retained declaration/layout/motion/interaction/application session state. |
| ShellCore | pkg/ui/window/core.blood:165 | Platform-independent frame planes, submit flags, texture ledger and common OS-event decoder. |
| HostEvent | pkg/ui/gpu/abi.blood:318 | 24-byte wire record: kind, mods, a, b, t_ns, with 1/16-point positions. |
| Input / KeyIn / InputKind / InputEvent | pkg/ui/step.blood:35; :83; pkg/ui/view.blood:1735; :1770 | UI-focused keys, absolute pointer, wheel/pan, text/composition/focus/timestamps. |
| InputDriver / begin_host_dispatch | pkg/ui/window/core.blood:791 | Hit/focus routing, callback probe draws and app messages; key-up is a separate dispatch path. |
| WindowInfo / DisplayMetrics | pkg/ui/window/core.blood:686; window/display.blood:15 | Window dimensions/focus/scale and display bounds/work/safe area; not full monitor-mode enumeration. |
| Native host table | pkg/ui/ui_host_table.h:26; :82 | Generational handles, in-flight borrows/deferred destruction; default limit 16 native windows. |
| ui.ios.Surface / ui.android.Surface / ui.web.Surface | pkg/ui/ios/surface.blood:19; android/android.blood:178; web/surface.blood:104 | Common UI scene/encoder driven by platform callbacks; not generic GPU swapchains. |
| ui.desktop | pkg/ui/desktop/README.md:3 | Optional dialogs/URLs/file reveal/clipboard/desktop integration sibling, not the event loop. |

### Rendering/support

| Component | Definition / entry | Responsibility |
|---|---|---|
| gpu.Gpu | pkg/gpu/service.blood:10 | General resource/encoder/pass contract; only Gpu.Sim implements it today (:5). |
| Linear GPU handles/descriptors | pkg/gpu/handles.blood:133; :156; :221; :259 | Ownership-checked resources/pipelines/passes; raw handle fields private to gpu. |
| Gpu.Sim | pkg/gpu/sim/sim.blood:41 | In-memory bytes/command validation/faults/fences/device-loss tests; no shader execution or rasterization. |
| RowLayout / LeaseTracker / FrameRing / LruIndex | pkg/gpu/layout.blood; lease.blood; ring.blood; cache.blood; README.md:22 | Hardware-independent alignment, pitch, exact-fence lifetime, bump allocation and cache primitives. |
| FrameBuffers / encode_gpu | pkg/ui/gpu/abi.blood:415; gpu/encode.blood:1941 | Typed UI instance planes and the sole retained-UI-to-instances encoder. |
| ui.engine.RenderQueue | pkg/ui/gpu/render_queue.blood:11 | External-image generations, pass-plan dependencies and native fence tokens, not hardware Gpu command dispatch. |
| ui.render_plan | pkg/ui/render_plan/contract.blood:12; :26; :91 | Pure ordered pass graph and lease validation, including Depth/Scene/Resolve tags; submit records resource use. |
| ui.canvas.Ctx | pkg/ui/canvas.blood:106 | Allocation-free local-space 2D strokes, curves, arcs, rings, colored triangles and drift. |
| UiMetal | pkg/ui/mac/metal_mac.m:6016 | Objective-C Metal UI renderer and CoreText glyph/icon atlases, also used on iOS. |
| Linux UiGpu | pkg/ui/linux/wgpu_linux.c:761 | C wgpu-native v29 renderer selecting Vulkan, plus HB/FT/Fontconfig text. |
| Windows UiGpu / WinShell | pkg/ui/win/d3d12_win.c; shell_win.c:3780 | C23 D3D12/DXGI/DirectComposition/Win32 renderer and DirectWrite text. |
| Browser renderer / shapePass | pkg/ui/web/js/render.js:863; :1359 | JavaScript WebGPU UI pipelines with Canvas 2D fallback; browser-side labels. |
| BloodAndroidRendererOps | pkg/ui/android/host/android_renderer.h:32 | Replaceable C renderer vtable; opt-in Vulkan 1.1 provider; unset registration is inert. |
| shader.Shader | pkg/shader/shader.blood:12 | WGSL source/schema/uniform packing, CPU reference evaluation and subset MSL emission; no GPU resources. |
| abi.Metal / Wgsl / Hlsl | pkg/abi/bridge_derive.blood:1; :13 | Memory-layout declaration generation; not Blood-to-GPU code compilation or API binding. |
| materials.MatSpec / MatSample | pkg/materials/spec.blood; README.md:3 | OpenPBR material data and seamless CPU recipe samples, not a PBR pipeline. |
| math | pkg/math/vec.blood; mat.blood; quat.blood; transform.blood; geom.blood | Pure f32 vectors/matrices/quaternions/transforms, camera projection and geometry helpers. |

## Flow

### Common desktop path and real-time loop feasibility

1. App provides ui.WindowHost and calls ui.app.run, or holds Runner and calls Runner.next itself. next explicitly advances one desktop turn; the application can own an outer loop. Older ui.run/Window.run_with helpers also exist (pkg/ui/app/runner.blood:2556, :2650; pkg/ui/window/run.blood:200, :268).
2. A turn declares Shell.window/window_with, reconciles windows, dispatches pre-shell messages, steps/presents scenes, reconciles wakes/timers/fds, polls, routes messages and reconciles again (runner.blood:2560-2643). Open chain is Window.open -> ShellCore.open_host -> WindowHost.open -> blood_ui_open (window/shell.blood:107; window/core.blood:229; host/abi.blood:397).
3. Draw declares retained nodes. UI phases produce layout, motion/paint and committed output; encode_gpu creates FrameBuffers. Window.flush_with_flags obtains a resource fence and invokes WindowHost.present_frame with specific quads/tris/icons/runs/text/strokes/images/clips (gpu/encode.blood:1941; window/shell.blood:1221-1259).
4. Window.poll takes an explicit wait_ms. Runner computes it from pending work, immediate wakes, timers and animation. Shell.frame sets .Now and compute_wait_ms returns 0; Shell.every sends repeating messages (app/sinks.blood:198, :253; app/runner.blood:1193). **An immediate wake is not an invalidation:** Shell.frame alone does not force a new draw. A game must advance state/send messages/invalidate or intentionally use lower-level polling/presentation.
5. Native active flags enable animation ticks and presentation provides backpressure. There is no ready fixed-update/variable-render game scheduler. Engine owns simulation accumulation, catch-up limit, interpolation and input-state snapshots; UI event timers and scanout pacing are not deterministic simulation ticks.
6. OS events become HostEvent. HostEvent.input decodes tick/resize/absolute pointer/wheel/key/text (window/core.blood:617); IME bytes travel separately into Preedit/Commit (:663, :695). begin_host_dispatch handles key-up/modifier events specially (:791). Scene focus/hit testing and View.on_input/shortcuts/fields then emit app messages. InputEvent carries local x/y, rect, modifiers and ns timestamp (view.blood:1770), not physical scancode/device/contact ID/axes. HostEvent.b can carry raw hardware release code, but high-level KeyIn is logical/UI-oriented.

### macOS: creation to presented frame

1. blood_ui_open allocates MacShell; standard windows use resizable NSWindow, panels/HUDs use NSPanel variants (pkg/ui/mac/shell_mac.m:2591, :2696-2725). It installs a Metal-backed view, reads backingScaleFactor and creates UiMetal (:2804-2806). AppKit window operations belong on the main thread.
2. ui_metal_create selects the lone built-in Apple Silicon GPU cheaply or MTLCreateSystemDefaultDevice, builds queue/UI pipelines/atlases, and attaches CAMetalLayer (metal_mac.m:6003, :6016). Layer is BGRA8 sRGB, initially framebufferOnly, sets contentsScale/drawableSize and allows three drawables (:6077-6091).
3. Blood owns the outer pull loop; shell pumps AppKit manually using nextEventMatchingMask/sendEvent rather than [NSApp run] (shell_mac.m:2100, :3211, :3251, :3603). AppKit mouse/keyboard events become inbox records; NSTextInputClient insertText/setMarkedText implement commit/preedit (:1724, :1824). Left/right/middle and scroll phases exist, without raw-relative pointing.
4. Per-window CADisplayLink starts paused, joins common run-loop modes, and requests an 80-120 Hz range/preferred 120 (:2824-2835). onDisplayLink produces timestamped EV_TICK using targetTimestamp (:2348-2365). present_frame active bit arms/disarms it (:3769-3775). Static UI sleeps; preferred rate is an OS hint, not a cross-platform FPS guarantee.
5. blood_ui_present_frame invokes ui_metal_render_frame; fixed UI passes encode into command buffers and presentDrawable (shell_mac.m:3839; metal_mac.m:7241, :7462). UI instance slices are borrowed only for the call (shell_mac.m:3752). Live resize can synchronously re-enter Blood relayout code.
6. Native AppKit fullscreen and failure/transition handling exist (:3894). Screen queries/backing scale produce display-at-pointer and window display metrics (:4184, :4220). No common monitor enumeration, video-mode/resolution/refresh-selection API was found.
7. Native C-only blood_mac_set_post_pass can receive borrowed Metal device/command buffer/target texture (pkg/ui/mac/ui_abi.h:32-35; metal_mac.m:6454). An app could create its own native pipeline/depth texture and encode 3D there, but there is no existing Blood gpu.Gpu provider or public general pipeline wrapper.

### Linux / SteamOS: creation to presented frame

1. blood_ui_open -> blood_linux_open_kind allocates LinuxShell. It tries Wayland when WAYLAND_DISPLAY is set, then X11 if DISPLAY exists and Wayland fails (pkg/ui/linux/shell_linux.c:974, :1054-1056). GPU-headless mode separately calls ui_gpu_create(NULL,...) (:1036-1050). Builds without headers can compile stub paths that cannot open/render a real window (ui_linux.h:54; shell_linux.c:977).
2. Wayland binds registry/compositor/seat/outputs, creates wl_surface and xdg-shell top-levels, optionally wlr-layer-shell for panels/HUDs (wayland_linux.c:1214, :1308, :1400; linux/AGENTS.md). Without layer-shell, compositor controls placement/stacking. X11 is XCB/EWMH, with optional RandR (x11_linux.c:1).
3. UiSurface describes a Wayland display/surface or XCB connection/window. ui_gpu_create creates WGPU instance/surface, requests Vulkan adapter, device and queue, then fixed UI pipelines/text (wgpu_linux.c:761-885). backendType is explicitly Vulkan (:812), surface mode FIFO (:481). This is wgpu-native's C API over Vulkan, not OpenGL or a general dynamic backend selector.
4. Wayland/X11 events and xkbcommon keyboard/compose fill HostEvent. blood_linux_poll pumps/waits on native fds with bounded timeouts. Active animation uses TICK_NS = 8,333,333 (~120 Hz; shell_linux.h:60; shell_linux.c:1420-1467); that is not proof of actual 120 Hz scanout.
5. Wayland additionally requests frame callbacks and waits/skips until frame_done permits present (wayland_linux.c:1517, :1548; shell_linux.c:1877-1881). Renderer encodes fixed instanced 2D work, calls wgpuQueueSubmit then wgpuSurfacePresent (wgpu_linux.c:1547-1573). FIFO and compositor ultimately pace delivery.
6. Wayland follows integer output scales, choosing sharpest entered output (wayland_linux.c:945-952). X11 has scale handling and optional RandR metrics. UI logical scale is separate from backing scale. Fullscreen is xdg set/unset or EWMH (wayland_linux.c:1612). Full display/mode selection is absent.
7. Full compositor IME is not stock-ready: text-input-v3 code is guarded by __has_include but the generated protocol files are absent (ui_linux.h:49-52; linux/AGENTS.md traps). xkb Unicode/compose works; it is not equivalent to full Wayland IME. “evdev” search matches keyboard keymap/fallback code.
8. Headless UiGpu allocates renderable/copyable/sampleable offscreen color texture (wgpu_linux.c:449-459). Windowed PRESENT_OFFSCREEN explicitly returns ENOSYS (shell_linux.c:1853-1858).
9. Native blood_linux_post_next exposes borrowed device/encoder/target to a one-shot callback, but ui_gpu_post_next checks g->headless (ui_linux.h:219-224; wgpu_linux.c:357-361, :1549-1554). It is not a live-window 3D integration point.
10. SteamOS can plausibly reuse generic Linux/Vulkan/Wayland/X11, but no SteamOS-specific layer, Steam Input or actual SteamOS validation was found. Do not equate Linux implementation with tested SteamOS support.

### Windows: creation to presented frame

1. Same Blood Runner/WindowHost path calls blood_ui_open; WinShell records owning thread, locks/state/wake event/geometry (pkg/ui/win/shell_win.c:3780-3821). Headless creates GPU without HWND/COM apartment; windowed initializes STA COM and init_windowed_surface (:3846-3862). Close/window operations retain owner-thread restrictions (:3910).
2. init_windowed_surface creates HWND with CreateWindowExW, prefers DirectComposition+D3D12 and falls back to opaque HWND swapchain (shell_win.c:3121, :3206-3251). Surface failure returns 0; native handle is generational (:3876).
3. D3D12 enumerates minimum-power DXGI adapters before feature-level 11_0 device creation, with WARP fallback (d3d12_win.c:552-586). Host owns queue, buffers/textures/descriptors/command lists and fixed UI PSOs. UI pipeline disables depth/stencil (:354-358). Shader assets are HLSL/embedded DXIL, not wgpu-native or SDL.
4. DXGI flip-discard swapchain is for composition or HWND. It requests frame-latency waitable-object support, sets maximum latency and acquires kernel wait handle, falling back if unavailable (d3d12_win.c:1289, :1361-1402). Present uses interval one, Present(...,1,0) (:4170). No public tearing/VSync-off/present-mode setting was found.
5. poll_internal pumps Win32 and can block in MsgWaitForMultipleObjectsEx on messages, wake events, own/sibling swapchain latency handles and high-resolution waitable timer (shell_win.c:4266, :4304, :4336, :4386, :4403). Frame readiness/deadline emits EV_TICK (:4432-4435). This can run continuously and sleep/backpressure efficiently.
6. blood_win_wndproc translates WM_MOUSEMOVE/button/wheel; KEYDOWN/SYSKEYDOWN, KEYUP/SYSKEYUP, CHAR/UNICODE; IMM32 composition into HostEvent (shell_win.c:1942, :2382, :2476, :2516, :2594, :2621, :2676). Common Blood dispatch handles UI/app messages. No raw mouse registration/WM_INPUT, native touch stream, XInput or controller enumeration was found.
7. blood_ui_present_frame lowers UI data and calls ui_gpu_render, then updates DirectComposition (shell_win.c:5385, :5483-5505). It does not submit gpu.Gpu commands. Offscreen/readback/screenshot are for its UI target.
8. Per-monitor V2 DPI / WM_DPICHANGED maintain scale/size (shell_win.c:2247, :3144). Fullscreen strips WS_OVERLAPPEDWINDOW and resizes to nearest MonitorFromWindow bounds, then restores placement (:1770-1802); bare F11 triggers it (:2542). This is borderless window fullscreen, not DXGI exclusive display-mode switching.
9. C blood_win_hwnd_for_host retrieves live HWND (pkg/ui/win/ui_win.h:298-300; shell_win.c:3473). It exposes no D3D12 device/queue/encoder. No Mac-like custom render post-pass was found. Attaching an engine swapchain needs deliberate ownership/integration work.
10. docs/windows-bootstrap.md:3-10 explicitly calls x64 experimental. It reports compiler/bootstrap/new-program CI validation on 22 December 2026, but **UI/full suites/C ABI proofs last passed on an earlier compiler and had not been rerun after the store rewrite**. Clang 16+, lld-link, MSVC desktop tools and Windows SDK are prerequisites (:18-23). Source is substantial; present validation is qualified.

### Browser, iOS and Android ownership

- **Browser:** ui.web.Surface steps hostless Scene/Window and exports a growable 12-plane snapshot (pkg/ui/web/surface.blood:104, :524, :969). JS openWindow reads wasm memory/plane exports (web/js/window.js:128, :259). host.js owns DOM input and RAF/deadline timers (:1004-1008), handles devicePixelRatio resize (:1038). renderer obtains WebGPU adapter/device/context or Canvas 2D (render.js:863, :1048); no WebGL backend found. Stock renderer consumes quads/strokes/runs; serialized triangle/icon/image/glyph planes are not all rendered. JS owns device, so 3D needs host JS extension/replacement and a wasm command bridge.
- **iOS:** UIKit embeds BloodSurface, shared UiMetal/CAMetalLayer, CADisplayLink; forwards events synchronously to app-exported blood_ios_event (BloodViewController.m:224, :281, :351-361). Returned requests pause/unpause link; Surface.requests derives WantsFrame from Scene work (surface.blood:522). Touch tracks one finger and translates drag/scroll (:388). Hidden UITextField owns text/IME; explicit hardware-key handling covers Escape/Tab/Enter (:476). Image path logs “image uploads unavailable” (:104); fullscreen toggle returns 0 (:92).
- **Android NativeActivity:** NDK host owns ALooper, AInputQueue, AChoreographer, native-window lifecycle, snapshots and synchronous Blood event bridge (native_activity.c:83-94, :374, :2025). Renderer vtable must be registered; unset draws/text are inert (android_renderer.h:3-10, :92). Opt-in bootstrap_android.c registers Vulkan. Backend dynamically loads libvulkan, creates Android surface/device, uses FIFO (vulkan_android.c:608, :616, :1121, :2232).
- **Android BloodView:** separate Java embedding owns render thread, Choreographer/FrameTimeline, native editor/IME/accessibility and refresh voting (pkg/ui/android/README.md:27-91). Scene.set_frame_rate and Surface.view_requests forward rate hints; these are not a portable desktop game present-mode API. NativeActivity maps D-pad and A to arrows/Enter without analog controller state (native_activity.c:1981-1995). Fullscreen toggle ABI remains a stub.

## What a game engine can reuse as is

Signatures below quote source; namespaces are in the surrounding text. Their presence does not remove platform caveats above.

### Desktop shell and scheduling

ui, pkg/ui/window/shell.blood:107, :280, :1274, :821, :860, :904, :912, :924:

~~~blood
pub fn Window.open(w: f32, h: f32, title: str, theme: ui.tokens.Theme, mode: ui.SurfaceMode) -> ui.Window needs { ui.WindowHost }
pub fn Window.poll(sh: ui.Window, wait_ms: u64, mut ev: [ui.engine.HostEvent]) -> u64 needs { ui.WindowHost }
pub fn Window.flush(mut sh: ui.Window, text_bytes: [u8], kind: ui.engine.FrameKind, active: bool) -> u64 needs { ui.WindowHost }
pub fn Window.font(mut sh: ui.Window, face: u8, spec: str, weight: u8) -> bool needs { ui.WindowHost }
pub fn Window.upload_image(mut sh: ui.Window, rgba: [u8], w: u64, h: u64) -> ui.ImageId needs { ui.WindowHost }
pub fn Window.read_pixels(sh: ui.Window, mut dst: [u8]) -> u64 needs { ui.WindowHost }
pub fn Window.display_at_pointer(sh: ui.Window) -> Option<ui.DisplayMetrics> needs { ui.WindowHost }
pub fn Window.window_display(sh: ui.Window) -> Option<ui.DisplayMetrics> needs { ui.WindowHost }
~~~

ui.app, pkg/ui/app/runner.blood:2650, :2560; app/sinks.blood:198, :253:

~~~blood
pub fn run<S, Msg: std.Clone + std.Storable>(
    title: str, w: f32, h: f32, move state: S,
    draw: |S, mut ui.View<Msg>| -> (),
    on: |mut S, move Msg, mut ui.Cmds<Msg>| -> (),
) -> u8 from {} needs { ui.WindowHost }

pub fn Runner.next<WinId: std.Copy + std.Eq + std.Storable, S: std.Storable, Msg: std.Clone + std.Storable>(
    mut r: ui.app.Runner<WinId, Msg>, mut state: S,
    shell: |S, mut ui.app.Shell<WinId, Msg>| -> (),
    draw: |WinId, S, mut ui.View<Msg>| -> (),
    update: |mut S, move Msg, mut ui.Cmds<Msg>| -> (),
) -> bool from {} needs { ui.WindowHost }

pub fn Shell.every<WinId, Msg>(mut sh: ui.app.Shell<WinId, Msg>, name: str, duration: std.time.Duration, move msg: Msg)
pub fn Shell.frame<WinId, Msg>(mut sh: ui.app.Shell<WinId, Msg>)
~~~

Useful now for editor/debug UI, overlays and basic 2D games. Prefer public Canvas/View API; docs/guide/ui.md:49 explicitly discourages writing Window.core.fb directly, even though its internals are visible.

### 2D drawing, input, text and images

ui, pkg/ui/view.blood:3107, :1482, :1960; pkg/ui/window/surface.blood:338:

~~~blood
pub fn View.canvas<Msg>(
    mut v: ui.View<Msg>, key: str, size: ui.Size,
    paint: |mut ui.canvas.Ctx, ui.Time| -> (),
)
pub fn View.tris<Msg>(mut v: ui.View<Msg>, tris: [ui.engine.TriInst])
pub fn View.text<Msg>(mut v: ui.View<Msg>, key: str, text: str, style: ui.StyleId)
pub fn View.on_input<Msg>(mut v: ui.View<Msg>, send: |move ui.InputEvent| -> ui.Reply<Msg>)
~~~

ui.canvas, pkg/ui/canvas.blood:217, :320, :514:

~~~blood
pub fn Ctx.tri(mut c: ui.canvas.Ctx, a: ui.canvas.Pt, b: ui.canvas.Pt, p: ui.canvas.Pt, ink_a: ui.Color, ink_b: ui.Color, ink_c: ui.Color, flags: u32)
pub fn Ctx.line(mut c: ui.canvas.Ctx, a: ui.canvas.Pt, b: ui.canvas.Pt, st: ui.canvas.StrokeStyle)
pub fn Ctx.arc(mut c: ui.canvas.Ctx, center: ui.canvas.Pt, radius: f32, a0_rad: f32, a1_rad: f32, st: ui.canvas.StrokeStyle)
~~~

Canvas handles lines, quadratic/cubic Beziers, arcs/rings/pulses and Gouraud/solid triangles. Per canvas storage is **256 strokes, 128 triangles**, extras dropped/counted (canvas.blood:115-126, :205, :216); View.tris avoids that canvas triangle cap (view.blood:3103-3105). Triangles remain 2D colored positions, not perspective/depth/textured 3D. Stroke Drift can animate without rerunning painter (view.blood:3101). on_input drag capture routes absolute pointer outside a node; it is not OS pointer lock.

Text is already substantial: shaping, measurement, font registration and cached GPU atlases. macOS/iOS uses CoreText with monochrome/color atlases (metal_mac.m:1, :555); Linux HB/FT/Fontconfig grayscale bitmaps (text_linux.c:342, :455); Windows DirectWrite shaping with grayscale and optional ClearType paths (text_win.c:960, :1143, :1255). Icon/color emoji parity differs. Window.font_features is unsupported on Linux/Windows (pkg/ui/ui_host_abi.h:261). Reuse as UI overlay now; exposing its atlas textures inside an independent 3D renderer needs a bridge.

image, pkg/image/decode.blood:58, :67; package.blood:1:

~~~blood
pub fn decode(bytes: [u8], caps: Caps) -> Image fails { Error }
pub fn decode_into(bytes: [u8], caps: Caps, mut out: Vec<u8>) -> Header fails { Error }
~~~

Pure Blood, no native decoder. PNG, JPEG including progressive, GIF, WebP VP8/VP8L, BMP, QOI, PPM decode to tightly packed straight RGBA8. GIF can be iterated; normal GIF/WebP decode chooses first image. Encoders/resizing/resampling/normalization/budgets exist. No automatic EXIF rotation, gamma or ICC conversion (pkg/image/README.md:3-38). Decoder output still needs renderer upload; CPU codecs are not a compressed-GPU-texture pipeline.

### Math, motion, deterministic time, procedural content, color

math has Vec2/3/4 (8/12/16B), Mat3/4 (36/64B), Quat (16B), affine Transform (48B), Aabb, Ray and closest-segment geometry. Pure Blood, allocation-free f32, tightly packed @repr(C) (pkg/math/README.md; vec.blood:21, :143, :331; mat.blood:135, :512; quat.blood:43; transform.blood:11; geom.blood:38, :121).

No arithmetic operator overloading: .add/.sub, scalar .scale(s), componentwise vector .mul(rhs); matrix/quaternion/transform .mul composes right argument first. Column-major/right-handed (+X right,+Y up,-Z forward), radians. Packed 12B Vec3 is not automatically aligned like a GPU float3; explicitly design shader layouts.

~~~blood
// math, pkg/math/vec.blood:159, :171, :185, :195
pub fn Vec3.new(x: f32, y: f32, z: f32) -> Vec3
pub fn Vec3.add(a: Vec3, b: Vec3) -> Vec3
pub fn Vec3.scale(a: Vec3, s: f32) -> Vec3
pub fn Vec3.cross(a: Vec3, b: Vec3) -> Vec3
// pkg/math/mat.blood:647, :1041, :1060, :1098
pub fn Mat4.mul(a: Mat4, b: Mat4) -> Mat4
pub fn Mat4.look_at_rh(eye: Vec3, center: Vec3, up: Vec3) -> Mat4
pub fn Mat4.perspective_rh_zo(fov_y_rad: f32, aspect: f32, z_near: f32, z_far: f32) -> Mat4
pub fn Mat4.perspective_infinite_reverse_rh(fov_y_rad: f32, aspect: f32, z_near: f32) -> Mat4
// pkg/math/quat.blood:251, :291
pub fn Quat.integrate(q: Quat, omega: Vec3, dt: f32) -> Quat
pub fn Quat.slerp(a: Quat, b: Quat, t: f32) -> Quat
// pkg/math/transform.blood:82, :111
pub fn Transform.from_scale_rotation_translation(scale: Vec3, rotation: Quat, translation: Vec3) -> Transform
pub fn Transform.transform_point3(t: Transform, p: Vec3) -> Vec3
~~~

Both [0,1] and [-1,1] depth projections plus reverse-Z infinite projection exist, as do stable normalization/optional inverses. Engine still handles backend viewport/Y conventions and camera integration.

- motion: closed-form springs/all damping regimes, retarget from position/velocity, easing/paths (pkg/motion/motion.blood:11, spring.blood:145, ease.blood:242, flow.blood); not skeletal animation.
- timeline: exact nanosecond/rational frame conversions, shutter/edit/source clocks (pkg/timeline/time.blood:179, :295; README.md); not OS pacing.
- noise: seeded value/Perlin/simplex/Worley/fBm/warp/curl, analytic derivatives and periodic variants (pkg/noise/noise.blood:32, :282; fractal.blood:95); pure allocation-free.
- color: linear/premultiplied conversion, transfer functions/primaries/HDR math, grading, curves and cube LUTs (pkg/color/color.blood:10, :107, :125; README.md).
- materials: twenty SI-unit OpenPBR specs and seamless CPU surface recipes, no renderer/GPU imports (pkg/materials/README.md:3; spec.blood:205, :232, :262).

~~~blood
// motion, pkg/motion/spring.blood:187; motion.blood:62
pub fn sample(s: Spring, x0: f32, v0: f32, target: f32, t: f32) -> Pose
pub fn advance(mut m: Value, s: Spring, dt: f32, eps: f32) -> bool
// timeline, pkg/timeline/time.blood:295
pub fn frame_to_ns(frame: u64, fps: Fps) -> u64
// noise, pkg/noise/noise.blood:282
pub fn Noise.perlin3(n: Noise, x: f32, y: f32, z: f32) -> Sample
// materials, pkg/materials/spec.blood:205
pub fn eval_recipe(recipe: RecipeId, x_m: f32, y_m: f32, seed: u32) -> MatSample
// color, pkg/color/color.blood:298, :309
pub fn from_rgba_u32(bits: u32) -> Rgba
pub fn to_rgba_u32(c: Rgba) -> u32
~~~

### Shader/source and GPU-data utilities

shader signatures: pkg/shader/shader.blood:130, :25, :188; msl.blood:74; schema.blood:545, :564.

~~~blood
pub fn load_source(id: str, source: str) -> Shader fails { Error }
pub fn Shader.wgsl(sh: Shader) -> view str from { sh }
pub fn Shader.msl(sh: Shader) -> str fails { Error }
pub fn Shader.render_cpu(sh: Shader, vals: Vec<V>, w: u64, h: u64, time: f32, mut out: Vec<u8>) fails { Error }
pub fn pack_params(s: Schema, vals: [V]) -> Vec<u8> requires vals.len() == s.params.len() && schema_layout_ok(s)
pub fn pack_frame(fr: [V]) -> Vec<u8> requires fr.len() == FRAME_FIELDS.len()
~~~

This handles procedural fullscreen fragment effects with WGSL shade(uv,px), reflected Params controls, packed uniforms, CPU reference rendering and subset MSL emission. CPU subset supports scalar/vector types/math/control flow, not matrices, arrays, pointers, textures or arbitrary structs (pkg/shader/README.md:107). Output has fullscreen-triangle shader_vs/shader_fs, not general 3D vertex/material/compute programs. load_module can retain GPU-only source outside CPU subset (shader.blood:114); Shader.msl refuses GpuOnly (msl.blood:73-75). It is not a universal WGSL-to-MSL compiler; no HLSL/SPIR-V emitter here. GPU compilation remains external host work. Bounded source/loops also constrain procedural effects (shader.blood:39; README.md:58).

abi, pkg/abi/bridge_derive.blood:13-19:

~~~blood
@deriver(abi.derive_metal) pub trait Metal { fn metal_decl(probe: Option<Self>) -> str }
@deriver(abi.derive_wgsl) pub trait Wgsl { fn wgsl_decl(probe: Option<Self>) -> str }
@deriver(abi.derive_hlsl) pub trait Hlsl { fn hlsl_decl(probe: Option<Self>) -> str }
~~~

@derive(abi.Metal) generates data declaration/layout assertions, not compiled Blood shader code or a device/pipeline. UI uses it for shared packed SIMD records (pkg/ui/gpu/abi.blood:332).

### General GPU contract and reusable bookkeeping

pkg/gpu/service.blood:14-68 defines real API shapes, including:

~~~blood
fn create_buffer(desc: BufferDesc) -> Buffer fails { Error }
fn create_texture(desc: TextureDesc) -> Texture fails { Error }
fn compile_shader(format: ShaderFormat, bytes: [u8]) -> Shader fails { Error }
fn create_compute_pipeline(shader: Shader, entry: str) -> ComputePipeline fails { Error }
fn create_render_pipeline(shader: Shader, vs_entry: str, fs_entry: str, desc: RenderPipelineDesc) -> Pipeline fails { Error }
fn begin_encoder() -> Encoder fails { Error }
fn begin_render(move e: Encoder, target: Texture, load: LoadOp, store: StoreOp, clear: ClearColor) -> RenderPass fails { Error }
fn set_vertex_buffer(mut p: RenderPass, slot: u32, b: Buffer, offset: u64, size: u64) fails { Error }
fn set_index_buffer(mut p: RenderPass, b: Buffer, format: IndexFormat, offset: u64, size: u64) fails { Error }
fn draw_indexed(mut p: RenderPass, indices: u32, instances: u32, first_index: u32, base_vertex: i32, first_instance: u32) fails { Error }
fn dispatch(mut p: ComputePass, x: u32, y: u32, z: u32) fails { Error }
fn submit(move cmd: CommandBuffer) -> Fence fails { Error }
~~~

Only provide { gpu.Gpu.Sim } supplies them in this snapshot. No live device/swapchain provider, UI integration or raw-handle bridge exists; service.blood:5-7 explicitly says the native bridge belongs alongside the first backend. ShaderFormat declares WGSL/MSL/SPIR-V/metallib/DXIL (handles.blood:106), not compilers. TextureDesc has 2D/mips/samples; RenderPipelineDesc has depth fields (:156, :221). But begin_render accepts one color target, **no depth attachment or resolve target**. Sim set_render_pipeline rejects any depth_format.Some (sim/sim.blood:399); sim_begin_render rejects depth-format target (sim/ops.blood:201). Simulator does not rasterize clears/draws or execute shader code (README.md:8).

Drop-in lower-level pieces are RowLayout/alignment, FrameRing, exact-fence LeaseTracker, cache primitives and Sim/tape tests. ui.render_plan validates Depth/Scene/Resolve relationships, but submit calls record_submission (contract.blood:91), not native rendering. UI RenderQueue connects its own native fence tokens to tracking. Neither gives working application depth rendering.

## What a game engine would have to build itself

| Gap | Realistic path |
|---|---|
| Portable hardware device/queue/surface/general pipelines | Implement native providers for an expanded gpu.Gpu plus a window-surface/presentation port, or engine-owned abstraction. Blood can own descriptors/lifetimes/engine logic. Bind Metal/D3D12/Vulkan, or integrate a C library such as wgpu-native. Cross-desktop wgpu-native is an architectural option, not something Blood already ships. |
| Depth-capable 3D passes | Expand attachments/load-store/depth clear/MSAA resolve plus vertex layouts/samplers/texture views, then hardware backend and meaningful tests. Current no-depth begin_render and simulator refusal are contract gaps, not just missing bindings. |
| Game renderer + UI composition | Define shared-device/target ownership, ordering/fences, texture import/export, resize/device loss and color spaces. Prototype via Mac native post-pass; extend Linux to live windows; add Windows hook or dedicated game window. CPU upload_external is not a portable zero-copy GPU bridge. |
| Shader authoring/toolchain | Use real shader languages/compilers or integrate a chosen WGSL/SPIR-V cross compiler. pkg/shader supports constrained procedural fragments but not arbitrary 3D/textured PBR/compute or universal MSL/HLSL/SPIR-V output. Requiring Blood function bodies as GPU kernels requires new compiler work. |
| Game input/bindings | Pure Blood action maps, held/pressed/released state, focus cancellation, tick snapshots, replay/recording and device contexts on a new platform input port. Existing callbacks are focus/hit-tested UI events. |
| Controllers | Bind SDL3 gamepad/joystick or platform GameController/XInput/GameInput/HID/evdev + browser Gamepad API. Add enumeration/hotplug/IDs, mappings, axes/dead zones/triggers and rumble. Android A/arrow mapping is insufficient; Steam Input is separate. |
| Relative mouse/pointer lock | SDL3 or platform raw Win32+clip, appropriate macOS relative APIs, Wayland relative-pointer/constraints, XInput2 and browser requestPointerLock/movement data. Add hide/grab/lock/focus cleanup; UI capture/set_cursor does not supply this. |
| Multi-contact touch/stylus | Preserve native contact IDs/phases/tool/pressure as needed; current mobile/web collapse primarily to one UI pointer plus gestures. Desktop hosts lack native touch streams. |
| Linux IME parity | Supply missing generated text-input-v3 protocol bindings and validate real compositor IME; decide X11 IME strategy rather than treating xkb compose as full IME. |
| Fixed-update game loop | Pure Blood monotonic clock/accumulator/catch-up limit/interpolation, coordinated with host polling and scanout. Browser/mobile must follow callbacks/suspension, not block in desktop while loop. |
| Display/game video settings | Add monitor enumeration/output selection/video modes/refresh, VSync/tearing policy, fullscreen semantics, latency, HDR/multi-GPU if needed. Current display geometry/fullscreen wrappers suit UI, not complete game settings. |
| Engine graphics feature layer | Pure Blood camera/scene/resource logic, sprite UV/batching/rotation, mesh formats/culling, lighting/shadows/BRDFs, animation/particles and render-graph execution on the new GPU port. Math/material/noise/motion data are reusable; names do not imply a renderer. |
| Texture/asset pipeline | GPU formats/compression/mips/import, async upload/cache budgets/lifetimes. pkg/image covers CPU raster codecs/resampling; UI uploads are presentation assets. |
| Windows development confidence | Validate exact compiler + source combination with an end-to-end window/input/present/readback program and appropriate existing Windows smoke/shell tests. Bootstrap guide explicitly says current UI/full suites were not rerun. |
| Web parity | Extend/replace JS host, expose pipelines/resources, implement missing plane consumers/controller/pointer lock and define wasm command bridge. Existing WebGPU+Canvas UI host is a reference, not the native game renderer compiled unchanged. |
| Consoles later | SDK GPU/window/input/lifecycle/certification ports; no console UI backend found. Pure Blood core ports can be planned, but SDK/toolchain/access need separate proof. |

“Entirely in Blood” can mean engine/game logic with explicit native SDK boundaries, as Blood's own UI does. Current platform/render/text implementations contain substantial C/Objective-C/JavaScript/Java. A stricter zero-native-glue requirement means replacing those too; memory safety in the surface language does not make the native implementations disappear.

## Files Read

Full docs or targeted source ranges/signature inventories were read; large shell/render files were traced at relevant definitions/call sites, not exhaustively audited. No native test was run.

- Orientation: skills/blood/SKILL.md, skills/blood/references/language.md, AGENTS.md.
- UI docs: pkg/ui/AGENTS.md, README.md, linux/AGENTS.md; docs/guide/ui.md, windows-bootstrap.md, targets.md; web/Android/desktop/render-plan READMEs.
- App/window: pkg/ui/app/{spec,sinks,runner}.blood; pkg/ui/window/{core,shell,run,display,surface}.blood.
- Shared: pkg/ui/host/abi.blood, host/text.blood, ui_host_abi.h, ui_host_table.h, app.blood, step.blood, view.blood, interaction.blood, canvas.blood, package.blood.
- UI rendering: pkg/ui/gpu/{abi,encode,render_queue}.blood; pkg/ui/render_plan/contract.blood and README.
- GPU: pkg/gpu/{README.md,service.blood,handles.blood,sim/sim.blood,sim/ops.blood,sim/state.blood}; layout/lease/ring/cache and manifests inventoried.
- macOS: pkg/ui/mac/{shell_mac.m,metal_mac.m,ui_abi.h}; generated types/shader filenames inventoried, not binary contents.
- Linux: pkg/ui/linux/{shell_linux.c,shell_linux.h,ui_linux.h,wgpu_linux.c,text_linux.c,wayland_linux.c,x11_linux.c,protocols_linux.c}; protocol inventory verifies absent text-input-v3 generated files.
- Windows: pkg/ui/win/{shell_win.c,d3d12_win.c,text_win.c,ui_win.h}; shader/smoke/a11y filenames inventoried; test matches used for navigation, not executed.
- Web: pkg/ui/web/{README.md,surface.blood,js/window.js,js/host.js,js/render.js,js/editor.js}.
- iOS: pkg/ui/ios/{surface.blood,BloodViewController.m}; header inventory.
- Android: pkg/ui/android/{README.md,android.blood,view.blood,editor.blood,host/android_renderer.h,host/native_activity.c,host/vulkan_android.c}; text/atlas/shader/bootstrap/Java files located/searched for interfaces, not exhaustively read.
- Support: pkg/math/README.md and pkg/math/{vec,mat,quat,transform,geom}.blood; pkg/image/{README.md,package.blood,types.blood,decode.blood}; pkg/motion/{README.md,motion.blood,spring.blood,ease.blood,flow.blood}; pkg/timeline/{README.md,time.blood}; pkg/noise/{README.md,noise.blood,fractal.blood,fractal_noise.blood}; pkg/color/{README.md,color.blood}; pkg/materials/{README.md,spec.blood}; pkg/shader/{README.md,shader.blood,wgsl.blood,library.blood,msl.blood,schema.blood,controls.blood}; pkg/abi/bridge_derive.blood and declaration/type emitter searches.

## Boundaries

- **Blood -> host:** WindowHost extern functions (pkg/ui/host/abi.blood:390) map to generated C prototypes and typed instance planes/HostEvent/handle tokens. No arbitrary Blood draw command stream crosses.
- **macOS:** pkg/ui/package.blood:25-28 links shell_mac.m/metal_mac.m/a11y_mac.m with ARC; AppKit, Metal, QuartzCore, CoreText/CoreGraphics, ImageIO, UniformTypeIdentifiers, Carbon, CoreVideo, IOSurface. Native SDK code creates windows, shapes text and submits GPU work.
- **Linux:** package.blood:34-48 links shell/wgpu/text/a11y/protocol C. Header probes enable Wayland/XCB/xkbcommon, wgpu-native v29, FT/HB/Fontconfig, optional RandR/a11y. Real rendering needs Vulkan driver and wgpu library. Minimal builds can compile stubs. Requirements are in linux/AGENTS.md:8-12. C23 embedding requirements and quoted Clang versions vary by doc/test; validate actual toolchain.
- **Windows:** package.blood:52-55 links win/d3d12_win.c,text_win.c,shell_win.c,uia_win.c plus common stub; system d3d12,dxgi,dwrite,dcomp,dwmapi,imm32,ole32,oleaut32,dxguid,user32,gdi32. No SDL/wgpu-native runtime. The compiler/bootstrap doc saying “no C shims” does not mean pkg/ui has no C renderer.
- **iOS:** UIKit Objective-C host/shared Metal calls exported Blood app functions. BloodViewController.m includes app-supplied BloodApp.h; embedding/native project needed, not desktop ui.app.run.
- **Android:** Blood app + NDK C host/Vulkan; JNI/optional Java View/Editor. Renderer explicitly registered/pluggable. Platform text/graphics/lifecycle remain SDK boundaries.
- **Web:** wasm exports/memory for frames/edits; JS/DOM schedule/input/IME and WebGPU/Canvas render. No browser device comes from Blood Surface.
- **Native extension access:** Mac C post-pass, Linux C headless one-shot post-pass, Windows C HWND getter, Android C renderer vtable. None turns raw platform objects into owned linear gpu.Texture/Encoder; in-package native-handle bridge is future work (pkg/gpu/service.blood:5-7).

## Non-Obvious Things

1. **gpu is neither bookkeeping-only nor a shipping GPU backend.** It has substantial commands/resources/compute/render contract, but only Sim supplies it; UI hardware renderers bypass it.
2. **Depth is declared but unusable through Gpu.** Depth32Float, pipeline fields and graph tags can mislead. begin_render lacks depth attachment; Sim rejects depth pipeline. Graph validation is not graphics execution.
3. **WindowHost is a fixed UI renderer.** Specific instance arrays/fixed host pipelines do not let an app submit arbitrary vertex/index/material pipelines.
4. **Custom 2D is real but constrained.** Canvas shapes/triangles are useful for simple games/editor overlays, with per-canvas caps; no implicit 3D/perspective/depth.
5. **Linux capability bits are stricter than some drawing paths.** present_frame forwards triangles while CAP_TRIS stays off pending analytic edge-AA parity (shell_linux.c:2411). Icons lower to Unicode but full-color capability stays off (:1473). Do not interpret absence of a bit as no pixels or existing pixels as full parity.
6. **Offscreen varies by platform.** Linux windowed rejects; Android only internal cards; web intermediate canvases; iOS flag without generic app texture; Mac/Windows support UI render/readback.
7. **Loop ownership differs.** Desktop Runner.next is caller-owned; browser/mobile callbacks own scheduling. Continuous is feasible, but not a common fixed game scheduler.
8. **Wake != invalidate.** Shell.frame requests another turn, while dirty-scene draw and native active-animation/present pacing are separate.
9. **Windows exists but latest validation is qualified.** D3D12/DirectWrite implementation is substantial; bootstrap guide still flags UI/full suites not rerun after store rewrite.
10. **UI keys differ from physical game input.** Printable text, named keys, separate release dispatch and Apple-style modifier names. Linux/Windows Ctrl -> cmd; Super/Windows -> ctrl (pkg/ui/README.md:267).
11. **evdev/joystick search matches were misleading.** XKB keyboard setup and shader panel JSON, not hidden gamepad support. Android A/arrow translation is the concrete exception.
12. **Web transport outruns renderer.** Twelve planes exist, but stock render.js consumes its implemented quads/strokes/labels path, not all serialized drawing types.
13. **abi.Metal is layout, not compilation.** Shader declarations do not make Blood function arithmetic GPU-executable; packed math Vec3 also needs explicit GPU layout.
14. **materials is data, not PBR renderer.** Twenty physical specs/CPU recipes still need BRDF/shadows/lights/texture upload.
15. **Some docs lag source.** UI README uses older ui.run/returned-Cmds example; ui.app.run source takes mut-Cmds. Some comments still name only Mac/Linux despite Windows implementation. This report follows implementation signatures.
16. **Two headless meanings:** Window.headless encodes with zero native handle; Window.open(...,SurfaceMode.Headless) creates real native offscreen GPU. Only latter can validate GPU pixels.

## Open Questions

- Which exact compiler/source snapshot will the engine pin? The provided 0.0.22 CLI is older than source; current Windows UI verification was not performed, and bootstrap doc flags that gap.
- Is upstream planning native gpu.Gpu providers soon? What attachment/sampler/surface/raw-handle contract should the engine contribute? No live provider found.
- Does “entirely in Blood” permit SDK/C ABI glue and separately authored GPU shaders, matching Blood's own UI policy? Stricter interpretation creates compiler/backend work.
- Choose native Metal/D3D12/Vulkan ports, wgpu-native bridge, or another established C graphics library; that controls existing host reuse.
- Actual game workload allocation, frame times, input latency, resize/device-loss recovery and high-refresh pacing need measurements. Source budgets/tests are intent, not Windows-machine measurements.
- Linux full IME/fractional-scale/output combinations and SteamOS/compositor behavior need platform tests.
- Mac post-pass is traceable, but target format/order/depth ownership needs design; Linux hook is headless-only and Windows exposes HWND, not GPU context.
- Browser parity, iOS image uploads, multi-contact input and general gamepad/relative-pointer APIs are concrete gaps; Android rate paths were not device-tested.
- No complete monitor/mode/VRR/HDR game settings or console host found; explicit ports and SDK/toolchain validation remain.
