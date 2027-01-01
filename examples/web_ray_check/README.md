# Unseen browser reflections

This tiny scene places a red and blue emissive wall behind the camera and a metal mirror in front. The full browser device sees the wall through software scene rays; the ordinary four-storage device uses Screen and sees no wall. No optional GPU feature is needed for the full-device path.

```text
blood run sack_tool.main -- build examples/web_ray_check --web --out build/web-rays
node tools/web/rays-prove.mjs build/web-rays OUT/proof
node tools/web/rays-prove.mjs build/web-rays OUT/broken --break-rays
python tools/web/rays-faults.py --out OUT/faults.json
```

The broken run must fail because the hidden wall disappears when actual scene dispatches are suppressed. The functional proof also destroys and recovers each of three devices without changing the saved world.

For startup comparisons, build a second delivery from the same fixture with only `.ScreenAndRays` changed to `.Screen`, then restore the source. Run `rays-startup.mjs SCREEN_DELIVERY RAY_DELIVERY OUT/startup-N.json N` for N=0,1,2 through the shared GPU turn runner when working in the swarm. Each turn uses a fresh browser profile per mode, then a warm visit, with mode order alternating. The probe observes the ordinary player loop and GPU completion, including the real loading picture. It does not time the loading picture as the game.

[Measurements and limits](../../docs/design/research/mirrors-rays-web.md) include the cold-start warning and ordinary starter size guard. Headless desktop Edge is not physical-phone evidence.

The [background feasibility experiment](../../docs/design/research/mirrors-rays-background.md) adds `--background` to the timing tool and uses `rays-changeover.mjs` for actual upload checks and pictures. It describes the temporary patch needed before the shared optional-pipeline API is available. The two independent stale-history controls are `--break-source` and `--break-history`; both must fail by name.
