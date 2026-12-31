# What to look at after an update

The engine promises no backward compatibility before 1.0. Most changes are refused by the compiler, which says what to write. This page has the others: the ones after which a game still compiles and does something else. The newest is at the top.

## December 2026

- **Bright colours keep more of their colour up to four times white, and lamps far above that turn paler.** Every game that draws with `platform.Native` gets it. A sunset is more orange and a glowing sign more red, and a lamp of 64 times white has a whiter middle. **Look at what you made glow by hand:** a sign that you made brighter until it looked right may now be too strong in colour.
- **Rooms by day are no longer black.** With `light.Dynamic`, floors, ceilings and walls that look away from a door lost their light as soon as the sky outside was bright. They have it again. **Look at the lamps that you put into such a room to make up for it.**
- **Things face along `+Z`.** Lamps, panels and suns with a transform, ears, sounds with a cone, the walkers of `nav`, the cars of `phys3` and whatever a `cine` camera follows had their front at `-Z`. Models from glTF files have it at `+Z`, so a walker walked backwards. Now all of them face along `+Z`, and `t.right()` is `-X`. **Look at each lamp that you have turned by hand:** it shines the other way. `place.look_at(goal)` aims it, and `rotation.mul(math.Quat.from_rotation_y(std.f32.PI))` turns it as it was. The front wheels of a car made with `Car.four` are at `+Z`. 2D games, `scene.sun(way)` and `scene.look` are as before.
- **`cx.window.close()` ends the game with the next frame.** That one is the last, and `is_closing()` says so to every hook in it, as it does when the player closes the window. In a test, take one more step before you look.
- **`held` and `released` are never true together.** A click that began and ended between two runs of a hook is `held` in the first and `released` in the next. In a test, take one more step after a `tap` before you look for what `released` does.
