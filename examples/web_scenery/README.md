# Scenery in a browser

This game lends the same `fx.Stage` to `scenery.Scenery` on desktop and in the
ordinary generated browser host. It learns its bank before the first particle
plays. `air.Outdoors` receives volume smoke through the ordinary Scenery loan.

- **1:** campfire, sparks and card smoke.
- **2:** thick volume smoke.
- **4:** a distant campfire, where smoke gives way to cards.
- **3:** the next of thirteen GPU budget stress cases, including zero and one
  particle, nine oversubscribed effects and the three-effect bank.

Build with `sack build examples/web_scenery --web`. The proof tool uses a fresh
muted Edge session, real key events, native reference pictures, GPU particle
readbacks, repeated redraw and graphics-device loss:

```text
node tools/web/scenery-prove.mjs build/web/web_scenery proof native-pictures native-budgets.json --baseline
```

`--baseline` requests no optional features or raised limits and checks the
actual device has eight storage buffers, four writable textures and 32 colour
bytes per sample. Without the switch it uses the host's ordinary device
request. `web_scenery.pictures.main` writes the native reference pictures;
`web_scenery.budgets.main` writes the native count oracle with `--native`.
Both native helpers open no visible window or audio device.

[The measured report](../../docs/design/research/scenery-browser.md) records
the actual core-device pictures, package checks, optional payload and live
startup. The learned bank prepares before its first burst; its cold sprite
preparation can still cause a one-time CPU hitch.
