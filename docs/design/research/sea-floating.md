# Floating crates and box hulls on the sea

PASS for the saved-sea body exchange and its native picture. Code `5593269f04699d966a9164eddb790059e09e5a9ed124b49d0bd6240905f51760`, base `0e8b1cb4c545c7f1b64a2677106f4538f2fa613c75cf171ca7bd320b829f5beb`, branch `feature/swarm-1-sea`, Blood 0.0.30. [Source, binary and image hashes and results](sea-floating.json). Full repository verification remains pending CI.

Save the same plain `liquid.Sea` that is lent for drawing. Give a crate or a closed box hull `liquid.Float` beside its dynamic body and collider, then opt in at the existing exchange:

```blood
liquid.step_with(mut w.liquid, w.transform, mut w.phys, mut cx, sea: .Some(w.sea))
phys3.step(mut w.phys, mut w.transform, mut cx)
```

Own physics keeps using `sack.Bodies`. Lift and bounded drag share the pool's eight vertical sample prisms. The sea height is queried at each world sample and fixed-step `cx.time.now`, including the existing double-precision phase reduction. Buoyancy is a force before physics; `Sea.lifts` also exposes its impulses for low-level users. No clock, picture or GPU answer enters the fixed step. Rendering clearness and roughness do not change lift. A paused zero-length step exchanges no body forces.

Each supported pool owns the buoyancy samples inside its XZ footprint, including an empty pool. The sea supplies the rest. A box across an edge therefore receives separate sample contributions without double lift. This is a rule for body support; it adds no pool/sea mixing simulation. Calls without a sea retain the pool force formula and pass the existing no-allocation unused-exchange test. Sea-only bodies need no pool solver or solver history and do not inherit the sixteen visual pool-footprint limit.

## Native picture

![A freely rolling cube and closed box hull on the shared gravity waves](sea-floating-pictures/crate-and-hull.png)

The fixture's crate is 0.8 m on each side; the hull is 3.2 x 0.6 x 1.3 m. Both have half the default water density, explicit mass and ordinary phys3 box colliders. Rails and the seat follow the hull pose. The cube can roll freely; the eight-prism model approximates a tilted hull. This is buoyancy for a closed box, without propulsion, a detailed hull solver, currents, displacement of the sea, or wakes.

`liquid_check.main -- sea-floating floating.png` makes this offscreen capture after 600 fixed steps and eight warm pictures, each with another fixed step. `vulkan` or `wgpu` selects the corresponding native backend. The fixture uses the existing simple sky and no Outdoors layer. It does not claim that the separate WebGPU atmosphere binding issue is fixed.

| Pair, 1280 x 720 | Pixels beyond 6/255 | Maximum channel delta | Result |
|---|---:|---:|---|
| Direct3D 12 and owned Vulkan | 4 / 921,600 | 10 | Pass |
| Direct3D 12 and native WebGPU | 5 / 921,600 | 10 | Pass |

Each backend ran the same fixed game and eight pictures once, in Direct3D 12, Vulkan, WebGPU order. The comparison uses the repository allowance of at most one pixel in 1,000 beyond 6/255. No performance claim is made for this fixture.

## Correctness

Liquid passes 50 tests, with 21 executed and 29 reused verdicts. All eight example tests execute and pass. Known calm-sea cases check full, half and dry displacement, zero-gravity lift, bounded drag and opposing spin torque. The waving case requires a torque that follows the queried spatial slope and a changed result at changed game time, then exact repetition at the original time. Optics settings produce exactly the same impulses.

The actual phys3 crate and hull settle within 1.5 cm of their analytic half-immersion centres and below 0.03 m/s in calm water, at a 20 km origin with game time starting at ten hours. That case simulates twenty seconds from the late-time origin, not ten hours of integration. Another twenty-second case checks finite, changing heave in waves. A new submerged body receives upward motion on its first step. `sack.try_game` checks the saved sea and bodies through snapshot continuation and repetition over 360 frames.

Six deliberate source faults each fail the selected runtime test: centre-only height sampling, doubled pool/sea lift, ignored sea choice, physics before lift, rendering clearness changing lift, and exchange while paused. Every source is restored byte for byte. API documentation is regenerated. No service operation or retained engine field was added.

The following [browser checkpoint](sea-browser.md) checks this sea on ordinary and baseline devices, under the sky already available there. Atmosphere integration remains separate.
