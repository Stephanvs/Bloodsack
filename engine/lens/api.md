# API of `lens`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The step from a correct picture to a beautiful one: smooth and steady edges, a camera that adapts to light, mirror images, glow, and colour like film. The comment in [`package.blood`](package.blood) says how to begin. These are the 14 types and 50
functions of the package, in the namespace `lens`.

| File | What it holds |
|---|---|
| `camera` | The camera's memory between frames: the look, the player's settings, and what the light meter read |
| `film` | From light in the scene to light on a screen: white balance, contrast, colour, and the curve of the film |
| `hold` | Drawing fewer pixels when the picture gets heavy, so that a game holds its pace |
| `look` | How a game wants its picture, and what its player wants to change about that |
| `passes` | The passes, in the order they run |
| `scene_rays` | The optional adapter from Film to the scene shared by ray queries |
| `shaders` | `shaders` |
| `table` | A colour table made in a paint or film program, for a look that numbers cannot describe |

## `camera.blood`: The camera's memory between frames: the look, the player's settings, and what the light meter read

```blood
/// What the passes of one frame need to know.
@derive(Copy)
pub struct Shot {
    /// The game's look with the player's settings over it.
    pub look: Look = Look {}
    pub player: Player = Player {}
    /// The share of the picture's width and height that the scene is drawn at.
    pub scale: f32 = 1.0
    /// Shifts of a drawn pixel.
    pub jitter: math.Vec2 = math.Vec2.ZERO
    /// The preceding frame's shift, for reflection reprojection.
    pub previous_jitter: math.Vec2 = math.Vec2.ZERO
    /// Counts the frames that `set_truth` adds up.
    pub index: u32 = 0
    pub truth: Truth = Truth.Off
    /// This is the picture's first view, whose light meter `Camera.reading` tells of. And somebody wants to know, so this frame asks the
    /// card for it.
    first: bool = true
    asks: bool = false
}

/// How a still scene is gathered into the picture that antialiasing is measured against.
@derive(Copy, Eq, Show)
pub enum Truth {
    Off
    /// Each sample counts for the pixel that it falls into: the sharpest right answer. A line thinner than a pixel jumps
    /// from one pixel to the next when it moves.
    Pixel
    /// Samples also count for the pixels beside, the less the farther they are. A thin line then glides, so this one
    /// is for measuring what lags behind.
    Soft
}

/// What the light meter read a few frames ago.
@derive(Copy, Eq, Show)
pub struct Reading {
    /// What the picture's light is multiplied by.
    pub exposure: f32 = 1.0
    /// The same in stops, without `Look.stops`.
    pub stops: f32 = 0.0
    /// The mean brightness of the picture before the exposure, in stops above 1.
    pub mean: f32 = 0.0
    /// Where the exposure is going, in stops.
    pub goal: f32 = 0.0
    /// The share of the picture's width and height that the scene is drawn at.
    pub scale: f32 = 1.0
}

/// The camera. A tool or a menu calls the `set_` functions and `reading`. The passes call the rest.
pub service Camera {
    /// The look of the pictures from now on. A game sets it before each one, where `platform.play_with` lends its world.
    fn set_look(look: Look);
    fn set_player(player: Player);
    /// A colour table for every scene. `Look.table` says how much of it shows. `.None` takes it away.
    fn set_table(table: Option<Table>) fails { BadTable };
    /// Adds up plain frames without end instead of using history. Many frames of a scene that stands still
    /// give the picture that antialiasing is measured against. It starts over with each call, and when the frame
    /// before is gone: after a cut, with another size, or on another card.
    fn set_truth(truth: Truth);
    /// What the light meter read a few frames ago. The first call only wakes it: asking the card takes the processor half a millisecond in
    /// each frame, so that happens only while somebody calls this at least once in a second. With several views it is the first one's.
    fn reading() -> Reading;

    // `view` is `render.Plan.view`. Each has a shift, a pace and a sum of its own.
    fn begin(view: u64, first: bool, frame: u32, now_ns: u64, wishes: sack.Wishes) -> Shot;
    fn shot(view: u64) -> Shot;
    /// The current look and player settings, without advancing history, metering or jitter.
    fn loading(wishes: sack.Wishes) -> Shot;
    /// Whether the preceding picture of this view used the same reflection source. Repeated calls for one frame agree.
    fn reflection_history(view: u64, frame: u32, scene: bool) -> bool;
    /// Makes this frame the first one that `set_truth` adds up.
    fn start_over(view: u64) -> Shot;
    /// What is wrong with the look or the settings of this frame.
    fn problem() -> Option<str>;
    /// The table, or the neutral one, and its key.
    fn table() -> (Table, u64);
    /// The reading that is on its way, and the GPU it is on.
    fn waiting() -> Option<(u64, gpu.Reading)>;
    fn wait_for(r: Option<(u64, gpu.Reading)>);
    fn heard(view: u64, numbers: Vec<f32>);
}

/// The camera that `Film` holds. It starts with the default look and settings.
/// A host may supply keep_film through render.Retained to keep this memory across provide scopes.
pub layer Held: Camera needs { render.LayerState }

/// Keeps lens.Film camera memory for a host whose provide scope ends between pictures.
pub fn keep_film() -> u64 fails { gpu.Error }

/// Releases kept lens.Film memory after its provide scopes have closed.
pub fn drop_film(kept: u64)

/// What is wrong with a player's settings. `.None` when they are fine.
pub fn Player.problem(p: Player) -> Option<str>

/// How far a frame is shifted, in drawn pixels around 0. The shifts fill a pixel evenly and repeat. A smaller
/// drawing takes more of them, so that every pixel of the picture gets its samples.
pub fn jitter(frame: u32, scale: f32) -> math.Vec2
```

