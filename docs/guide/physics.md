# Bodies, hands and cars

### A body that floats

`sack add liquid` brings the water. A `Pool` transform is the middle of its floor; its calm surface is `depth` above that. Give a body `liquid.Float` too. Call `liquid.step_with` before `phys3.step`: it reads each body's actual mass and motion and applies buoyancy. `Float` holds only size and drag. Own physics implements the small `sack.Bodies` contract; the liquid never depends on `phys3`. For pools and pours without floating bodies, use `liquid.step`.

<!-- program: floating_body -->
```blood
namespace guide.floating_body

const SIZE: math.Vec3 = math.Vec3 { x: 0.8, y: 0.8, z: 0.8 }

@derive(sack.Entity)
pub struct Wood {
    pub transform: sack.Transform3 = sack.Transform3.at(math.Vec3.new(0.0, 1.0, 0.0))
    pub body: phys3.Body = phys3.Body { mass: .Some(100.0) }
    pub collider: phys3.Collider = phys3.Collider.of(phys3.Shape.box(SIZE))
    pub floating: liquid.Float = liquid.Float { size: SIZE }
}

@derive(sack.Entity)
pub struct Bowl {
    pub transform: sack.Transform3 = sack.Transform3.at(math.Vec3.new(0.0, -2.0, 0.0))
    pub pool: liquid.Pool = liquid.Pool { size: math.Vec3.new(4.0, 3.0, 4.0), depth: 2.0, cell: 0.5 }
}

@derive(sack.World)
pub struct Water {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
    pub liquid: liquid.Part = liquid.Part {}
    pub woods: sack.Spawns<Wood> = sack.Spawns.new()
    pub bowls: sack.Spawns<Bowl> = sack.Spawns.new()
}

impl sack.Game for Water {
    fn start(mut cx: sack.Ctx) -> Water {
        let w = Water {}
        w.woods.add(Wood {})
        w.bowls.add(Bowl {})
        w
    }
    fn fixed_update(mut w: Water, mut cx: sack.Ctx) {
        liquid.step_with(mut w.liquid, w.transform, mut w.phys, mut cx)
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
}

test "wood settles across the waterline without a window or a graphics card" {
    let t = sack.headless<Water>()
    t.step(360)
    let .Some(e) = t.world.phys.body.first() else { return assert false }
    let .Some(at) = t.world.transform.get(e) else { return assert false }
    assert at.pos.y > 0.05 && at.pos.y < 0.4
    assert t.problem_text() == ""
}
```

For pictures, provide `liquid.Show` after `platform.Native` and call `liquid.show(w.liquid, w.transform)` in the closure of `platform.play_with`, beside `screen.show`. A newly created pool appears at its calm level on the first picture, also behind a paused title or loading page; no bootstrap simulation is needed. The fixed step never reads waves from the graphics card.

Open water is a saved `liquid.Sea { level: 0.0, wind: 6.0 }`, lent with `liquid.show_sea(w.sea)` under the same `liquid.Show`. There is no distant plate edge or pool solver. `w.sea.height(at, cx.time)` and `slope` use the same gravity waves as the picture, from 2.5 metres in wavelength up; smaller ripples only change the drawn normal. Drawing takes the scene's own picture time, so it interpolates with the game and stops while paused. With default coastal water, take the seabed about 8 metres below the mean surface before ending its mesh; `clearness: 4.0` makes tropical water and needs about 32 metres with the default matter. Pools and sea share sun, sky, absorption, scattering, refraction and air haze. Clear water reflects visible opaque things with a bounded screen search; a miss keeps the sky. The sea adds a narrow wave-driven foam line and wets visible ground and models near the waterline. Give a crate or closed box hull the same `liquid.Float` and pass `sea: .Some(w.sea)` to `liquid.step_with`, before the physics step. Its eight sample prisms use the saved sea at fixed-step `cx.time.now`, with no card feedback. A supported pool owns each sample within its XZ footprint, including an empty pool; the sea supplies the rest. [Details and the numerical probe](../../engine/liquid/README.md).

### Picking up a crate

Keep a `phys3.Hold` in the world and call `hand.update(mut w.phys, target, cx.time)` before `phys3.step`. `target` is a world point for the hand. `pick_nearest` searches the bodies already seen by physics; hand it the game's component store and a test for which things may be carried. `drop` leaves the body's gravity and momentum intact; `throw` adds an impulse. A blocked hand lets go after half a second, and `released()` returns its reason once. Reach, force, allowed gap and wait are settings on the hand. `phys2.Hold` has the same calls with `Vec2`.

