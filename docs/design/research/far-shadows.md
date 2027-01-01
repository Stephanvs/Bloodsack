# Sun shadows beyond 80 metres

The renderer now adds two shared, world-stable sun maps when a sun and relevant model casters are present. They reach about 250 and 800 metres. A game needs no setting to enable them. `lens.Player { far_shadows: false }` turns them off for all views and releases the maps. A sunless frame releases them immediately; a scene that loses its distant casters releases them after 600 frames.

The implementation was ported by comparing the earlier `far1` tree with its `views4` parent, then applying its cache, pass and player-setting changes to the current renderer. Newer lamp shadows, views and subsequent renderer repairs were retained. The final integration base is `6ba844a3d45fed6a480c9b9518d4a33a1a93c2b2ce185a7c6eef82f7695732e8`, including liquid and WebGPU 3D. Smoke variants are to take this interface when smoke integrates.

## Maps and moving things

Each map has two 2048 by 2048 Depth16 layers. The map being shown stays still while its replacement is drawn in 16 slices; the picture then glides to the replacement over 32 frames. Large camera or sun jumps refresh it in one frame. All views share the same four layers, including during a cut.

The first map has texels about 24 centimetres wide; the second about 78 centimetres. A caster that moves farther than a texel leaves that map. It becomes eligible again after 144 resting frames, then waits for a refresh and glide. A quarter-texel change requests a refresh. This is measured in the transformed mesh and joints, rather than a game-authored label of whether something moves. Replacing the mesh of a keyed copy also invalidates it.

- A cart loses its distant shadow while moving and qualifies again after resting for 144 frames.
- A tree keeps its cached shadow through sway within a texel; larger sway removes it from the affected map.
- A windmill's stationary tower keeps a shadow, while its rotating sails lose theirs.
- A standing character keeps a shadow through small breathing, while walking or a large gesture removes it.

A cut initially draws the casters in their current pose. Cached shadows have refresh latency; these rules do not provide continuously animated distant shadows. Tiny casters are excluded: less than about 37 centimetres in the first map or 1.2 metres in the second. Opaque and cut-out model casters are covered. Coloured glass transmission stays in the near tint maps. Liquid receives the far shadows; its moving surface is not inserted into the model-caster cache.

## Two defects caught by direct probes

The grazing yard wall is tested at hour 16.5, at 2,048 receiver points, on both native backends with full and half-size near maps. Both the common tent filter and `light.Dynamic`'s soft filter must give at least 0.99 light at every point. The prototype's 2.5-texel grazing offset gave a minimum of 0.97558594; three texels pass. Far receivers also step a full texel off the surface for LOD error, plus one Depth16 depth unit.

At low sun the smaller far map used to clip a hill that the larger map could see, then hide the larger map's valid shadow. Both maps now start 3,360 metres toward the sun. A receiver at `(0, 0, -100)` under a caster at `(1500, 180, -100)` was fully lit before that repair and is now shadowed on both backends. The adjacent unshadowed receiver must still be fully lit.

## Frame-to-frame evidence

The harness is [examples/far_check](../../../examples/far_check/README.md). Every temporal comparison uses a second renderer that redraws the far maps in full for the current camera and sun. There are no lens, dynamic-light or fog layers in this walk. Separate tests exercise those bindings.

At source revision `a3143ec712eab22d7d4eca84a9ec437d4df263547e3f2499f25813f127b57f6d`, a full minute was drawn at 60 frames a second, 192 by 108 pixels and 1.5 metres a second. Three 1,200-frame intervals cover all 3,599 adjacent pairs, including the interval boundaries. Rows of boxes cross the 80 and 250 metre distances. The path is clear; an earlier scene with a box in the walking path was discarded because walking through that box obscured the transition measurement.

| FLIP measurement | Direct3D 12 | Vulkan |
|---|---:|---:|
| Adjacent cached mean | 0.0024665684 | 0.0024665392 |
| Adjacent fresh mean | 0.0024664551 | 0.0024664293 |
| Cached against fresh mean | 0.0000671056 | 0.0000671057 |
| Cached against fresh maximum | 0.0002808178 | 0.0002808178 |

The cached adjacent maximum must be at most `fresh maximum * 1.1 + 0.001`; cached against fresh must stay below 0.002. Both backends passed. Ten seconds with a stationary eye and a low sun moving at a ten-minute-day rate also passed on both: adjacent cached mean about 0.0012522, fresh about 0.0012647, cached against fresh mean about 0.00009857 and maximum about 0.00025788.

Actual 1920 by 1080 cached, fresh and disabled-map pictures were then rendered for frames 2160/2161 and 2360/2361 and inspected. A separate 10,000-part wood pair under a sun about seven degrees above the horizon was rendered with the merged engine and inspected too. No map boundary was visible in those samples, and the cached/fresh edges looked alike. These still pairs supplement the low-resolution minute; they do not prove a full-resolution minute or every scene. The plain renderer's geometric edge stair-stepping is present with the far maps disabled too.