## `film.blood`: From light in the scene to light on a screen: white balance, contrast, colour, and the curve of the film

```blood
/// Brings brightness from the scene to 0 to 1: `x^c / (x^c * s + t)`. It has a soft toe and a long shoulder.
/// `GREY` in the scene shows as `SHOWN`, and `WHITE` is the first brightness that shows as full white.
pub const CONTRAST: f32 = 1.25
pub const GREY: f32 = 0.13
pub const SHOWN: f32 = 0.18
pub const WHITE: f32 = 16.0

/// The numbers of a look that change colour, ready for a shader.
@derive(Copy, Eq)
pub struct Grade {
    /// White balance, as a factor for each channel.
    pub balance: math.Vec3 = math.Vec3.ONE
    pub contrast: f32 = 1.0
    pub saturation: f32 = 1.0
    /// Factors for the dark and for the bright parts of the picture.
    pub shade: math.Vec3 = math.Vec3.ONE
    pub light: math.Vec3 = math.Vec3.ONE
    /// The brightest the screen can show, where 1 is the white of paper. Above 1 only on a screen with a high
    /// range.
    pub peak: f32 = 1.0
}

/// The curve alone. A screen with a high range gets the same picture up to middle grey and above, and a later
/// shoulder: `peak` moves the white of the scene along with the white of the screen.
pub fn curve(x: f32, peak: f32 = 1.0) -> f32

/// What the screen shows, in linear light, for light `c` of the scene after the exposure.
pub fn Grade.develop(g: Grade, c: math.Vec3) -> math.Vec3

/// Lightness, and how far a colour is from grey in two directions. Ottosson, "A perceptual color space for
/// image processing", 2020. Its angle is the hue that people see, so the tests measure with it.
pub fn seen(c: math.Vec3) -> math.Vec3
```

## `hold.blood`: Drawing fewer pixels when the picture gets heavy, so that a game holds its pace

```blood
/// Shares of the picture's width and height, one step apart. History has the size of the picture, so a step
/// changes how much new detail a frame brings and not what the past already knows.
pub const STEPS: [f32; 9] = [1.0, 0.92, 0.85, 0.77, 0.71, 0.667, 0.6, 0.55, 0.5]

/// Chooses the share for the next frame from how long the last ones took. SDL reads no GPU clock, so all it
/// knows is the time from frame to frame, which never falls below the pace of the screen. It therefore steps
/// down at once when frames are late, and tries the next larger step after a quiet while. When that try
/// fails it waits twice as long before the next one.
@derive(Copy, Eq, Show)
pub struct Hold {
    pub step: u64 = 0
    // private state
}

/// Takes the milliseconds of the last frame, and the milliseconds that a frame may take.
pub fn Hold.after(h: Hold, ms: f32, goal: f32) -> Hold
```

