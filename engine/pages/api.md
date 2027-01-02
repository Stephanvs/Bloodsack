# API of `pages`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The pages around a game: loading, title, pause, settings and the end. The comment in [`package.blood`](package.blood) says how to begin. These are the 9 types and 27
functions of the package, in the namespace `pages`.

| File | What it holds |
|---|---|
| `front` | Which page is open, and everything that `show` does by itself |
| `look` | What a game says about its pages, and what the player set |
| `views` | The pages |
| `words` | The words on the pages, in the languages that the built-in fonts of `gui` can write |

## `front.blood`: Which page is open, and everything that `show` does by itself

```blood
/// The pages of a game, its UI and the player's settings. A world has one, as a resource.
///
/// No hook should know the settings, because the world is the game, and two players with other settings play the same one. So they cannot be read
/// here. They are in the save data too, under `SAVED`, and a game must not read them there. What a picture
/// needs of them is in `scene.wishes`, in `draw`. For other values to begin with see `Front.begin_with`.
@derive(sack.Dump)
pub struct Front {
    /// The UI that `screen.show` draws in `main`. Its theme and its texts are the game's.
    pub ui: gui.Ui
    // private state
}

/// Pages for a new game, with the default theme.
pub fn Front.new() -> Front

/// What the settings are for somebody who has not chosen yet. Call it in `start`: `w.front.begin_with(pages.Settings { music: 0.5 })`.
/// What a player has set in an earlier run counts more. A kind of sound without a slider on the settings page counts as 1, whatever this says: see
/// `Look.music` and `Look.speech`.
pub fn Front.begin_with(mut f: Front, s: Settings)

/// Shows the page that is open. Call it once in the hook `update`. `body` builds what the game shows over its own
/// picture, and the answer is what the player asked for there.
///
/// This is all that it does by itself:
///
/// - **Time.** `cx.time.paused` is on while a page is open, so `fixed_update` stands still, also while files come. With
/// `look.alive` the title and the end page let the time go on. A game that sets `cx.time.paused` itself does so
/// before `show`, and has its own pause back when the page closes. A new game begins without one. Nobody can stop a
/// match over a network, so there the pages open over the game that goes on.
/// - **Buttons.** `look.pause` opens the pause and closes it, and `look.full_screen` switches to the full screen and
/// back. For a player with a finger there is a button in the corner.
/// - **A game in its middle.** With `look.lost` the pause asks before the player starts again or leaves.
/// - **Quit** calls `cx.window.close()`. The next frame is the last one, and there `front.quits()` is true.
/// - **Settings.** They come from `pages.settings` in the save data with the first call, and go there when the
/// player changes one. It sets the player's wishes with `cx.wish`, `cx.window.fullscreen`, `ui.options` and the language.
/// `gui` keeps the player's buttons in `gui.buttons`. The language counts as soon as the game has it.
/// - **Cursor.** It is `look.cursor` in the game and shows on every page.
/// - **Words.** Every language of the game gets the words of the pages that it does not have.
/// - **Loading.** The loading page opens before the title and before every new game, until `look.loading` is whole and the
/// picture that is drawn behind it then has every model and image that it names. A load of less than 0.4 seconds shows no
/// bar, and a bar stays for 0.6 seconds, so nothing flashes. Whatever loads stands in `update`, because `fixed_update`
/// stands still.
/// - **A file that hangs.** When nothing new has come for 10 seconds, the page goes on without what the picture lacks. For
/// the game's own files it names them, and the player can go on. `cx.problems` names them in both cases.
/// - **The end page** takes no answer until nobody has pressed anything for 0.4 seconds, because the players may still be
/// pressing a button of the game. After 2 seconds it takes any. So do the title in a game without an end page, and the pause
/// that opens because a gamepad is gone.
/// - **Several players.** With `look.players` above 1 each joins with a button on the page after the title. Whoever pressed
/// Play is in already. When somebody's gamepad goes away the pause opens and asks for it. The same one has its place again as
/// soon as it is back, and another one takes it with A, Enter or Space while the page asks. The press with which somebody sits
/// down does nothing else. Everybody works the pages, also with a keyboard on which nobody plays, and who opened the pause
/// closes it.
///
/// `Msg` is the type of the messages that the game's own buttons send. A game that only shows texts there writes
/// `w.front.show<()>(mut cx, look) { mut v => v.text("$taken of 10", at: .TopLeft) }`.
pub fn Front.show<Msg: std.Storable + std.Clone>(mut f: Front, mut cx: sack.Ctx, look: Look, body: (mut gui.View<Msg>) -> ()) -> Vec<Msg>

/// `show` for a game with settings of its own. `rows` builds them above the others:
/// `w.front.show_more(mut cx, look, { mut v => v.toggle("Tips", tips, Msg.Tips) }) { mut v => .. }`.
pub fn Front.show_more<Msg: std.Storable + std.Clone>(
    mut f: Front, mut cx: sack.Ctx, look: Look, rows: (mut gui.View<Msg>) -> (), body: (mut gui.View<Msg>) -> (),
) -> Vec<Msg>

/// Whether a new game begins now: the player pressed Play, Again or Start again, or a game without a title page has
/// files to load when it starts. Ask it once after `show`, and make the world new:
///
/// ```blood
/// if w.front.begins() { w = fresh(w.front.take()) }
/// ```
///
/// `fresh` is a function of the game that `start` calls too: `fresh(pages.Front.new())`.
pub fn Front.begins(mut f: Front) -> bool

