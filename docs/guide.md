# How to write a game

Begin with a game you can play. Change its colour, change its speed, then draw something of your own. The first three edits below need only `game/game.blood`; the next pages explain how the pieces work.

## From nothing to a running game

Start in the engine's folder, with Blood installed. These commands create your own project beside it and open its game:

First try: allow about a minute to get set up, then a minute or two for the first native build; slower computers can take longer. The first `blood run` may also compile the tool before it can print progress. Once `sack` is running, a long build names its task and elapsed time every ten seconds. Later edits reuse the engine's build data and usually rebuild in seconds.

```sh
blood run sack_tool.main -- new ../my_game
cd ../my_game
blood run sack_tool.main -- run
blood run sack_tool.main -- check
```

You should see a title with **Play**. Press Enter or click Play: yellow stars fall towards a blue basket. Move with A/D, the arrow keys or the left stick. Three missed stars end the game. Close the window to return to the terminal. The last command checks the game and its tests.

The project has its own engine, guide and API pages. You can read its topic pages offline. For **3D**, add `--3d` to the first command: the basket is a blue ball on a green yard, and W/A/S/D moves it. Follow the matching column below; [the 3D page](guide/3d.md) goes further. On Linux, follow [the SDL setup](linux.md) first.

Without a window or graphics card, use `blood run sack_tool.main -- shot --replay play.txt`. Open `game.png`: it shows gameplay after the recording presses Play. Without `--replay play.txt`, the picture shows the title.

## 1. Change a colour

Allow about a minute to find and edit the line, then wait for the shorter rebuild.

Open `game/game.blood`:

| | 2D | 3D (`--3d`) |
|---|---|---|
| Find | `fn draw_basket`, its rectangle's colour | `struct BasketKind`, its mesh's colour |
| Replace | `sack.Color.rgb(0.45, 0.75, 1.0)` | `sack.Color.rgb(0.2, 0.5, 1.0)` |
| With | `sack.Color.ORANGE` | `sack.Color.ORANGE` |

Save, then run `blood run sack_tool.main -- run` again and press Play. **The basket or ball should now be orange.** Use the same `shot --replay play.txt` command without a window.

## 2. Choose the speed

This edit takes a few seconds. Let the rebuild finish before comparing the movement.

Find `fn steer`:

| | 2D | 3D (`--3d`) |
|---|---|---|
| Change the speed | `15.5` to `8.0` | `scale(7.0)` to `scale(3.5)` |

Compare before and after with `blood run sack_tool.main -- shot --replay move.txt`. This recording presses Play, waits for loading, then holds D for **half a second**. Before the edit it travels 7.75 metres in 2D or 3.5 in 3D; afterwards, 4 or 1.75. **The second picture should stop about halfway to the first position.** Neither reaches the edge, so clamping cannot hide the difference. Speeds are metres per second.

## 3. Draw something of your own

Allow another minute to add and adjust this line. The first software `shot` build can take a minute of its own; following pictures reuse it.

**2D:** in `fn draw_basket`, add this line after `scene.background = ...`, before the join that draws the basket:

```text
scene.shape(sack.Shape2.circle(math.Vec2.new(-9.0, 5.0), 0.7), color: sack.Color.YELLOW)
```

**3D:** in `fn draw_yard`, after `scene.sky.ground = ...`, add a yellow ball above the yard:

```text
scene.model(sack.BALL, sack.Transform3 { pos: math.Vec3.new(-4.0, 3.0, -4.0), scale: 1.4 }, color: sack.Color.YELLOW)
```

Save and run, or take another `shot --replay play.txt`. **A yellow sun marker should stay near the upper left of the play area.** In 2D, `[-9, 5]` is its centre and `0.7` its radius. In 3D, `[-4, 3, -4]` is its place and `1.4` its diameter; +Y is up. This is a drawn shape, so the existing sunlight stays as it was.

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

## Find the thing you want

