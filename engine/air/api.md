# API of `air`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Sky and air: a real sky with a sun, a moon, stars and clouds, haze over distance, and fog with the light of the sun and of lamps in it. The comment in [`package.blood`](package.blood) says how to begin. These are the 38 types and 110
functions of the package, in the namespace `air`.

| File | What it holds |
|---|---|
| `part` | The weather and its clock in a game's world, and entities that carry fog |
| `above` | The light that comes down from the sky, worked out on the processor and kept while nothing changes |
| `fog` | Fog near the camera: fog that lies on the ground, bodies of fog and smoke, and lamps that shine into them |
| `frame` | One frame's description, and the numbers the shaders read |
| `light` | Light from the sky for surfaces: the sun or the moon after the air has taken its share, and the light of the whole sky as spherical harmonics |
| `outdoors` | The layer that puts a real sky into the renderer's frame |
| `passes` | The passes on the GPU |
| `planet` | A planet and its air, as numbers, and the geometry of rays around it |
| `shaders` | `shaders` |
| `sky` | All the air of one view: `begin` before you draw solid things, `finish` after |
| `tables` | Light through the air on the CPU, after Hillaire (2020) |
| `view` | The camera, as the passes need it |
| `weather` | The sky as a game describes it, and the presets |

## `part.blood`: The weather and its clock in a game's world, and entities that carry fog

```blood
/// Fog, steam or smoke around an entity: a cloud over a swamp, a layer in a pit, or a cellar full of it. It turns with the entity.
/// Fog that lies on all of the ground is `Weather.fog`.
///
/// ```blood
/// air.Mist { size: math.Vec3.new(30.0, 2.0, 20.0) }                       // lies flat over a swamp
/// air.Mist { size: math.Vec3.new(6.0, 2.5, 8.0), soft: 0.1, density: 0.1 }   // fills a cellar from wall to wall
/// ```
@derive(Copy, sack.Component)
pub struct Mist {
    /// Its sides in metres. The scale of the entity's transform counts too.
    pub size: math.Vec3 = math.Vec3 { x: 6.0, y: 6.0, z: 6.0 }
    /// At 1 it fades from its middle outward: a ball, or an egg when its sides are not the same. At 0 it is a box, full of fog up
    /// to a short edge.
    pub soft: f32 = 1.0
    /// The share of light that its middle takes in each metre. 0.05 is a haze and 1 a thick cloud of smoke.
    pub density: f32 = 0.3
    /// White for steam, grey for smoke.
    pub color: sack.Color = sack.Color { r: 0.95, g: 0.95, b: 0.95, a: 1.0 }
}

/// How the time of day and the weather move on.
@derive(Copy, sack.Dump)
pub struct Clock {
    /// Hours of the day that pass in a minute of play. 0 stops the sun, and 24 is a day a minute.
    pub hours_a_minute: f32 = 0.0
    /// The weather that is on its way, and the seconds until it is there.
    pub coming: Weather = Weather {}
    pub left: f32 = 0.0
}

/// Everything this module stores. A game puts one in its world.
@derive(sack.Part)
pub struct Part {
    pub mist: sack.Store<Mist> = sack.Store.new()
    pub weather: Weather = Weather {}
    pub clock: Clock = Clock {}
}

/// This module's systems. A game calls one from a hook: `air.System_for_pass_time(mut w.air, mut cx)`.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// Moves the time of day on, and the weather toward what is coming. Call it from `fixed_update`.
pub fn pass_time(mut weather: Weather, mut clock: Clock, time: sack.Time)

/// Lets another weather come up over some seconds: `w.air.turn_to(air.storm(), 60.0)`. The time of day
/// stays its own.
pub fn Part.turn_to(mut p: Part, weather: Weather, seconds: f32)

/// Shows the hour, the weather and the mist of every entity with a transform. Call it from `draw`:
/// `w.air.show(w.transform, mut cx.scene)`. The scene's lights shine into the mist by themselves.
pub fn Part.show(p: Part, transform: sack.Store<sack.Transform3>, mut scene: sack.Scene)
```

## `above.blood`: The light that comes down from the sky, worked out on the processor and kept while nothing changes

```blood
/// The tables of the air over a place, and the last light that was worked out with them.
pub struct Above {
    pub tables: Tables
    /// Another one for each air, so that a card notices when its own tables are for an old one.
    number: u64 = 1
    // private state
}

/// The air of a clear day on Earth.
pub fn Above.new() -> Above

/// Brings the tables up to date. While the haze changes, the next ones are built a row or two a frame, and the air stays as
/// it was until they are complete. That takes about half a second and never holds up a frame. `at_once` builds them all.
pub fn Above.follow(mut a: Above, planet: Planet, at_once: bool = false)

/// The light under this weather at a place, or the last one again when nothing that it depends on has changed. The sun and the
/// moon are always where they are now. What the sky sends from every side follows within a third of a second, or at once with `anew`.
pub fn Above.day(mut a: Above, w: Weather, h: Heights, eye: math.Vec3, anew: bool = false) -> Daylight
```

## `fog.blood`: Fog near the camera: fog that lies on the ground, bodies of fog and smoke, and lamps that shine into them

```blood
/// Fog that is thickest at the ground and thins out upward.
@derive(Copy, sack.Dump)
pub struct GroundFog {
    /// The share of light it takes in each metre at its base. You see about `3.9 / extinction` metres.
    pub extinction: f32 = 0.0
    /// The height of its base in the world.
    pub base: f32 = 0.0
    /// The height over which it thins out by a factor of e.
    pub height: f32 = 40.0
    /// The share of light that it scatters and does not swallow.
    pub color: math.Vec3 = math.Vec3 { x: 0.98, y: 0.985, z: 0.99 }
    /// How strongly it scatters forward, from -0.95 to 0.95. High values make bright shafts toward a light.
    pub forward: f32 = 0.55
}