/// Hands the pages over to the world of a new game, with the player's settings and the page that is open. What stays
/// behind is empty and goes away with the old world.
pub fn Front.take(mut f: Front) -> Front

/// Whether this is the last frame, by the button Quit or by the X of the window. The last moment to save something:
/// `if w.front.quits() { cx.save.keep_run("run") }`. Ask it after `show`. In `fixed_update` ask `cx.window.is_closing()`.
pub fn Front.quits(f: Front) -> bool

/// Whether the game itself is open, and no page. For systems that must not run behind a title that is `alive`. Without
/// `alive` nobody has to ask, because the time stands still on every page.
///
/// A new game loads for a frame or more before it runs, and a press goes nowhere then. A test that presses something right after
/// Play takes a few steps first, until this is true.
pub fn Front.playing(f: Front) -> bool

/// Who plays in this game, in the order in which they joined: `for p in w.front.players() { .. }` in the function that makes a
/// new one. In a game for one it is one player, and `cx.input.of(p)` is everybody's input there.
pub fn Front.players(f: Front) -> Vec<sack.Player>

/// The page that the next `show` builds. Ask it before `show`, because `w` is lent to it: `let page = w.front.page()`.
///
/// It says `.Play` as soon as the player sees the game. A new game that loads in less than 0.4 seconds never shows the loading
/// page, so it never says `.Loading` either. `playing()` says whether the game runs.
pub fn Front.page(f: Front) -> Page

/// Ends the game that is played, and says how: `if won { w.front.end("Every coin is yours") }`. Call it before
/// `show`, and the time stands still at once. Calling it again while the end page is open changes nothing. When the
/// player has just opened the pause, the end page comes as soon as they go back. The words may be a key of the texts.
///
/// `w.front.end("Orange wins with 15", note: "Green was 1 short")` puts a line below them, in place of `look.note`.
pub fn Front.end(mut f: Front, words: str, how: Ending = Ending {})

/// Opens a page, for a button of the game's own. `.Settings` lead back to the page that was open. `.Loading` covers a
/// game that needs more files for its next level, and leads back to the game. Call it before `show`, and the time stands
/// still at once.
pub fn Front.open(mut f: Front, page: Page)

/// What a page needs to know. Only a game that uses one page by itself calls this, once in each frame. The first call
/// reads the player's settings and puts them to use.
pub fn Front.seen(mut f: Front, mut cx: sack.Ctx, look: Look) -> Seen

