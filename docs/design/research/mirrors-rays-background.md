# Browser scene shaders after the first picture

PASS for feasibility on desktop Edge. Compiling the two scene-reflection programs while Screen draws did not cross the 100 ms running-frame stop gate in any of six visits. The temporary renderer API has been removed from shipping source. The actual changeover will use the shared optional-pipeline API when it is available; this experiment does not add a competing API.

The experiment is based on `a56264b092051d6c44a45b76c27b34f246501859ea80c6c04f88cc70c9077c2c`. [The throwaway patch](mirrors-rays-background.patch) preserves its exact source, and [the data](mirrors-rays-background.json) records the patch and delivered wasm hashes. Apply it only to that base to repeat the experiment, then reverse it. It puts the chosen scene pair first among Last work, leaves Screen drawing until both are cached, and rejects the previous reflection history and witness on each view's first scene frame. Exact and manual pictures still prepare the pair before drawing.

This is a follow-up to the [loading-page measurement](mirrors-rays-web.md), which remains the current shipping behaviour and retains its enum warning.

## First picture and first unseen wall

Three paired card turns at 480 x 270 with the ordinary player loop. Mode order is Screen/Scene, Scene/Screen, Screen/Scene. Each mode gets a fresh muted headless Edge process and profile, then a same-profile warm visit. HTTP on localhost uses max-age 3600. System and driver caches were not cleared; earlier validation had warmed driver caches. These shared-machine rough costs measure navigation to GPU completion of the named game picture. Screenshot checks run separately.

| Picture | Cold median (range), seconds | Warm median (range), seconds |
|---|---:|---:|
| Screen, first game | 3.417 (3.126 to 3.884) | 0.463 (0.419 to 0.532) |
| Scene choice, first game using Screen | 3.423 (3.258 to 3.499) | 1.428 (0.457 to 2.352) |
| Scene choice, first game using scene rays | 21.326 (21.037 to 24.723) | 4.533 (3.547 to 5.472) |

The first game picture has no scene-ray dispatch in all six Scene visits. The actual source dispatch appears only after both programs finish. The cold first game starts about as soon as Screen. Warm startup still varies, including time before the canvas loading picture; deferring a shader does not remove that cost. Optional work waits for the host's two-second settled interval and compiles one request at a time.

## Running frames during compilation

After the first game picture and through the first scene picture, the probe records synchronous host-step work, start-to-start gaps of the actual player loop, and a separate requestAnimationFrame observer. There are 3,983 measured host steps, 3,977 actual player gaps and 3,977 independent animation gaps across the six Scene visits.

| Measure | Largest observed | Over 100 ms |
|---|---:|---:|
| Synchronous host step | 5.20 ms | 0 |
| Actual player-frame gap | 44.40 ms | 0 |
| Independent animation gap | 44.60 ms | 0 |

Cold scene pipeline compilation lasts about 14 to 18 seconds in these sequential-background turns, compared with about 22 seconds while all foreground preparation was active in the preceding experiment. This is a different schedule, not a shader change or an isolated compiler speedup. The game continues submitting ordinary Screen pictures while it waits. A static mirror fixture does not establish smooth animation of a moving game, or behaviour on another GPU, browser or phone.

## Changeover pictures and history

The functional run first captures Screen, then captures it again four seconds later while the scene pair is pending. After the first scene-ray picture completes, the probe freezes the automatic loop and captures 32 more controlled live pictures. It reads the real uploaded dispatch uniforms, including source validation and temporal history. Capturing pictures perturbs scheduling and makes no frame-time claim.

| Stage | Coloured mirror pixels | Mean brighter red/blue channel |
|---|---:|---:|
| First Screen game | 0 | 20.928 |
| Still compiling | 0 | 20.875 |
| First scene picture | 8,143 | 243.363 |
| Scene picture 32 | 8,305 | 251.046 |

Across all 33 scene pictures, the largest mean is 251.080, just 0.014% above the settled picture. The first scene frame gives both source validation and scene history a seen value of zero, so neither accepts pre-changeover samples. Later frames resume their valid history. Both deliberate faults are caught independently: changing the actual uploaded source seen value to 99 fails the source assertion; doing the same to the temporal seen value fails the history assertion. These faults modify the upload before WebGPU receives it, not just the observed proof rows.

| Screen while compiling | First scene picture | Scene picture 32 |
|---|---|---|
| ![Compiling](mirrors-rays-background-pictures/compiling.png) | ![First scene](mirrors-rays-background-pictures/scene-0.png) | ![Settled](mirrors-rays-background-pictures/scene-32.png) |

The brightness assertion rejects an overshoot above 110% of the settled region. The actual result is much closer. This small, static fixture proves this changeover and its history reset; it is not a broad motion, convergence or lighting proof. The accepted bias in the [desktop report](mirrors-rays.md) remains.

## Repeating the experiment

On the stated base, apply the saved patch and build `examples/web_ray_check` to a separate browser delivery. The ordinary Screen delivery differs in only its settings choice. Use the swarm card runner for each timing turn:

```text
node tools/web/rays-startup.mjs SCREEN_DELIVERY BACKGROUND_DELIVERY OUT/background-N.json N --background
node tools/web/rays-changeover.mjs BACKGROUND_DELIVERY OUT/pictures
node tools/web/rays-changeover.mjs BACKGROUND_DELIVERY OUT/broken-source --break-source
node tools/web/rays-changeover.mjs BACKGROUND_DELIVERY OUT/broken-history --break-history
```

The last two commands must fail with their named pre-changeover-history assertion. The throwaway focused CPU test also passes: with neither or only one program ready it draws Screen, both ready enable scene history, the first scene frame is fresh, and exact preparation keeps both programs First. No full repository verification is claimed.