/// Fog you can see `metres` through, by Koschmieder's rule that a black thing fades to 2 percent contrast.
pub fn GroundFog.sight(metres: f32) -> GroundFog

/// What this fog leaves of the sun at a height, for a sun whose way has the height `up`: the share that still comes straight, and the
/// share that arrives from all of the sky, both of what falls on level ground. The shaders have the same as `sun_in_fog`: Eddington's
/// two-stream solution. Both together are never more than 1.
pub fn GroundFog.sunlight(f: GroundFog, y: f32, up: f32) -> (f32, f32)

/// The share of the light of an even sky that gets down through this fog to a height.
pub fn GroundFog.skylight(f: GroundFog, y: f32) -> f32

/// A body of fog or smoke at a place. Smoke particles are many small ones. Billows that drift with the wind eat into its edge.
@derive(Copy)
pub struct Body {
    pub pos: math.Vec3
    /// Half its size along its own axes.
    pub half: math.Vec3
    pub rotation: math.Quat = math.Quat.IDENTITY
    /// The share of light it scatters and does not swallow. White steam is near 1 and black soot near 0.1.
    pub color: math.Vec3 = math.Vec3 { x: 0.95, y: 0.95, z: 0.95 }
    /// The share of light it takes in each metre.
    pub extinction: f32 = 0.2
    /// At 1 it fades from its middle outward, as a puff of smoke does. Toward 0 it is a box, full of fog up to a short edge.
    pub soft: f32 = 1.0
}

/// A ball of smoke, thickest in its middle. The numbers of a fog puff of `fx` fit here.
pub fn Body.puff(pos: math.Vec3, radius: f32, extinction: f32, color: sack.Color) -> Body

/// A lamp that shines into the fog. Its light is in candela: a bulb of 800 lumen has about 64.
@derive(Copy)
pub struct Lamp {
    pub pos: math.Vec3
    /// Its colour times its strength in candela.
    pub candela: math.Vec3
    /// Its light fades to nothing at this distance.
    pub range: f32 = 20.0
    /// A spotlight shines along this unit vector. `.None` shines all around.
    pub toward: Option<math.Vec3> = .None
    /// Half the angle of a spotlight's cone in degrees, and the part of it that is fully lit.
    pub outer: f32 = 30.0
    pub inner: f32 = 20.0
}

/// The most lamps and bodies one frame can have.
pub const MOST_LAMPS: u64 = 256

/// See `MOST_LAMPS`.
pub const MOST_BODIES: u64 = 1024
```

## `frame.blood`: One frame's description, and the numbers the shaders read

```blood
/// A shadow map of the sun or the moon, which `Daylight.toward` names. Depth runs from 0 at the light
/// to 1, and smaller is nearer to the light.
@derive(Copy)
pub struct Shadow {
    /// An array of depth textures, one layer for each cascade. Its uses must include `sampled`.
    pub map: gpu.Texture
    /// From the world to the map: x and y from 0 to 1 with y down, and z as the map's depth. One matrix
    /// for each cascade, finest first.
    pub to_map: [math.Mat4; 4]
    pub cascades: u32 = 1
    /// How many metres nearer to the light a thing must be to cast a shadow.
    pub bias: f32 = 0.05
}

/// A map from the clip space that a shadow map was drawn with to the numbers `Shadow` wants.
pub fn to_map(clip: math.Mat4) -> math.Mat4

/// Lamps that somebody else keeps on the GPU, in the 64 bytes that `render.World.lights` has. The fog then
/// takes them from there, also the ones that other passes add.
@derive(Copy)
pub struct LampBuffer {
    pub buffer: gpu.Buffer
    pub count: u32
    /// All their light added up. When it jumps, the fog forgets its past, so that no light lingers.
    pub strength: f32 = 0.0
}

/// What a renderer knows of the light in the air: its sorted lamps, their shadow maps, and the mean light from all around.
@derive(Copy)
pub struct Listed { pub lamps: render.LampLists, pub maps: render.LampMaps, pub around: gpu.Texture }

/// Smoke in a grid like the fog's own: 3D textures in the shape that `sizes` gives, from the eye to `fog_reach`.
@derive(Copy)
pub struct Smoke {
    /// What it scatters in red, green and blue, and its extinction, for each metre.
    pub media: gpu.Texture
    /// Light that it gives off for each metre, and the share of the sun that gets through it.
    pub glow: gpu.Texture
    /// Multiplies `glow`, to turn it into light in candela for each square metre.
    pub nits: f32 = 1.0
}

/// Everything the air needs to know about a frame. Only `view` has no default:
/// `air.Scene { view, weather: air.golden_hour() }`.
pub struct Scene {
    pub view: View
    pub weather: Weather = Weather {}
    /// Another planet than Earth. `Weather.turbidity` then does nothing.
    pub planet: Option<Planet> = .None
    /// Seconds since the game started. Clouds drift with it.
    pub seconds: f32 = 0.0
    /// How far the wind has carried the clouds and the smoke. Without it they are where a wind that never changed would have them.
    pub drift: Option<Drift> = .None
    pub lamps: Vec<Lamp> = []
    /// Takes the place of `lamps`.
    pub lamp_buffer: Option<LampBuffer> = .None
    /// Lamps that the renderer has sorted, with their shadow maps. They take the place of both.
    pub listed: Option<Listed> = .None
    /// Smoke and local fog.
    pub bodies: Vec<Body> = []
    pub smoke: Option<Smoke> = .None
    /// Without it nothing casts shafts into the fog.
    pub shadow: Option<Shadow> = .None
    /// The fog gets the depth of solid things, as `Frame.solid`, so that none of it takes light from behind a wall.
    pub walls: bool = false
    /// How far the fog grid reaches, in metres. Height fog goes on beyond it, without lamps and shafts.
    pub fog_reach: f32 = 150.0
    /// The share of the sky's light that gets to the fog. A room with a small window has about 0.05.
    pub fog_open: f32 = 1.0
    /// Replaces the fog of the weather.
    pub ground_fog: Option<GroundFog> = .None
    /// Replaces the clouds of the weather.
    pub cloud_layer: Option<Clouds> = .None
    /// Replaces the exposure of `Daylight`.
    pub exposure: Option<f32> = .None
    /// Set it for one frame when the camera jumps, so that nothing of the old picture is kept.
    pub cut: bool = false
    /// How much of the past the fog and the clouds keep, 0 to 1. 0 turns smoothing over time off.
    pub memory: f32 = 0.92
}

