# Terrain paths in Edge

This fixture draws the same island as ordinary or paged ground. L turns material layers on and off, P changes storage, and H hides the terrain. The default is ordinary ground without layers. Its supplied page is generated from the same height function; it needs no asset files. Both storage families are lent from the first picture, with the unused island out of view. This matrix tests their drawing paths independently; late arrival of another family is a separate case.

Build it before the regular baseline gate:

```sh
sack build examples/web_ground_modes --web --out build/web/web_ground_modes
node tools/web/baseline-prove.mjs STARTER_DELIVERY OUTPUT MODEL_DELIVERY build/web/web_ground_modes
```

The gate first runs `tools/web/ground-layout-test.py` with Blood on PATH. It discovers every generated ground entry, calculates each uniform's WGSL layout, and compares its minimum with the actual CPU packets. The capture includes the shared frame and the inline instance block's driver writes. A new uniform type needs a packet sample, and an unknown layout form fails explicitly.

It then runs all four modes on both an ordinary Edge device and the baseline device with default limits and no optional features. Every terrain picture must differ visibly from an out-of-view control, and material layers must change the picture in both storage modes. It checks the world switches, complete presentation, empty GPU and game diagnostics, and unchanged game state while pending drawing programs finish. The browser is isolated, muted, and closed after the proof. These are functional checks, not timing measurements or a physical phone test.

The default terrain argument of `baseline-prove.mjs` is `build/web/web_ground_modes`. To run only this part, give `phone-prove.mjs` a JSON case with `name`, `delivery`, and `terrain: true`.
