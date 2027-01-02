# Characters and animation from files

## 11. A character from a file

You have a model of a character from a shop or an artist: a `.glb` or `.gltf` file with pictures, a skeleton and clips. This game shows it, and it walks where the arrow keys point.

1. Put the file in the folder `assets` of your game. Its name there is what `sack.Model` names.
2. The package `figure` plays its clips. `sack add figure` brings it into a project of the tool, and `package.blood` lists it: `Dep { name: "figure" }`.

<!-- file: examples/stroll/stroll.blood -->
```blood
/// A character from a downloaded file walks where the arrow keys point, and strikes with the space bar.
namespace stroll

@derive(sack.World)
pub struct Stroll {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub mesh: sack.Store<sack.Mesh> = sack.Store.new()
    pub people: figure.Part = figure.Part {}
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Stroll, mut cx: sack.Ctx) }

/// Metres a second.
const SPEED: f32 = 1.0

/// Walks and turns with the arrow keys. The names of the clips are those in the file.
@derive(System)
fn walk(mut transform: sack.Store<sack.Transform3>, mut people: sack.Store<figure.Figure>, input: sack.Input, time: sack.Time) {
    let way = input.move_dir()
    let goes = way != math.Vec2.ZERO
    sack.both2(mut transform, mut people) { _, mut t, mut f =>
        if input.pressed(.Space) {
            f.clip = "1H_Melee_Attack_Chop"
            f.once = true
            // From its start, also when the last blow is not over.
            f.again()
        }
        // A blow goes on to its end, and then the character stands or walks again.
        if !f.once || f.ended() {
            f.once = false
            f.clip = if goes { "Walking_A" } else { "Idle" }
        }
        // The feet step as fast as the character moves.
        f.pace = if goes && !f.once { SPEED } else { 0.0 }
        if goes && !f.once {
            let to = math.Vec3.new(way.x, 0.0, -way.y)
            t.look_at(t.pos.add(to))
            t.pos = t.pos.add(to.scale(SPEED * time.dt))
        }
    }
}

@derive(System)
fn light_up(mut scene: sack.Scene) {
    scene.look(math.Vec3.new(0.0, 2.5, 5.0), math.Vec3.new(0.0, 1.0, 0.0))
    scene.sun(math.Vec3.new(-0.5, -1.0, -0.6))
    scene.model(sack.GROUND, sack.Transform3 {})
}

impl sack.Game for Stroll {
    fn start(mut cx: sack.Ctx) -> Stroll {
        let w = Stroll {}
        let hero = w.ids.spawn()
        w.transform.add(hero, sack.Transform3 {})
        w.mesh.add(hero, sack.Mesh { model: sack.Model { path: "rogue.glb" } })
        w.people.figure.add(hero, figure.Figure {})
        w
    }
    fn fixed_update(mut w: Stroll, mut cx: sack.Ctx) {
        System_for_walk(mut w, mut cx)
        // Plays the clip and bends the mesh.
        figure.step(mut w.people, w.transform, mut w.mesh, mut cx)
    }
    // Loads the file. This goes on while the game is paused, so whatever loads stands here.
    fn update(mut w: Stroll, mut cx: sack.Ctx) { w.people.exchange(w.mesh, mut cx) }
    fn draw(w: Stroll, mut cx: sack.Ctx) {
        System_for_light_up(w, mut cx)
        sack.draw_meshes(mut cx, w.transform, w.mesh)
        for line in w.people.problems() { cx.scene.ui.text(line) }
    }
}
```

