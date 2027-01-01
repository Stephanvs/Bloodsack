# Sea in the browser

The saved sea and two floating closed boxes use the normal host, with its existing simple sky and no Outdoors layer. No assets, native-only backend, card result or custom browser export is part of the game. H hides only the sea loan for a visible control; physics keeps the same saved sea.

Build with `sack build examples/web_sea --web`. The browser checkpoint checks both the ordinary device and `?test-device=baseline`, without a performance or physical-phone claim.

For deterministic pictures add `?manual&mute`, choose native quality, and advance 24 fixed steps from a fresh run. Wait for shader preparation, then redraw at zero time. H removes only the visible sea. The saved bodies continue to use the same sea for lift and drag. The [browser checkpoint](../../docs/design/research/sea-browser.md) records device limits, visibility controls, recovery and pictures.
