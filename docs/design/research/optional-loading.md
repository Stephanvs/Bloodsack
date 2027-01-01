ISSUES

# Optional drawing inventories

All engine frame layers now declare their programs through `render.Prepares`. Old custom layers remain valid and retain the named on-demand fallback. This inventory does not make an unsupported backend support an effect, and does not change Slang or the Blood pin.

| Layer or feature | Chosen preparation | Optional work and shared specifications |
| --- | --- | --- |
| `air.Outdoors` | Seventeen compute programs and the composition program when the layer is provided for 3D | Two smoke-lighting compute programs become chosen when a declared GPU bank contains volume smoke. Otherwise they stay Last. `compose_spec` is shared with `Passes.open`. The layer also marks the atmosphere so Dynamic's `light air` belongs to chosen work. |
| `liquid.Show` | Seven compute programs and four surface/stream/shadow specifications in 3D | The layer can receive pools and pours without a model arrival, so its possible ways remain ready. `surface_spec` is shared with ordinary drawing. A game without this layer adds none of these requests. |
| `paths.Traced` | Trace, accumulation and display specifications while tracing is enabled | Off leaves these Last. The display factory is shared with drawing. Active tracing marks the shared ray scene before forwarding the inventory. |
| `rays.Tracing` | Three compute programs and the two material-picture formats when a provided layer asks for the scene | Otherwise these five requests stay Last. Hardware and software ray-scene setup share these programs; hardware acceleration structures are separate driver operations. The material-picture factory is shared with setup. |
| `screen.Over` | The existing painter when a tool has lent its UI | An unrequested painter stays Last. Menus, tool overlays and captions deduplicate their identical complete specification. |
| `vgeo.Clustered` | Its existing thirteen compute programs, rigid visibility and depth-only shadow specifications when a loaded model has clusters | Otherwise Last. The new consequence test opens the actual rigid kernel set, adoption, visibility bookkeeping and shadow pipeline with misses refused. The broader low-level `Kernels.open` API is not the engine frame layer; callers already open it explicitly while loading. |
| Cloth and soft bodies | Ordinary loaded model states in the core inventory | `soft` owns CPU simulation and no GPU pass. The cloth/block picture examples turn its points and triangles into `render.Model`, including two-sided cloth. There is no separate cloth shader family to inventory. A later model with a new state uses the existing arrival path. |

Every inventory returns immediately for a flat picture where the layer has no flat drawing. Preparation names complete graphics specifications; formats, depth, blending, culling and the shader bytes match the ordinary factories. It neither consumes a loan nor steps a simulation. The scenery bank caches whether it contains volume smoke when the bank metadata changes, including a hidden `known` loan, so atmosphere preparation does not wait for the first burst. The hint is set before forwarding and works with either ordering of the two layers.

The audit began with every actual engine `Frame.pipeline` / `compute_pipeline` user and with the GPU construction in the helpers they call. `tools/web/layer_inventory_test.py` now checks both the browser registry and seven native optional layers, refuses a newly provided frame layer without an audit entry, and records the CPU-only cloth/soft-body path. It does not add native-only layers to the browser's supported layer table.

Consequence tests prepare chosen jobs, refuse cache misses, and then open or draw the real feature: sky/fog and declared smoke, opaque liquid pools and pours, active path tracing and its ray scene, material-picture setup, tool UI, and the actual rigid cluster kernels. Disabled tracing and inactive rays stay outside chosen loading.

The changed packages passed 432 tests: air 31, liquid 33, paths and rays 92, scenery and screen 26, render and light 220, and vgeo 30. The source guard passed four tests. Six separate negative controls detected an omitted fog sum, liquid depth, path accumulation, ray refit, cluster reset, or tool-overlay preparation declaration. Each control restored the original source bytes. The path test also requires accumulated samples and no renderer problems, so silently falling back to ordinary drawing cannot pass it. The air test checks hidden volume smoke and shared fog lighting with both layer orders.

The requested wider preparation-user checks also passed: light2/glazes 26, ground/screen 32, web/vfx_check 51, sum_check/views_check 12, and first_use/gallery 30. These 151 test executions include the screen package already counted above. They run on joined base `13ac1879f95c973532169622ecc04af9d21ba1a611d8f3f521624200629ea7c5`, which includes the diagnostic-count and impossible-effect expectation corrections.

These are simulator consequence tests and source guards, not native timing or picture evidence. The earlier outdoor starter's nineteen on-demand gaps were eighteen atmosphere specifications and Dynamic's fog-lighting program; all nineteen now have chosen requests. A native run must still verify that no other gap appears. Full CI verification remains pending.