/// What is wrong with the scene and how to put it right. `.None` when it can be drawn.
pub fn Scene.problem(s: Scene) -> Option<str>

/// How fine the air is worked out. The light and the colours are the same with every one.
@derive(Copy, Eq)
pub struct Grain {
    /// Pixels to a cell of the fog across and down, and its cells in depth.
    pub fog: u32 = 8
    pub slices: u32 = 64
    /// Pixels to a ray through the clouds, across and down. Four frames together make a picture with twice as many.
    pub clouds: u32 = 4
    /// How many steps a ray takes, beside the usual.
    pub steps: f32 = 1.0
    /// The sky around the eye and the shadows of the clouds are made again in every so many frames.
    pub every: u32 = 1
}

/// How far the wind has carried the clouds and the smoke, added up frame by frame. Were it the wind of now times all seconds of play, a
/// wind that changes would send the clouds across the sky.
@derive(Copy)
pub struct Drift {
    /// Along `X` and `Z`, in metres. A sum of so many small steps needs the digits.
    pub clouds: [f64; 2] = [0.0, 0.0]
    /// The part of it that came with the last frame.
    pub step: math.Vec2 = math.Vec2.ZERO
    /// The smoke rises too.
    pub smoke: [f64; 3] = [0.0, 0.0, 0.0]
}

/// Where a wind that always was the same has carried them by now.
pub fn Drift.at(wind: math.Vec2, seconds: f64) -> Drift

/// The same some seconds later.
pub fn Drift.later(d: Drift, wind: math.Vec2, seconds: f32) -> Drift

/// The numbers of a frame in the order of `Frame` in `shaders/air.slang`.
pub struct Frame {
    pub numbers: Vec<f32>
    /// The same bits, which compute passes take.
    pub bits: Vec<u32>
    pub daylight: Daylight
    /// What light is multiplied by before it is stored. Draw solid things with it too.
    pub exposure: f32
    /// The same for all that is kept from frame to frame: never below `DARKEST`.
    pub kept: f32
    pub cloudy: bool
    pub shadow: Option<gpu.Texture>
    /// The renderer's near and far sun maps, in `render.Frame.shadow_numbers` order. Empty uses `shadow` alone.
    pub sun_shadows: Vec<f32> = []
    /// The shared maps beyond 80 metres, when the renderer supplies them.
    pub far_shadow: Option<gpu.Sampled> = .None
    pub smoke: Option<Smoke>
    pub lamp_buffer: Option<gpu.Buffer>
    pub listed: Option<Listed>
    /// The depth buffer, for a scene with `walls`.
    pub solid: Option<gpu.Texture>
    /// The lamps and the bodies of fog, as the shaders read them.
    pub lamps: Vec<f32>
    pub bodies: Vec<f32>
    // private state
}
```

## `light.blood`: Light from the sky for surfaces: the sun or the moon after the air has taken its share, and the light of the whole sky as spherical harmonics

```blood
/// Light from all around a place, as nine numbers for each colour (Ramamoorthi and Hanrahan, 2001).
@derive(Copy)
pub struct Ambient {
    /// The harmonics in the order 1, y, z, x, xy, yz, 3zz-1, xz, xx-yy.
    pub waves: [math.Vec3; 9] = [math.Vec3.ZERO; 9]
}

/// The same light from every side.
pub fn Ambient.even(light: math.Vec3) -> Ambient

/// Adds light that comes from `solid` steradians around `dir`.
pub fn Ambient.add(mut a: Ambient, dir: math.Vec3, light: math.Vec3, solid: f32)

/// The light a white, dull surface facing `n` sends out. Multiply it by the surface's colour.
pub fn Ambient.on(a: Ambient, n: math.Vec3) -> math.Vec3

/// The mean light from all around.
pub fn Ambient.mean(a: Ambient) -> math.Vec3

/// The light of the whole sky and of the lit ground at a place.
pub fn Tables.ambient(t: Tables, eye: math.Vec3, lights: [FarLight]) -> Ambient

/// The sun's light outside the air of Earth, in lux, and its colour as a black body of 5778 K.
pub const SUNLIGHT: math.Vec3 = math.Vec3 { x: 142500.0, y: 124800.0, z: 116900.0 }

/// The light of the full moon. Eyes that see little see it bluer than it is (the Purkinje shift), and
/// this colour stands in for that.
pub const MOONLIGHT: math.Vec3 = math.Vec3 { x: 0.2, y: 0.265, z: 0.36 }

/// The faint glow of a night sky without a moon, in candela for each square metre.
pub const NIGHT_GLOW: math.Vec3 = math.Vec3 { x: 0.00016, y: 0.0002, z: 0.0003 }

/// What a night has besides the moon. The defaults are a real one.
@derive(Copy)
pub struct Night {
    /// The glow of the high air as the eye sees it, and as it lights things. A film's night shows a dark sky and still lights
    /// the ground, so the two may differ.
    pub shown: math.Vec3 = NIGHT_GLOW
    pub sheds: math.Vec3 = NIGHT_GLOW
    /// What the stars are multiplied by, and the Milky Way once more.
    pub stars: f32 = 1.0
    pub band: f32 = 1.0
}

