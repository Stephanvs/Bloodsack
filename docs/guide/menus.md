# Input, menus and sound

## 5. Keys, a pause and what is on the screen

`fixed_update` always covers 1/60 of a second, and stops during a pause. `update` runs once for each picture, also during a pause. `draw` gets the world to look at only.

A display may show 144 pictures in the time of 60 steps. So the picture shows everything that has a transform on its way from one step to the next, and it moves evenly on every display. The same goes for `cx.camera` and for what the packages draw:

| Hook | What it finds in a transform and in `cx.camera` | What belongs there |
|---|---|---|
| `fixed_update` | Where things are | All that decides the game: moving, walls, hits, falling out of the world |
| `update`, `late_update`, `draw` | Where the picture shows them, up to one step behind | Menus, a camera that follows somebody or turns with the mouse, a name over a head. A physics space has the true places here too, so ask it in `fixed_update` |

A place that your game keeps itself, in a resource or in a component of its own, stays where the step has put it. So it shakes against the camera. Put it into a transform, or draw it on its way with two lines: `w.was = w.at` in `fixed_update` before it moves, and `let at = w.was.lerp(w.at, cx.time.share)` in `draw`.

What `update` writes to a place counts, exactly, and the next step starts from it. So `t.pos = SPAWN` there works. Do not move a thing a little in both hooks. What `update` writes takes the place of the rest of the step's way, and the thing goes too slowly. `sack run` prints a line when that happens. To stop a thing where the player sees it, keep the place and write it in the next `fixed_update`. A thing that jumps, such as through a portal, does not slide. Neither does a floor that scrolls by one tile and begins anew, if it goes less than half a tile in a step. A faster one looks like a thing that goes to and fro. A pixel game that should move in whole steps sets `cx.window.smooth = false` in `start`.

<!-- program: input -->
```blood
namespace guide.input

/// A value that the world has once is a resource. It derives `sack.Dump`.
@derive(sack.Dump)
pub struct Walker { pub x: f32 = 0.0, pub jumps: u64 = 0 }

@derive(sack.World)
pub struct Walk { pub ids: sack.Entities = sack.Entities.new(), pub walker: Walker = Walker {} }

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Walk, mut cx: sack.Ctx) }

/// `held` is true as long as the key is down, and `pressed` is true once for each press.
@derive(System)
fn walk(mut walker: Walker, input: sack.Input, time: sack.Time) {
    walker.x += input.move_side() * 60.0 * time.dt
    if input.pressed(.Space) { walker.jumps += 1 }
}

@derive(System)
fn pause(mut time: sack.Time, input: sack.Input) { if input.pressed(.Escape) { time.paused = !time.paused } }

@derive(System)
fn show(mut ui: sack.Ui, walker: Walker, time: sack.Time) {
    ui.text("Jumps ${walker.jumps}")
    if time.paused { ui.text("Paused", at: .Center) }
}

impl sack.Game for Walk {
    fn start(mut cx: sack.Ctx) -> Walk { Walk {} }
    fn fixed_update(mut w: Walk, mut cx: sack.Ctx) { System_for_walk(mut w, mut cx) }
    fn update(mut w: Walk, mut cx: sack.Ctx) { System_for_pause(w, mut cx) }
    fn draw(w: Walk, mut cx: sack.Ctx) { System_for_show(w, mut cx) }
}

test "a script of keys plays the game" {
    let t = sack.headless<Walk>()
    t.hold(.D)
    t.tap(.Space)
    t.step(10)
    assert (t.world.walker.x - 10.0).abs() < 0.001 && t.scene.shows("Jumps 1")

    // `update` comes after `fixed_update`, so the pause begins with the next step.
    t.tap(.Escape)
    t.step(1)
    let there = t.world.walker.x
    t.step(30)
    assert t.world.walker.x == there && t.scene.shows("Paused")
}

test "Walk holds together" { assert sack.try_game<Walk>() == "" }
```

Buttons are `.A`, `.Digit1`, `.ArrowLeft`, `.MouseLeft` and `.PadSouth`. `blood show sack.Button` lists all.

### Buttons, a dialog and a slider

`sack.Ui` writes lines of text, and no more. For buttons, dialogs and settings there is `gui.Ui` in the package `gui`. `sack add gui` brings it into a game of your own and says what to write. The screen is a function that runs for every picture: it looks at what the game knows, and builds the widgets. Each widget sends a value of your own enum, and `update` answers it. Mouse, touch, keys and gamepad all work with that.