## `look.blood`: How a game wants its picture, and what its player wants to change about that

```blood
/// The look of a picture. `Look {}` is what a game gets without a word, and every number has a neutral value.
///
/// ```
/// platform.play_with<Island>("island", platform.DesktopOptions {}) { w =>
/// lens.Camera.set_look(lens.Look.golden().toward(lens.Look.night(), w.dusk))
/// }
/// ```
@derive(Copy, Eq, Show)
pub struct Look {
    /// Stops to add to the exposure. 1 is twice as bright.
    pub stops: f32 = 0.0
    /// How much of the difference between dark and bright places the camera takes out: 0 leaves the exposure
    /// alone, and 1 shows a cellar as bright as a beach.
    pub adapt: f32 = 0.5
    /// Stops around an ordinary brightness in which the camera does nothing, so a scene keeps the light that
    /// its author gave it, and a night stays a night.
    pub calm: f32 = 1.75
    /// The most stops the camera opens and closes. It never opens more than half a stop beyond the scene's own
    /// exposure at night, whatever `most_open` says.
    pub most_open: f32 = 6.0
    pub most_closed: f32 = 3.0
    /// How fast it opens in the dark and closes in the light. After `1 / speed` seconds a third is left.
    pub open_speed: f32 = 1.2
    pub close_speed: f32 = 3.5

    /// Above 0 is warmer, below 0 colder. 1 is a lot.
    pub warmth: f32 = 0.0
    /// Above 0 is more magenta, below 0 more green.
    pub tint: f32 = 0.0
    pub contrast: f32 = 1.0
    pub saturation: f32 = 1.0
    /// What the dark and the bright parts are multiplied by, in linear light. White changes nothing.
    pub shade: sack.Color = sack.Color.WHITE
    pub light: sack.Color = sack.Color.WHITE
    /// The share of the table that `Camera.set_table` brought. Without one it does nothing.
    pub table: f32 = 1.0

    /// The share of light that the lens scatters around bright things.
    pub glow: f32 = 0.04
    pub sharpness: f32 = 0.35
    pub vignette: f32 = 0.0
    pub grain: f32 = 0.0
    pub fringe: f32 = 0.0

    /// Metres to what is sharp. It counts only when `aperture` is above 0.
    pub focus: f32 = 5.0
    /// The width of the lens opening in millimetres. 0 keeps everything sharp, 25 is a portrait.
    pub aperture: f32 = 0.0
    /// How long the shutter is open, as an angle. 0 freezes what moves, and 180 is what films use.
    pub shutter: f32 = 0.0
    /// The strength of mirror images of what is on the screen.
    pub reflections: f32 = 1.0
}

/// Late sun: warm light, blue shade, a little more glow.
pub fn Look.golden() -> Look

/// A clear night: cold, darker, and the camera opens less.
pub fn Look.night() -> Look

/// A film in a cinema: strong contrast, cold shade, warm light, blur of motion, grain and dark corners.
pub fn Look.cinema() -> Look

/// Bright and colourful, for cartoons.
pub fn Look.bright() -> Look

/// Nothing but antialiasing and the film curve: no metering, no glow, no sharpening. For measurements.
pub fn Look.plain() -> Look

/// This look on its way to another: 0 is this one, and 1 the other. Outside that it stops at the ends.
pub fn Look.toward(a: Look, b: Look, share: f32) -> Look

/// What is wrong with a look, and what to write instead. `.None` when it is fine.
pub fn Look.problem(l: Look) -> Option<str>

/// How large the scene is drawn before it is scaled up to the picture.
@derive(Copy, Eq, Show)
pub enum Quality {
    /// Every pixel, and the past for smooth edges.
    Native
    /// 77 % of the width and height: 59 % of the pixels.
    Fine
    /// 67 %: 44 % of the pixels.
    Balanced
    /// 50 %: a quarter of the pixels.
    Fast
}

pub fn Quality.scale(q: Quality) -> f32