/// All the light a renderer needs from the sky, at one place and moment.
///
/// ```blood
/// let lit = albedo.scale(0.31831).mul(day.lux.scale(facing_the_sun * shadow)).add(albedo.mul(day.ambient.on(normal)))
/// let shown = lit.scale(day.exposure)
/// ```
@derive(Copy)
pub struct Daylight {
    /// The unit vector to the brighter of the sun and the moon. Point the shadow map along it.
    pub toward: math.Vec3
    /// Its light on a surface that faces it, in lux, after the air took its share. Clouds are not in
    /// it, because their shadows move. `air.slang` has `cloud_shadow` for them.
    pub lux: math.Vec3
    /// The light of the sky, the clouds and the ground from all around.
    pub ambient: Ambient
    /// A good exposure for a camera here. Multiply light by it before tone mapping.
    pub exposure: f32
    /// Both lights as they are outside the air. The sky is made of them.
    pub sun: FarLight
    pub moon: FarLight
    pub stars: [math.Vec3; 3]
    pub night: Night = Night {}
    /// The mean light of the sky a little above the horizon, on all sides, without the glow around the sun.
    pub horizon: math.Vec3 = math.Vec3.ZERO
    /// The share of the sun's light that clouds keep from the ground as a whole: nothing while there are gaps for it to shine
    /// through, and all of it when the sky is closed.
    pub closed: f32 = 0.0
    /// The share of the sky that is cloud and not a gap.
    pub shut: f32 = 0.0
    /// The light of the clear sky above the clouds, and the light that comes out below them.
    pub cloud_top: math.Vec3
    pub cloud_low: math.Vec3
}

/// An exposure that suits a level of light in lux. It follows the light most of the way, so a night
/// is dark and not a grey day.
pub fn exposure_for(lux: f32) -> f32

/// How bright a colour looks.
pub fn brightness(c: math.Vec3) -> f32
```

## `outdoors.blood`: The layer that puts a real sky into the renderer's frame

```blood
/// How much the sky may cost. The light and the colours stay the same.
@derive(Copy, Eq, Show)
pub enum Tier { High, Medium, Low }
@derive(Copy)
pub struct Options { pub tier: Tier = Tier.High }

/// Keeps Outdoors across a host's separate frame exports. Give the layer the same options.
pub fn keep_outdoors(how: Options = Options {}) -> u64 fails { gpu.Error }

/// Releases retained Outdoors after the GPU and its provide scopes have closed.
pub fn drop_outdoors(kept: u64)

/// The sky of the scene in the numbers of this package.
pub fn Weather.of(sky: sack.Sky) -> Weather

/// What a camera that is set to daylight makes of the sun: white paper at noon is white, and not yellow.
pub const BALANCE: math.Vec3 = math.Vec3 { x: 0.937, y: 1.011, z: 1.098 }

/// Name it in `main` after `platform.Native`.
pub layer Outdoors(how: Options): render.Passes needs { render.Passes, gpu.Driver, render.LayerState }
```

## `passes.blood`: The passes on the GPU

```blood
/// Every pipeline and sampler of the package. One serves any number of views, and the device keeps it until it is closed.
@derive(Copy)
pub struct Passes {
    /// Blends between texels and holds the edge.
    pub smooth: gpu.Sampler
    /// Takes the nearest texel.
    pub nearest: gpu.Sampler
    /// Blends between texels and repeats.
    pub wrap: gpu.Sampler
    // private state
}

/// Builds the pipelines. `format` is the picture that `compose` draws into, in linear light.
pub fn Passes.open(mut g: gpu.Gpu, format: gpu.Format = gpu.Format.Rgba16Float) -> Passes needs { gpu.Driver } fails { gpu.Error }

/// Makes the smoke-lighting pipelines only when a game first uses volume smoke. `Smoke.glow.a` must hold sunlight times extinction.
/// Frames without smoke keep their old shader.
pub fn Passes.prepare_smoke(mut p: Passes, mut g: gpu.Gpu) needs { gpu.Driver } fails { gpu.Error }

/// The tables of the atmosphere for one view.
@derive(Copy)
pub struct SkyTables {
    /// 256 by 64: what gets through from space.
    pub through: gpu.Texture
    /// 224 by 32: light scattered more than once, and from where it comes. The second is the round before.
    pub again: gpu.Texture
    pub again_before: gpu.Texture
    /// 256 by 256: the sky around the eye.
    pub view: gpu.Texture
    /// 64 by 64 by 48: the light of the haze, and what gets through it.
    pub haze: gpu.Texture
    pub haze_through: gpu.Texture
}

/// The fog of one view. `Air` swaps `now` and `before` each frame.
@derive(Copy)
pub struct FogGrid {
    pub now: gpu.Texture
    pub before: gpu.Texture
    /// Light so far in the colours, and the share of light left in alpha.
    pub sum: gpu.Texture
    pub lamps: gpu.Buffer
    pub bodies: gpu.Buffer
    pub bits: gpu.Buffer
}

/// The clouds of one view. `Air` swaps `kept` and `before` each frame.
@derive(Copy)
pub struct CloudTextures {
    pub shape: gpu.Texture
    pub detail: gpu.Texture
    pub weather: gpu.Texture
    pub traced: gpu.Texture
    pub traced_far: gpu.Texture
    pub kept: gpu.Texture
    pub before: gpu.Texture
    pub kept_far: gpu.Texture
    /// The share of the sun's light that the clouds let through to the ground.
    pub shade: gpu.Texture
}

/// Fills the two tables that depend on the planet alone.
pub fn Passes.planet(p: Passes, mut c: gpu.Commands, f: Frame, to: SkyTables) needs { gpu.Driver }

/// Fills the table of the sky around the eye. `shade` is the map that `cloud_shade` fills.
pub fn Passes.sky(p: Passes, mut c: gpu.Commands, f: Frame, shade: gpu.Texture, to: SkyTables) needs { gpu.Driver }

/// Fills the volume of haze before the eye.
pub fn Passes.haze(p: Passes, mut c: gpu.Commands, f: Frame, shade: gpu.Texture, to: SkyTables) needs { gpu.Driver }

/// Makes the noise that clouds are cut from. Once is enough.
pub fn Passes.cloud_noise(p: Passes, mut c: gpu.Commands, to: CloudTextures) needs { gpu.Driver }