| Line | What it does |
|---|---|
| `sack.Mesh { model: .. }` | Shows the model where the `Transform3` of the entity is. The pictures come along |
| `figure.Figure {}` | Lets it play clips. `clip` is a name from the file, and `w.people.clips("rogue.glb")` lists them |
| `f.once`, `f.again()`, `f.ended()` | A blow plays once. `again` starts it over, or the second blow would show nothing. `ended` says that it is over |
| `f.pace` | How fast the character moves, in metres a second. Then its feet do not slide. Below 0 it walks backwards |
| `f.feet` | How far the feet are below the place of the entity. A body of `phys3` has its place in the middle, so write `f.feet = m.feet()` for its `phys3.Mover`, or the character floats |
| `figure.step(..)` | Plays every character on by a step and bends its mesh. It stands in `fixed_update`, after your own systems |
| `w.people.exchange(..)` | Loads the files that the meshes name. It stands in `update`, which goes on while the game is paused |
| `scene.look`, `scene.sun` | The camera and the light. The game sets both again for every picture |
| `sack.draw_meshes(..)` | Draws every entity with a mesh. In 3D nothing draws itself |
| `w.people.problems()` | What is wrong: a file that is missing, a clip that is not in it |

A character in a file looks along `+Z`, and up is `+Y`. A unit is a metre.

**How detailed may a character be?** As detailed as you like, for a crowd that stands farther away. The engine makes simpler versions of every model by itself and shows them where nobody can tell the difference. `sack bake` and `sack pack` make them for good. While you work, a thread makes them after the game has started. Milliseconds of an RTX 3090 for the picture and the shadows of the sun, at 2560 by 1440:

| Crowd | Without them | With them |
|---|---|---|
| 200 characters of 4,000 triangles, 30 to 100 metres away | 0.4 | 0.4 |
| 200 characters of 70,000 triangles, 30 to 100 metres away | 3.0 | 0.6 |
| 1,000 characters of 70,000 triangles, up to 200 metres away | 12.8 | 1.4 |

A light character gains nothing and needs nothing. Close to the camera every one is drawn whole, so a crowd in front of it costs what its triangles cost.

Whatever loads stands in `update`. On a loading page `fixed_update` stands still, and a character that is loaded there would never come. With [`engine/pages`](../../engine/pages/package.blood) the page waits for the characters when you write `loading: pages.progress(w.people.store)` in its `Look`.

The meshes and the pictures need no line of yours. `draw` goes on behind the page, and the page stays until every model and picture that you draw there is loaded. So draw your game also while a page is open: with `if !w.front.playing() { return }` at the top of `draw` the page has nothing to wait for. It does not know what no picture has named yet, such as an enemy that comes in after a minute.

On SDL, the host first shows a plain progress bar while it prepares the chosen drawing programs. As soon as the menu painter is ready, it shows the UI lent with `screen.show` over a plain colour, leaving the 3D scene out until its chosen programs are ready. The same letters, images and buffers continue into the complete game picture. A game without a lent UI keeps the host bar. The window continues taking events between portions. One driver call cannot be divided and can still make an update stutter. Other settings are made when requested, and a program missing from the inventory is made on demand and named once in `problems()`; the gap does not end the game.

Lend an empty GPU effects stage during loading too. When a bank is deliberately hidden until later, declare it with `scenery.Shown { known: .Some(w.fx.stage) }`. That prepares its learned programs and resources without playing its pending steps. A plain 2D game without a loading page keeps its on-demand opening path.

The same Scenery loan works in browser builds on core WebGPU limits, without optional features. [The browser effects example](../../examples/web_scenery/README.md) and [its native comparisons](../design/research/scenery-browser.md) cover fire, sparks, card smoke, volume smoke, integer particle budgets and device recovery. A recovered device discards flying GPU particles; continuing streams refill as the game takes new fixed steps. Browser GPU particles use a visual tolerance rather than native bit equality. Gameplay that needs particle facts uses a CPU stage.

When a game begins anew, give the new world the files of the old one. In the function that makes it, write `people: figure.Part { figure: sack.Store.new(), ..people }`, where `people` is `std.mem.replace(mut w.people, figure.Part {})`. Otherwise the clips load again, and the hero stands stiff for the first few pictures.