<!-- program: buttons -->
```blood
namespace guide.buttons

/// What a player can ask for.
@derive(Copy)
enum Ask { Open(bool), Buy, Volume(f32) }

@derive(sack.Dump)
pub struct Shop { pub open: bool = false, pub coins: u64 = 30, pub apples: u64 = 0, pub volume: f32 = 0.5 }

@derive(sack.World)
pub struct Market { pub ids: sack.Entities = sack.Entities.new(), pub shop: Shop = Shop {}, pub ui: gui.Ui = gui.Ui.new() }

/// The screen. A dialog lies over everything else, and Escape closes it.
fn stall(s: Shop, mut v: gui.View<Ask>) {
    v.col { mut v =>
        v.text("Coins ${s.coins}   Apples ${s.apples}")
        v.button("Shop", .Open(true), weight: .Main)
        v.slider("Volume", s.volume, Ask.Volume)
    }
    if s.open {
        v.dialog("Apples for sale", .Open(false)) { mut v => v.button("An apple for 10", .Buy, off: s.coins < 10) }
    }
}

impl sack.Game for Market {
    fn start(mut cx: sack.Ctx) -> Market { Market {} }
    fn update(mut w: Market, mut cx: sack.Ctx) {
        let s: view Shop = w.shop
        let asked = w.ui.show(mut cx) { mut v => stall(s, mut v) }
        for a in asked {
            match a {
                .Open(yes) => w.shop.open = yes
                .Buy => { w.shop.coins -= 10; w.shop.apples += 1 }
                .Volume(x) => w.shop.volume = x
            }
        }
    }
}

test "a player opens the shop, buys an apple and closes it" {
    let t = sack.headless<Market>()
    t.step(1)
    // The main button has the focus, so Enter presses it. Then the dialog has it.
    for _ in 0..2 { t.tap(.Enter); t.step(2) }
    assert t.world.ui.outline() == "Dialog \"Apples for sale\"\nText \"Apples for sale\"\nButton \"An apple for 10\" (focus)\n"
    t.tap(.Escape)
    t.step(2)
    assert t.world.shop.apples == 1 && t.world.ui.outline().contains("Coins 20   Apples 1")
    // With the mouse: point at a widget by its name.
    t.send(.Pointer(t.world.ui.place("Shop")))
    t.tap(.MouseLeft)
    t.step(2)
    assert t.world.shop.open && t.world.ui.problems().is_empty()
}

test "Market holds together" { assert sack.try_game<Market>() == "" }
```

To see it, `main` names the package that draws it, as `sack add gui` prints. The comment in [`engine/gui/package.blood`](../../engine/gui/package.blood) lists every widget. `v.controls([JUMP, FIRE])` is a whole page on which players choose their own keys.

An explicit action binding claims that player's chosen movement buttons: bind Jump to W in settings, and W jumps without also moving through `move_dir` or `move_side`. Moving the binding elsewhere, clearing it or restoring its default gives the old buttons back. Each seat has its own choices; the analog stick, raw `held`/`pressed`/`released`, `axis` and `vector` keep their meaning. An action's declared defaults alone do not claim movement buttons.

New recordings include `movement 1`. An older recording still plays when no override claims a movement button; a saved choice or a rebind during that run is refused by name, before its first frame or at the frame of the rebind: "recorded before movement respected rebound keys; record it again". No movement policy is carried in input or snapshots.

### A test that presses Play

Wait for the title's state, press Enter, then wait for `playing()`. The limit below is a deadline for a broken or missing load, so a failed test ends; it does not prescribe how many frames loading takes. Use your own world in place of `Ready`. This complete example tries several loading delays, with loading work in `update` while gameplay stands still.