/// Does what a page asks for. `show` calls it, and so does a game that uses one page by itself or builds one of its
/// own. The end page leads nowhere while the players still press buttons of the game, for at most 2 seconds.
pub fn Front.answer(mut f: Front, mut cx: sack.Ctx, a: Ask)
```

## `look.blood`: What a game says about its pages, and what the player set

```blood
/// A page around the game, or the game itself.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Page {
    /// Covers the game while its files come.
    Loading
    Title
    /// Who plays: each presses a button. Between the title and a game for several, see `Look.players`.
    Join
    /// The game itself, with whatever it shows over its picture.
    Play
    Pause
    Settings
    /// Won or lost.
    End
}

/// What the pages show. A game makes one in every frame, from what it knows then. Only `title` has no default. A
/// text may be a key of `front.ui.texts`.
pub struct Look {
    pub title: str
    /// Below the title.
    pub line: str = ""
    /// At the foot of the title page and on the end page, such as the best score.
    pub note: str = ""
    /// What a player loses who leaves a game in the middle: `lost: "The lanterns of this trip are lost."`. The pause
    /// then asks with this sentence before `Start again` and before `To the title`. Without it nothing asks.
    pub lost: str = ""
    /// The game goes on where it was, as a farm or an idle game does. The title then says `Go on` once somebody has played, with
    /// `Start again` below it, and the pause has no `Start again`. Neither Play nor Go on makes anything new: `front.begins()` is
    /// true only after `Start again`, which always asks first, with the words of `lost`. Save the game yourself, with `cx.save.write`
    /// or `cx.save.keep_run`, and read it in `start`.
    pub keeps: bool = false
    /// The player can choose other buttons for these in the settings. `pause`, `full_screen` and `read_aloud` come with them.
    pub actions: Vec<sack.Action> = []
    /// Overrides automatic touch sticks, or turns host controls off for a game that draws its own.
    /// Without it the build detects sticks and these pages offer the current bindings of `actions`.
    pub touch: Option<sack.TouchControls> = .None
    pub pause: sack.Action = sack.Action { name: "pause", buttons: [.Escape, .PadStart] }
    pub full_screen: sack.Action = sack.Action { name: "full_screen", buttons: [.F11] }
    /// Turns the voice on that reads the menus aloud, and reads all that is on the screen again. Held for a second it turns it off.
    pub read_aloud: sack.Action = sack.Action { name: "read_aloud", buttons: [.F6] }
    /// How far the files are: `pages.progress(w.store)`. What the game reads itself with `cx.files.read` counts without a word.
    pub loading: Loading = Loading {}
    /// How many can play at one computer, up to 8. With more than 1, each presses a button on a page after the title, and
    /// `front.players()` says who they are: `JUMP.pressed(cx.input.of(p))`. The settings have the buttons of each. It may be
    /// another number on another day: `Play` takes the one of its moment.
    pub players: u64 = 1
    /// The colour of each player in the game, which then marks them on the pages: who plays, whose pause it is, and whose
    /// buttons.
    pub colors: Vec<sack.Color> = []
    /// How many have to be there before a game begins.
    pub least_players: u64 = 1
    /// Each player has a part of the window while a game runs: `views.edit(p)` is the camera of one, `v.part(p)` builds what they see over
    /// the game, and in 3D each has a `sack.Camera3 { player: p }`. Somebody who plays alone has the whole window, with the same code. The
    /// pages lie over all of it. Without this everybody shares one picture, and `cx.camera.hold` keeps them in it.
    ///
    /// It counts for those who play when a game begins. In a game in which people sit down later, without the page `Join`, say
    /// `cx.views.split(cx.input.players())` in each step. That changes nothing until somebody comes.
    pub split: bool = false
    /// The settings have sliders for music and for effects. The engine plays both as loud as the player sets them.
    pub music: bool = false
    /// They have one for voices. That is what a game plays on `sound.Bus.SPEECH`.
    pub speech: bool = false
    /// Off where a program cannot end itself, as on a phone.
    pub quit: bool = true
    /// The game goes on behind the title and the end page, for moving water or for music. Its systems ask
    /// `front.playing()`. Otherwise time stands still there.
    pub alive: bool = false
    /// The game shows buttons of its own all the time, as a farm or a card game does. The settings then say which
    /// keys the menus need.
    pub in_menus: bool = false
    /// What the mouse cursor does in the game: `.Captured` for looking around. On every page it shows.
    pub cursor: sack.Cursor = sack.Cursor.Shown
    /// Pages that this game does not have. With `[.Title]` it begins at once. With `[.End]` a game that ends leads to
    /// the title. A game that only wants the settings leaves out `[.Title, .Pause, .End]` and opens them with
    /// `front.open(.Settings)`.
    pub without: Vec<Page> = []
    /// Pages that the game builds itself, in the same block as its score display. Read `let page = w.front.page()`
    /// before `show` to know which one is open.
    pub own: Vec<Page> = []
}