<!-- program: carry_body -->
```blood
namespace guide.carry_body

@derive(sack.Component)
pub struct Supply { pub loose: bool = true }

@derive(sack.World)
pub struct Yard {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub supplies: sack.Store<Supply> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
    pub hand: phys3.Hold = phys3.Hold.new()
}

test "the hand carries an eligible body and throws it with momentum" {
    let w = Yard {}
    let e = w.ids.spawn()
    w.transform.add(e, sack.Transform3 {})
    w.supplies.add(e, Supply {})
    w.phys.body.add(e, phys3.Body { mass: .Some(10.0) })
    w.phys.collider.add(e, phys3.Collider.of(phys3.Shape.box(math.Vec3.ONE)))
    let cx = sack.Ctx {}
    cx.time.dt = sack.TICK
    phys3.step_for(mut w.phys, mut w.transform, mut cx, 0.0)
    let target = math.Vec3.new(0.0, 1.5, 0.0)
    assert w.hand.pick_nearest(mut w.phys, math.Vec3.ZERO, target, w.supplies) { item => item.loose } == .Some(e)
    for _ in 0..60 {
        w.hand.update(mut w.phys, target, cx.time)
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
    assert w.transform.get(e) is .Some(t) && t.pos.y > 1.4
    w.hand.throw(mut w.phys, math.Vec3.new(100.0, 0.0, 0.0))
    assert w.hand.held() is .None && w.hand.released() == .Some(.Thrown)
}
```

<!-- car recipe -->
### Driving a car

Add a `phys3.Car` to `w.phys.car` on the same entity as a dynamic body, collider and transform. Set its controls in `fixed_update`, then call `phys3.step` once. The step finds the entity's body, drives the car and retains its changing wheel data from its very first step. No separate initialization step or body ID is needed.

Use `car.edit(entity) { mut car => ... }` for one car, or `sack.each` for several. Read its wheels with `car.get(entity)`; `wheel.pose(transform)` gives each wheel's complete drawing transform. Its optional second transform places a rim, tyre or another model part relative to the wheel. The chassis's scale, suspension, steering and rolling are included. A program that uses a bare `phys3.Space` instead of a Part can still pass `body: id` to `Car.four` and call `space.drive` itself.

This complete game uses only built-in models. It accelerates with W or the right trigger, reverses with S or the left trigger, steers with A/D or the left stick, and brakes with Space or the bottom gamepad button. Its actions can use the same rebinding UI as other games. The three tests check the first step, retained wheels, pushing a crate and continuing from a snapshot. In this repository `blood run guide.car.main` opens it. In a project from `sack new --3d`, add `phys3` and use this world in the project's `main`.