<!-- program: play -->
```blood
namespace guide.play

@derive(sack.World)
pub struct Ready {
    pub ids: sack.Entities = sack.Entities.new()
    pub front: pages.Front = pages.Front.new()
    pub updates: u64 = 0
    pub loading_for: u64 = 0
    pub ticks: u64 = 0
}

impl sack.Game for Ready {
    fn start(mut _cx: sack.Ctx) -> Ready { Ready {} }
    fn fixed_update(mut w: Ready, mut _cx: sack.Ctx) { w.ticks += 1 }
    fn update(mut w: Ready, mut cx: sack.Ctx) {
        w.updates += 1
        let progress = pages.Loading { part: if w.updates <= w.loading_for { 0.0 } else { 1.0 }, done: w.updates }
        let _ = w.front.show<()>(mut cx, pages.Look { title: "Ready", loading: progress }) { _ => {} }
        if w.front.begins() { w.ticks = 0 }
    }
}

/// Waits for the title and Play, returning false at either deadline.
fn press_play(mut t: sack.Sim<Ready>) -> bool {
    for _ in 0..600 {
        if t.world.front.page() == .Title { break }
        t.step(1)
    }
    if t.world.front.page() != .Title { return false }
    t.tap(.Enter)
    for _ in 0..600 {
        if t.world.front.playing() { return true }
        t.step(1)
    }
    t.world.front.playing()
}

test "Play follows the page state with short and long loading" {
    for delay in [0u64, 80, 200] {
        let t = sack.headless<Ready>(); t.world.loading_for = delay
        assert press_play(mut t)
        let before = t.world.ticks
        t.step(1)
        assert t.world.ticks == before + 1 && t.problem_text() == ""
    }
}

test "the Play recipe stops waiting when loading never finishes" {
    let t = sack.headless<Ready>(); t.world.loading_for = 10000
    assert !press_play(mut t) && t.cx.time.frame <= 600 && t.world.ticks == 0
}
```

### Music, and sounds from files

A game needs `engine/sound` for more than a short sound now and then: for music, for a sound that repeats, and for one that comes from where something is. `sack add sound` brings it. `mixer.load` names a file, and the name is good at once:

<!-- program: tune -->
```blood
namespace guide.tune

const CALM: sack.Sound = sack.Sound { path: "calm.wav" }

@derive(sack.World)
pub struct Stage {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub sound: sound.Part = sound.Part {}
}

impl sack.Game for Stage {
    fn start(mut cx: sack.Ctx) -> Stage {
        let w = Stage {}
        // A song repeats until another one takes its place.
        let calm = w.sound.music.add(sound.Song { stems: [sound.Stem { clip: w.sound.mixer.load(mut cx, CALM) }] })
        w.sound.music.change(mut w.sound.mixer, calm)
        w
    }
    fn fixed_update(mut w: Stage, mut cx: sack.Ctx) { sound.step2(mut w.sound, w.transform, mut cx) }
}

test "the music begins when its file is there, and goes on" {
    let files: Map<str, Vec<u8>> = Map.new()
    files.insert("calm.wav", sound.encode_wav(48000, sound.sine(220.0, 0.3, 48000, 48000)))
    let t = sack.headless<Stage>(files: files)
    t.step(1)
    assert sound.peak(t.samples) == 0.0
    t.step(120)
    assert sound.peak(t.samples) > 0.2 && t.problem_text() == ""
}
```

Take WAV, FLAC or OGG, and a song as long as you like: one of more than ten seconds stays as its file and is decoded while it plays. A sound that somebody plays before its file has come waits for it. Only a shot or a step that would come too late is left out. The first page of `engine/sound/package.blood` says more, also about layers that come and go with the danger.

For walls, replace the sound step in a 3D game with `sound.step3_with_walls(mut w.sound, w.transform, mut cx, w.phys.space) { walls, path => walls.thickness(path.from, path.to) }`. `Space.thickness` in both physics packages measures metres of solid matter, including endpoints inside a solid, with overlapping colliders counted once and air gaps excluded. Its optional filter can select a sound-wall layer so the emitter and listener bodies do not block themselves. In 2D use `step2_with_walls` and `walls.thickness(path.from.truncate(), path.to.truncate())`. A new sound is answered before its first sample; at most sixteen new paths are asked per frame, and excess new voices wait silently. Older paths share four refresh calls per frame and slide to their new sound. The mixer keeps no callback or physics dependency. [Limits, known answers and measured cost](../../engine/sound/WALLS.md).

Give a sound a short description beside its file: `const DOOR: sack.Sound = sack.Sound { path: "door.wav", caption: "sounds.door" }`. Add `sounds.door = a door creaks` to the menus' usual text table in each language. Playing it needs the same line as before: `cx.audio.play(DOOR, pan: -0.5)`. The mixer keeps the description too, including a sound in 3D and its direction from the listener who hears it best.

