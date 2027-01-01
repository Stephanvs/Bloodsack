# Terrain first lent during play

This silent fixture starts with one terrain island. Press **N** to lend the other storage family while keeping the first. Seed 2 starts with ordinary terrain; seed 1 starts with paged terrain. Both sources are generated in memory.

`blood test examples/web_ground_late` runs both arrival orders against a controlled GPU driver. It holds the new family's four near/far shadow programs while allowing its two colour programs to finish. Existing terrain must keep drawing; new colour and shadow must wait together. Releasing the shadows admits both without a missing-program diagnostic.

Another renderer regression settles the first far-map cycle, holds the new shadow programs for 80 pictures under a fixed sun and camera, and then requires exactly one refresh: both distant-shadow layers clear and receive the new terrain. Unready paged programs also publish no accuracy note.

`blood run web_ground_late.native.main` runs the far-map audit with real Direct3D12, without a window or sound device. It writes the two final 480 by 270 pictures under `.scratch/ground-late-native`.

Build the browser delivery with `sack build examples/web_ground_late --web --out build/web/web_ground_late`. The normal baseline gate includes it as the fifth optional delivery argument:

```sh
node tools/web/baseline-prove.mjs STARTER_DELIVERY OUTPUT MODEL_DELIVERY TERRAIN_DELIVERY build/web/web_ground_late
```

`tools/web/ground-late.mjs` runs ordinary-first and paged-first on both full and default-limit Edge devices. It holds the actual new shadow pipeline promises, checks submitted colour/shadow commands and complete pictures, saves initial/pending/ready PNGs, and records the draw counts. Compilation waits redraw the cached scene without advancing the game. The initial pipeline cache must contain only the first storage family. These are correctness checks, not timing measurements.