/// Draws the shadows of the clouds on the ground.
pub fn Passes.cloud_shade(p: Passes, mut c: gpu.Commands, f: Frame, to: CloudTextures) needs { gpu.Driver }

/// Marches through the clouds. Things in `depth` hide what is behind them.
pub fn Passes.cloud_trace(p: Passes, mut c: gpu.Commands, f: Frame, depth: gpu.Texture, sky: SkyTables, to: CloudTextures) needs { gpu.Driver }

/// Builds the clouds up over frames.
pub fn Passes.cloud_keep(p: Passes, mut c: gpu.Commands, f: Frame, to: CloudTextures) needs { gpu.Driver }

/// Lights the fog. `shadow` is a depth array, `depth` a depth buffer even without walls, and `smoke` any volumes.
pub fn Passes.fog(p: Passes, mut c: gpu.Commands, f: Frame, shadow: gpu.Texture, depth: gpu.Texture, shade: gpu.Texture, smoke: Smoke, to: FogGrid) needs { gpu.Driver }

/// Draws the solid picture with all the air over it into `to`. `solid` holds light times the frame's
/// exposure.
pub fn Passes.compose(p: Passes, mut c: gpu.Commands, f: Frame, solid: gpu.Texture, depth: gpu.Texture, sky: SkyTables, fog: FogGrid, clouds: CloudTextures, to: gpu.Texture) needs { gpu.Driver }

/// Fills a volume with the air before every place in view, for see-through things. `veil.slangh` reads it.
pub fn Passes.veil(p: Passes, mut c: gpu.Commands, f: Frame, sheets: [gpu.Sampled; 4], to: gpu.Texture) needs { gpu.Driver }
```

## `planet.blood`: A planet and its air, as numbers, and the geometry of rays around it

```blood
/// What the air of a planet is made of. Coefficients are for each metre at ground level, for red,
/// green and blue light. The defaults are Earth on a clear day.
///
/// The physics is that of Bruneton's reference implementation (2017). Red, green and blue are light of
/// 605, 545 and 455 nm. Papers use 680, 550 and 440, which are not what the colours of a screen stand
/// for: against a sky of 42 wavelengths they give 57 percent too much red at dusk, and a violet sky.
/// These give 6 percent too much. `air_check.main -- spectrum` measures it. `Planet.paper` has the
/// numbers of the papers.
@derive(Copy, sack.Dump)
pub struct Planet {
    /// From its middle to the ground.
    pub radius: f32 = 6360000.0
    /// How far above the ground the air ends.
    pub height: f32 = 100000.0
    /// The share of light the ground gives back.
    pub ground: math.Vec3 = math.Vec3 { x: 0.1, y: 0.1, z: 0.1 }
    /// Light that gas molecules scatter (Rayleigh). It makes a sky blue.
    pub gas: math.Vec3 = math.Vec3 { x: 0.00000926, y: 0.00001406, z: 0.00002895 }
    /// The height over which gas thins out by a factor of e.
    pub gas_height: f32 = 8000.0
    /// Light that dust and droplets scatter (Mie). It makes haze and the glow around the sun.
    pub dust: math.Vec3 = math.Vec3 { x: 0.00007187, y: 0.00008231, z: 0.00010409 }
    /// Light that dust and droplets swallow.
    pub dust_dark: math.Vec3 = math.Vec3 { x: 0.00000799, y: 0.00000915, z: 0.00001157 }
    /// The height over which dust thins out by a factor of e.
    pub dust_height: f32 = 1200.0
    /// How strongly dust scatters forward, from -0.95 to 0.95.
    pub dust_forward: f32 = 0.76
    /// Light that ozone swallows at the middle of its layer. It keeps the evening sky blue.
    pub ozone: math.Vec3 = math.Vec3 { x: 0.000002505, y: 0.000001771, z: 0.000000161 }
    pub ozone_middle: f32 = 25000.0
    /// Half the thickness of the ozone layer.
    pub ozone_reach: f32 = 15000.0
    /// The share of the planet that is sea, seen from high up. 0 is dry land of the colour `ground`.
    pub sea: f32 = 0.7
}

/// Earth with a `turbidity` of 1 (only gas) to 10 (thick haze). A clear day is 2.
///
/// Turbidity is how much light the whole air takes away, over what its gas takes away alone, for
/// green light and a sun straight above.
pub fn Planet.earth(turbidity: f32) -> Planet

/// Earth with the numbers of Hillaire's table 1 (2020), to compare with papers and other renderers.
///
/// The table prints 4.40 for what dust swallows. It is 0.444 here. The table's source, Bruneton's
/// implementation, has an extinction of 0.005328 / 1200 = 4.44e-6 and an albedo of 0.9, which leaves
/// 0.444e-6. 4.40 would be nearly the whole extinction.
pub fn Planet.paper() -> Planet

/// Mars. Its fine dust swallows blue light, so the day is butterscotch and the glow at sunset blue.
pub fn Planet.mars() -> Planet

/// What is wrong with the numbers, in words. `.None` when a sky can be made of them.
pub fn Planet.problem(p: Planet) -> Option<str>

/// How high a place is above the ground. It stays exact to centimetres, which the plain distance
/// from the middle of the planet does not in 32 bits.
pub fn Planet.altitude(p: Planet, at: math.Vec3) -> f32

/// The way up at a place.
pub fn Planet.up(p: Planet, at: math.Vec3) -> math.Vec3

/// The two distances along a ray where it crosses the shell `height` above the ground, nearest first.
/// They can be behind the start. `.None` when it misses.
pub fn Planet.crossings(p: Planet, at: math.Vec3, dir: math.Vec3, height: f32) -> Option<(f32, f32)>

/// Where a ray hits the ground. `.None` when it does not.
pub fn Planet.ground_hit(p: Planet, at: math.Vec3, dir: math.Vec3) -> Option<f32>