While you work on the file, start the game with `--watch`: `blood run stroll.cli.main -- --watch`. The mesh, the pictures and the clips are then new as soon as you save them. A run in which a file changed cannot be played back with `--replay`, because no folder holds both forms of the file.

The model here is `examples/walkers/assets/rogue.glb`, which is in the public domain. A test gives it to the game as bytes, because a test reads no asset folder by itself: `provide { std.sys.Host } { sack.headless<Stroll>(files: headless.files()?) }`. `headless.files()` reads the folder `assets`, and `headless.files("examples/walkers/assets")` another one. A game from `sack new` has it in its first test. `main` is the one of program 10, in a package of its own: [`examples/stroll_cli`](../../examples/stroll_cli).

### Choosing animation by where the character should go

`anim.Matcher` replaces the hand-written animation state machine. Bake a shared `anim.MotionSet`
after loading ordinary clips and registering the two feet. The one `m.follow` call below takes a
world-space stick velocity and the actual character transform. It predicts a curved path, chooses a
clip and second, and keeps the existing inertial transitions and foot locks. Pass the remaining
`nav.Route.points` to `anim.Trajectory.way` for a navigation path. The inspector shows the candidate,
pose and path errors, and whether it caused a transition.

This complete example draws the character's joints. `matching.collection()` supplies the disclosed
procedural stand-in clips in [examples/matching/clips.blood](../../examples/matching/clips.blood); they
are not motion capture. For glTF, bake the same set from the rig and clip handles that the file loaded.
The [design and measurements](../design/motion-matching.md) give the limits and the comparison.

<!-- motion-matching-program -->
<!-- file: examples/matching/matching.blood -->
```blood
/// A whole game with one new animation component and one selection call. See clips.blood for the
/// generated stand-in assets; a loaded glTF rig uses the same MotionSet.build call.
namespace matching

/// A character follows the world-space direction of the arrow keys, without an animation state machine.
@derive(sack.World)
pub struct Matching {
    pub ids: sack.Entities = sack.Entities.new()
    pub anim: anim.Part = anim.Part {}
    pub matcher: sack.Store<anim.Matcher> = sack.Store.new()
    pub transform: sack.Store<sack.Transform3> = sack.Store.new()
    pub set: anim.MotionSet
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Matching, mut cx: sack.Ctx) }

@derive(System)
fn follow(mut matcher: sack.Store<anim.Matcher>, mut animator: sack.Store<anim.Animator>, transform: sack.Store<sack.Transform3>, rigs: anim.Rigs, set: anim.MotionSet, input: sack.Input) {
    let stick = input.move_dir()
    let wanted = math.Vec3.new(stick.x, 0.0, -stick.y).scale(2.4)
    sack.both3(mut matcher, mut animator, transform) { _, mut m, mut a, t =>
        m.follow(set, rigs.get(a.rig), mut a, anim.Trajectory.velocity(wanted, t))
    }
}

@derive(System)
fn feet(mut animator: sack.Store<anim.Animator>, transform: sack.Store<sack.Transform3>, rigs: anim.Rigs, time: sack.Time) {
    sack.each2(mut animator, transform) { _, mut a, t =>
        a.stand(rigs.get(a.rig), anim.Transform { pos: t.pos, rotation: t.rotation }, time.dt) { _ => anim.Ground {} }
    }
}

@derive(System)
fn draw(animator: sack.Store<anim.Animator>, transform: sack.Store<sack.Transform3>, mut scene: sack.Scene) {
    scene.sun(math.Vec3.new(-0.5, -1.0, -0.5))
    scene.model(sack.GROUND, sack.Transform3 {})
    sack.read2(animator, transform) { _, a, t =>
        scene.look(t.pos.add(math.Vec3.new(2.5, 2.0, 4.0)), t.pos.add(math.Vec3.Y.scale(0.7)))
        for joint in a.model {
            scene.model(sack.BALL, sack.Transform3 { pos: t.pos.add(t.rotation.mul_vec3(joint.pos())), scale: 0.07 }, color: sack.Color.rgb(0.25, 0.65, 0.8))
        }
    }
}

fn build_game() -> Matching fails { anim.Error } {
        let (rig, set, _) = collection()?
        let w = Matching { set: move set }
        let body = w.anim.rigs.add(move rig)
        let e = w.ids.spawn()
        w.transform.add(e, sack.Transform3 {})
        w.anim.animator.add(e, anim.Animator { rig: body })
        w.matcher.add(e, anim.Matcher.for_entity(e))
        w
}

impl sack.Game for Matching {
    fn start(mut cx: sack.Ctx) -> Matching {
        build_game() catch { anim.Error { why } => { assert why == ""; Matching { set: anim.MotionSet.empty() } } }
    }
    fn fixed_update(mut w: Matching, mut cx: sack.Ctx) {
        System_for_follow(mut w, mut cx)
        anim.System_for_animate(mut w.anim, mut cx)
        anim.carry(mut cx, mut w.transform, w.anim.animator)
        System_for_feet(mut w, mut cx)
        anim.trail(mut cx, mut w.anim.animator, w.anim.rigs, w.transform)
        anim.System_for_skin(mut w.anim, mut cx)
    }
    fn draw(w: Matching, mut cx: sack.Ctx) { System_for_draw(w, mut cx) }
}
```
<!-- /motion-matching-program -->

