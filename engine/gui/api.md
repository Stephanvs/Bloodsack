# API of `gui`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The UI kit: menus, settings, inventories, score displays, and labels over things in the game. The comment in [`package.blood`](package.blood) says how to begin. These are the 70 types and 174
functions of the package, in the namespace `gui`.

| File | What it holds |
|---|---|
| `part` | The part of a split window that belongs to one player: a score, a map or a health bar for each |
| `atlas_pages` | Atlas pages of exact fonts or a live host's prepared glyphs |
| `badge` | Buttons as pictures: a round one with a letter for a pad, and a key cap for a keyboard |
| `breaks` | Where a line of text may end: the Unicode line breaking algorithm (UAX #14, revision for 16.0) |
| `controls` | The page where players choose their own buttons |
| `core` | The part of a UI that knows nothing about a game's messages: the boxes of this frame, and what is kept between frames |
| `edit` | Typing in a text field: the caret, the selection and the clipboard, as plain data |
| `field` | Distance fields: small pictures of letters that stay sharp at any size |
| `font` | Reads TrueType and OpenType fonts: which glyph shows a character, how wide it is, kerning, where marks sit, and outlines |
| `font_file` | Font assets follow the same lifetime as the UI's decoded fonts, outside snapshots |
| `fonts` | The fonts of a UI, and the picture that holds the letters in use |
| `glyphs` | Live glyphs are an asset cache, outside the game's saved state and clock |
| `lang` | Texts in several languages: looked up by a key, with plurals and numbers the way each language writes them, and a check for what is missing |
| `layout` | Turns a tree of boxes into rectangles |
| `measure` | Numbers that say how good the focus map is |
| `outline` | The outline of a glyph as lines and curves, from the `glyf` table of TrueType or the `CFF ` table of OpenType |
| `over` | Finds where a thing in the game is on the screen, so that a name or a health bar can go over it |
| `paint` | Turns the boxes of a frame into a picture |
| `picture` | What a UI hands to a renderer: plain boxes, images and letters, in the order they are drawn |
| `react` | What the player does, and what the widgets make of it |
| `read` | Reading a UI back: what a screen reader would say, where a widget is, and what is wrong |
| `size` | The words a layout is written in: sizes, padding, alignment and boxes on the screen |
| `state` | What a UI remembers from one frame to the next |
| `theme` | How a UI looks: colours, sizes and motion in one value, and the check that its text can be read |
| `ui` | A whole UI, and the one call that shows it |
| `view` | The way a UI is written: a function that builds the screen from the game's state, every frame |
| `widgets` | The widgets |

## `part.blood`: The part of a split window that belongs to one player: a score, a map or a health bar for each

```blood
/// Builds what one player sees in their part of the window. `at: .TopLeft` is a corner of the part then, `v.size()` its size and `v.narrow()`
/// whether it is a narrow one. A `v.over` in it ends at its edge. See the top of `part.blood`.
pub fn View.part<Msg>(mut v: View<Msg>, p: sack.Player, body: (mut View<Msg>) -> ())

/// Builds what lies in the place that nobody has, such as the score with three players. `at`, `v.size()` and `v.narrow()` go by that place. When
/// nothing is free nothing is built.
pub fn View.free_area<Msg>(mut v: View<Msg>, body: (mut View<Msg>) -> ())

/// The 2D camera of the picture behind this place: `cx.camera`, and in a `v.part` that of the player. For a label over a thing in the game:
/// `v.over(gui.over2(v.camera(), at))`.
pub fn View.camera<Msg>(v: View<Msg>) -> sack.Camera2
```

## `atlas_pages.blood`: Atlas pages of exact fonts or a live host's prepared glyphs

```blood
/// A painter copies each page's changed rows. A live cache may include temporary pages while older
/// letters are still being prepared; no letter moves in a completed picture.
pub trait AtlasPages {
    /// Pages that this picture uses, starting at zero.
    fn page_count(p: Self) -> u32
    /// Names a page's pixels. Keep it with a copy.
    fn page_stamp(p: Self, page: u32) -> u64
    /// Rows the copy lacks, or none when it already has every pixel.
    fn page_rows_since(p: Self, page: u32, stamp: u64, height: u32) -> Option<AtlasRows>
    /// The bounded cache could not fit this picture. It never overwrites a ready letter.
    fn is_full(p: Self) -> bool
}
```

## `badge.blood`: Buttons as pictures: a round one with a letter for a pad, and a key cap for a keyboard

```blood
/// `PadSouth` for `sack.Button.PadSouth`.
pub fn button_name(b: sack.Button) -> str

/// What is written on a button. Pads use the letters of an Xbox pad.
pub fn button_label(b: sack.Button) -> str
```

## `breaks.blood`: Where a line of text may end: the Unicode line breaking algorithm (UAX #14, revision for 16.0)

```blood
/// A place where a line may end, as a byte offset into the text. The end of the text is one too.
@derive(Copy, Eq, Show)
pub struct LineEnd {
    pub at: u32
    /// The line has to end here, after a line feed for example.
    pub must: bool
}

/// Finds every place where a line of `text` may end, in order. Clears `out` first.
pub fn line_ends(text: str, mut out: Vec<LineEnd>)
```

## `controls.blood`: The page where players choose their own buttons

```blood
/// Where the player's buttons are in the save data. They are a `Vec<sack.Binding>`.
pub const SAVED_BUTTONS: str = "gui.buttons"

/// Where the buttons of a player are, when several play. The first one has those of a game for one.
pub fn saved_buttons_of(p: sack.Player) -> str

/// Whose buttons, when several play: `v.hint(JUMP, player: p)`.
@derive(Copy)
pub struct Whose { pub player: sack.Player = sack.EVERYBODY }

/// How `v.controls` judges what the player chooses.
pub struct Controls {
    /// The game shows its buttons all the time, as a farm or a card game does. A key that works the menus then
    /// does nothing else, and the page says so.
    pub in_menus: bool = false
    /// The actions that the game asks for with `ui.action_anywhere`, such as its pause. Escape, and B on a pad, do these beside the
    /// menus too, so the page does not say that they do nothing else.
    pub anywhere: Vec<sack.Action> = []
    /// When several play: whose buttons these are. The page has only the column for what they play on, and a row that
    /// waits for a button hears nobody else.
    pub player: sack.Player = sack.EVERYBODY
}

/// Whether the menus use this button: the arrows, W, A, S and D, Enter, Space, Tab and Escape, and on a pad the
/// cross, A and B. While a menu has the focus, an action on such a button does not happen. On a screen with tabs LB
/// and RB turn those, which this function cannot know. `ui.takes` does, and so does the page.
pub fn works_menus(b: sack.Button) -> bool

/// A row for each action, with its key and its pad button. The player picks one and presses another button. A key
/// or a mouse button goes to the left and a pad button to the right, whichever of the two was picked. When two of
/// these actions share a button, both rows say so. A last button brings the usual ones back. Escape leaves a row as
/// it was, unless the action starts on Escape, and so does waiting for six seconds.
pub fn View.controls<Msg>(mut v: View<Msg>, actions: [sack.Action], how: Controls = Controls {})

/// The button that does an action now, on the device in use, to put into a text: `[Space]`, which shows as a key.
/// Empty when it has none.
pub fn View.hint<Msg>(v: View<Msg>, a: sack.Action, whose: Whose = Whose {}) -> str
```

## `core.blood`: The part of a UI that knows nothing about a game's messages: the boxes of this frame, and what is kept between frames

```blood
/// What a box is for a player, and for a program that reads the screen aloud.
@derive(Copy, Eq, Show)
pub enum Role { None, Text, Button, Toggle, Slider, Choice, Field, Tab, Option, Progress, Slot, KeyField, Dialog, Scroll, Image, Toast }

/// What a colour is for. The theme says which colour that is.
@derive(Copy, Eq, Show)
pub enum Tone { Text, Dim, Accent, Good, Warn, Bad }

/// Where a text starts in its box.
@derive(Copy, Eq, Show)
pub enum Along {
    /// On the side where reading starts: left, or right in Hebrew.
    Start
    Center
    End
}

/// Something was carried from one slot to another. The grids are the numbers the game gave them.
@derive(Copy, Eq, Show)
pub struct Move { pub from_grid: u32, pub from: u64, pub to_grid: u32, pub to: u64 }

/// The screen a UI is drawn on.
@derive(Copy, Eq)
pub struct Screen {
    /// Live hosts may prepare new glyph fields between pictures. Text measurement stays exact.
    /// Tools, tests and saved pictures leave this false.
    pub live: bool = false
    /// In pixels.
    pub width: f32 = 1280.0
    pub height: f32 = 720.0
    /// How many pixels one point of the system has: 1 on most monitors, 2 or 3 on phones.
    pub density: f32 = 1.0
    /// Pixels at the edges that a notch or round corners take.
    pub safe: Edges = Edges {}
}

/// The pixels in one unit on this screen: as many as make it 1280 by 720 units, and never fewer than
/// one point, so nothing gets too small to touch.
pub fn Screen.unit(s: Screen) -> f32
```

## `edit.blood`: Typing in a text field: the caret, the selection and the clipboard, as plain data

```blood
/// Text and a caret. What is between `caret` and `anchor` is selected. Both are bytes in `text`, and
/// always between two characters as a reader counts them.
@derive(Eq)
pub struct Typing {
    pub text: str = ""
    pub caret: u64 = 0
    pub anchor: u64 = 0
}

/// Puts the caret and the anchor on places that exist, after the text was changed by somebody else.
pub fn Typing.repair(mut t: Typing)

/// The start and the end of the selection.
pub fn Typing.selection(t: Typing) -> (u64, u64)

/// The selected text.
pub fn Typing.selected(t: Typing) -> str

/// Replaces the selection by `more`. Line feeds and other control characters become spaces or vanish,
/// and what goes past `most` characters is left out.
pub fn Typing.insert(mut t: Typing, more: str, most: u64)

/// Deletes the selection, or the character before the caret.
pub fn Typing.delete_back(mut t: Typing)

/// Deletes the selection, or the character after the caret.
pub fn Typing.delete_forward(mut t: Typing)

/// A move of the caret.
@derive(Copy)
pub struct Step {
    pub forward: bool = true
    /// To the next word, and not to the next character.
    pub word: bool = false
    /// The selection grows.
    pub keep: bool = false
}

/// Moves the caret: `t.step(forward: false, word: true)`.
pub fn Typing.step(mut t: Typing, how: Step = Step {})

/// Puts the caret in front of byte `to`, or at the nearest place before it. With `keep`, the selection grows.
pub fn Typing.go(mut t: Typing, to: u64, keep: bool)

/// Selects the whole text.
pub fn Typing.select_all(mut t: Typing)
```

## `field.blood`: Distance fields: small pictures of letters that stay sharp at any size

```blood
/// A texel is this many ems wide, turned around.
pub const FIELD_EM: f32 = 40.0

/// The distances in a field go from this many texels outside to as many inside.
pub const FIELD_REACH: f32 = 4.0

/// One letter's field. Four bytes a texel, 128 on the edge and more inside.
pub struct DistanceField {
    pub width: u32 = 0
    pub height: u32 = 0
    /// The place of its left edge and its top edge, in texels from the pen on the line, `+Y` up.
    pub left: f32 = 0.0
    pub top: f32 = 0.0
    pub texels: Vec<u8> = []
}

/// Makes the field of an outline. An empty outline gives an empty field.
pub fn make_field(o: Outline) -> DistanceField
```

## `font.blood`: Reads TrueType and OpenType fonts: which glyph shows a character, how wide it is, kerning, where marks sit, and outlines

```blood
/// Why a file is not a font the engine can use.
@derive(Copy, Eq, Show)
pub enum FontError {
    /// It does not start like a TrueType or OpenType file. A `.woff2` file has to be unpacked first.
    NotAFont
    /// It lacks a table that every font needs, such as `cmap` or `glyf`.
    Incomplete
}

/// The whole message.
pub fn FontError.text(e: FontError) -> str

/// What is wrong with the file, and what to do.
pub fn FontError.why(e: FontError) -> str

/// A font, ready to use.
pub struct Font {
    /// Font units in one em, which is the font's size.
    pub units: f32
    /// How far letters reach above and below the line, in ems. Both are positive.
    pub ascent: f32
    pub descent: f32
    /// Glyphs in the font.
    pub count: u32
    // private state
}

/// Reads a `.ttf` or `.otf` file.
pub fn Font.read(data: [u8]) -> Font fails { FontError }

/// The glyph that shows `cp`, or 0 when the font has none.
pub fn Font.glyph(f: Font, cp: u32) -> u32

/// How far the pen moves after a glyph, in ems.
pub fn Font.advance(f: Font, glyph: u32) -> f32

/// How much closer the pen moves between two glyphs, in ems. Negative is closer.
pub fn Font.kerning(f: Font, left: u32, right: u32) -> f32

/// How far `mark` moves from the start of `base` to sit where the font wants it, in ems with `+Y` up.
/// `.None` when the font does not say.
pub fn Font.mark_offset(f: Font, base: u32, mark: u32) -> Option<math.Vec2>
```

## `font_file.blood`: Font assets follow the same lifetime as the UI's decoded fonts, outside snapshots

```blood
/// Loads a .ttf or .otf asset for missing characters, or replaces `face` when supplied.
/// Call before `show` in every update, including while paused. Returns true when ready.
/// Unchanged files use their host checksum and are neither hashed nor parsed again.
/// Missing or malformed files are named by `cx.problems`; a malformed font is refused
/// through `Files`, so a corrected file can be read again. Readiness follows the actual
/// UI fonts across snapshot restoration; no saved `font_loaded` flag is needed.
pub fn Ui.load_font(mut u: Ui, mut files: sack.Files, asset: sack.Asset, face: Option<Face> = .None) -> bool
```

## `fonts.blood`: The fonts of a UI, and the picture that holds the letters in use

```blood
/// Which of the UI's fonts a text uses.
@derive(Copy, Eq, Show)
pub enum Face { Text, Title }

/// Where a letter is in the atlas.
@derive(Copy, Eq)
pub struct Slot {
    /// Which atlas page holds it. Page zero is `Fonts.atlas`.
    pub page: u32 = 0
    /// Its corner and its size in texels. The size is 0 for a letter without ink, such as a space.
    pub x: u32 = 0
    pub y: u32 = 0
    pub w: u32 = 0
    pub h: u32 = 0
    /// Its box from the pen on the line, in ems, `+Y` down.
    pub left: f32 = 0.0
    pub top: f32 = 0.0
}

/// Every letter in use, as distance fields next to each other. Four bytes a texel: a renderer uploads
/// it as `Rgba8` without sRGB. `Fonts.rows_since` gives the rows that a copy lacks.
pub struct Atlas {
    pub width: u32
    pub height: u32
    pub texels: Vec<u8>
    // private state
}

/// An atlas of one field, to draw or to measure it alone.
pub fn Atlas.of(f: DistanceField) -> Atlas

/// The fonts and the atlas. Texts look for a letter in their own face first, then in the fallbacks,
/// in the order they were added.
pub struct Fonts {
    /// The first page. Small menus need no other one.
    pub atlas: Atlas
    /// Goes up when a font was added or replaced, so texts are measured again.
    pub round: u64
    // private state
}

/// Whole rows of an atlas, for a copy of it on the graphics card.
pub struct AtlasRows {
    /// The size of the whole atlas. When it differs from the copy's, `whole` is true.
    pub width: u32
    pub height: u32
    pub first: u32
    /// Four bytes a texel, `width` texels a row.
    pub texels: Vec<u8>
    /// The copy has these rows and nothing else that counts.
    pub whole: bool
}

/// Names this state of the atlas. A copy keeps it, and `rows_since` then says what the copy lacks.
pub fn Fonts.stamp(f: Fonts) -> u64

/// How many atlas pages are in use. Page zero is `atlas`; the others exist only when it filled up.
pub fn Fonts.page_count(f: Fonts) -> u32

/// Whether one picture asked for more than sixteen atlas pages. Ready letters are never overwritten.
pub fn Fonts.is_full(f: Fonts) -> bool

/// A page's pixels. A letter's `page` chooses it.
pub fn Fonts.page(f: Fonts, page: u32) -> view Atlas

/// Names the current pixels of a page. Keep it with a copy and ask `page_rows_since` for changes.
pub fn Fonts.page_stamp(f: Fonts, page: u32) -> u64

/// The rows that a copy of the atlas lacks, when the copy was made at `stamp`: only the new ones, or all of
/// them when the copy is of another atlas. `.None` when it lacks nothing.
pub fn Fonts.rows_since(f: Fonts, stamp: u64, height: u32) -> Option<AtlasRows>

/// Changed rows of one page, with the same rules as `rows_since` for the first page.
pub fn Fonts.page_rows_since(f: Fonts, page: u32, stamp: u64, height: u32) -> Option<AtlasRows>

/// The built-in fonts. They cover Latin, Greek, Cyrillic and Hebrew.
pub fn Fonts.new() -> Fonts

/// Replaces the letters of one face by those of a font file. The built-in ones stay as a fallback.
pub fn Fonts.set(mut f: Fonts, face: Face, file: [u8]) fails { FontError }

/// Adds a font for characters that the others lack.
pub fn Fonts.add(mut f: Fonts, file: [u8]) fails { FontError }

/// The font of a face.
pub fn Fonts.font(f: Fonts, face: Face) -> view Font

/// Whether some font has the character.
pub fn Fonts.has(f: Fonts, cp: u32) -> bool

/// Finds a letter in the atlas, and draws it there when it is new.
pub fn Fonts.slot(mut f: Fonts, font: u32, glyph: u32) -> Slot
```

## `glyphs.blood`: Live glyphs are an asset cache, outside the game's saved state and clock

```blood
/// A glyph's place before its distance field is ready. Widths and caret positions are already known.
@derive(Copy, Eq)
pub struct Glyph {
    /// New texts have larger numbers. A host prepares them first.
    pub priority: u64
    // private state
}

/// The host prepares newest text first, then copies fields into their original atlas order.
pub struct Glyphs {
    // private state
}

/// An empty cache, which owns no font bytes or atlas pixels.
pub fn Glyphs.new() -> Glyphs

/// Missing glyphs of the current picture, newest text first. An abandoned earlier request gets a
/// little work too: it must not prevent the completed picture from keeping its original atlas slots.
pub fn Glyphs.ask(mut g: Glyphs, ui: Ui) -> Vec<Glyph>

/// Makes one requested field. A field that was ready already costs no work.
pub fn Glyphs.make(mut g: Glyphs, glyph: Glyph)

/// Copies one completed field into its original slot, without making it again. A host interleaves
/// these cheap copies with `make` under the same deadline. False when the oldest field is not ready.
pub fn Glyphs.promote(mut g: Glyphs) -> bool

/// Prepares all fields synchronously, including older requests whose slots precede this picture.
/// Tests and saved pictures use this instead of a time budget.
pub fn Glyphs.finish(mut g: Glyphs, ui: Ui)

/// Resolves each ready field. A pending letter keeps its measured place, but emits no ink.
/// Keeps completed places for a later picture with the same requests, without scanning the maps.
pub fn Glyphs.resolve(mut g: Glyphs, picture: Picture) -> Picture
```

## `lang.blood`: Texts in several languages: looked up by a key, with plurals and numbers the way each language writes them, and a check for what is missing

```blood
/// The forms a language has for amounts. The names are those of the Unicode CLDR.
@derive(Copy, Eq, Show)
pub enum Plural { Zero, One, Two, Few, Many, Other }

/// All texts of a game. `ui.texts.add("nl", "...")` adds a language, and `ui.texts.use_language("nl")`
/// switches to it.
///
/// A text is a line `key = text`. Lines that start with `#` are notes. `{n}` stands for a value.
///
/// ```text
/// # nl
/// menu.play = Spelen
/// bag.items.one = {n} ding
/// bag.items.other = {n} dingen
/// ```
///
/// Wherever a widget takes a text, it takes a key. A text that is no key is shown as it is.
pub struct Texts {
    // private state
}

/// No languages yet. Every name is then shown as it is written.
pub fn Texts.new() -> Texts

/// Adds the texts of a language, or more texts for one that is there. `code` is like `en` or `pt-BR`.
/// Returns what is wrong with the lines, and uses the others.
pub fn Texts.add(mut t: Texts, code: str, lines: str) -> Vec<str>

/// Shows the UI in this language from now on. False when it was never added, and nothing changes.
pub fn Texts.use_language(mut t: Texts, code: str) -> bool

/// The code of the language in use, or `en` when there are no texts.
pub fn Texts.language(t: Texts) -> str

/// The place of the language in use in `languages`.
pub fn Texts.number(t: Texts) -> u64

/// The codes of all languages, in the order they were added.
pub fn Texts.languages(t: Texts) -> Vec<str>

/// Whether the language in use runs from right to left.
pub fn Texts.right_to_left(t: Texts) -> bool

/// Whether a language has a text of its own for a key. A package adds only the words that a game left out.
pub fn Texts.has(t: Texts, code: str, key: str) -> bool

/// The text of a key in the language in use, then in the first language. `.None` when neither has it.
pub fn Texts.get(t: Texts, key: str) -> Option<view str>

/// The text of `key` for an amount: `bag.items.one`, `bag.items.other`. `{n}` in it becomes the number.
pub fn Texts.count(t: Texts, key: str, n: u64) -> str

/// The text of `key` with values in the places of `{name}`.
pub fn Texts.fill(t: Texts, key: str, values: Vec<(str, str)>) -> str

/// A whole number with the marks of the language in use, for a toast or a window title.
pub fn Texts.number_text(t: Texts, n: i64) -> str

/// Which form a language uses for an amount, from the plural rules of the Unicode CLDR 45 for whole
/// numbers. A language that is not listed follows English.
pub fn plural(code: str, n: u64) -> Plural

/// The forms a language needs, so that a check knows what is missing.
pub fn plural_forms(code: str) -> Vec<Plural>

/// A whole number with the marks between thousands that a language uses: `1,234`, `1.234`, `1 234`.
pub fn number_text(n: i64, code: str) -> str

/// Compares every language with the first one. Names each text that is missing, each that no other
/// language has, each plural form that a language needs, and each `{value}` that was lost. 32 lines at most.
pub fn Texts.problems(t: Texts) -> Vec<str>
```

## `layout.blood`: Turns a tree of boxes into rectangles

```blood
/// How a box arranges its children.
@derive(Copy, Eq, Show)
pub enum Flow { Row, Column, Stack, Grid }

/// What the layout has to know about one box. All lengths are in pixels.
@derive(Copy)
pub struct Spec {
    pub flow: Flow = Flow.Column
    pub w: Size = Size.Auto
    pub h: Size = Size.Auto
    pub min_w: f32 = 0.0
    pub max_w: f32 = std.f32.INFINITY
    pub min_h: f32 = 0.0
    pub max_h: f32 = std.f32.INFINITY
    pub pad: Edges = Edges {}
    /// Between neighbours, and between the columns of a grid.
    pub gap: f32 = 0.0
    /// Between the lines of a row that wraps, and between the rows of a grid.
    pub line_gap: f32 = 0.0
    pub align: Align = Align.Stretch
    pub justify: Justify = Justify.Start
    /// Overrides the parent's `align` for this box.
    pub own_align: Option<Align> = .None
    /// In a row: starts a new line when the next child does not fit.
    pub wrap: bool = false
    /// Width divided by height, or 0 for none. The height follows the width, unless the height is `.Px`.
    pub aspect: f32 = 0.0
    /// Where a child of a stack sits.
    pub at: sack.Anchor = sack.Anchor.Center
    /// The content may be larger than the box, which then needs no room for it.
    pub scroll_x: bool = false
    pub scroll_y: bool = false
    /// In a grid: how many columns the box covers.
    pub span: u32 = 1
    /// In a stack: the place in pixels where the middle of the box's lower edge goes, in place of `at`.
    pub pin: Option<math.Vec2> = .None
    /// In a stack: exactly this place in pixels, counted from the corner of the stack, in place of `at`, `w` and `h`.
    pub spot: Option<Rect> = .None
    /// A child of the root that ignores the root's padding, such as a background behind a safe area.
    pub bleed: bool = false
    /// A number the measurer knows for a box whose content is text or a picture, or -1.
    pub leaf: i32 = -1
}

/// One box in the tree, and where it ended up.
@derive(Copy)
pub struct Node {
    pub spec: Spec
    /// The place in pixels from the parent's corner, before scrolling.
    pub x: f32 = 0.0
    pub y: f32 = 0.0
    pub w: f32 = 0.0
    pub h: f32 = 0.0
    /// How far the content reaches, for scrolling. At least as large as the inside of the box.
    pub content_w: f32 = 0.0
    pub content_h: f32 = 0.0
    // private state
}

/// How many boxes are directly inside.
pub fn Node.count_children(n: Node) -> u32

/// Answers how large the content of a leaf is.
pub trait Measure {
    /// The least width without cutting a word, and the width of everything on one line.
    fn widths(mut m: Self, leaf: i32) -> (f32, f32)
    /// The height when the content is `w` wide.
    fn height(mut m: Self, leaf: i32, w: f32) -> f32
}

/// A tree of boxes. Add a box, then its children, then `close` it. Then `solve` places them all.
/// It keeps its memory from one use to the next.
pub struct Tree {
    pub nodes: Vec<Node> = []
    /// Whether every length becomes a whole number of pixels.
    pub whole: bool = true
    // private state
}

/// An empty tree. `whole` rounds every length to whole pixels, which is what a screen wants.
pub fn Tree.new(whole: bool = true) -> Tree

/// Empties the tree and keeps its memory.
pub fn Tree.clear(mut t: Tree)

/// Adds a box inside the open one and opens it. Returns its number.
pub fn Tree.open(mut t: Tree, spec: Spec) -> u32

/// Adds a box to any box that is there, and opens it. A dialog goes into the root this way, from
/// wherever it is written.
pub fn Tree.open_in(mut t: Tree, parent: Option<u32>, spec: Spec) -> u32

/// Closes the box that was opened last. Without an open box it does nothing.
pub fn Tree.close(mut t: Tree)

/// Adds a box without children.
pub fn Tree.leaf(mut t: Tree, spec: Spec) -> u32

/// Sets the columns of a grid. `scale` turns units into pixels.
pub fn Tree.columns(mut t: Tree, grid: u32, columns: Columns, scale: f32 = 1.0)

/// Places every box. The first box is the root and becomes `width` by `height`.
pub fn Tree.solve<M: Measure>(mut t: Tree, width: f32, height: f32, mut m: M)
```

## `measure.blood`: Numbers that say how good the focus map is

```blood
/// How a player gets around on random screens.
@derive(Copy, Show)
pub struct FocusScore {
    pub screens: u64 = 0
    /// Ways from one widget to another that were tried.
    pub ways: u64 = 0
    /// Ways that do not exist. It has to be 0.
    pub cut_off: u64 = 0
    /// The mean number of presses on the shortest way.
    pub shortest: f64 = 0.0
    /// The share of ways on which a player arrives who always presses towards the goal.
    pub straight: f64 = 0.0
    /// The presses of that player for each press of the shortest way, where they arrive. 1 is best.
    pub detour: f64 = 0.0
}

/// Lays widgets out at random in rows, as screens have them, and walks from each to each.
pub fn measure_focus(screens: u64, seed: u64) -> FocusScore
```

## `outline.blood`: The outline of a glyph as lines and curves, from the `glyf` table of TrueType or the `CFF ` table of OpenType

```blood
/// One piece of an outline, in ems with `+Y` up. It starts where the one before it ends.
@derive(Copy)
pub enum Stroke {
    Line { a: math.Vec2, b: math.Vec2 }
    /// A curve with one handle.
    Quad { a: math.Vec2, h: math.Vec2, b: math.Vec2 }
    /// A curve with two handles.
    Cubic { a: math.Vec2, h: math.Vec2, k: math.Vec2, b: math.Vec2 }
}

/// The closed curves of one glyph.
pub struct Outline {
    pub strokes: Vec<Stroke> = []
    /// Where each curve ends in `strokes`.
    pub ends: Vec<u64> = []
}

/// The outline of `glyph`. It is empty for a space, and for a glyph that is damaged.
pub fn Font.outline(f: Font, glyph: u32) -> Outline
```

## `over.blood`: Finds where a thing in the game is on the screen, so that a name or a health bar can go over it

```blood
/// The place on the screen, in pixels, of a point `lift` units of the world above `pos`.
pub fn over2(camera: sack.Camera2, pos: math.Vec2, lift: f32 = 0.0) -> Option<math.Vec2>

/// The place on the screen, in pixels, of a point `lift` units above `pos`, seen by a 3D camera. `.None` when the point is behind it.
///
/// `picture` is `v.camera()`: it says where the picture of this eye lies and how large it is, also in the `v.part` of a player.
/// `cx.scene.eye` is only set in the hook `draw`, so give it the eye from a function of your own.
pub fn over3(eye: sack.Eye3, picture: sack.Camera2, pos: math.Vec3, lift: f32 = 0.0) -> Option<math.Vec2>
```

## `paint.blood`: Turns the boxes of a frame into a picture

```blood
/// The colour of a tone.
pub fn Theme.color(t: Theme, tone: Tone) -> sack.Color
```

## `picture.blood`: What a UI hands to a renderer: plain boxes, images and letters, in the order they are drawn

```blood
/// A box. The colour runs from `top` to `bottom`.
@derive(Copy, Eq)
pub struct BoxDraw {
    pub rect: Rect
    pub top: sack.Color
    pub bottom: sack.Color
    /// The radius of its corners, at most half its shorter side.
    pub radius: f32 = 0.0
    /// The border, inside the box.
    pub border: f32 = 0.0
    pub border_color: sack.Color = sack.Color.WHITE
    /// Above 0 the box is a shadow: its edge fades over this many pixels to both sides.
    pub blur: f32 = 0.0
    pub clip: u32 = 0
}

/// A part of an image, stretched over a box.
@derive(Copy, Eq)
pub struct ImageDraw {
    /// An index into `Picture.images`.
    pub image: u32
    pub rect: Rect
    /// The part of the image, from 0 to 1.
    pub part: Rect
    pub tint: sack.Color = sack.Color.WHITE
    pub clip: u32 = 0
}

/// Letters next to each other in `Picture.letters`.
@derive(Copy, Eq)
pub struct LettersDraw { pub first: u32, pub count: u32, pub clip: u32 = 0 }

/// One letter: a box on the screen and a box in the atlas.
@derive(Copy, Eq)
pub struct Letter {
    /// Atlas page. Zero is `Fonts.atlas`.
    pub page: u32 = 0
    /// A live painter resolves this request outside the game hooks. Exact pictures have none.
    pub glyph: Option<Glyph> = .None
    pub rect: Rect
    /// In texels of `Fonts.atlas`.
    pub texels: Rect
    pub color: sack.Color
    /// How many pixels one step of a texel's value from 0 to 1 is worth. The coverage of a pixel is
    /// `(median(r, g, b) - 0.5) * reach + 0.5`, held between 0 and 1.
    pub reach: f32
    /// Above 0 this is the shadow of a letter. Its edge lies this many pixels further out and is as
    /// soft: the coverage is `((a - 0.5) * reach + halo) / halo`, from the fourth channel.
    pub halo: f32 = 0.0
}

/// A rectangle with round corners that cuts off what is outside.
@derive(Copy, Eq)
pub struct Clip { pub rect: Rect, pub radius: f32 = 0.0 }

/// One step of the picture.
@derive(Copy, Eq)
pub enum Draw { Box(BoxDraw), Image(ImageDraw), Letters(LettersDraw) }

/// One frame of a UI.
pub struct Picture {
    pub width: f32 = 0.0
    pub height: f32 = 0.0
    pub draws: Vec<Draw> = []
    pub letters: Vec<Letter> = []
    /// Entry 0 is the whole screen.
    pub clips: Vec<Clip> = []
    pub images: Vec<sack.Image> = []
}

/// Cuts an image into nine parts. The corners keep their size, and the rest is stretched. `size` is the
/// image in pixels, `slice` its borders in pixels, and `scale` how large a pixel of a corner is drawn.
pub fn nine_slices(rect: Rect, size: math.Vec2, slice: Edges, scale: f32) -> Vec<(Rect, Rect)>
```

## `react.blood`: What the player does, and what the widgets make of it

```blood
/// Something the player did. `ui.show` makes these from `sack.Input`. A platform or a test can send
/// more with `ui.send`.
@derive(Eq, sack.Saved)
pub enum Event {
    Down(sack.Button)
    Up(sack.Button)
    /// The pointer is here now, in pixels from the top left corner.
    Pointer(math.Vec2)
    /// Notches of the wheel. Up is positive.
    Wheel(f32)
    /// The left stick, once a frame. `+Y` is up.
    Stick(math.Vec2)
    /// A finger came down, moved, or left. Only the first finger counts.
    TouchDown { finger: u32, at: math.Vec2 }
    TouchMove { finger: u32, at: math.Vec2 }
    TouchUp { finger: u32 }
    /// Typed text, after the keyboard layout and dead keys did their work.
    Text(str)
    /// Text that an input method is still working on. It replaces what was sent this way before, and
    /// `Text` or an empty one ends it.
    Compose(str)
    /// The preview's selected clause in Unicode scalars. Zero length places its caret.
    ComposeRange { start: u32, length: u32 }
    /// The window lost the focus. Everything held is let go.
    FocusLost
    /// Activates one enabled widget on the top layer by its exact label, including below the fold.
    Press(str)
    /// Replaces the whole value of one enabled text field by its exact label.
    Fill { label: str, text: str }
}
```

## `read.blood`: Reading a UI back: what a screen reader would say, where a widget is, and what is wrong

```blood
/// Why a `Press` or `Fill` was refused in the last frame. Empty means neither was refused.
pub fn Ui.refusal(u: Ui) -> str

/// One widget as a screen reader needs it.
pub struct Reading {
    pub role: Role
    /// What the widget is called, in the language in use.
    pub label: str
    /// Its value: `on`, `70%`, `High`, the text of a field, the button of a key field, or what a `v.button_of`
    /// says besides its name.
    pub value: str
    pub focused: bool
    pub off: bool
    /// Its box in pixels.
    pub rect: Rect
    /// The part of it that is in sight. It is empty for what is scrolled away, and for a toast, which nobody can press.
    pub shown: Rect
}

/// Every widget and every text of the top layer, in reading order, and then the toasts. A platform hands this to the
/// system's screen reader.
pub fn Ui.read(u: Ui) -> Vec<Reading>

/// Adds what is on the screen to what a host reads aloud: see `sack.Reader`. `screen.show` calls it while somebody listens. A test needs
/// nothing for it, because `ui.show` does the same there.
pub fn Ui.describe(u: Ui, mut s: sack.OnScreen)

/// The top layer as text, one widget a line, for a log or a stored test. An open dialog is the top layer, and
/// its title has a line of its own:
///
/// ```text
/// Dialog "Paused"
/// Text "Paused"
/// Button "Go on" (focus)
/// Slider "Music" 70%
/// KeyField "Jump, key" Space
/// Button "Bed 1" Wheat, ripe
/// Toast "Your game is saved"
/// ```
pub fn Ui.outline(u: Ui) -> str

/// The widget with this label on the top layer, or `.None`. The label is what the player reads.
pub fn Ui.find(u: Ui, label: str) -> Option<Reading>

/// The middle of the widget with this label, in pixels, for a finger or a pointer in a test. `t.click("Play")` is the short way to
/// press it, and also scrolls. Far outside the screen when there is none, and `problems` then says what there is, and also when it
/// is scrolled out of sight.
pub fn Ui.place(mut u: Ui, label: str) -> math.Vec2

/// What went wrong so far, one line each, oldest first, each line once, and at most 32: two widgets of one
/// name, a slider outside its range, a tag nobody knows, a text that does not fit, a box that sticks out.
/// A line says where it is and what to do. Assert in a test that there is none, and print them while you work.
pub fn Ui.problems(u: Ui) -> Vec<str>

/// Forgets the lines of `problems`. What is still wrong comes back with the next frame.
pub fn Ui.clear_problems(mut u: Ui)
```

## `size.blood`: The words a layout is written in: sizes, padding, alignment and boxes on the screen

```blood
/// How long a side of a box is. Lengths are in units. A unit is one pixel on a 1280 by 720 screen,
/// and it grows with the screen.
@derive(Copy, Eq, Show)
pub enum Size {
    /// As long as the content. Across the direction of a row or a column, it stretches when the
    /// parent aligns with `.Stretch`, which is the default.
    Auto
    /// As long as the content, and never stretched.
    Hug
    /// All the room that is left. The same as `.Share(1.0)`.
    Fill
    /// A fixed length.
    Px(f32)
    /// A part of the room that is left. `.Share(2.0)` gets twice as much as `.Share(1.0)`. It never
    /// gets smaller than its content.
    Share(f32)
    /// A part of the parent's inside, from 0 to 100.
    Percent(f32)
}

/// The empty room between a box's edge and its content, in units.
@derive(Copy, Eq, Show)
pub enum Pad {
    None
    /// The same on all four sides.
    All(f32)
    /// Left and right first, then top and bottom.
    Sides(f32, f32)
    Each(Edges)
}

/// Four lengths, one for each side.
@derive(Copy, Eq, Show, sack.Dump)
pub struct Edges {
    pub left: f32 = 0.0
    pub top: f32 = 0.0
    pub right: f32 = 0.0
    pub bottom: f32 = 0.0
}

/// The four sides of a padding.
pub fn Pad.edges(p: Pad) -> Edges

/// Where children sit across the direction of a row or a column.
@derive(Copy, Eq, Show)
pub enum Align { Stretch, Start, Center, End }

/// Where children sit along the direction of a row or a column when there is room to spare.
@derive(Copy, Eq, Show)
pub enum Justify {
    Start, Center, End
    /// The first and the last child touch the ends.
    Between
    /// Half a gap before the first child and after the last one.
    Around
    /// The same gap everywhere, also at the ends.
    Evenly
}

/// The columns of a grid.
@derive(Eq, Show)
pub enum Columns {
    /// This many, all equally wide.
    Count(u64)
    /// As many as fit when each is at least this wide. They share the rest.
    AtLeast(f32)
    /// One size for each column. `.Auto` and `.Hug` are as wide as the widest cell.
    Sizes(Vec<Size>)
}

/// A box on the screen in pixels, from its top left corner. `+Y` is down.
@derive(Copy, Eq, Show, sack.Dump)
pub struct Rect {
    pub x: f32 = 0.0
    pub y: f32 = 0.0
    pub w: f32 = 0.0
    pub h: f32 = 0.0
}

/// The right edge.
pub fn Rect.right(r: Rect) -> f32

/// The lower edge.
pub fn Rect.bottom(r: Rect) -> f32

/// The middle.
pub fn Rect.center(r: Rect) -> math.Vec2

/// Whether nothing is inside.
pub fn Rect.is_empty(r: Rect) -> bool

/// Whether `at` is inside. The left and top edges count, and the right and bottom ones do not, so
/// a point is never in two boxes that touch.
pub fn Rect.has(r: Rect, at: math.Vec2) -> bool

/// The part that both boxes cover. It is empty when they do not touch.
pub fn Rect.overlap(a: Rect, b: Rect) -> Rect

/// The box without its outer `e`.
pub fn Rect.inside(r: Rect, e: Edges) -> Rect

/// The box, larger by `by` on every side.
pub fn Rect.grow(r: Rect, by: f32) -> Rect
```

## `state.blood`: What a UI remembers from one frame to the next

```blood
/// What the player used last. It decides whether a focus ring shows and which buttons texts name.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Device { Keys, Pad, Pointer, Touch }

/// A direction in which the focus moves.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Way { Left, Right, Up, Down }

/// What the UI remembers between two frames. A game may look at it, and only the UI changes it.
@derive(sack.Dump)
pub struct State {
    /// The widget with the focus, or 0. A widget's number comes from the names of the scopes around it
    /// and its own, so it stays the same when its neighbours change.
    pub focus: u64 = 0
    /// The widget under the pointer, or 0.
    pub hover: u64 = 0
    /// The widget that is held down, or 0.
    pub pressed: u64 = 0
    pub device: Device = Device.Keys
    pub pointer: math.Vec2 = math.Vec2 { x: -1.0, y: -1.0 }
    /// Frames shown.
    pub frame: u64 = 0
    // What the game may not use.
    // private state
}
```

## `theme.blood`: How a UI looks: colours, sizes and motion in one value, and the check that its text can be read

```blood
/// A look for a whole UI. Start from one of the three, and change fields:
///
/// `ui.theme = gui.Theme { accent: sack.Color.rgb(0.4, 0.8, 1.0), ..gui.Theme.night() }`
///
/// Lengths are in units, as in `gui.Size`.
@derive(Copy, Eq)
pub struct Theme {
    /// Behind everything, when a screen has a background of its own.
    pub ground: sack.Color
    /// A panel, and what stands out from it, such as a button.
    pub panel: sack.Color
    pub raised: sack.Color
    /// Borders and tracks.
    pub line: sack.Color
    pub text: sack.Color
    /// Text of less weight.
    pub dim: sack.Color
    /// The main button, what is chosen, and how full something is. `on_accent` is text on it.
    pub accent: sack.Color
    pub on_accent: sack.Color
    pub good: sack.Color
    pub warn: sack.Color
    pub bad: sack.Color
    /// The ring around the widget that has the focus.
    pub focus: sack.Color
    /// Shadows, and what covers the game behind a dialog.
    pub shade: sack.Color
    pub radius: f32 = 10.0
    pub border: f32 = 1.5
    pub gap: f32 = 12.0
    pub pad: f32 = 24.0
    /// Heights of letters.
    pub size: f32 = 19.0
    pub small: f32 = 15.0
    pub head: f32 = 26.0
    pub title: f32 = 56.0
    /// The least height of what can be pressed. Fingers need about 44.
    pub touch: f32 = 48.0
    /// Seconds until a change of state is mostly done, or 0 for at once.
    pub motion: f32 = 0.09
}

/// Dark blue with amber. The default.
pub fn Theme.night() -> Theme

/// Warm paper with rust red, for bright games.
pub fn Theme.paper() -> Theme

/// Violet with mint, round and loud.
pub fn Theme.arcade() -> Theme

/// What a player can change about any theme.
@derive(Copy, Eq, sack.Dump)
pub struct Options {
    /// Makes letters larger or smaller. 1.5 is half as large again. From 0.75 to 2.
    pub text: f32 = 1.0
    /// Makes everything larger or smaller. From 0.5 to 3.
    pub scale: f32 = 1.0
    /// Black, white and yellow, with thick borders.
    pub high_contrast: bool = false
    /// Changes of state happen at once, and nothing slides.
    pub less_motion: bool = false
}

/// The theme with a player's options worked in.
pub fn Theme.with_options(t: Theme, o: Options) -> Theme

/// How bright a colour is, from 0 to 1, as WCAG 2.2 defines it.
pub fn luminance(c: sack.Color) -> f32

/// How far apart two colours are, from 1 to 21, as WCAG 2.2 defines it. Text needs 4.5.
pub fn contrast(a: sack.Color, b: sack.Color) -> f32

/// Two colours of a theme that are used on each other.
pub struct Pair {
    /// `text on raised`.
    pub name: str
    pub ratio: f32
    /// What WCAG 2.2 asks for: 4.5 for text, and 3 for borders and rings that carry meaning.
    pub least: f32
}

/// Every pair of colours the widgets put on each other.
pub fn Theme.pairs(t: Theme) -> Vec<Pair>

/// Says which colours are too close to read, and what would help. Empty for a good theme.
pub fn Theme.problems(t: Theme) -> Vec<str>
```

## `ui.blood`: A whole UI, and the one call that shows it

```blood
/// A UI: its look, its texts, and what it remembers. A game has one of these in its world, as a resource.
pub struct Ui {
    /// The look. Set it at any time.
    pub theme: Theme
    /// What the player chose: larger text, more contrast, less motion.
    pub options: Options
    /// The texts in every language.
    pub texts: Texts
    /// What the last frame looks like.
    pub picture: Picture
    /// What was cut or copied last. A platform may exchange it with the system's clipboard.
    pub clipboard: str
    /// Pixels in one point. `show` takes it from the window.
    pub density: f32
    /// Pixels at the edges that a notch or round corners take. A platform sets it.
    pub safe: Edges
    // private state
}

/// A UI with the built-in fonts, the theme `night` and no languages.
pub fn Ui.new() -> Ui

/// A UI without a single font, which costs nothing. It takes the place of one that another world takes over, as in
/// `std.mem.replace(mut w.ui, gui.Ui.hollow())`, and it cannot show a text.
pub fn Ui.hollow() -> Ui

/// Shows the screen that `body` builds, for this frame of a game. Call it once in the hook `update`:
/// `w.ui.show(mut cx) { mut v => menu(d, mut v) }`. Returns what the player asked for, in the order it
/// happened. While a text field is open, `cx.window.typing` is on. The first call gives the player the buttons
/// back that they chose on the page `v.controls` in an earlier run.
pub fn Ui.show<Msg: std.Storable + std.Clone>(mut u: Ui, mut cx: sack.Ctx, body: (mut View<Msg>) -> ()) -> Vec<Msg>

/// Shows a screen without an engine around it: for tools, for tests, and for platforms of their own.
/// `dt` is the time since the last frame in seconds.
pub fn Ui.frame<Msg: std.Storable + std.Clone>(mut u: Ui, screen: Screen, events: Vec<Event>, dt: f32, body: (mut View<Msg>) -> ()) -> Vec<Msg>

/// What the player asked for in the part of the screen that a guest built: see `gui.Guest`. Call it after `show`.
pub fn Ui.asked<Msg: std.Storable + std.Clone>(mut u: Ui, mut cx: sack.Ctx, g: Guest<Msg>) -> Vec<Msg>

/// A guest's messages after `frame`, for tools that have no game context. With `show`, use `asked` so key bindings apply too.
pub fn Ui.asked_after<Msg: std.Storable + std.Clone>(mut u: Ui, g: Guest<Msg>) -> Vec<Msg>

/// Adds something the player did, for the next frame. A platform sends typed text, input methods and
/// touches this way, and a test sends anything.
pub fn Ui.send(mut u: Ui, move e: Event)

/// The next `show` does not hear what these players press in this frame. For a press that has done something else
/// already, such as the one with which somebody joins the game. With `sack.EVERYBODY` it hears nothing at all, and a stick
/// that is held then has to come back before it counts.
pub fn Ui.hush(mut u: Ui, players: [sack.Player])

/// Shows a short message at the bottom of the screen for a while.
pub fn Ui.toast(mut u: Ui, key: str, seconds: f32 = 3.0)

/// The fonts and the picture of all letters, for the renderer, or to add a font.
pub fn Ui.fonts(u: Ui) -> view Fonts

/// Replaces a built-in font. The file is a `.ttf` or an `.otf`.
pub fn Ui.set_font(mut u: Ui, face: Face, file: [u8]) fails { FontError }

/// Adds a font for characters that the built-in ones lack, such as Chinese.
pub fn Ui.add_font(mut u: Ui, file: [u8]) fails { FontError }

/// What is remembered between frames, to look at.
pub fn Ui.state(u: Ui) -> view State

/// Where the caret of the open text field is, for the window of an input method.
pub fn Ui.caret(u: Ui) -> Option<Rect>

/// Whether the UI has use for this button now, so the game should not act on it. A button that the UI
/// used stays taken until it is let go. The answer comes from the last screen that was shown, so the steps of
/// the frame in which a menu opens do not know it yet. A game that knows its page can ask that instead.
pub fn Ui.takes(u: Ui, b: sack.Button) -> bool

/// Whether a widget made use of this button: of a press that the game has not seen yet, or of one that is still
/// held. An open dialog takes every button from the game, and uses only a few.
pub fn Ui.used(u: Ui, b: sack.Button) -> bool

/// `FULL_SCREEN.pressed(cx.input)` on every page, also while a dialog is open, unless a widget made use of the button
/// that did it: a press on a button, or the choice of a new key. For what works everywhere, such as the full
/// screen, or the button that opens a pause and closes it.
pub fn Ui.action_anywhere(u: Ui, input: sack.Input, a: sack.Action) -> bool

/// `cx.input.pressed(b)`, unless the UI has use for the button. Ask this in `fixed_update` and `update`.
pub fn Ui.pressed(u: Ui, input: sack.Input, b: sack.Button) -> bool

/// `FIRE.pressed(cx.input)`, unless the UI has use for the button that did it. A press that chose something in
/// a menu does not also fire once the menu is gone.
pub fn Ui.action_pressed(u: Ui, input: sack.Input, a: sack.Action) -> bool

/// `cx.input.held(b)`, unless the UI has use for the button.
pub fn Ui.held(u: Ui, input: sack.Input, b: sack.Button) -> bool

/// `cx.input.move_dir()`, or nothing while the UI uses the keys and the stick.
pub fn Ui.move_dir(u: Ui, input: sack.Input) -> math.Vec2

/// Whether the pointer is on the game and not on the UI.
pub fn Ui.pointer_is_free(u: Ui) -> bool
```

## `view.blood`: The way a UI is written: a function that builds the screen from the game's state, every frame

```blood
/// The screen while it is being built.
pub struct View<Msg> {
    // private state
}

/// A package that builds a part of a game's screen, as `pages` does. Its widgets send messages of its own, and the
/// game sees nothing of them:
///
/// ```blood
/// let own: gui.Guest<Ask> = gui.Guest.new()
/// let sent = ui.show(mut cx) { mut v =>
/// score(mut v)                                            // the game's widgets, with the game's messages
/// v.guest(mut own) { mut v => v.button("Pause", .Pause) } // the package's
/// }
/// for a in ui.asked(mut cx, own) { .. }                       // what the package's widgets sent
/// ```
///
/// A guest is made anew for every frame. It may build several parts, and it can have guests of its own.
pub struct Guest<Msg> {
    // private state
}

pub fn Guest.new<Msg>() -> Guest<Msg>

/// Builds a part of the screen with the messages of a guest.
pub fn View.guest<Msg, Own>(mut v: View<Msg>, mut g: Guest<Own>, body: (mut View<Own>) -> ())

/// What a box looks like.
@derive(Copy, Eq)
pub enum Surface {
    None
    /// A raised sheet with a border and a shadow.
    Panel
    Raised
    Sunken
    /// The theme's background, for the whole screen.
    Ground
    /// Darkens what is behind it.
    Scrim
    Color(sack.Color)
}

/// The theme decides this length.
pub const FROM_THEME: f32 = -1.0

/// How a box is laid out. All lengths are in units.
@derive(Copy)
pub struct Box {
    pub w: Size = Size.Auto
    pub h: Size = Size.Auto
    pub min_w: f32 = 0.0
    pub max_w: f32 = std.f32.INFINITY
    pub min_h: f32 = 0.0
    pub max_h: f32 = std.f32.INFINITY
    /// Without one, a panel has the theme's padding and other boxes have none.
    pub pad: Option<Pad> = .None
    pub gap: f32 = FROM_THEME
    pub align: Align = Align.Stretch
    pub justify: Justify = Justify.Start
    /// Overrides the parent's `align` for this box.
    pub own: Option<Align> = .None
    /// Where it sits on the screen, or in a stack.
    pub at: sack.Anchor = sack.Anchor.Center
    /// In a row: goes on in a new line when there is no more room.
    pub wrap: bool = false
    /// Width divided by height.
    pub aspect: f32 = 0.0
    /// In a grid: covers this many columns.
    pub span: u32 = 1
    /// Reaches the edges of the screen, also behind a notch.
    pub bleed: bool = false
    pub surface: Surface = Surface.None
    /// Everything inside shows, pale, and cannot be used.
    pub off: bool = false
    /// When the page opens, the focus goes to this box, or to the first thing in it that can have it.
    pub first: bool = false
}

/// Children below each other.
pub fn View.col<Msg>(mut v: View<Msg>, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// Children beside each other.
pub fn View.row<Msg>(mut v: View<Msg>, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// Children on top of each other, each at its own `at`. The screen itself is one.
pub fn View.stack<Msg>(mut v: View<Msg>, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// Children in columns, from left to right and then in the next row.
pub fn View.grid<Msg>(mut v: View<Msg>, columns: Columns, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// An area whose content may be taller than its room. `name` keeps its place from frame to frame.
/// Give it a height, or let it `.Fill` a column that has one.
pub fn View.scroll<Msg>(mut v: View<Msg>, name: str, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// A long list. Only the rows in sight are built, so a list may have a million of them. Every row is
/// `row` units tall. `body` gets the number of the row it builds.
pub fn View.list<Msg>(mut v: View<Msg>, name: str, count: u64, row: f32, how: Box = Box {}, body: (mut View<Msg>, u64) -> ())

/// Gives what is built inside a name of its own, such as the number of a thing in the game. The focus
/// and other state then follow the thing when the order of a list changes.
pub fn View.keyed<Msg>(mut v: View<Msg>, key: u64, body: (mut View<Msg>) -> ())

/// A window above everything else. Nothing behind it can be used. Escape, or B on a pad, sends `close`.
pub fn View.dialog<Msg>(mut v: View<Msg>, title: str, move close: Msg, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// Puts a box above a place on the screen, in pixels: a name or a health bar over a thing in the game.
/// `gui.over2` and `gui.over3` find the place. Nothing is built when it is far outside the screen. Near the other
/// texts and boxes of the screen it fades out, so a score in a corner stays readable.
pub fn View.over<Msg>(mut v: View<Msg>, place: Option<math.Vec2>, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// Fills the whole screen behind everything that is built after it.
pub fn View.backdrop<Msg>(mut v: View<Msg>, surface: Surface = Surface.Ground)

/// Takes the room that is left in a row or a column, and pushes the rest to its end.
pub fn View.spacer<Msg>(mut v: View<Msg>)

/// A thin line between two parts.
pub fn View.line<Msg>(mut v: View<Msg>)

/// What Escape, or B on a pad, sends on this screen while no dialog is open.
pub fn View.back<Msg>(mut v: View<Msg>, move msg: Msg)

/// Says that this screen lies over a running game. The keyboard and the pad go to the game, and the
/// widgets here take only the pointer. A dialog still takes everything.
pub fn View.hud<Msg>(mut v: View<Msg>)

/// The size of the screen in units, and in a `v.part` that of the part.
pub fn View.size<Msg>(v: View<Msg>) -> math.Vec2

/// Whether the screen is a phone held upright, or another narrow one, such as a `v.part` beside another. Put columns below each other then.
pub fn View.narrow<Msg>(v: View<Msg>) -> bool

/// Whether the player uses a gamepad now.
pub fn View.using_pad<Msg>(v: View<Msg>) -> bool

/// The theme in use, for a colour or a size of your own.
pub fn View.theme<Msg>(v: View<Msg>) -> Theme

/// The place of the language in use among those that were added, for a `v.choice`. `ui.texts.language()` is its
/// code.
pub fn View.language_number<Msg>(v: View<Msg>) -> u64

/// A whole number for the middle of a text, with the marks of the language in use:
/// `v.text(v.fill("coins", [("n", v.number_text(coins))]))` shows `25,600 coins`. `v.number` shows one by itself.
///
/// A button with a price says it below its name, and is easy to find for a test and for somebody who hears the screen:
/// `v.button_of("compost", .Buy(x)) { mut v => v.text(v.number_text(price)) }`.
pub fn View.number_text<Msg>(v: View<Msg>, n: i64) -> str

/// The text of a key for an amount, in the right plural: `v.text(v.count("bag.items", n))`.
pub fn View.count<Msg>(v: View<Msg>, key: str, n: u64) -> str

/// The text of a key with values in the places of `{name}`.
pub fn View.fill<Msg>(v: View<Msg>, key: str, values: Vec<(str, str)>) -> str

/// What the player chose about the UI: larger text, more contrast, less motion.
pub fn View.options<Msg>(v: View<Msg>) -> Options
```

## `widgets.blood`: The widgets

```blood
/// How a text looks. Every field has a default.
@derive(Copy)
pub struct TextStyle {
    pub tone: Tone = Tone.Text
    /// The height of the letters in units, or `FROM_THEME`. A number of your own stays as it is when the player asks for larger letters, as a
    /// title may. For all that has to be read take the sizes of the theme, such as `size: v.theme().small`, which follow the player.
    pub size: f32 = FROM_THEME
    pub face: Face = Face.Text
    pub along: Along = Along.Start
    /// The most lines. What does not fit ends in dots. 0 is any number of lines.
    pub lines: u32 = 0
    pub color: Option<sack.Color> = .None
    /// Every digit takes the same room.
    pub even: bool = false
    pub w: Size = Size.Auto
    pub max_w: f32 = std.f32.INFINITY
    pub own: Option<Align> = .None
    pub at: sack.Anchor = sack.Anchor.Center
}

/// A text, or the text of a key in the language in use. Square brackets hold colours and buttons:
/// `Press [Space|PadSouth] for [accent]gold[/]`. For a name that a player typed, use `v.plain`.
pub fn View.text<Msg>(mut v: View<Msg>, key: str, how: TextStyle = TextStyle {})

/// A text shown exactly as it is: no key, no square brackets.
pub fn View.plain<Msg>(mut v: View<Msg>, text: str, how: TextStyle = TextStyle {})

/// The name of the game, or of a screen.
pub fn View.title<Msg>(mut v: View<Msg>, key: str, how: TextStyle = TextStyle {})

/// The heading of a part.
pub fn View.heading<Msg>(mut v: View<Msg>, key: str, how: TextStyle = TextStyle {})

/// A number with the marks of the language in use. It stays still while it counts.
pub fn View.number<Msg>(mut v: View<Msg>, n: i64, how: TextStyle = TextStyle {})

/// How a badge looks.
@derive(Copy)
pub struct Badge {
    pub at: sack.Anchor = sack.Anchor.Center
    pub tone: Tone = Tone.Text
}

/// A small label on a dark or light plate: a count on a picture, a key, a level.
pub fn View.badge<Msg>(mut v: View<Msg>, text: str, how: Badge = Badge {})

/// Empty room of `units`, besides the gaps.
pub fn View.space<Msg>(mut v: View<Msg>, units: f32)

/// How much a button wants to be pressed.
@derive(Copy, Eq, Show)
pub enum Weight {
    /// The one thing most players want. It gets the focus first.
    Main
    Plain
    /// Without a box until the pointer is on it.
    Quiet
    /// Something that cannot be undone.
    Danger
}

/// How a button looks and where it sits.
@derive(Copy)
pub struct Button {
    pub weight: Weight = Weight.Plain
    /// It shows, and cannot be pressed.
    pub off: bool = false
    pub w: Size = Size.Auto
    pub own: Option<Align> = .None
    pub at: sack.Anchor = sack.Anchor.Center
    /// The mouse and a finger can press it, and keys and pads pass it by. For a button in the corner of a running
    /// game, where Space and A belong to the game.
    pub pointer_only: bool = false
}

/// A button. `msg` is sent when it is pressed.
/// Build it on the `gui.View` lent by `ui.show`, and handle the returned message in `update`.
/// Try: v.button("Play", .Play)
pub fn View.button<Msg>(mut v: View<Msg>, name: str, move msg: Msg, how: Button = Button {})

/// A button with anything inside: a picture, two lines, a price. `name` is what a screen reader says, and the
/// texts inside after it. What lies inside belongs to this button, so ten of them can each hold a meter `grown`.
///
/// What lies inside stands in a row, in the middle and no wider than it has to be. A meter with `w: .Fill` is as wide as the button.
/// With `first: true` this button has the focus when the page opens.
pub fn View.button_of<Msg>(mut v: View<Msg>, name: str, move msg: Msg, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// Whether a widget can be used.
@derive(Copy)
pub struct Control {
    /// It shows, pale, and cannot be changed. `v.toggle("Music", s.music, Msg.Music, off: !s.has_sound)`.
    pub off: bool = false
}

/// One of a few answers in a list, such as a level or a save. The chosen one is marked.
pub fn View.option<Msg>(mut v: View<Msg>, name: str, chosen: bool, move msg: Msg, how: Control = Control {})

/// A switch that is on or off. `send` is a message that takes a `bool`: `v.toggle("Music", s.music, Msg.Music)`.
pub fn View.toggle<Msg>(mut v: View<Msg>, name: str, on: bool, send: fn(bool) -> Msg, how: Control = Control {})

/// How a slider writes its value.
@derive(Copy, Eq, Show)
pub enum Shown {
    /// As a percentage when the range lies between 0 and 2, such as a volume or a size, and else as a
    /// number.
    Auto
    /// 0.5 is `50%`.
    Percent
    /// With as many decimals as the step has.
    Number
}

/// What a slider may be.
@derive(Copy)
pub struct Range {
    pub least: f32 = 0.0
    pub most: f32 = 1.0
    /// How far one press of a key goes. 0 is a twentieth of the whole.
    pub step: f32 = 0.0
    pub show: Shown = Shown.Auto
    pub off: bool = false
}

/// A value on a line, dragged with the pointer or moved with left and right. `send` is a message that takes an
/// `f32`: `v.slider("Volume", s.volume, Msg.Volume)`.
pub fn View.slider<Msg>(mut v: View<Msg>, name: str, value: f32, send: fn(f32) -> Msg, range: Range = Range {})

/// One of a few answers, changed with left and right or by pressing it. `send` takes the number of the
/// answer: `v.choice("Quality", ["Low", "High"], s.quality, Msg.Quality)`.
pub fn View.choice<Msg>(mut v: View<Msg>, name: str, answers: Vec<str>, chosen: u64, send: fn(u64) -> Msg, how: Control = Control {})

/// Tabs beside each other. LB and RB on a pad change them from anywhere on the screen.
pub fn View.tabs<Msg>(mut v: View<Msg>, names: Vec<str>, chosen: u64, send: fn(u64) -> Msg)

/// How a bar looks.
@derive(Copy)
pub struct Meter {
    pub tone: Tone = Tone.Accent
    pub color: Option<sack.Color> = .None
    pub w: Size = Size.Auto
    pub h: f32 = 14.0
    pub min_w: f32 = 60.0
}

/// How full something is, from 0 to 1: health, loading, experience. `name` is not shown. A screen
/// reader says it.
pub fn View.meter<Msg>(mut v: View<Msg>, name: str, part: f32, how: Meter = Meter {})

/// What a text field may hold.
pub struct Field {
    /// Shows while the field is empty.
    pub hint: str = ""
    /// The most characters.
    pub most: u64 = 200
    pub off: bool = false
    /// Above 0, Up and Down change a number by this much, and a horizontal drag changes it by one step per four UI units.
    pub step: f32 = 0.0
}

/// A line of text the player types. `send` gets the whole new text:
/// `v.field("Name", s.name, Msg.Name, hint: "Type a name", most: 12)`.
pub fn View.field<Msg>(mut v: View<Msg>, name: str, text: str, send: fn(move str) -> Msg, how: Field = Field {})

/// A standalone text box. Its name is read aloud; build any visible label alongside it.
pub struct Input {
    pub w: Size = Size.Fill
    pub hint: str = ""
    pub most: u64 = 200
    pub off: bool = false
    /// Above 0, Up/Down and a sideways drag step a number. See `Field.step`.
    pub step: f32 = 0.0
}

/// A text box without a visible label, for aligned forms, ranges and tables. Its accessible name stays `name`.
pub fn View.input<Msg>(mut v: View<Msg>, name: str, text: str, send: fn(move str) -> Msg, how: Input = Input {})

/// A field that waits six seconds for the next button and sends it. Escape leaves it as it was. The text while it waits has
/// the key `gui.press_a_button`. For the actions of a game, `v.controls` is the whole page. Ask
/// `gui.works_menus(b)` before you give an action a button that a menu needs too, such as Space.
pub fn View.key_field<Msg>(mut v: View<Msg>, name: str, button: sack.Button, send: fn(sack.Button) -> Msg)

/// How the slots of an inventory are laid out.
@derive(Copy)
pub struct Slots {
    /// The least width of a slot. As many as fit go beside each other.
    pub size: f32 = 72.0
    pub gap: f32 = 8.0
}

/// The slots of an inventory. The player drags the content of one to another, or picks it up with A and
/// puts it down with A. `grid` is a number of your own that tells two of these apart. `body` builds what
/// is in slot `i`, and an empty slot builds nothing. `send` gets a `gui.Move`.
pub fn View.slots<Msg>(mut v: View<Msg>, grid: u32, count: u64, send: fn(move Move) -> Msg, how: Slots = Slots {}, body: (mut View<Msg>, u64) -> ())

/// An image, `w` by `h` units. `part` selects a normalized rectangle of the source, such as one tile of an atlas.
pub fn View.image<Msg>(mut v: View<Msg>, image: sack.Image, w: Size, h: Size, tint: sack.Color = sack.Color.WHITE, part: Rect = Rect { w: 1.0, h: 1.0 })

/// A picture for a border: its corners keep their size, and the rest is stretched.
@derive(Copy)
pub struct Frame {
    /// The whole image in pixels.
    pub size: math.Vec2
    /// How far the corners reach in, in pixels of the image.
    pub slice: Edges
}

/// A box with an image for its border and its background.
pub fn View.framed<Msg>(mut v: View<Msg>, image: sack.Image, frame: Frame, how: Box = Box {}, body: (mut View<Msg>) -> ())

/// Explains the widget that was built just before, once the pointer or the focus has rested on it.
pub fn View.tip<Msg>(mut v: View<Msg>, key: str)
```