/// The part of a ray inside the air and above the ground. `.None` when it misses the air.
pub fn Planet.inside(p: Planet, at: math.Vec3, dir: math.Vec3) -> Option<(f32, f32)>

/// What a metre of air does with light.
@derive(Copy)
pub struct Medium {
    /// Scattered by gas.
    pub gas: math.Vec3
    /// Scattered by dust.
    pub dust: math.Vec3
    /// Taken out of a ray, by scattering or for good.
    pub out: math.Vec3
}

/// The air at a height above the ground.
pub fn Planet.medium(p: Planet, altitude: f32) -> Medium

/// The share of light that gas scatters into each steradian at an angle with cosine `c`.
pub fn gas_phase(c: f32) -> f32

/// The share that dust or droplets scatter into each steradian (Cornette and Shanks, 1992). `g` is how
/// strongly it goes forward.
pub fn dust_phase(c: f32, g: f32) -> f32

/// `e` to the power of minus each channel.
pub fn fade(depth: math.Vec3) -> math.Vec3
```

## `shaders.blood`: `shaders`

```blood
/// `again_cs` of `shaders/again.slang`.
pub fn again_cs() -> gpu.Shader

/// `around_cs` of `shaders/around.slang`.
pub fn around_cs() -> gpu.Shader

/// `cloud_keep_cs` of `shaders/cloud_keep.slang`.
pub fn cloud_keep_cs() -> gpu.Shader

/// `cloud_shape_cs` of `shaders/cloud_noise.slang`.
pub fn cloud_shape_cs() -> gpu.Shader

/// `cloud_detail_cs` of `shaders/cloud_noise.slang`.
pub fn cloud_detail_cs() -> gpu.Shader

/// `cloud_weather_cs` of `shaders/cloud_noise.slang`.
pub fn cloud_weather_cs() -> gpu.Shader

/// `cloud_shadow_cs` of `shaders/cloud_shadow.slang`.
pub fn cloud_shadow_cs() -> gpu.Shader

/// `cloud_trace_cs` of `shaders/cloud_trace.slang`.
pub fn cloud_trace_cs() -> gpu.Shader

/// `compose_vs` of `shaders/compose.slang`.
pub fn compose_vs() -> gpu.Shader

/// `compose_fs` of `shaders/compose.slang`.
pub fn compose_fs() -> gpu.Shader

/// `fog_light_cs` of `shaders/fog_light.slang`.
pub fn fog_light_cs() -> gpu.Shader

/// `fog_listed_cs` of `shaders/fog_listed.slang`.
pub fn fog_listed_cs() -> gpu.Shader

/// `fog_lists_cs` of `shaders/fog_lists.slang`.
pub fn fog_lists_cs() -> gpu.Shader

/// `fog_smoke_cs` of `shaders/fog_smoke.slang`.
pub fn fog_smoke_cs() -> gpu.Shader

/// `fog_smoke_listed_cs` of `shaders/fog_smoke_listed.slang`.
pub fn fog_smoke_listed_cs() -> gpu.Shader

/// `fog_sum_cs` of `shaders/fog_sum.slang`.
pub fn fog_sum_cs() -> gpu.Shader

/// `gather_cs` of `shaders/gather.slang`.
pub fn gather_cs() -> gpu.Shader

/// `haze_cs` of `shaders/haze.slang`.
pub fn haze_cs() -> gpu.Shader

/// `sky_view_cs` of `shaders/sky_view.slang`.
pub fn sky_view_cs() -> gpu.Shader

/// `through_cs` of `shaders/through.slang`.
pub fn through_cs() -> gpu.Shader

/// `veil_cs` of `shaders/veil.slang`.
pub fn veil_cs() -> gpu.Shader
```

## `sky.blood`: All the air of one view: `begin` before you draw solid things, `finish` after

```blood
/// The textures, pipelines and memory of the air of one view.
pub struct Air {
    pub passes: Passes
    pub above: Above
    pub sky: SkyTables
    pub fog: FogGrid
    pub clouds: CloudTextures
    /// Frames drawn so far.
    pub frames: u32 = 0
    /// Notices a `begin` or a `finish` in the wrong order. A frame plan that keeps them in order, and repeats them
    /// to measure them, turns it off.
    pub checks_order: bool = true
    pub grain: Grain
    // private state
}

/// Makes everything for pictures of `width` by `height`. `format` is the picture that `draw` fills.
pub fn Air.open(mut g: gpu.Gpu, width: u32, height: u32, format: gpu.Format = gpu.Format.Rgba16Float, grain: Grain = Grain {}) -> Air needs { gpu.Driver } fails { gpu.Error }

/// The same with pipelines that are there already, for a second view on one device.
pub fn Air.open_with(mut g: gpu.Gpu, passes: Passes, width: u32, height: u32, grain: Grain = Grain {}) -> Air needs { gpu.Driver } fails { gpu.Error }

/// Smoke for a scene without any.
pub fn Air.no_smoke(a: Air) -> Smoke

/// Gives everything back that belongs to this view. The pipelines stay with the device.
pub fn Air.close(move a: Air, mut g: gpu.Gpu) needs { gpu.Driver }

/// Gives it another size, or does nothing when it has that one. Tables, cloud shapes and the shadows of the clouds do not depend on
/// the size and stay. The fog and the clouds of the last frame are read once more by the next, so a new size is no cut. Call it in
/// each frame before `frame`.
pub fn Air.fit(mut a: Air, mut g: gpu.Gpu, width: u32, height: u32) needs { gpu.Driver } fails { gpu.Error }

/// What a shader needs to put see-through things into the air, in the order of the arguments of
/// `through_air` in `shaders/air.slang`: haze, haze that gets through, fog, cloud shadows. Bind them
/// after `finish`, with `Frame.numbers` as the uniform.
pub fn Air.sheets(a: Air) -> [gpu.Sampled; 4]

