# API of `shot`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

A picture of a game without a graphics card and without a window, on any system that Blood runs on. The comment in [`package.blood`](package.blood) says how to begin. These are the 7 types and 17
functions of the package, in the namespace `shot`.

| File | What it holds |
|---|---|
| `shot` | A picture of a running game, for a test |
| `blank` | Whether anything of a game is in its picture |
| `compare` | Comparing a picture with one that was kept |
| `host` | `sack shot`: a run without a window that ends with a picture in a file |
| `menus` | The menus of a game: what `gui.Ui` built, laid over the picture |
| `picture` | A picture in memory, and how a draw is laid over it: light is mixed as light, and every result is rounded to the nearest byte of sRGB, as a graphics card does with a picture of bytes |
| `shelf` | The files that a picture needs, read once |

## `shot.blood`: A picture of a running game, for a test

```blood
/// The picture of the last frame of a test's game, with the menus over it:
///
/// `shot.of(t, t.world.front.ui).check("game/shots/shop.png")`
///
/// `ui` is the one that `main` gives to `screen.show`. A game without a `gui.Ui` has `shot.plain(t)`. The files are those that
/// the test gave its game: `sack.headless(files: headless.files()?)`. Pink squares stand in for a picture that is missing.
pub fn of<G>(t: sack.Sim<G>, ui: gui.Ui) -> Picture

/// The picture of the last frame of a game that has no menus of `gui.Ui`.
pub fn plain<G>(t: sack.Sim<G>) -> Picture

/// Draws a scene in the size that its camera sees, with the marks of `cx.debug` and the menus. A scene with parts, `scene.views`,
/// gets all of them, each through its own camera. `shelf` keeps what `read` brought, for the next picture.
pub fn draw(scene: sack.Scene, marks: [sack.DebugMark], menus: Option<Menus>, mut shelf: Shelf, read: (sack.FileWant) -> sack.File) -> Picture
```

## `blank.blood`: Whether anything of a game is in its picture

```blood
/// Why nobody sees anything of this scene, in a sentence that says where to look, or nothing when something shows. Nothing too
/// when this package cannot tell, because the scene has cards, bands or puffs, which it does not draw.
pub fn nothing_shows(scene: sack.Scene, menus: Option<Menus>, mut shelf: Shelf, read: (sack.FileWant) -> sack.File) -> str
```

## `compare.blood`: Comparing a picture with one that was kept

```blood
/// How far two pictures may be apart and still count as the same.
///
/// The same scene gives the same bytes on every computer, so nothing has to be allowed for the drawing itself. What may
/// change are the last digits of a place, after an update of the engine or of the compiler. That moves the rim of a thing by
/// less than a thousandth of a pixel, and a channel there by less than 8 of its 255 steps, mostly by one. So no pixel may be
/// further off.
///
/// A rim is few pixels. In a dark game a shadow or a hint is a few steps too, over many pixels, and everybody sees it come and
/// go. So of a thousand pixels only one may be off by more than 2 steps.
@derive(Copy)
pub struct Near {
    /// How far a channel may be off, of 255 steps.
    pub steps: u8 = 8
    /// How many pixels may be further off than that.
    pub pixels: u64 = 0
    /// The share of all pixels that may be off by more than 2 steps, beside those `pixels`.
    pub faint: f32 = 0.001
}

/// Where two pictures of the same size differ.
@derive(Copy, Eq, Show)
pub struct Difference {
    /// How many pixels are further off than the steps that were asked about.
    pub pixels: u64
    /// The rectangle around them: the first column and row, and the last ones.
    pub left: u32
    pub top: u32
    pub right: u32
    pub bottom: u32
}

/// What differs between two pictures of the same size, or `.None` when nothing does.
pub fn Picture.differs(p: Picture, other: Picture, steps: u8 = 8) -> Option<Difference>

/// Compares the picture with the one that is kept in the file `path`, seen from the root of the workspace, wherever the test was
/// started. The answer is empty when they are the same, and otherwise says what is different, so a test asks for an empty one:
///
/// `assert shot.of(t, t.world.front.ui).check("game/shots/shop.png") == ""`
///
/// Then `shop.new.png` has the new picture and `shop.diff.png` shows the places in red. When there is no kept picture, this one
/// is written there and the test fails once, so that somebody looks at it. `blood test` prints 200 letters of the answer, so
/// what to do stands in those, behind the names of files that are missing.
pub fn Picture.check(p: Picture, path: str, how: Near = Near {}) -> str needs { std.sys.Fs }

/// Writes the picture as a PNG file, and makes the folder for it. The answer is `.None`, or why it could not be written.
pub fn Picture.save(p: Picture, path: str) -> Option<str> needs { std.sys.Fs }
```