/// What the end page says besides its words.
pub struct Ending { pub note: str = "" }

/// How far the files of a game are.
pub struct Loading {
    /// From 0 to 1. The game begins at 1.
    pub part: f32 = 1.0
    /// The names of the files that could not be loaded. The loading page then stays, shows them, and offers to go on.
    /// Why each one failed is for whoever makes the game, so it belongs into `cx.problems`. An asset store sees to
    /// that itself.
    pub missing: Vec<str> = []
    /// The names of some that are on their way. When nothing has come for 10 seconds, the page shows them like missing ones,
    /// and offers to go on. Without names the player waits for as long as it takes.
    pub waits: Vec<str> = []
    /// Rises with each piece of work, as `store.done()` does. When neither this nor `part` changes for 5 seconds,
    /// `cx.problems` says what may be wrong.
    pub done: u64 = 0
}

/// What to say about an asset store: `loading: pages.progress(w.store)`. Its failed files are the missing ones. The
/// store has to go on while the time stands still, so call `store.exchange` in `update`.
pub fn progress(store: assets.Assets) -> Loading

/// What the player set. It is saved as `pages.settings`, and the engine heeds all of it: see `sack.Wishes`. Other values to begin with go
/// in with `front.begin_with` in `start`.
@derive(Eq, std.Json)
pub struct Settings {
    /// How loud everything is, and how loud the music, the effects and the voices are in it.
    pub volume: f32 = 1.0
    pub music: f32 = 0.8
    pub effects: f32 = 1.0
    pub speech: f32 = 1.0
    /// The same sound on both sides, for somebody who hears with one ear.
    pub mono: bool = false
    /// Sound descriptions on a temporary plate.
    pub captions: bool = false
    /// Reserves a permanent band below the full game picture instead.
    pub caption_band: bool = false
    /// `cx.window.fullscreen`.
    pub full_screen: bool = false
    /// How large the letters are, up to 2. 1 is the size that the theme has.
    pub letters: f32 = 1.0
    pub contrast: bool = false
    pub less_motion: bool = false
    /// When the menus are read aloud, and how fast.
    pub aloud: sack.Aloud = sack.Aloud.WithScreenReader
    pub pace: f32 = 1.0
    /// The code of the language, or empty for the one that the game begins with.
    pub language: str = ""
}

/// Where the settings are in the save data. The buttons that the player chose are in `gui.SAVED_BUTTONS`.
pub const SAVED: str = "pages.settings"