`pages.languages()` lists the built-in menu language codes, including regional versions such as `pt-PT`. Use it to check that each has your sound descriptions. `front.ui.texts.languages()` instead lists the languages your game has already added.

Whoever chooses **Sound captions** in settings sees `[a door creaks, left]` on a dark plate over the lower edge of the full-sized picture. One centred plate follows the longest visible line plus its padding, also for several descriptions. The plate appears only while there are words, stays in the safe area and above visible phone controls, and the pages keep their buttons clear of it. Letters follow the player's size up to twice the least; a small display shows fewer recent descriptions and wraps their words. **Reserve a caption band** keeps the optional permanent band below a fitted complete picture. Games without pages choose that with `sack.Wishes { captions: true, caption_band: true }`. `assert t.captions() == ["[a door creaks, left]"]` reads them in a silent test. Call `DOOR.problems()` or `mixer.problems(captions: true)` to find sounds that have no description. An older game with none keeps working.

Two texts at `.TopLeft` lie on top of each other: put them inside `v.col(at: .TopLeft) { ... }` to read them one below the other.

## 13. Several players in one window

Up to eight people play at one computer. The package `pages` has a page on which each presses a button to join, and `w.front.players()` says who is there. `input.of(p)` is what one of them does. `sack add pages` brings it.

People who stay together share one picture: `cx.camera.hold(places, margin: 4.0)` keeps all of them in it, as in [`examples/geese`](../../examples/geese/geese.blood). People who go their own ways need a part of the window each. `split: true` divides it when a game begins. `views.edit(p)` is then the camera of one player, and `v.part(p)` builds what they see over their part. Somebody who plays alone has the whole window, with the same lines.