/// How the 3D picture gets smooth edges. It is one choice, because two ways at once only blur. The package's comment
/// has a table of what each does and costs.
@derive(Copy, Eq, Show)
pub enum Antialiasing {
    /// Gathers the samples of the last frames. It gives the best picture for its cost, and can draw the scene smaller.
    /// Behind what moves fast a little of the past may show.
    Temporal(Quality)
    /// Smooths the steps of the finished picture. It has no memory, so nothing trails, but what is thinner than a pixel
    /// still breaks up and flickers.
    Filter
    /// Draws 2 to 16 samples for each pixel and shows their mean. It costs as many times more. For screenshots and strong
    /// cards.
    Supersampled(u32)
    /// Draws edges with 2, 4 or 8 samples and everything else with one. Only for the engine's own models, without
    /// passes that light or draw surfaces by themselves.
    Multisampled(u32)
    /// One sample a pixel, with all its steps.
    Off
}

/// How large the scene is drawn: a share of the picture's width and height.
pub fn Antialiasing.scale(a: Antialiasing) -> f32

/// Whether it uses the frames before.
pub fn Antialiasing.is_temporal(a: Antialiasing) -> bool

/// Where mirror images come from. A game still sets their strength with `Look.reflections`.
@derive(Copy, Eq, Show)
pub enum Reflections {
    Off
    Screen
    /// Adds the shared ray scene when it is provided and the device and quality allow it.
    /// Live hosts start with Screen while the scene programs prepare, which can take tens of seconds in a browser.
    /// Exact pictures wait for them before drawing.
    ScreenAndRays
}

/// The memory and filtering of mirror images, in drawn pixels before any temporal upscale.
@derive(Copy, Eq, Show)
pub enum ReflectionQuality {
    /// A small spatial filter, no kept history and no scene rays: four bytes a drawn pixel before allocation reuse.
    Low
    /// Moments, surface guides and local hit checks: 23 bytes a drawn pixel before allocation reuse.
    /// Scene rays add one raw byte per drawn pixel before reuse, and borrow the shared ray scene and lighting field.
    High
}

/// What a player sets in a menu. It has the last word over a game's `Look`.
@derive(Copy, Eq, Show)
pub struct Player {
    /// Off, the screen, or the screen and optional scene rays. Without the adapter the last is screen-only.
    pub reflections: Reflections = Reflections.Screen
    /// Low needs less memory; High retains and validates the light of preceding frames.
    pub reflection_quality: ReflectionQuality = ReflectionQuality.High
    pub antialiasing: Antialiasing = Antialiasing.Temporal(.Native)
    /// Frames a second to hold by drawing fewer pixels when the picture gets heavy. 0 keeps the quality. It needs
    /// `.Temporal`, which brings back what the smaller picture leaves out.
    pub hold: f32 = 0.0
    /// A share of the game's blur of motion. 0 turns it off for people whom it makes sick.
    pub motion_blur: f32 = 1.0
    /// A share of the game's grain, colour fringe and dark corners.
    pub film_effects: f32 = 1.0
    /// Stops to add for a dark screen or a bright room.
    pub brightness: f32 = 0.0
    /// Stronger contrast and colour, and nothing that veils the picture.
    pub high_contrast: bool = false
    /// The brightest the screen can show, where 1 is the white of paper. 1 is an ordinary screen.
    pub peak: f32 = 1.0
    /// The sun casts shadows beyond 80 metres. Off saves the shared maps and their work for every view.
    pub far_shadows: bool = true
}

/// These settings with what the player wishes everywhere, from the settings page of the game: see `sack.Wishes`. Less motion has no blur
/// of motion and no film effects, whose grain flickers. The game does nothing for it.
pub fn Player.heeding(p: Player, w: sack.Wishes) -> Player

/// The look as this player gets it.
pub fn Player.over(p: Player, l: Look) -> Look

/// The colour numbers of a look, for a screen with this peak.
pub fn Look.grade(l: Look, peak: f32 = 1.0) -> Grade
```

## `passes.blood`: The passes, in the order they run

```blood
/// The passes and their camera. A program names it after `platform.Native`:
///
/// ```
/// provide { platform.Native, lens.Film, platform.Desktop(options) } {
/// lens.Camera.set_look(lens.Look.cinema())     // or nothing, for the default look
/// sack.run<MyGame>()?
/// }
/// ```
pub bundle Film = { Held, Lens }