/// The light of the sun, the moon and the sky for this scene, without anything else. `frame` has it too.
/// Ask for it first when you need its `toward` to place a shadow map.
pub fn Air.light(mut a: Air, s: Scene) -> Daylight fails { gpu.Error }

/// Works out one frame: the light, and every number the passes need. This is the only call each frame
/// that can fail, so make it before you start the commands.
pub fn Air.frame(mut a: Air, s: Scene) -> Frame fails { gpu.Error }

/// Records what does not need the picture of solid things: the sky, the haze and the shadows of the
/// clouds. Then draw your things. `Frame.daylight` lights them, `Frame.exposure` scales their light,
/// and `clouds.shade` holds the shadows of the clouds.
pub fn Air.begin(mut a: Air, g: gpu.Gpu, mut c: gpu.Commands, f: Frame) needs { gpu.Driver }

/// Records the clouds and the fog, and puts all the air over the picture of solid things into `to`.
/// `solid` holds light times `Frame.exposure`, and `depth` is its depth buffer. Fill the shadow map
/// of the scene before this.
pub fn Air.finish(mut a: Air, mut c: gpu.Commands, f: Frame, solid: gpu.Texture, depth: gpu.Texture, to: gpu.Texture) needs { gpu.Driver }
```

## `tables.blood`: Light through the air on the CPU, after Hillaire (2020)

```blood
/// How fine the tables are. The default suits light for a game. `FINE` is what the GPU uses.
@derive(Copy, Eq)
pub struct Detail {
    /// Texels of the table of how much light gets through: across directions, and across heights.
    pub through: [u32; 2] = [128, 32]
    /// Texels of the table of light scattered more than once: across sun heights, and across heights.
    pub again: [u32; 2] = [16, 16]
    /// Directions that table looks in.
    pub directions: u32 = 32
    /// Directions that `Tables.ambient` looks in, and the steps along each.
    pub gather: [u32; 2] = [96, 12]
}

/// The sizes of the GPU's tables.
pub const FINE: Detail = Detail { through: [256, 64], again: [32, 32], directions: 64, gather: [512, 32] }

/// What the air of one planet does with light. Building it takes some milliseconds, so keep it for as
/// long as the planet's numbers stay the same.
pub struct Tables {
    pub planet: Planet
    pub detail: Detail
    /// The share of light that reaches the edge of the air, by row from the ground up.
    pub through: Vec<math.Vec3>
    /// The same with the light that dust sends almost straight on. The sky is made of this.
    pub soft: Vec<math.Vec3>
    /// Light scattered twice or more, for a sun of strength 1, by row from the ground up.
    pub again: Vec<math.Vec3>
    /// From where the light comes that is scattered for the second time, six numbers for each of these: see `Sides`.
    sides: Vec<[math.Vec3; 6]>
    // private state
}

/// One light far away: the sun or the moon.
@derive(Copy)
pub struct FarLight {
    /// The unit vector to it.
    pub toward: math.Vec3
    /// Its light in lux on a surface that faces it, before the air takes its part.
    pub lux: math.Vec3
}

/// What a ray through the air sees.
@derive(Copy)
pub struct Seen {
    /// Light that the air adds, in candela for each square metre.
    pub light: math.Vec3
    /// The share of light from behind it that gets through.
    pub through: math.Vec3
}

/// Builds the tables: `air.Tables.new(air.Planet.earth(2.0))`.
pub fn Tables.new(planet: Planet, detail: Detail = Detail {}) -> Tables

/// Empty tables to build a little at a time with `go_on`.
pub fn Tables.start(planet: Planet, detail: Detail = Detail {}) -> Tables

/// Builds the next row, and says whether the tables are complete. They can be used only then.
pub fn Tables.go_on(mut t: Tables) -> bool

/// The share of the light scattered by dust that goes almost straight on.
pub fn Planet.onward(p: Planet) -> f32

/// The share of light from outside that reaches a height, from an angle with the cosine `up`. The
/// planet hides a light below the horizon. `width` is the angular radius of the light, which softens
/// that edge.
pub fn Tables.from_space(t: Tables, altitude: f32, up: f32, width: f32 = 0.004675) -> math.Vec3

/// Light scattered twice or more at a height, for a light of 1 lux and each metre of scattering air.
/// The texels of its table crowd where the sun is at the horizon and near the ground, since the light
/// changes fastest there.
pub fn Tables.scattered_again(t: Tables, altitude: f32, up: f32) -> math.Vec3

/// Direction `k` of `n` that cover the sphere evenly, on a Fibonacci spiral.
pub fn spread(k: u32, n: u32) -> math.Vec3

/// How to follow a ray through the air.
@derive(Copy)
pub struct Look {
    /// Where it ends, in metres. The default goes on to the ground or to space.
    pub reach: f32 = 1.0e9
    /// More steps are more exact.
    pub steps: u32 = 32
    /// Adds the lit ground where the ray ends on it.
    pub ground: bool = false
    /// Leaves out the sharp glow around the lights. It takes from the rest of the sky what it adds
    /// there, so a sum over all directions is the same, and needs fewer of them.
    pub even: bool = false
}

/// What a ray from `eye` along the unit vector `dir` sees of the air: `tables.look(eye, dir, [sun])`.
/// The discs of the lights themselves are not in it.
pub fn Tables.look(t: Tables, eye: math.Vec3, dir: math.Vec3, lights: [FarLight], how: Look = Look {}) -> Seen

/// One of the six numbers of `sides`, from 0, for every texel.
pub fn Tables.sides_of(t: Tables, k: u64) -> Vec<math.Vec3>
```

## `view.blood`: The camera, as the passes need it

```blood
/// How the camera sees. The defaults are the engine's conventions: reversed depth, with 1 at `near`,
/// 0 at `far` and 0 where nothing was drawn.
@derive(Copy)
pub struct Lens {
    /// The vertical field of view in degrees.
    pub fov: f32 = 60.0
    pub width: u32 = 1920
    pub height: u32 = 1080
    pub near: f32 = 0.05
    pub far: f32 = 10000.0
    /// Set it to false for a depth buffer with 0 at `near` and 1 at `far` and where nothing was drawn.
    pub reversed: bool = true
}