## `host.blood`: `sack shot`: a run without a window that ends with a picture in a file

```blood
/// What the command line asks for.
pub struct How {
    pub run: headless.How = headless.How { frames: 120 }
    /// The file that gets the picture.
    pub png: str = "game.png"
    /// Seconds from the start after which the picture is taken, and the run ends. 0 is its end.
    pub at: f64 = 0.0
    /// The size of the picture in pixels. The game sees it as the size of its window. 0 by 0 is the size that a recording
    /// has, and 1280 by 720 otherwise.
    pub size: math.Vec2 = math.Vec2.ZERO
    /// What the game lends to a layer that draws, and this picture cannot show.
    pub lost: str = ""
    /// Above 0 it takes no picture. It tries the edits after so many frames, and says when nothing of the game shows.
    pub looks: u64 = 0
}

/// Takes what a game lends for its picture, as `screen.Screen` does in a window.
///
/// ```blood
/// pub fn main() -> u8 needs { headless.Computer } {
/// provide { shot.Desk } { shot.play<MyGame>("my_game", "") { w => screen.show(w.front.ui) } }
/// }
/// ```
///
/// `sack shot` writes this program by itself.
pub layer Desk: screen.Easel, Lent

/// Hands over what was lent.
pub service Lent { fn menus() -> Option<Menus>; }

/// Runs a game without a window, saves a picture of its end, and gives the program's exit code: 0 when all went well, 1 when it
/// could not run, 2 when the arguments are wrong. `lost` names what the game's own `main` lends to other layers. `each` lends
/// its menus, as in `platform.play_with`.
pub fn play<G: sack.Game + sack.World + std.Portable + std.Shareable + std.Storable>(name: str, lost: str, each: (G) -> ()) -> u8 needs { headless.Computer, Lent }

/// The switches, or nothing when they ask for help.
pub fn read_arguments(args: Vec<str>) -> Option<How> fails { headless.Error }
```

## `menus.blood`: The menus of a game: what `gui.Ui` built, laid over the picture

```blood
/// A UI from the moment that a picture shows. A host keeps one, because the UI itself goes on with the game.
pub struct Menus {
    // private state
}

/// Menus of which nothing is known yet.
pub fn Menus.new() -> Menus

/// Takes over what the UI shows now. Of the letters it copies those that are new.
pub fn Menus.follow(mut m: Menus, ui: gui.Ui)
```

## `picture.blood`: A picture in memory, and how a draw is laid over it: light is mixed as light, and every result is rounded to the nearest byte of sRGB, as a graphics card does with a picture of bytes

```blood
/// A finished picture.
pub struct Picture {
    pub width: u32
    pub height: u32
    /// Four bytes a pixel: red, green and blue as sRGB, and 255. The top row comes first.
    pub rgba: Vec<u8>
    /// What the light of lamps does to each pixel, three numbers each, and whether what is drawn now gets it. Empty by day.
    light: Vec<f32> = []
    lit: bool = false
    /// Whether this is a mask of what throws shadows. All its edges are smooth.
    mask: bool = false
    /// `Scene.pixel_art`, how many pixels here are one of the art, or 0 when nobody knows, and where the middle of the world is.
    blocky: bool = false
    grid: f32 = 0.0
    zero: math.Vec2 = math.Vec2.ZERO
    // private state
}

/// A picture of one colour. A side has at least 1 pixel and at most 8192.
pub fn Picture.new(width: u32, height: u32, color: sack.Color = sack.Color.BLACK) -> Picture

/// The four bytes of a pixel, counted from the top left. `[0, 0, 0, 0]` outside of the picture.
pub fn Picture.at(p: Picture, x: u32, y: u32) -> [u8; 4]

/// The picture as a PNG file.
pub fn Picture.png(p: Picture) -> Vec<u8>

/// What somebody who looks at the picture has to know: `not drawn: glass, 3 cards`, and a line for each thing that is missing
/// and has something in its place. Empty when the picture has everything.
pub fn Picture.notes(p: Picture) -> Vec<str>

/// Whether all pixels have the same colour.
pub fn Picture.is_even(p: Picture) -> bool
```

## `shelf.blood`: The files that a picture needs, read once

```blood
/// The pictures and models that a scene names, by their paths in the asset folder. Keep one for a row of pictures.
pub struct Shelf {
    // private state
}

/// A shelf with nothing on it.
pub fn Shelf.new() -> Shelf
```