/// Where a game with `keeps` remembers that somebody has played it, so that the title says `Go on`.
pub const BEGUN: str = "pages.begun"
```

## `views.blood`: The pages

```blood
/// What a page shows. `Front.seen` makes it.
pub struct Seen {
    pub look: Look
    pub settings: Settings
    /// There is a game to go on with, in one with `look.keeps`.
    pub goes_on: bool
    /// What `front.end` was given.
    pub words: str
    pub note: str
    /// The codes of the languages that the game has.
    pub languages: Vec<str>
    /// What the player wants to do and is asked about, when `look.lost` has something to say.
    pub sure: Option<Loss>
    /// How full the bar is, or `.None` while loading is too young to tell.
    pub bar: Option<f32>
    /// The player uses a finger, so there is no key for a pause.
    pub touch: bool
    /// What each player plays on, when several can, and who of them has no gamepad any more.
    pub hands: Vec<sack.Device>
    pub away: Vec<sack.Player>
    /// Who opened the pause, when several play.
    pub paused_by: Option<sack.Player>
    /// The one of `away` whose place another device can take now, and whether nobody plays on the keyboard, the mouse or a finger.
    pub asks: Option<sack.Player>
    pub idle_keys: bool
}

/// The ways out of a game in its middle.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Loss { Again, Title, Quit }

/// What a page asks for. `Front.answer` does it.
@derive(Copy)
pub enum Ask {
    /// Somebody wants to play. It begins a new game. With `players` above 1 it leads to the page on which they join, from every page.
    Play
    /// Everybody has joined. It does something only on that page, and only when `least_players` are here.
    Start
    /// A new game with the same people: `Again` and `Start again`. When too few of them are here, it leads to the page `Join`.
    Again
    /// The mouse or a finger plays for somebody whose gamepad is gone.
    StandIn(sack.Player)
    GoOn
    Open(Page)
    /// Out of the settings, to where they were opened.
    Back
    /// Ends the program.
    Quit
    /// Asks the player whether they are sure, or takes the question back.
    Sure(Option<Loss>)
    /// Goes on without the files that are missing.
    Skip
    Volume(f32)
    Music(f32)
    Effects(f32)
    Speech(f32)
    /// The same sound on both sides.
    Mono(bool)
    /// Descriptions and directions for sounds.
    Captions(bool)
    /// A permanent band instead of a temporary plate.
    CaptionBand(bool)
    FullScreen(bool)
    Letters(f32)
    Contrast(bool)
    LessMotion(bool)
    /// When the menus are read aloud, and how fast.
    Aloud(sack.Aloud)
    Pace(f32)
    /// The place of the language in `ui.texts.languages()`.
    Language(u64)
}

/// The name of the game, and Play. A game that goes on where it was has `Go on`, and asks before it starts again.
pub fn title(s: Seen, mut v: gui.View<Ask>)

/// Who plays. Each presses a button on what they play with. It lies where the title was.
pub fn join(s: Seen, mut v: gui.View<Ask>)

/// A bar while the files come. When some of them are missing it names them.
pub fn loading(s: Seen, mut v: gui.View<Ask>)

/// Lies over the game while it stands still. A player who would lose something is asked first.
pub fn pause(s: Seen, mut v: gui.View<Ask>)

/// The question before a game in its middle is lost. Going back is the answer that a quick press gives.
pub fn sure(s: Seen, loss: Loss, mut v: gui.View<Ask>)

/// Won or lost, in the words that `front.end` was given.
pub fn end(s: Seen, mut v: gui.View<Ask>)

/// Sound, picture, reading and buttons.
pub fn settings(s: Seen, mut v: gui.View<Ask>)

/// The settings with rows of the game's own above the others.
pub fn settings_with(s: Seen, mut v: gui.View<Ask>, rows: (mut gui.View<Ask>) -> ())

/// Over the running game: a button for a pause, for a player without keys.
pub fn play(s: Seen, mut v: gui.View<Ask>)
```

## `words.blood`: The words on the pages, in the languages that the built-in fonts of `gui` can write

```blood
/// The words of a language as lines for `ui.texts.add`, to translate them into another one. Empty for a language
/// that is not here.
pub fn words(code: str) -> str

/// Codes of the built-in menu languages, in menu order, including regional versions such as `pt-PT`.
pub fn languages() -> Vec<str>

/// How the speakers of a language write its name, or the code of one that is not here.
pub fn name_of(code: str) -> str
```
