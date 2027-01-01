# Browser model and solid-surface proof

This silent fixture draws an animated skinned GLB, a plain multi-file glTF,
cut-out and mirrored two-sided panels, a glass pane, and a reflective floor.
Temporal antialiasing and motion blur exercise material and motion outputs.
Space starts movement; before that the pose stays fixed while files and programs
load. All geometry and textures are small original generated test data.

From the repository root on Windows:

```text
python examples/web_solid_check/make.py
blood run sack_tool.main -- build examples/web_solid_check --web
blood build web_solid_check.reference.main --dev -o .scratch/model-native.exe
.scratch/model-native.exe
```

The native executable uses SDL Direct3D 12 offscreen, without opening a window
or sound device. It writes the three reference frames and submitted view numbers
under `.scratch/phone-web/model-native`. Create a case file, for example
`.scratch/model-cases.json`:

```json
[
  {
    "name": "solid_basic",
    "delivery": "build/web/web_solid_check",
    "compare": true,
    "native": ".scratch/phone-web/model-native",
    "recovery": true
  }
]
```

Then run the isolated muted Edge gate:

```text
node tools/web/phone-prove.mjs .scratch/model-cases.json .scratch/model-proof --models-only
```

This mode checks the actual imported model kinds, three native pictures and
graphics recovery on the ordinary device. The native reference expects a
full-limit device with at least 36 colour-attachment bytes per sample. It uses
the repository's existing tolerance: at most one pixel in a thousand over 6/255.
`--omit-model-files` and `--broken-model` are deliberate failure controls.

After the separate restricted-device rendering changes are joined, omit
`--models-only` to include the full-budget/core-Film/baseline comparisons from
the phone trial. The actual core-limit device has no optional features;
its split-pass motion must agree with the combined path. `--break-motion`
corrupts just the served split shader and must fail the moving pictures. None
of these controls edits a delivered file. Full-size PNGs, device metadata,
actual loaded-model reports and channel differences go to the output folder.
This is desktop browser emulation, not a physical phone test.

## Fast baseline round

After building a fresh 3D starter and this fixture, run:

```text
node tools/web/baseline-prove.mjs PATH_TO_STARTER_DELIVERY .scratch/baseline
```

The optional third argument replaces `build/web/web_solid_check`. This one
command opens fresh muted headless Edge profiles with exactly the default
limits and no optional features. It runs the starter's complete portrait and
landscape touch flow, checks score contrast and the horizon, then loads all five
animated fixture models at frames 12, 24 and 36 and checks device recovery. It
keeps the reflection history active. It normally finishes within a minute or
two using already built deliveries. It reports actual execution; run the native
model comparison above separately for pixel agreement.