<!-- program: several -->
```blood
namespace guide.several

/// Whose dot it is.
@derive(Copy, sack.Component)
pub struct Dot { pub player: sack.Player, pub steps: u64 = 0 }

@derive(sack.Entity)
pub struct DotKind { pub transform: sack.Transform2, pub dot: Dot }

@derive(sack.World)
pub struct Dots {
    pub ids: sack.Entities = sack.Entities.new()
    pub transform: sack.Store<sack.Transform2> = sack.Store.new()
    pub dot: sack.Store<Dot> = sack.Store.new()
    pub new_dots: sack.Spawns<DotKind> = sack.Spawns.new()
    pub front: pages.Front
}

/// A new game, with a dot for everybody who has joined.
fn fresh(move front: pages.Front) -> Dots {
    let w = Dots { front }
    for p in w.front.players() { w.new_dots.add(DotKind { transform: sack.Transform2.at(math.Vec2.new(0.0, p.number.to_f32() * 200.0)), dot: Dot { player: p } }) }
    w
}

@deriver(sack.derive_wired)
pub trait System { fn run(mut w: Dots, mut cx: sack.Ctx) }

/// Each dot hears only its own player.
@derive(System)
fn walk(mut transform: sack.Store<sack.Transform2>, mut dot: sack.Store<Dot>, input: sack.Input, time: sack.Time) {
    sack.both2(mut transform, mut dot) { _, mut t, mut d =>
        let way = input.of(d.player).move_dir()
        if way == math.Vec2.ZERO { return }
        t.pos = t.pos.add(way.scale(300.0 * time.dt))
        d.steps += 1
    }
}

/// Each camera follows its own dot. For somebody who plays alone it is `cx.camera`.
@derive(System)
fn follow(dot: sack.Store<Dot>, transform: sack.Store<sack.Transform2>, mut views: sack.Views) {
    sack.read2(dot, transform) { _, d, t => views.edit(d.player) { mut c => c.target = t.pos } }
}

/// The world is drawn once, whoever looks at it.
@derive(System)
fn paint(mut scene: sack.Scene, dot: sack.Store<Dot>, transform: sack.Store<sack.Transform2>) {
    for x in -20i64..=20 { scene.shape(sack.Shape2.circle(math.Vec2.new(x.to_f32() * 90.0, 100.0), 6.0)) }
    sack.read2(dot, transform) { _, d, t => scene.shape(sack.Shape2.circle(t.pos, 30.0), color: sack.PLAYER_COLORS[d.player.number]) }
}

impl sack.Game for Dots {
    fn start(mut cx: sack.Ctx) -> Dots { fresh(pages.Front.new()) }

    fn fixed_update(mut w: Dots, mut cx: sack.Ctx) {
        System_for_walk(mut w, mut cx)
        System_for_follow(w, mut cx)
    }

    fn update(mut w: Dots, mut cx: sack.Ctx) {
        let dots: Vec<(Dot, math.Vec2)> = []
        sack.read2(w.dot, w.transform) { _, d, t => dots.push((d, t.pos)) }
        // The end page has these words, and the buttons for another game and for the title.
        for d in dots { if d.0.steps >= 1200 { w.front.end("Player ${d.0.player.number + 1} has walked the farthest") } }
        let look = pages.Look { title: "Dots", players: 4, split: true, colors: sack.PLAYER_COLORS.to_vec() }
        let _ = w.front.show<()>(mut cx, look) { mut v =>
            for me in dots {
                v.part(me.0.player) { mut v =>
                    v.text("Steps ${me.0.steps}", at: .TopLeft)
                    // A name over everybody else, 40 above their middle. `v.camera()` is the camera of this part.
                    for d in dots { if d.0.player != me.0.player { v.over(gui.over2(v.camera(), d.1, 40.0)) { mut v => v.text("Player ${d.0.player.number + 1}") } } }
                }
            }
        }
        if w.front.begins() { w = fresh(w.front.take()) }
    }

    fn draw(w: Dots, mut cx: sack.Ctx) { System_for_paint(w, mut cx) }
}

/// Begins a game: the first player has the keyboard, and each other one a gamepad.
priv fn begun(players: u64) -> sack.Sim<Dots> {
    let t = sack.headless<Dots>()
    t.step(2)
    t.tap(.Enter)
    t.step(2)
    for n in 1..players { t.tap(.PadSouth, pad: n.to_u8()); t.step(2) }
    t.tap(.Enter)
    t.step(3)
    t
}

test "two players have two cameras, and only one of them walks" {
    let t = begun(2)
    t.send(.Stick { side: .Left, value: math.Vec2.X }, pad: 1)
    t.step(60)
    let v = t.scene.views
    assert v.len() == 2 && v[0].camera.pos.x == 0.0 && v[1].camera.pos.x > 250.0
    // Each sees the name of the other one, and not their own.
    assert t.shows("Steps 0") && t.shows("Steps 60") && t.shows("Player 1") && t.shows("Player 2") && t.problem_text() == ""
}

test "whoever walks long enough wins, and the next game begins anew" {
    let t = begun(2)
    t.send(.Stick { side: .Left, value: math.Vec2.X }, pad: 1)
    t.step(1300)
    assert t.world.front.page() == pages.Page.End && t.shows("Player 2 has walked the farthest")
    t.send(.Stick { side: .Left, value: math.Vec2.ZERO }, pad: 1)
    t.step(40)
    t.click("Again")
    t.step(3)
    assert t.world.front.playing() && t.shows("Steps 0") && !t.shows("Steps 1")
}

test "one player has the whole window" {
    let t = begun(1)
    t.hold(.D)
    t.step(60)
    assert t.scene.views.is_empty() && t.scene.camera.pos.x > 250.0 && t.shows("Steps 60")
}

test "Dots holds together" { assert sack.try_game<Dots>(players: 3) == "" }
```

To try it alone, start the game with `--players 2`. F7 hands the keyboard to the next player.

**In 3D** each player has a camera of their own, an entity with a `sack.Camera3 { player: p }`. `sack.look_through` finds the one of each part, and the rest of `draw` stays as it is. At most four can have a part. `sack.Mesh { model: HEAD, hidden_from: .Some(p) }` hides from a player what they would see of themselves in first person.

**What more players cost in 3D.** For two, the graphics card needs a tenth to two fifths more time than for one, and for four one and a half to three times as much. Drawing takes the processor up to twice as long for two, and two to three and a half times as long for four. Your own game runs once, however many look. If four are too slow, put fewer things that throw a shadow around the players. Each player has their own shadows of the sun, and with many things those grow the most. The numbers behind it are in the comment of [`engine/render`](../../engine/render/package.blood).

A name over a thing in 3D takes the eye of that player too: `v.over(gui.over3(eye, v.camera(), at, 2.0))`, with an `eye` as `examples/skates` makes it.

[`examples/moles`](../../examples/moles/moles.blood) is a whole game with a split window in 2D, and [`examples/skates`](../../examples/skates/skates.blood) one in 3D.

## Text and font assets

