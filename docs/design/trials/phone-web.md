# Phone browser trial

Research snapshot: 2027-01-01. Base: `20bf51df9969854cf477dd64ccb8b1f61e04e61db75c9d2c114a85992288360c`.
No phone is available. Edge device emulation can prove event handling, layout,
restricted-device validation and recovery; it cannot prove an Android or iOS
driver, browser memory budget, keyboard, thermal behaviour or battery use.

## What a portable device offers

| Resource | Contract and primary source |
|---|---|
| Browser availability | [gpuweb status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status) lists Android ARM/Qualcomm/Intel with Android 12+ from Chrome 121, Imagination with Android 16+ from Chrome 139, and other combinations separately. [Chrome's announcement](https://developer.chrome.com/blog/new-in-webgpu-121) describes the initial ARM/Qualcomm rollout. [WebKit](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/#webgpu) ships WebGPU in Safari 26 on iOS/iPadOS 26. A current browser name alone is not an adapter guarantee. |
| Core limits | [Specification defaults](https://www.w3.org/TR/webgpu/#limits): 32 colour-attachment bytes/sample, 8 colour attachments, 4 storage textures, 8 storage buffers, 16 sampled textures and 16 samplers per stage; 4 bind groups. The separate compatibility profile can be lower and is outside this initial test. |
| Sizes and compute | [Same limits](https://www.w3.org/TR/webgpu/#limits): 8192-pixel 2D textures, 256 MiB per buffer, 128 MiB per storage-buffer binding, 64 KiB per uniform binding, 16 KiB workgroup storage and 256 invocations/workgroup. These are individual limits, not an allocation budget. |
| Formats | RGBA8 and RGBA16Float are core. [Compressed formats](https://www.w3.org/TR/webgpu/#texture-format-caps) require their features. The [adapter guarantee](https://www.w3.org/TR/webgpu/#adapter-capability-guarantees) is BC **or** both ETC2 and ASTC. Treat BC as unavailable for the phone path; detect ETC2/ASTC, never infer them from the user agent. This engine currently has BC enum values, not ETC2/ASTC delivery support. |
| Half floats and timing | [Features](https://www.w3.org/TR/webgpu/#features): WGSL `f16` needs `shader-f16`; RGBA16Float textures do not. `timestamp-query`, `float32-filterable` and `rg11b10ufloat-renderable` are optional. [Chrome 121](https://developer.chrome.com/blog/new-in-webgpu-121) documents 100 microsecond timestamp quantization; neither availability nor precision is a portable frame timer guarantee. |
| Tab memory | No portable per-tab RAM/GPU budget is specified. [V8's 4 GiB wasm32 ceiling](https://v8.dev/blog/4gb-wasm-memory) is an address-space ceiling, not available phone RAM. [Device Memory](https://www.w3.org/TR/device-memory/) is coarse, privacy-limited device information, not a tab allocation allowance. Measure actual wasm and tracked GPU allocations; handle allocation/device loss and persist progress. |

## What the engine currently asks for

[`WebGPUHost.open`](../../../engine/web/wgpu.mjs) requests two larger limits:
storage textures up to **8** and colour bytes/sample up to **128**, each clamped
to the adapter. Every other limit uses the device default. It also opts into
every advertised member of `shader-f16`, `float32-filterable`,
`texture-compression-bc`, `depth32float-stencil8`, `indirect-first-instance` and
`rg11b10ufloat-renderable`. It does not request timestamps, ETC2 or ASTC.

These are source requirements, not phone execution results. Counts below are
the maxima of generated shader declarations; each live binding/pipeline still
needs validation. The retained browser layer table is in
[`web_layers.blood`](../../../tools/sack/web_layers.blood).

| Layer | Requirement and default-device consequence |
|---|---|
| `render.Flat2` | One RGBA colour output; up to 9 sampled images for ordinary sprites/text. Within the core limits. |
| `render.Engine` | Standard solid pass has HDR + ambient + surface RGBA16Float, RGBA8 albedo and RG16Float motion: **36 attachment bytes/sample**, beyond the default **32** ([cost rules](https://www.w3.org/TR/webgpu/#texture-format-caps)). The repaired core path splits surface and light into 20- and 16-byte passes. Built-in shaders use up to 10 samplers, 2 storage buffers and 1 writable texture. |
| `screen.Screen` and captions | RGBA8/colour output, up to 9 sampled textures, 2 uniforms, no storage writes. Core path; glyph/text resolution must remain sharp when scene resolution is reduced. |
| `light2.Lamps` | Up to 3 sampled textures, 3 read and 1 writable buffer, 1 writable texture; RG32Float way tables now use sampler-free loads and pass without float32 filtering. |
| `light.Dynamic` | Up to 15 samplers, 7 read buffers and **6 writable textures** in its families. At **4**, planning and preparation select basic light, naming bounced light and soft lamp shadows as omitted once. |
| `lens.Film` | Up to 7 samplers, 2 writable textures, 2 read and 1 writable buffer. Its `before` pass normally renders RG11B10Float, which needs the optional format feature. It now substitutes core RGBA16Float without losing an effect. |
| `ground.Show` | Up to 12 samplers; surface/albedo/glow/motion cost **28 bytes/sample**. Fits the default, but ordinary models drawn beside it still meet the solid-pass problem. Image material decoding and numeric formats also need the restricted proof. |
| Generated `_glazes.Ready` | 10 sampled images, 2 uniforms, 8 vertex attributes, one colour output. Refused optional programs already draw plain sprites and report once. |

The [restricted-device results](phone-results.md) record the actual failures,
repairs and complete pictures. `?test-device=baseline` requests exactly empty
optional-feature and required-limit lists; normal play keeps its existing
request. This validates the core profile on Edge, not phone hardware.