## Switch the animation with gameplay

<!-- find: switch animation state, idle to walk, change the clip. -->

For `figure`, choose the named clip before `figure.step`. Use names from `people.clips(model.path)`; a missing name is a problem, not an invented animation. Calling this every step keeps the current clip going. Set `once` and call `again()` for a fresh one-shot action.

<!-- program: switch_animation -->
```blood
namespace guide.switch_animation

fn choose(mut person: figure.Figure, moving: bool) {
    person.clip = if moving { "Walk" } else { "Idle" }
    person.once = false
}

test "movement chooses a looping walk and stopping chooses idle" {
    let person = figure.Figure {}
    choose(mut person, true)
    assert person.clip == "Walk" && !person.once
    choose(mut person, false)
    assert person.clip == "Idle"
}
```

## A weapon in a hand

<!-- find: attach a weapon, hand socket, hold a sword on an animated joint. -->

`sack add anim` brings the pose-level functions. Find the hand once with `rig.skeleton.joint("Hand")`, or `people.joint(model.path, "Hand")` after the file arrives. After animation has advanced, its pose gives the hand in model space. Compose that with the character's place. This draws an unskinned prop at the hand; the prop's authored origin is its grip. The joint's scale becomes the prop's stretch.

<!-- program: hand_weapon -->
```blood
namespace guide.hand_weapon

fn weapon(mut scene: sack.Scene, actor: anim.Transform, skeleton: anim.Skeleton, pose: anim.Pose, hand: u32) {
    let grip = actor.mul(skeleton.place(pose, hand))
    let place = sack.Transform3 { pos: grip.pos, rotation: grip.rotation }
    scene.model(sack.BOX, place, stretch: grip.scale)
}

test "the prop follows the animated hand through the character's place" {
    let skeleton = anim.Skeleton.build([anim.Joint { name: "Hand", rest: anim.Transform.at(math.Vec3.X) }])?
    let scene = sack.Scene.new()
    weapon(mut scene, anim.Transform.at(math.Vec3.new(10.0, 0.0, 0.0)), skeleton, skeleton.rest().to_owned(), 0)
    assert scene.draws3.len() == 1 && scene.draws3[0].pos == math.Vec3.new(11.0, 0.0, 0.0)
}
```

Replace `sack.BOX` with the weapon's model. Use the character's shown transform when drawing, and its true transform for a weapon's gameplay collider.

## What next

[Back to the first hour](../guide.md), or continue with [Models, lamps and effects in 3D](3d.md).