/// Draws the passes of this package. It needs a `Camera`, which `Film` brings.
pub layer Lens: render.Passes needs { render.Passes, gpu.Driver, Camera, render.LayerState }
```

## `scene_rays.blood`: The optional adapter from Film to the scene shared by ray queries

```blood
/// Fills what screen reflections cannot see with the shared ray scene. Provide with `rays.Tracing` and `lens.Film`.
/// Off, Screen, Low and devices with four storage textures join no ray scene. Without this adapter Film stays screen-only.
pub layer SceneReflections: render.Passes needs { render.Passes, rays.Rays, Camera, gpu.Driver }
```

## `shaders.blood`: `shaders`

```blood
/// `before_fs` of `shaders/before.slang`.
pub fn before_fs() -> gpu.Shader

/// `film_fs` of `shaders/film.slang`.
pub fn film_fs() -> gpu.Shader

/// `focus_cs` of `shaders/focus.slang`.
pub fn focus_cs() -> gpu.Shader

/// `glow_down_fs` of `shaders/glow.slang`.
pub fn glow_down_fs() -> gpu.Shader

/// `glow_up_fs` of `shaders/glow.slang`.
pub fn glow_up_fs() -> gpu.Shader

/// `grade_cs` of `shaders/grade.slang`.
pub fn grade_cs() -> gpu.Shader

/// `meter_cs` of `shaders/meter.slang`.
pub fn meter_cs() -> gpu.Shader

/// `meter_clear_cs` of `shaders/meter_clear.slang`.
pub fn meter_clear_cs() -> gpu.Shader

/// `meter_count_cs` of `shaders/meter_count.slang`.
pub fn meter_count_cs() -> gpu.Shader

/// `mirror_cs` of `shaders/mirror.slang`.
pub fn mirror_cs() -> gpu.Shader

/// `mirror_low_cs` of `shaders/mirror_low.slang`.
pub fn mirror_low_cs() -> gpu.Shader

/// `mirror_scene_cs` of `shaders/mirror_scene.slang`.
pub fn mirror_scene_cs() -> gpu.Shader

/// `mirror_scene_history_cs` of `shaders/mirror_scene_history.slang`.
pub fn mirror_scene_history_cs() -> gpu.Shader

/// `mirror_smooth_cs` of `shaders/mirror_smooth.slang`.
pub fn mirror_smooth_cs() -> gpu.Shader

/// `mirror_weights_cs` of `shaders/mirror_weights.slang`.
pub fn mirror_weights_cs() -> gpu.Shader

/// `rays_cs` of `shaders/rays.slang`.
pub fn rays_cs() -> gpu.Shader

/// `rays_low_cs` of `shaders/rays_low.slang`.
pub fn rays_low_cs() -> gpu.Shader

/// `reflect_fs` of `shaders/reflect.slang`.
pub fn reflect_fs() -> gpu.Shader

/// `smooth_fs` of `shaders/smooth.slang`.
pub fn smooth_fs() -> gpu.Shader

/// `smooth_parts_fs` of `shaders/smooth_parts.slang`.
pub fn smooth_parts_fs() -> gpu.Shader

/// `smooth_steps_fs` of `shaders/smooth_steps.slang`.
pub fn smooth_steps_fs() -> gpu.Shader

/// `soft_cs` of `shaders/soft.slang`.
pub fn soft_cs() -> gpu.Shader

/// `speed_cs` of `shaders/speed.slang`.
pub fn speed_cs() -> gpu.Shader

/// `steady_cs` of `shaders/steady.slang`.
pub fn steady_cs() -> gpu.Shader

/// `streaks_cs` of `shaders/streaks.slang`.
pub fn streaks_cs() -> gpu.Shader
```

## `table.blood`: A colour table made in a paint or film program, for a look that numbers cannot describe

```blood
/// Colours of the screen for colours of the screen: `side` steps of red, then of green, then of blue, three
/// numbers each, coded as sRGB from 0 to 1.
@derive(Eq)
pub struct Table {
    pub side: u32
    pub rgb: Vec<f32>
}

/// A table that cannot be used, and why.
@derive(Eq, Show)
pub struct BadTable { pub why: str }

/// The whole message.
pub fn BadTable.text(e: BadTable) -> str

/// The table that changes nothing.
pub fn Table.neutral(side: u32 = 2) -> Table

/// Reads the text of a `.cube` file, which most programs write.
pub fn Table.from_cube(text: str) -> Table fails { BadTable }

/// Fails when the table does not hold what it says.
pub fn Table.check(t: Table) fails { BadTable }
```