| First-game task | Begin with | Complete recipe |
|---|---|---|
| Something moves | `Transform2.pos`, `Velocity2.linear`, then `sack.move2` in the fixed step | [Components](guide/components.md) |
| A picture or model from a file | `sack.Image { path: "hero.png" }` or `sack.Model { path: "hero.glb" }` | [Models and file characters](guide/characters.md) |
| A sound | `cx.audio.play(sack.COIN)` or a named `sack.Sound { path: "catch.wav" }` | [Sound](guide/menus.md#music-and-sounds-from-files) |
| A click | `cx.input.pressed(.MouseLeft)`; position is `cx.input.pointer` | [Input](guide/menus.md#5-keys-a-pause-and-what-is-on-the-screen) |
| Text on the screen | `cx.scene.ui.text("Score 3")` | [Menus and text](guide/menus.md) |
| A score that is kept | `cx.save.keep_max("best", points)` | [Records](guide/saving.md#keep-a-high-score) |
| An enemy that chases | `nav.seek(at, target, 3.0)` gives its wanted velocity | [Chasing](guide/components.md#an-enemy-that-chases) |
| Slow motion, a hit stop | `cx.time.slow(0.0, 0.08)` stops everything for an instant | [Slow motion](guide/components.md#slow-motion-and-a-hit-stop) |
| A level from a file | `worlds.open_file(mut w, mut cx, LEVEL)` with a `sack.Asset` | [Levels](guide/levels.md) |
| A lamp | `cx.scene.light(sack.Light.lamp(1000.0), sack.Transform3 {})` | [A box and lamp](guide/3d.md#first-a-box-and-a-lamp) |
| A menu button | `v.button("Play", .Play)` inside the view lent by `show` | [Buttons](guide/menus.md#buttons-a-dialog-and-a-slider) |

## What is ready made

Use `blood run sack_tool.main -- find smoke` to search by purpose, then `blood show fx.smoke_column` to read its exact signature. `chase`, `save` and `button` work too. These lookups read the local API and need no network.

An exact name works in the same command: `sack find worlds.Grid` shows the type and lists its associated functions. Types found by purpose list them too. A missing optional package says `sack add NAME`; `sack find phys2.Shape.box` points to the 2D rectangle and its 3D counterpart. The compiler's `blood show` remains available for a full reference.

<!-- ready-made: begin -->
| Ready made | Names from the source | Begin with |
|---|---|---|
| Effects | `fx.campfire()`, `fx.sparks()`, `fx.smoke_column()`, `fx.rain()`, `fx.snow()`, `fx.firework()`, `fx.explosion()`, `fx.portal()`, `fx.healing()`, `fx.landing_dust()`, `fx.fountain()`, `fx.fireflies()`, `fx.comet()`, `fx.slash_hit()`, `fx.pickup()`, `fx.blast()` | `fx.library()` lists them; learn one on an effects stage |
| Sounds without files | `sack.CLICK`, `sack.COIN`, `sack.JUMP`, `sack.HIT`, `sack.BOOM`, `sack.CHIME` | `cx.audio.play(sack.COIN)` |
| Shapes | `sack.BOX`, `sack.BALL`, `sack.GROUND`, `sack.Shape2.circle(...)`, `sack.Shape2.rect(...)` | `scene.model` in 3D; `scene.shape` in 2D |
| Pages | `Loading`, `Title`, `Join`, `Play`, `Pause`, `Settings`, `End` | `pages.Front` owns them; a new game has it already |
| Widgets | `v.text`, `v.plain`, `v.title`, `v.heading`, `v.number`, `v.badge`, `v.space`, `v.button`, `v.button_of`, `v.option`, `v.toggle`, `v.slider`, `v.choice`, `v.tabs`, `v.meter`, `v.field`, `v.input`, `v.key_field`, `v.slots`, `v.image`, `v.framed`, `v.tip`, `v.dialog` | Inside `ui.show` or `front.show`; button messages are handled in `update` |
<!-- ready-made: end -->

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
| [Components and systems](guide/components.md) | Stores, joins, spawning, events, parts, and work on other threads |
| [Input, menus and sound](guide/menus.md) | Buttons and dialogs, keys that a player chooses, several players, text, fonts, music and captions |
| [Records, saved runs and updates](guide/saving.md) | High scores, a run that goes on tomorrow, and what happens to old saves |
| [Models, lamps and effects in 3D](guide/3d.md) | A box and a lamp first, then models from files, sky, fire and smoke, and drawing in a local frame |
| [Bodies, hands and cars](guide/physics.md) | Things that fall, carry, break and float, a hand that grabs, and a car |
| [Ground, islands and large terrain](guide/terrain.md) | Hills, painted materials, digging, and worlds larger than the memory |
| [Characters and animation from files](guide/characters.md) | A person from a glTF file who walks, turns and stands on slopes |
| [Large tile worlds](guide/tile-streams.md) | Bounded square pages, an offline maker and a walking camera |
| [Levels and tile rooms](guide/levels.md) | Levels as text, rooms of tiles that are solid, and building them in the running game |
| [Running a game in a browser](guide/browser.md) | Hosting, loading, phones, saves, and what a small graphics chip can do |
| [Tests, pictures and finding mistakes](guide/testing.md) | Playing a game in a test, recordings, pictures without a window, the inspector and the profiler |

## Links from earlier pages

<a id="text-and-font-assets"></a>

[Text and font assets](guide/menus.md#text-and-font-assets).

<a id="a-frame-layer-of-your-own"></a>

[A frame layer of your own](guide/3d.md#a-frame-layer-of-your-own).