## Repeated costs

The original baseline is `ef1ed50cd1a7b4887757f1ad8031dcdeaac70bffb2dff39d791804300e699cc1`, compiled separately with the identical harness. Its disabled-map layer is a no-op. Each comparison interleaves a baseline process and a feature process, twice for the dense scene. A process warms 96 frames, then alternates disabled and enabled maps for 16 samples in each of four cases. Normal costs are the median of the runs' lower quartiles. CPU samples record one real frame before submission. GPU intervals use waits and repeated recording, because the backend supplies no hardware timestamps. The card was an RTX 3090 on Windows; the timed backends were SDL Direct3D 12 and SDL Vulkan.

The final repeat measured the exact merged engine `ebb9d0a32899bec165c4c5053cce6677414431d9a8effbe295f5e7c9cb9a30f1`, with the matching measurement harness of `4837862efe8fa0a967e87f03a5f896ae2ce1b703bdf1bcd7e19f912f1addf077`. The coordinator subsequently included that harness in its merged tree. The first merged timing run was discarded because concurrent correctness tests made even the unchanged baseline several times slower. The runs below used the shared GPU scheduler after those tests stopped. The wood is 5,000 box trunks and 5,000 stock ball crowns over two kilometres, at 960 by 540 pixels. Objects stand in both cases; only the sun moves in the moving-sun case.

Normal-frame milliseconds, with eight prepared-frame recordings per GPU sample:

| Backend, sun, views | GPU baseline -> far | CPU baseline -> far |
|---|---:|---:|
| Direct3D 12, still, 1 | 0.381 -> 0.378 | 1.541 -> 1.354 |
| Direct3D 12, still, 4 | 1.813 -> 1.150 | 2.431 -> 2.236 |
| Direct3D 12, moving, 1 | 0.337 -> 0.362 | 1.137 -> 1.359 |
| Direct3D 12, moving, 4 | 1.156 -> 1.235 | 2.366 -> 2.681 |
| Vulkan, still, 1 | 0.296 -> 0.298 | 0.900 -> 1.033 |
| Vulkan, still, 4 | 0.997 -> 1.001 | 1.837 -> 1.943 |
| Vulkan, moving, 1 | 0.293 -> 0.302 | 1.017 -> 1.624 |
| Vulkan, moving, 4 | 0.989 -> 1.028 | 1.961 -> 2.540 |

The Direct3D 12 static four-view baseline varied from 1.140 to 2.487 milliseconds between runs. Its larger median is not evidence that adding shadows makes the renderer faster. CPU work was also shared; these medians do not establish small differences to microsecond precision.

Cuts with the moving sun, using the same eight-recording method:

| Backend, views | GPU baseline -> far | CPU baseline -> far |
|---|---:|---:|
| Direct3D 12, 1 | 0.338 -> 1.434 | 1.137 -> 4.221 |
| Direct3D 12, 4 | 1.175 -> 2.247 | 2.213 -> 4.226 |
| Vulkan, 1 | 0.294 -> 1.328 | 0.936 -> 3.853 |
| Vulkan, 4 | 0.993 -> 2.040 | 1.977 -> 4.202 |

A separate repeat used just one prepared-frame recording per sample. Its largest observed cut intervals are below. They include driver, queue and scheduler effects and are not upper bounds or costs attributable to the feature alone. The unchanged baseline also had large outliers.

| Backend, views | Typical far GPU interval | Largest baseline interval | Largest far interval |
|---|---:|---:|---:|
| Direct3D 12, 1 | 1.648 | 29.976 | 20.513 |
| Direct3D 12, 4 | 2.900 | 69.836 | 16.983 |
| Vulkan, 1 | 1.451 | 0.429 | 8.671 |
| Vulkan, 4 | 2.004 | 29.755 | 13.183 |

The small unused-scene repeat is below. An eight-recording near-only Vulkan sample produced a clamped zero after its empty wait was delayed, so that comparison was replaced with 64 recordings per sample. The public timing helper subtracts one empty interval; it has no hardware GPU timestamps.

Normal-frame milliseconds in scenes with no far maps, with 64 recordings per GPU sample. Both scenes add zero requested texture, world-buffer or staging bytes. Direct enabled/disabled byte checks give zero far passes and the identical picture.

| Backend, scene, views | GPU baseline -> enabled | CPU baseline -> enabled |
|---|---:|---:|
| Direct3D 12, near only, 1 | 0.137 -> 0.137 | 0.331 -> 0.307 |
| Direct3D 12, near only, 4 | 0.288 -> 0.296 | 0.647 -> 0.682 |
| Direct3D 12, no sun, 1 | 0.084 -> 0.084 | 0.253 -> 0.223 |
| Direct3D 12, no sun, 4 | 0.168 -> 0.169 | 0.586 -> 0.576 |
| Vulkan, near only, 1 | 0.101 -> 0.107 | 0.233 -> 0.276 |
| Vulkan, near only, 4 | 0.205 -> 0.213 | 0.751 -> 0.752 |
| Vulkan, no sun, 1 | 0.070 -> 0.070 | 0.227 -> 0.202 |
| Vulkan, no sun, 4 | 0.143 -> 0.143 | 0.551 -> 0.590 |

