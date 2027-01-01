# Models from files in the browser

The browser now loads the models named by `Scene.model`, through the same
`assets.Assets` decoder and `platform.model_from` conversion as the desktop.
GLB and glTF work, including a separate `.bin` and images. The existing asset
resolver normalizes relative references, including `..` within the asset
folder, and refuses paths outside it or another host. Model fetches refuse
redirects. No JavaScript model decoder is involved.

The spatial host requests files asynchronously and advances decoding between
pictures. It expects each missing model before drawing, so a loading page waits
for it. A model's materials enter preparation after decoding. The first custom
model picture also waits for its drawing programs. Missing or broken files get
one diagnostic containing their path, then the ordinary named failure path can
continue. Device recovery creates a fresh loader and restores the models before
accepting a complete picture, without advancing the live world. Flat hosts keep
their no-op model implementation and omit the model-file export.

## The gap and the test that missed it

The shared spatial browser host arrived in
`79b6d1cd82e8f956130f561b19083d243afd30528ff6de4c394b0173315013b1`
on 2027-01-01. It supplied missing images but never supplied `Renderer.missing()`
models. The earlier complete-game proofs used built-in boxes, balls and ground,
sprites, menus or the separately lent terrain layer. None required a model file.
A nonempty picture alone also accepts the renderer's pink placeholder boxes.

The new Edge case requires five actual model-import reports, with nonzero part
counts and the expected skin, cut-out, two-sided and glass material states.
It also compares pictures with the native decoder and renderer. These guards
belong to the same `tools/web/phone-prove.mjs` runner as the restricted-device
trial; `--models-only` runs this independent model gate on an ordinary full-limit
device. It does not need the restricted-device changes.

The fixture uncovered a second existing browser fault: a depth-only pipeline
dropped its fragment shader. Cut-out shadow maps consequently lost their alpha
discard and their declared bindings disagreed with the automatic GPU layout.
Keeping the fragment even with zero colour outputs repairs both. Its Node
regression was demonstrated failing first. Bind-group errors now include their
shader entries and group number.

## Actual proof

[`web_solid_check`](../../../examples/web_solid_check/README.md) contains original
tiny assets: a two-joint animated GLB, cut-out and mirrored two-sided panels,
a glass pane, a reflective floor, and an ordinary glTF with parent-relative
buffer and image files. The same game code draws both references. No new
component, window or sound device is needed by the proof.

The native reference is SDL Direct3D 12 offscreen. Edge uses a fresh muted
profile, 390 by 844 CSS points and density 2: 780 by 1688 pixels. The three
movement frames are 12, 24 and 36, after one initial static model picture.
Both submitted view uniforms must have temporal sample counters 13, 25 and 37.
Waiting for browser presentation adds no game step. Reflections, temporal edge
smoothing and motion blur remain enabled on both sides.

| Movement frame | Largest RGBA difference, in 8-bit values | Pixels over 6/255, of 1,316,640 |
|---|---|---|
| 12 | 27, 19, 58, 0 | 63 |
| 24 | 30, 10, 51, 0 | 20 |
| 36 | 25, 10, 48, 0 | 58 |

All three pass the existing picture criterion of at most one pixel in a thousand
over 6/255 in any channel. This is a tolerance comparison, not byte equality.
An actual device destruction restores all five model reports and a complete
picture while preserving the exact raw live-world dump.

Negative controls return HTTP 404 for `skin.glb`, or replace it with malformed
bytes. Both fail the proof with that path and no GPU errors. The model loader
also has a focused request/wait/refusal test, and Node tests cover asset path
containment, redirect refusal and stale-device responses. The complete-picture
guard now excludes pending models, so a missing import cannot pass as a pink
placeholder. The phone trial also uses this runner for restricted-device motion
comparisons after its separate rendering changes are joined.

The private reports and full-size PNGs remain under the trial's scratch folder.
No Android or iOS execution, memory-pressure test or timing claim follows from
these desktop results. Full verification remains pending CI.