<!-- file: examples/phys3_check/guide_car.blood -->
```blood
/// A complete car game: W/S drive, A/D or the left stick steer, and Space brakes.
namespace guide.car

const FORWARD: sack.Action = sack.Action { name: "Accelerate", buttons: [.W, .PadR2] }
const REVERSE: sack.Action = sack.Action { name: "Reverse", buttons: [.S, .PadL2] }
const LEFT: sack.Action = sack.Action { name: "Steer left", buttons: [.A] }
const RIGHT: sack.Action = sack.Action { name: "Steer right", buttons: [.D] }
const BRAKE: sack.Action = sack.Action { name: "Brake", buttons: [.Space, .PadSouth] }

/// Physics keeps the bodies, car controls and changing wheel state together.
@derive(sack.World)
pub struct Driving {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub mesh: sack.Store<sack.Mesh> = sack.Store.new()
    pub phys: phys3.Part = phys3.Part {}
}

fn box(mut w: Driving, pos: math.Vec3, sides: math.Vec3, body: phys3.Body, density: f32, colour: sack.Color) -> sack.Id {
    let e = w.ids.spawn()
    w.transform.add(e, sack.Transform3.at(pos))
    w.mesh.add(e, sack.Mesh { model: sack.BOX, stretch: sides, color: colour })
    w.phys.body.add(e, body)
    w.phys.collider.add(e, phys3.Collider { shape: phys3.Shape.box(sides), density })
    e
}

impl sack.Game for Driving {
    fn start(mut cx: sack.Ctx) -> Driving {
        let w = Driving {}
        let _ = box(mut w, math.Vec3.new(0.0, -0.5, 0.0), math.Vec3.new(200.0, 1.0, 200.0), phys3.Body.fixed(), 100.0, sack.Color.GRAY)
        let chassis = box(mut w, math.Vec3.new(0.0, 1.0, -8.0), math.Vec3.new(1.8, 0.6, 4.0), phys3.Body {}, 280.0, sack.Color.ORANGE)
        w.phys.car.add(chassis, phys3.Car.four(half: math.Vec3.new(0.8, 0.1, 1.3)))
        let _ = box(mut w, math.Vec3.new(0.0, 0.4, 8.0), math.Vec3.splat(0.8), phys3.Body {}, 100.0, sack.Color.GREEN)
        w
    }
    fn fixed_update(mut w: Driving, mut cx: sack.Ctx) {
        sack.each(mut w.phys.car) { _e, mut car =>
            car.throttle = (if FORWARD.held(cx.input) { 1.0 } else { 0.0 }) - (if REVERSE.held(cx.input) { 1.0 } else { 0.0 })
            car.steer = std.num.clamp((if RIGHT.held(cx.input) { 1.0 } else { 0.0 }) - (if LEFT.held(cx.input) { 1.0 } else { 0.0 }) + cx.input.stick(.Left).x, -1.0, 1.0)
            car.brake = if BRAKE.held(cx.input) { 1.0 } else { 0.0 }
        }
        phys3.step(mut w.phys, mut w.transform, mut cx)
    }
    fn draw(w: Driving, mut cx: sack.Ctx) {
        sack.draw_meshes(mut cx, w.transform, w.mesh)
        sack.read2(w.phys.car, w.transform) { _e, car, t =>
            for wheel in car.wheels {
                cx.scene.model(sack.BALL, wheel.pose(t), stretch: math.Vec3.new(0.28, wheel.radius * 2.0, wheel.radius * 2.0), color: sack.Color.BLACK)
            }
            cx.scene.look(t.pos.add(math.Vec3.new(0.0, 4.0, -9.0)), t.pos.add(math.Vec3.new(0.0, 0.5, 3.0)))
        }
        cx.scene.sun(math.Vec3.new(-0.5, -1.0, -0.3))
    }
}

/// Opens the car game with the ordinary native host.
pub fn main() -> u8 needs { platform.Computer } {
    provide { platform.Native } { platform.play<Driving>("A car") }
}

test "guide car components are ready at start and acquire their body on the first positive tick" {
    let t = sack.headless<Driving>()
    let .Some(e) = t.world.phys.car.first() else { assert false; return }
    assert t.world.phys.body_of(e).is_none() && t.cx.time.tick == 0
    assert t.world.transform.get(e) is .Some(at) && at.pos == math.Vec3.new(0.0, 1.0, -8.0)
    t.step(1)
    let .Some(car) = t.world.phys.car.get(e) else { assert false; return }
    assert t.world.phys.body_of(e) == .Some(car.body) && t.world.phys.space.has(car.body)
    assert t.problem_text() == ""
}

test "the guide car keeps its wheel state while accelerating and pushing a crate" {
    let t = sack.headless<Driving>(); t.step(120)
    t.hold(.W); t.step(120)
    let .Some(before) = t.world.phys.car.one() else { assert false; return }
    let turned = before.wheels[0].turned
    assert before.speed > 5.0 && before.wheels.all { wheel => wheel.ground.is_some() }
    t.step(120)
    let .Some(after) = t.world.phys.car.one() else { assert false; return }
    assert after.wheels[0].turned > turned + 10.0
    sack.read2(t.world.phys.body, t.world.transform) { e, body, at =>
        if body.kind == .Dynamic && !t.world.phys.car.has(e) { assert at.pos.z > 8.5 }
    }
    assert t.problem_text() == ""
}

test "the complete guide car continues from a snapshot with the same retained wheels" {
    let t = sack.headless<Driving>(); t.step(120); t.hold(.W); t.step(90)
    let back = sack.headless<Driving>()
    sack.restore(mut back.world, mut back.cx, sack.snapshot(t.world, t.cx)?)?
    // A resumed live run releases held inputs. Supply the same controls to both continuations.
    back.hold(.W)
    for _ in 0..60 { t.step(1); back.step(1); assert t.dump() == back.dump() }
    assert t.problem_text() == "" && back.problem_text() == ""
}
```
<!-- end car recipe -->

## What next

[Back to the first hour](../guide.md), or continue with [Ground, islands and large terrain](terrain.md).
