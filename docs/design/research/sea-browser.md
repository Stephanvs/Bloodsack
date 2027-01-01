# Sea through the ordinary browser host

PASS for the saved sea and two floating closed boxes on ordinary and baseline WebGPU devices. Source `c31c6634beb9ee599deea66afe3c54405ce27644c04b54fd1b4ac519751107a7`, parent `cdf1c2b0e74cec32301bdb157934415628f28a672d2b932ce7f7e8e955c5a263`, branch `feature/swarm-1-sea`, Blood 0.0.30. This continues the sea stage based on `184e4e3b85a7f188a9a9bdd5eeeacf5778cfc8f5e137f98f8000bfab308c3297`. [Source, delivery and image hashes, saved worlds and results](sea-browser.json). Full repository verification remains pending CI.

`examples/web_sea` is an ordinary game. Its saved Sea drives the existing eight-prism lift and drag before physics, and its normal loan callback lends that same sea for drawing. Main provides `platform.Native` and `liquid.Show`; the web builder generates the host entry. There are no external assets, custom browser exports or native-only rendering calls in the game.

```blood
provide { platform.Native, liquid.Show } {
    platform.play_with<Water>("Sea", platform.DesktopOptions {}) { w => web_sea.show(w) }
}
```

Build with `sack build examples/web_sea --web` and serve the whole output folder over HTTP. The crate is 0.8 m on each side and the closed box hull is 3.2 x 0.6 x 1.3 m. Both have half the default water density, explicit masses and ordinary physics colliders. The picture uses the existing simple sky. Fog and Outdoors remain a separate slice 2 task; this result does not establish their browser compatibility.

## The two changes needed

The generated browser entry previously omitted `liquid.Show` and could not supply `liquid.Shelf`. A row in the existing retained-layer table now selects its provider, imports, shader roots and host handle only when the game explicitly provides it. `keep_liquid` and `drop_liquid` keep the existing Picture through `render.LayerState`. Pool cards and their consumed fixed-step orders survive separate host frame exports; pool and sea loans are still fresh for every provide scope. A dropped handle produces a named refusal before drawing. No service operation or saved engine field was added.

The first baseline draw then refused the sea horizon binding: group 2 binding 8 inferred a filterable Float texture for the R32Float depth copy. Without the optional `float32-filterable` feature it supports UnfilterableFloat instead. Liquid now uses a shared depth helper: WGSL emits `textureLoad` with floor-and-clamp texel coordinates and no sampler, while native targets keep the earlier `SampleLevel` expression. Pool refraction, water reflections, the sea horizon and the optical probe use that helper. Both generated native DXIL/SPIR-V banks match the previous bodies byte for byte; only their source stamp changes. The separately generated WGSL banks carry the new loads.

This concerns liquid's R32Float depth copy. It is separate from the atmosphere's depth-texture binding.

## Device and picture proof

Both runs used a fresh origin, muted manual mode and native quality. The CSS viewport was 480 x 270 at device pixel ratio 1.5, giving 720 x 405 captures. Baseline ran first, ordinary second. Each started with zero frames and no restored physics space, advanced 24 fixed steps to 0.400000008 seconds, then used zero-time draws until the complete scene and GPU work had finished. Warm drawing counts varied; those extra draws did not advance physics. Startup and frame time are not measured here.

| Actual device choice | Baseline | Ordinary |
|---|---|---|
| Required optional features | None | shader-f16, float32-filterable, BC, depth32float-stencil8, indirect-first-instance, rg11b10ufloat-renderable |
| Requested limits | Default | Storage textures 8, colour bytes 128 |
| Actual storage textures per stage | 4 | 8 |
| Actual colour bytes per sample | 32 | 128 |
| Actual storage buffers per stage | 8 | 8 |
| Film target | rgba16float | rg11b10ufloat |
| Split solid pass | Yes | No |
| Game and GPU diagnostics | 0 | 0 |

Chromium also lists its automatic `core-features-and-limits` feature on both devices. The baseline request itself has `requiredFeatures: []` and `requiredLimits: {}`. The only console warning during these checks says that Chromium ignores adapter powerPreference on Windows.

![Baseline device: sea, crate and closed box hull under the existing sky](sea-browser-pictures/baseline-on.png)

H hides only the sea loan. On each device the saved sea, entity bodies and transforms and physics digest remain unchanged. The picture visibly loses the sea, reflections and waterline. The image control includes the resulting exposure change too; it is not an isolated water-pass measurement.

![The same scene after H removes the sea loan](sea-browser-pictures/baseline-off.png)

After H restores the sea, destroying that device forces the normal host recovery path. Each run recovers in one attempt, redraws its complete scene without game or GPU errors, and preserves the exact snapshot text recorded immediately before loss. The recovered screenshot matches its earlier sea screenshot exactly.

| Picture pair, 291,600 pixels | Pixels beyond 6/255 | Maximum channel delta |
|---|---:|---:|
| Baseline and ordinary sea | 0 | 0 |
| Baseline before and after recovery | 0 | 0 |
| Ordinary before and after recovery | 0 | 0 |
| Baseline sea shown and hidden | 218,823 | 149 |
| Ordinary sea shown and hidden | 218,823 | 149 |

The saved worlds from both devices also match exactly at the shared fixed time, including physics digest `17135580593876467737`. Cross-device frame counters differ because shader preparation needed different numbers of zero-time draws. Every captured pair is retained beside this report, with SHA-256 hashes in the JSON record.

## Checks and boundaries

The final liquid package run passes 53 tests, with 13 executed and 40 reused verdicts. The driver package executes and passes all 12 tests, including reachable WGSL preparation and a real offscreen sea draw. The shader probe package executes and passes all eight tests; the browser fixture executes and passes its two deterministic tests. The sack package's retained-layer change passed 163 tests, 162 executed and one cached, with one Windows-inapplicable filename-case test skipped. API generation writes no further changes.

Three deliberate source faults each fail the selected runtime test: losing the retained Picture, accepting a closed handle and omitting the browser layer. Each source is restored byte for byte. The baseline device also exposed the old R32 binding failure before the point-load fix and draws successfully after it. Native bank comparison confirms unchanged shader bodies, so the earlier [optics costs](sea-optics.md) are not presented as newly measured browser costs.

This is one functional run and one recovery on each of two logical devices on a Windows Chromium GPU adapter. Baseline limits do not establish physical phone performance. No startup, frame time, memory, long soak, shoreline browser image or pool browser image is claimed. Native floating-body comparisons remain in the [preceding checkpoint](sea-floating.md). All owned preview tabs and the temporary static server were closed after capture.

Adopt this sea path for the tested ordinary and baseline browser devices under the existing sky. Keep atmosphere integration and physical-device performance as separate remaining checks.
