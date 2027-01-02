# How to write a game

Begin with a game you can play. Change its colour, change its speed, then draw something of your own. The first three edits below need only `game/game.blood`; the next pages explain how the pieces work.

## From nothing to a running game

Start in the engine's folder, with Blood installed. These commands create your own project beside it and open its game:

```sh
blood run sack_tool.main -- new ../my_game
cd ../my_game
blood run sack_tool.main -- run
blood run sack_tool.main -- check
```

You should see a title with **Play**. Press Enter or click Play: yellow stars fall towards a blue basket. Move with A/D, the arrow keys or the left stick. Three missed stars end the game. Close the window to return to the terminal. The last command checks the game and its tests.

The project has its own engine, guide and API pages. You can read its topic pages offline. For 3D, use `new ../my_game --3d`; the colour and movement ideas are the same, and [the 3D page](guide/3d.md) explains models, lamps and effects. On Linux, follow [the SDL setup](linux.md) first.

Without a window or graphics card, use `blood run sack_tool.main -- shot --replay play.txt`. Open `game.png`: it shows gameplay after the recording presses Play. Without `--replay play.txt`, the picture shows the title.

## 1. Change a colour

Open `game/game.blood` and find `fn draw_basket`. Its rectangle has this colour:

```text
color: sack.Color.rgb(0.45, 0.75, 1.0)
```

Replace just that expression with:

```text
color: sack.Color.ORANGE
```

Save, then run `blood run sack_tool.main -- run` again and press Play. **The basket should now be orange.** The stars, movement and score stay as they were. Use the same `shot --replay play.txt` command if you are working without a window.

## 2. Choose the speed

Find `fn steer`. Change the `15.5` in its velocity line to `8.0`. Save and run again. **The basket should take about twice as long to cross the screen.** It is a speed in metres per second; the engine's fixed step applies the elapsed time.

## 3. Draw something of your own

Still in `fn draw_basket`, add this line after `scene.background = ...`, before the join that draws the basket:

```text
scene.shape(sack.Shape2.circle(math.Vec2.new(-9.0, 5.0), 0.7), color: sack.Color.YELLOW)
```

Save and run. **A small yellow sun should now stay near the upper left of the play area.** Change `-9.0` and `5.0` to move it, or `0.7` to make it bigger. The camera fits a world 32 metres wide and 18 high, centred at zero; X goes right and Y goes up.

![After the three edits: an orange basket and a yellow sun.](guide/pictures/first-changes.png)

Run `blood run sack_tool.main -- check` after your edits. If it names a line, correct the first error first. [Finding mistakes](guide/testing.md) explains the messages, tests and inspector.

## Where your game goes

| Place | What to put there |
|---|---|
| `World` and its components | What exists and what it remembers |
| `fixed_update` and the systems it calls | Moving, scoring, enemies and the rules, 60 times a second |
| `update` | Menus and loading, also while paused |
| `draw` | This picture, looking at the world without changing it |
| `show_pages` at the bottom | The title, pause, settings and score over the game |
| `assets/` | Your pictures, models, sounds and fonts |

Keep the starter's pages while you change the game. Play and Again already restart it. For a different game, replace its old `game/game_tests.blood` too: those tests describe catching stars. Keep tests for your own rules and `sack.try_game`.

## One whole moving picture

This small complete program shows the three hooks together, without pages or a custom system trait. Its test holds D and checks movement and the drawn colour. The [components page](guide/components.md) then shows how to split larger rules into systems.

<!-- program: first_picture -->
```blood
namespace guide.first_picture

@derive(sack.World)
pub struct Dot {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
}

impl sack.Game for Dot {
    fn start(mut cx: sack.Ctx) -> Dot {
        cx.camera.fit(math.Vec2.new(16.0, 9.0))
        let w = Dot {}
        let e = w.ids.spawn()
        w.transform.add(e, sack.Transform2 {})
        w
    }
    fn fixed_update(mut w: Dot, mut cx: sack.Ctx) {
        let step = cx.input.move_dir().scale(4.0 * cx.time.dt)
        sack.each(mut w.transform) { _, mut t => t.pos = t.pos.add(step) }
    }
    fn draw(w: Dot, mut cx: sack.Ctx) {
        cx.scene.background = sack.Color.rgb(0.04, 0.05, 0.12)
        sack.read(w.transform) { _, t =>
            cx.scene.shape(sack.Shape2.circle(t.pos, 0.5), color: sack.Color.ORANGE)
        }
    }
}

test "the orange dot moves right when D is held" {
    let t = sack.headless<Dot>()
    t.hold(.D)
    t.step(30)
    assert t.world.transform.one() is .Some(at) && (at.pos.x - 2.0).abs() < 0.001
    assert t.scene.draws2.len() == 1 && t.scene.draws2[0].color == sack.Color.ORANGE
}

test "the small game holds together" { assert sack.try_game<Dot>() == "" }
```

## Seven Blood rules

Seven rules of Blood are enough to begin.

- There are no imports. You write the full name, such as `sack.Store`.
- `let` makes a variable, and you may change it. A line has no semicolon.
- A parameter `x: T` is only looked at. `mut x: T` may be changed, and the call says so too: `f(mut x)`.
- `.Some(x)` and `.None` are the two cases of an `Option`. `if o is .Some(x) { .. }` looks inside.
- A block after a call is a function that the call runs: `sack.read(store) { e, x => .. }`.
- A number needs a type. `let n: u64 = 0` has one, and so has `0.5` in a field of type `f32`.
- A label names a field of the struct that is the last parameter, and never a parameter. Right: `scene.shape(s, color: c)` and `sack.pixels(48.0)`. Wrong: `sack.pixels(per_metre: 48.0)`. `color:` alone does not stand for `color: color`. [`api.md`](api.md) shows such a struct as `how: ShapeStyle`.

[`api.md`](api.md) has a table of all packages and lists the public types and functions of each. `blood show sack.Sprite` prints one with its comment, also in your own game. In the engine's repository, [`examples/town`](https://github.com/Stephanvs/Bloodsack/tree/main/examples/town) is a game of forty components from three modules.

## Choose the next thing

| Topic | What is there |
|---|---|
| [Components and systems](guide/components.md) | Complete programs and the details for this topic |
| [Input, menus and sound](guide/menus.md) | Complete programs and the details for this topic |
| [Records, saved runs and updates](guide/saving.md) | Complete programs and the details for this topic |
| [Models, lamps and effects in 3D](guide/3d.md) | Complete programs and the details for this topic |
| [Bodies, hands and cars](guide/physics.md) | Complete programs and the details for this topic |
| [Ground, islands and large terrain](guide/terrain.md) | Complete programs and the details for this topic |
| [Characters and animation from files](guide/characters.md) | Complete programs and the details for this topic |
| [Levels and tile rooms](guide/levels.md) | Complete programs and the details for this topic |
| [Running a game in a browser](guide/browser.md) | Complete programs and the details for this topic |
| [Tests, pictures and finding mistakes](guide/testing.md) | Complete programs and the details for this topic |

## Links from earlier pages

<a id="text-and-font-assets"></a>

[Text and font assets](guide/menus.md#text-and-font-assets).

<a id="a-frame-layer-of-your-own"></a>

[A frame layer of your own](guide/3d.md#a-frame-layer-of-your-own).