Put a licensed `.ttf` or `.otf` in `assets/fonts/menu.otf` and add its notice
to the game's `THIRD_PARTY.md`. The built-in fonts cover Latin, Greek,
Cyrillic and Hebrew; CJK coverage is a game asset. A `.woff2` must be
unpacked first. Desktop and browser use the same file and game code.

<!-- program: menu_font -->
```blood
namespace guide.menu_font

const MENU_FONT: sack.Asset = sack.Asset { path: "fonts/menu.otf" }

@derive(sack.World)
pub struct Menu { pub ids: sack.Entities = sack.Entities.new(), pub ui: gui.Ui = gui.Ui.new() }

impl sack.Game for Menu {
    fn start(mut _cx: sack.Ctx) -> Menu { Menu {} }
    fn update(mut w: Menu, mut cx: sack.Ctx) {
        // Before the menu is shown, and also while the game is paused.
        let ready = w.ui.load_font(mut cx.files, MENU_FONT)
        let _ = w.ui.show<()>(mut cx) { mut v => v.plain(if ready { "开始游戏" } else { "Loading the font" }) }
    }
}

test "the menu shows its own letters until the font is there" {
    let t = sack.headless<Menu>()
    t.step(3)
    assert t.world.ui.problems().is_empty()
}
```

In a game with the finished pages, call `w.front.ui.load_font` before `w.front.show`. The call adds a fallback
for characters the other fonts lack. To replace a face, use
`ui.load_font(mut cx.files, MENU_FONT, .Some(.Title))` or `.Some(.Text)`.
Keep calling it in `update`: an unchanged file is neither parsed nor hashed
again. The return is false while it is on its way or refused; a missing or
broken font is named with its path in `cx.problems`, and the built-in letters
still work. Show a short loading message with them until the CJK font is
ready. A corrected file is retried through the normal file-loading path.

Readiness stays beside the UI's decoded fonts, outside snapshots. A restored
UI reuses its fonts, and a fresh UI decodes a restored file once. Do not save
a separate `font_loaded` flag in the world. The file is fetched by the browser
and copied with the other assets by `sack build --web` and `sack pack`.
If the game already owns bytes, `ui.add_font` and `ui.set_font` remain available.

Adjacent kana voice marks and modern Hangul components select their composed
glyph where a font has it. Text values and byte offsets stay as supplied;
copying and editing keep the original Unicode spelling and move by grapheme.
Wrapping follows Unicode 16.0 UAX #14. Strict Japanese locale tailoring and
dictionary line breaking are outside the current text layout support.

Normal GUI fields show an input method's selected clause without committing
its preview. The preview replaces selected text on screen, and cancelling
keeps that text. Desktop and browser hosts place candidates by the painted
caret, including the field's horizontal scroll and the display's scale.
Custom hosts can send `gui.Event.ComposeRange { start, length }` after
`Compose`, in Unicode scalars, and use `ui.caret()` for their candidate area.

## Menus that are read aloud

The pages can read themselves aloud with the voice of Windows. The player's settings have `Read aloud` and its speed. F6 turns it on and reads the screen again; holding F6 for a second turns it off. A running screen reader turns it on by default. A host without a voice stays silent.

A number that changes by itself says nothing. At the moment that matters, write `cx.speech.say("Ten seconds left")`. For one of several players, add `player: p`. A silent test turns it on with `t.cx.wish(sack.Wishes { aloud: .Always })` and reads the lines with `t.said()`. The settings and the voice never change a fixed step or a recording.

The owner can listen with `blood run aloud.main`. It reads a page, moves the focus three times and shows a toast. This command makes sound and is for the owner to run.

## Choose the window size

<!-- find: change resolution, resize the window, set a display size. -->

Request a desktop window size through `cx.window`. These are window points; the host's pixel density is `window.scale`, and the camera's pixel size is `camera.view`. A browser follows its canvas and page layout instead of resizing the browser window. Fit the camera to the play area when the visible area should stay the same.

<!-- program: window_size -->
```blood
namespace guide.window_size

fn resolution(mut window: sack.Window) {
    window.size = math.Vec2.new(960.0, 540.0)
}

test "the window request carries the chosen logical size" {
    let window = sack.Window.new()
    resolution(mut window)
    assert window.size == math.Vec2.new(960.0, 540.0)
}
```

## What next

[Back to the first hour](../guide.md), or continue with [Records, saved runs and updates](saving.md).