The sunless GPU costs are indistinguishable at this precision. Near-only differences are a few microseconds on the GPU; CPU differences of a few hundredths of a millisecond are within the variation of these shared-machine runs. The comparisons include all other engine changes since the original baseline. They are not a proof of exactly zero CPU work.

The requested texture increase is exactly 33,554,432 bytes, shared by one or four views. In the dense scene, additional requested world buffers and staging total 113,980 bytes, giving about 32.109 MiB in all. This excludes driver allocation overhead. `Renderer.memory()` counts the frame resources; the harness reports world buffers separately.

At pre-integration revision `a3143ec712eab22d7d4eca84a9ec437d4df263547e3f2499f25813f127b57f6d`, three independent CPU benchmark runs on Mini each treat one iteration as a complete simulated frame of 10,000 rigid copies, including the checker. The median of reported medians was 1.483 milliseconds disabled versus 1.645 enabled for static copies, and 1.494 versus 1.854 for moving copies. Moving sun with stationary copies was 1.853. Peak process RSS was 13.8 to 14.0 MiB disabled and 16.5 to 16.7 enabled. Individual medians varied substantially with concurrent work, about 1.36 to 2.56 milliseconds. These are not measurements of 10,000 skinned characters.

## Unused feature and integration

Sunless and near-only scenes give identical RGBA byte vectors with the setting enabled and disabled, with zero far passes. Their fingerprints also match the separately compiled original baseline on each backend. Direct3D 12 fingerprints are 13905250779532216106 without a sun and 14487032894192699311 near-only; Vulkan gives 11931103533369721183 and 14487032894192699311 respectively.

`Shadows` has 156 floats: the earlier 80 followed by four far matrices, `far_texels`, `far_more` and `far_layer`. Consumers bind an extra comparison array from `Frame.far_shadow()` and use `Frame.shadow_numbers()`. Liquid binds it after the air texture. Fog and future smoke variants bind it after `solid`: listed slot 8, unlisted slot 6. Standalone air may leave the far maps absent; its two existing native fog law checks pass. The retained near array supplies the renderer's absent-far binding without changing pass resource-validation state.

At integrated source revision `cca71f3132fd2c59c7a5238b51e41bd10ccaa32f1a5cbb41cdf26a5456a8cc28`, the six affected engine packages passed 302 tests on Mini. The local GPU run passed 108 across the far probes, gallery, light checks, WGPU driver and WGPU examples. WGPU Swarm and flat pictures were byte-identical to Direct3D 12; solids and hidden-window solids had no pixels beyond 6/255, with a maximum channel difference of 2. Hidden-window presentation had no WebGPU or SDL errors. Both liquid example tests passed locally, including an opaque pool 134 metres from the eye that darkens beneath a far caster on Direct3D 12 and owned Vulkan. Deliberately binding the near array instead makes that test fail. Mini could not link the example's Vulkan dependency, so its crate check ran locally.

The audit covered all 76 generated fragment entry points. The maximum is 15 samplers in `shine_glass_fs` and `direct_rays_panes_fs`, within the limit of 16; liquid uses seven. API generation, shader freshness and diff checks pass. The four cache faults numbered 1, 6, 7 and 13 are detected, as are the grazing-wall and low-sun defects described above. Mesh replacement requests sixteen redraw frames; it requested zero before its repair.

Full repository verification is reserved for CI and remains pending. The coordinator integrated the implementation and subsequent proof/harness commit into its local merged version. Later changes on main and CI still need their own integration results.

## Faint face bands follow-up

A supplied amplified image showed faint diagonal steps on the lower part of a plain box face around 135 metres away. Its original scene parameters were unavailable. The new direct probe uses a 20-metre box centred at 135 metres, five low sun directions, and 4,096 positions across its lit front face. Both the common and dynamic-light filters are sampled on SDL D3D12 and SDL Vulkan: 40,960 positions, each checked through two filters. Without a ground caster every position is fully lit. With a ground plane at the box's foot, every checked point above 1.5 metres is still fully lit; the closest contact row reaches 0.538 to 0.640 as the filter footprint includes ground below the edge. The two backends agree on the clear face and closely on that contact region.

This did not reproduce the original faint steps away from contact. No wider filter or extra bias was shipped without that reproduction, so the existing filter cost and map memory remain unchanged. The faint supplied-image artifact remains an unverified limit; the new probe guards the clear part of the face. The minute walk, running hour and four-view/cut measurements above were not repeated for this test-only change.