/// Where the camera is, where it looks and how it sees.
@derive(Copy)
pub struct View {
    pub eye: math.Vec3
    pub right: math.Vec3
    pub up: math.Vec3
    pub forward: math.Vec3
    pub lens: Lens
}

/// A camera at `eye` that looks at `target`: `air.View.looking(eye, target, width: 1280, height: 720)`.
pub fn View.looking(eye: math.Vec3, target: math.Vec3, lens: Lens = Lens {}) -> View

/// A camera at `eye` that looks along `way`.
pub fn View.toward(eye: math.Vec3, way: math.Vec3, lens: Lens = Lens {}) -> View

/// The tangents of half the angle of view, across and up.
pub fn View.tangents(v: View) -> (f32, f32)

/// The matrix from the world to clip space that fits the depth this view expects. Draw with it.
pub fn View.to_clip(v: View) -> math.Mat4

/// What is wrong with the view, in words.
pub fn View.problem(v: View) -> Option<str>
```

## `weather.blood`: The sky as a game describes it, and the presets

```blood
/// The time and the weather. Every number has a good default, so `air.Weather {}` is a fine day.
///
/// ```blood
/// let evening = air.Weather { hour: 19.5, clouds: 0.5 }
/// let mist = air.Weather { fog: 0.4, fog_height: 20.0, ..air.golden_hour() }
/// ```
@derive(Copy, sack.Dump)
pub struct Weather {
    /// The hour by the sun, 0 to 24. The sun is highest at 12.
    pub hour: f32 = 10.0
    /// Degrees north of the equator, or south when negative.
    pub latitude: f32 = 45.0
    /// The day of the year, 1 to 366. 172 is the longest in the north.
    pub day: f32 = 172.0
    /// The age of the moon at noon of that day: 0 is new, 0.5 is full and 1 is new again.
    pub moon: f32 = 0.5
    /// How bright a night is shown, as in `sack.Almanac`: 1 is a night in a film, 0.17 a real one and 0 is black.
    pub night: f32 = 1.0
    /// How hazy the air is: 1 is pure gas, 2 a clear day and 10 thick haze.
    pub turbidity: f32 = 2.0
    /// Fog on the ground: 0 is none, 0.3 hides hills and 1 hides your own feet.
    pub fog: f32 = 0.0
    /// The height in metres over which the fog thins out.
    pub fog_height: f32 = 40.0
    /// The height of the ground the fog lies on.
    pub fog_base: f32 = 0.0
    /// The part of the sky that clouds cover, 0 to 1.
    pub clouds: f32 = 0.35
    /// From fair weather at 0 to thunderclouds at 1.
    pub storm: f32 = 0.0
    /// How fast the clouds drift, in metres a second to the east and to the south.
    pub wind: math.Vec2 = math.Vec2 { x: 9.0, y: 4.0 }
}

/// The sun near its highest, a few clouds.
pub fn clear_noon() -> Weather

/// The last warm light before sunset.
pub fn golden_hour() -> Weather

/// Heavy clouds and rain haze in the afternoon.
pub fn storm() -> Weather

/// A grey sky without shadows.
pub fn overcast() -> Weather

/// Low sun over ground fog.
pub fn misty_morning() -> Weather

/// A full moon and stars.
pub fn moonlit_night() -> Weather

/// What is wrong with the numbers and what they may be. `.None` when they are fine.
pub fn Weather.problem(w: Weather) -> Option<str>

/// The same weather some hours later. It wraps around midnight and moves the day and the moon on.
pub fn Weather.later(w: Weather, hours: f32) -> Weather

/// Part of the way from one weather to another, for `t` from 0 to 1. The time and place are the first's.
pub fn Weather.toward(w: Weather, to: Weather, t: f32) -> Weather

/// Shows this weather at its hour, in the place of a sun that the scene has: `air.golden_hour().show(mut cx.scene)` in `draw`.
pub fn Weather.show(w: Weather, mut scene: sack.Scene)

/// Earth with this weather's haze.
pub fn Weather.planet(w: Weather) -> Planet

/// The height fog of this weather.
pub fn Weather.ground_fog(w: Weather) -> GroundFog

/// The clouds that drift overhead.
@derive(Copy)
pub struct Clouds {
    /// The height of their undersides above the ground, and how far they reach up from there.
    pub base: f32 = 1500.0
    pub thickness: f32 = 1700.0
    /// The part of the sky they cover, 0 to 1.
    pub cover: f32 = 0.35
    /// The share of light that the middle of a cloud takes in each metre.
    pub extinction: f32 = 0.045
    pub storm: f32 = 0.0
    /// Metres a second to the east and to the south.
    pub wind: math.Vec2 = math.Vec2.ZERO
    /// How many steps the picture takes through them. 2 takes twice as many, and as much longer.
    pub fine: f32 = 1.0
}

/// The clouds of this weather.
pub fn Weather.cloud_layer(w: Weather) -> Clouds

/// The lights above a place, before the air takes its share.
@derive(Copy)
pub struct Heights {
    pub sun: FarLight
    pub moon: FarLight
    pub stars: [math.Vec3; 3] = [math.Vec3.X, math.Vec3.Y, math.Vec3.Z]
    pub night: Night = Night {}
}

/// What stands above at the hour of this weather, as bright as it really is.
pub fn Weather.heavens(w: Weather) -> Heights

/// All the light a renderer needs, for a camera at `eye`. `tables` belongs to the planet:
/// `air.Tables.new(weather.planet())`.
pub fn Weather.daylight(w: Weather, tables: Tables, eye: math.Vec3) -> Daylight

/// The same under lights that somebody else has placed.
pub fn Weather.daylight_under(w: Weather, tables: Tables, eye: math.Vec3, h: Heights) -> Daylight
```
