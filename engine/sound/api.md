# API of `sound`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Bloodsack's sound. The comment in [`package.blood`](package.blood) says how to begin. These are the 52 types and 150
functions of the package, in the namespace `sound`.

| File | What it holds |
|---|---|
| `clip` | Sounds in memory, and reading files |
| `file` | Files that are decoded while they play |
| `mixer` | The mixer: clips, voices, buses, samples |
| `voice` | How to play a sound |
| `stream` | Streams, what a voice is doing, and files in parts |
| `problems` | What was refused, and why |
| `bus` | Buses, effects and ducking |
| `dynamics` | The compressor and the limiter |
| `reverb` | Rooms and echoes |
| `filter` | Filters |
| `space` | Places, the listener, and what it hears |
| `pinna` | The outer ear, for headphones |
| `event` | Events: one name for many recordings |
| `music` | Songs, layers, and changes on the beat |
| `once` | Copies, and games that take steps back |
| `part` | Sound on entities |
| `level` | Loudness, time and fades |
| `resample` | Changing the rate of a clip |
| `measure` | Measuring sound |
| `apart` | What of the mix is music, and what is speech, beside the whole |
| `captions` | Descriptions travel with the named sound, and leave the mixer when its voice first plays |
| `load` | Sounds that the mixer reads itself, by the path of their file |
| `small` | Small sounds from a few numbers, as clips for a mixer |
| `walls` | Bounded, repeatable questions about what stands between a sound and each listener |

## `clip.blood`: Sounds in memory, and reading files

```blood
/// A sound that cannot be used. `why` names what is wrong and what to do about it.
@derive(Eq, Show)
pub struct BadSound { pub why: str }

/// The whole message.
pub fn BadSound.text(e: BadSound) -> str

/// The most frames `decode` makes: 45 minutes at 48000 frames a second. A small file can claim any length,
/// so there has to be an end. Longer sounds play as a `File`.
pub const MOST_FRAMES: u64 = 129600000

/// The samples of one sound, one list per channel, at the rate it was recorded at.
pub struct Clip {
    pub rate: u32
    pub left: Vec<f32>
    /// Empty when the sound has one channel.
    pub right: Vec<f32> = []
}

/// Names a clip or a file that a mixer holds. Another mixer refuses it.
@derive(Copy, Eq, Show, sack.Saved)
pub struct ClipId {
    // private state
}

/// A sound with one channel, at `rate` frames a second.
pub fn Clip.mono(rate: u32, move samples: Vec<f32>) -> Clip

/// Both channels must have the same length. The longer one is cut.
pub fn Clip.stereo(rate: u32, move left: Vec<f32>, move right: Vec<f32>) -> Clip

/// Samples of one channel.
pub fn Clip.frames(c: Clip) -> u64

/// Whether it has two channels.
pub fn Clip.is_stereo(c: Clip) -> bool

/// How long it lasts at its own rate.
pub fn Clip.seconds(c: Clip) -> f32

/// Makes a clip loop without a seam. The last `seconds` are blended into the start and cut off, so
/// the clip gets that much shorter.
pub fn Clip.seamless(move c: Clip, seconds: f32) -> Clip

/// Reads a whole WAV file: 8, 16, 24 or 32-bit samples, or 32-bit floats.
pub fn decode_wav(data: [u8]) -> Clip fails { BadSound }

/// Reads a whole WAV, FLAC or OGG Vorbis file. The first bytes tell which it is.
pub fn decode(data: [u8]) -> Clip fails { BadSound }

/// Reads a whole OGG Vorbis file. Of more than two channels it takes the first two.
pub fn decode_ogg(data: [u8]) -> Clip fails { BadSound }

/// Reads a whole FLAC file. Blood's `flac` package decodes it.
pub fn decode_flac(data: [u8]) -> Clip fails { BadSound }

/// Writes interleaved stereo samples as a 24-bit WAV file. Samples beyond full scale are cut.
pub fn encode_wav(rate: u32, samples: [f32]) -> Vec<u8>
```

## `file.blood`: Files that are decoded while they play

```blood
/// A WAV, FLAC or OGG Vorbis file that a mixer plays without decoding it first. Half an hour of music
/// would fill 700 MB as samples.
///
/// `let theme = mixer.add_file(sound.File.whole(bytes)?)`
///
/// The answer is a `ClipId` like any other: `play` it, or put it into a `Stem` of a song.
pub struct File {
    pub rate: u32
    pub stereo: bool
    /// Frames in the whole file, or 0 when it does not say. `When.End` of a song needs it, so set it when
    /// you know it.
    pub frames: u64
    // private state
}

/// A file that is in memory as a whole.
pub fn File.whole(move bytes: Vec<u8>) -> File fails { BadSound }

/// A file of which only the beginning is here, for songs that stay on the disk. `head` is its first part,
/// 65536 bytes or more, and `size` is the length of the whole file in bytes. While it plays, the mixer
/// asks for the rest with `Mixer.take_wants`.
pub fn File.parts(head: [u8], size: u64) -> File fails { BadSound }

/// Seconds of the file, or 0 when the length is not known.
pub fn File.seconds(f: File) -> f32
```

## `mixer.blood`: The mixer: clips, voices, buses, samples

```blood
/// What the listener wears.
@derive(Copy, Eq, Show, sack.Dump, sack.Saved)
pub enum Output {
    /// Two loudspeakers. A side is a difference in volume.
    Speakers
    /// Headphones. A side is a difference in time and tone, from a model of the head.
    Headphones
}

/// Clips, voices and buses, and the samples they make together: see the top of this file. A copy goes on
/// exactly like the original.
@derive(sack.Saved)
pub struct Mixer {
    /// Speakers or headphones. A change fades over within a few milliseconds. It is the player's choice, so an
    /// older run that goes on leaves it as it is.
    pub output: Output = Output.Speakers
    /// How many voices are heard at once. Beyond it, looping voices run on unheard and come back
    /// when there is room. Other voices end.
    pub limit: u64 = 96
    // private state
}

/// A mixer with the five standard buses, music that ducks under speech, and a room on `Bus.REVERB`.
pub fn Mixer.new() -> Mixer

/// Hands a clip to the mixer. The answer names it, in this mixer and in no other.
///
/// A clip that cannot be played is refused: `problems` says why, and playing its name does nothing.
/// `Clip.check` finds out beforehand.
pub fn Mixer.add(mut m: Mixer, move clip: Clip) -> ClipId

/// Hands a file to the mixer, to be decoded while it plays. Its name works wherever a clip's does.
pub fn Mixer.add_file(mut m: Mixer, move file: File) -> ClipId

/// Takes a clip or a file out of the mixer and frees its memory. What still plays of it fades out first,
/// within 10 ms. Its name is refused from now on.
pub fn Mixer.remove(mut m: Mixer, clip: ClipId)

/// Lets a clip answer to an engine asset, so `play_cue` finds it.
pub fn Mixer.name(mut m: Mixer, sound: sack.Sound, clip: ClipId)

/// The clip that answers to an engine asset. `sack.COIN` and the others like it answer once one of them was played.
pub fn Mixer.find(m: Mixer, sound: sack.Sound) -> Option<ClipId>

/// Plays what a game asked for with `cx.audio.play`. The host calls it for each cue of a frame.
pub fn Mixer.play_cue(mut m: Mixer, cue: sack.Cue) -> Option<Voice>

/// Frames mixed so far, which is also when the next command takes effect. 48000 are one second.
pub fn Mixer.now(m: Mixer) -> u64

/// Plays a clip or a file. The answer names the voice, to change it or stop it later.
///
/// What makes no sense is refused, such as a clip of another mixer, a volume that is not a number or a
/// loop that ends before it begins. Then nothing plays, `state` of the voice is `Failed`, and `problems`
/// says why.
pub fn Mixer.play(mut m: Mixer, clip: ClipId, how: Play = Play {}) -> Voice

/// Plays a stream. `loop_at` repeats a stretch of a file, and `Stream.looped` all of it.
pub fn Mixer.play_stream(mut m: Mixer, move stream: Stream, how: Play = Play {}) -> Voice

/// Gives samples to a stream made with `Stream.fed`. It takes what fits and answers how many frames
/// that was. `right` is ignored for a stream with one channel.
pub fn Mixer.feed(mut m: Mixer, v: Voice, left: [f32], right: [f32]) -> u64

/// Says that a fed stream is complete, so the voice ends when it has played everything.
pub fn Mixer.finish(mut m: Mixer, v: Voice)

/// Whether the voice still plays, is paused, or runs unheard.
pub fn Mixer.playing(m: Mixer, v: Voice) -> bool

/// Fades a voice out and ends it. The default is short enough to feel immediate and does not click.
pub fn Mixer.stop(mut m: Mixer, v: Voice, seconds: f32 = 0.01)

/// `stop`, with the fade starting at a given frame. The voice is as loud as before up to that frame and
/// silent from `frame + frames_in(seconds)` on, to the frame. The shortest fade has 128 frames.
pub fn Mixer.stop_at(mut m: Mixer, v: Voice, frame: u64, seconds: f32 = 0.01)

/// Holds a voice where it is.
pub fn Mixer.pause(mut m: Mixer, v: Voice)

/// Lets a paused voice go on from where it was held.
pub fn Mixer.resume(mut m: Mixer, v: Voice)

/// Moves a voice's volume to a new value.
pub fn Mixer.set_volume(mut m: Mixer, v: Voice, volume: f32, seconds: f32 = 0.02)

/// Changes how fast a voice plays: 2 is an octave up. It glides there.
pub fn Mixer.set_pitch(mut m: Mixer, v: Voice, pitch: f32)

/// Moves a voice without a place, from -1 at the left to 1 at the right.
pub fn Mixer.set_pan(mut m: Mixer, v: Voice, pan: f32)

/// Sets how much of a voice goes to `Bus.REVERB`.
pub fn Mixer.set_reverb(mut m: Mixer, v: Voice, amount: f32)

/// Moves the source of a voice that was started with a place.
pub fn Mixer.set_place(mut m: Mixer, v: Voice, place: Place)

/// Moves the listener. From then on there is one.
pub fn Mixer.set_listener(mut m: Mixer, listener: Listener)

/// For several who hear, such as the players in a split window. Each sound is played once, as whoever hears it loudest gets it. `sound.step2` and
/// `sound.step3` do this for every entity with `Ears`.
pub fn Mixer.set_listeners(mut m: Mixer, all: [Listener])

/// Where the listener is now, and with several the first one.
pub fn Mixer.listener(m: Mixer) -> Listener

/// Everybody who hears.
pub fn Mixer.listeners(m: Mixer) -> Vec<Listener>

/// Seconds of the source that a voice has played. A loop keeps counting.
pub fn Mixer.played(m: Mixer, v: Voice) -> f32

/// How many voices play, heard or not.
pub fn Mixer.voices(m: Mixer) -> u64

/// How many voices are loud enough and important enough to be mixed.
pub fn Mixer.heard(m: Mixer) -> u64

/// A new bus that flows into `parent`. The answer names it, in this mixer and in no other.
pub fn Mixer.add_bus(mut m: Mixer, name: str, parent: Bus = Bus.MASTER) -> Bus

/// The bus with this name.
pub fn Mixer.bus(m: Mixer, name: str) -> Option<Bus>

/// Turns a whole bus up or down: 1 is as it comes. This is how the game mixes. How loud the player wishes music, effects and speech goes in
/// with `cx.wish`, and works after the mixer: see `apart.blood`. An older run that goes on leaves the volume as it is.
pub fn Mixer.set_bus_volume(mut m: Mixer, b: Bus, volume: f32)

/// The volume that was set. A bus of another mixer has 0.
pub fn Mixer.bus_volume(m: Mixer, b: Bus) -> f32

/// Silences a bus, or lets it sound again. An older run that goes on leaves this as it is, like the volume.
pub fn Mixer.mute(mut m: Mixer, b: Bus, on: bool)

/// While any bus is solo, only solo buses are heard, with what flows into them and the reverb.
pub fn Mixer.solo(mut m: Mixer, b: Bus, on: bool)

/// Sets a bus's effects: `mixer.set_effects(sound.Bus.MUSIC, high_cut: 800.0)`. Cutoffs slide.
pub fn Mixer.set_effects(mut m: Mixer, b: Bus, effects: Effects)

/// The effects that were set. A bus of another mixer has none.
pub fn Mixer.effects(m: Mixer, b: Bus) -> Effects

/// Sends a part of one bus to another, after its volume. It answers false, and changes nothing, when
/// the sound would run in a circle.
pub fn Mixer.send(mut m: Mixer, from: Bus, to: Bus, level: f32) -> bool

/// Replaces the ducking of `duck.bus` under `duck.under`, or adds it. `by_db: 0` turns it off.
pub fn Mixer.duck(mut m: Mixer, how: Duck = Duck {})

/// How loud a bus was in the last 64 frames, as its largest sample. A bus of another mixer has 0.
pub fn Mixer.level(m: Mixer, b: Bus) -> f32

/// Sets the level nothing may pass. The default is -1 dB, which leaves room for what a converter
/// draws between two samples.
pub fn Mixer.set_ceiling(mut m: Mixer, db: f32)

/// The gain the limiter applies now. Below about 0.7 the mix is too loud.
pub fn Mixer.limiter_gain(m: Mixer) -> f32

/// Fills `out` with interleaved stereo samples at 48000 frames a second.
pub fn Mixer.render(mut m: Mixer, mut out: [f32])

/// `render` into a new list. For tests, tools and headless runs.
pub fn Mixer.take(mut m: Mixer, frames: u64) -> Vec<f32>
```

## `voice.blood`: How to play a sound

```blood
/// Names a sound that plays. It goes stale when the sound ends, and never names a later one or one of
/// another mixer. Commands for a voice that has ended do nothing.
@derive(Copy, Eq, Show, sack.Saved)
pub struct Voice {
    // private state
}

/// A stretch that plays again and again, in frames of the clip. It works for files too, so a song can have
/// a beginning that is heard once.
@derive(Copy, Eq, Show, sack.Saved)
pub struct Loop {
    pub from: u64 = 0
    /// The frame after the last one. 0 is the end of the clip.
    pub to: u64 = 0
}

/// How to play a sound. `mixer.play(HIT, volume: 0.5, pitch: 1.2)` names only what differs.
@derive(Copy, sack.Saved)
pub struct Play {
    pub bus: Bus = Bus.EFFECTS
    /// 1 is as recorded.
    pub volume: f32 = 1.0
    /// 2 is an octave up and twice as fast.
    pub pitch: f32 = 1.0
    /// From -1 at the left to 1 at the right. A sound with a place ignores it.
    pub pan: f32 = 0.0
    /// How much goes to `Bus.REVERB`.
    pub reverb: f32 = 0.0
    /// Plays until it is stopped: `loop_at: .Some(sound.Loop {})` repeats the whole clip.
    pub loop_at: Option<Loop> = Option.None
    /// Among more sounds than `Mixer.limit`, the higher priority is heard.
    pub priority: u8 = 128u8
    /// Seconds to fade in.
    pub fade_in: f32 = 0.0
    /// Seconds into the clip to start at.
    pub skip: f32 = 0.0
    /// The mixer frame to start at, for sounds that must fall on a beat. The default is now.
    pub at: u64 = 0
    /// Where it is in the world. Without a place it plays beside the ear.
    pub place: Option<Place> = Option.None
}
```

## `stream.blood`: Streams, what a voice is doing, and files in parts

```blood
/// A sound that is decoded while it plays. `Mixer.play_stream` takes it.
///
/// A song that plays more than once, or belongs to a `Song`, is better off as a `File`.
@derive(sack.Saved)
pub struct Stream {
    pub rate: u32
    pub stereo: bool
    /// Starts again at the end of the file.
    pub looped: bool = false
    // private state
}

/// What a voice is doing.
@derive(Eq, Show)
pub enum State {
    /// It plays, is paused, waits for its first frame, or runs unheard.
    Playing
    /// It is silent until its sound comes, or more of it: the file of `Mixer.load`, or what `Mixer.feed` or `Mixer.supply`
    /// brings.
    Waiting
    /// It has played to its end or was stopped.
    Ended
    /// It could not play, or stopped early. `why` says what is wrong and what to do.
    Failed { why: str }
}

/// Bytes that a stream needs next. Read them from the file that `clip` names, and hand them to
/// `Mixer.supply`.
@derive(Copy, Eq, Show)
pub struct Want {
    pub clip: ClipId
    pub voice: Voice
    /// The first byte, counted from the start of the file.
    pub from: u64
    pub count: u64
}

/// A stream over the bytes of a WAV file.
pub fn Stream.wav(move bytes: Vec<u8>) -> Stream fails { BadSound }

/// A stream over the bytes of a FLAC file. Blood's `flac` package decodes the frames.
pub fn Stream.flac(move bytes: Vec<u8>) -> Stream fails { BadSound }

/// A stream over the bytes of an OGG Vorbis file.
pub fn Stream.ogg(move bytes: Vec<u8>) -> Stream fails { BadSound }

/// A stream over the bytes of a WAV, FLAC or OGG Vorbis file. The first bytes tell which it is.
pub fn Stream.open(move bytes: Vec<u8>) -> Stream fails { BadSound }

/// A stream that the game or the host fills with `Mixer.feed`, for speech or for sound from a network.
pub fn Stream.fed(rate: u32, stereo: bool) -> Stream

/// Seconds of the file, or 0 when the length is not known.
pub fn Stream.seconds(s: Stream) -> f32

/// True when the file was damaged and the sound stopped early. After `play_stream`, ask `Mixer.state`.
pub fn Stream.is_broken(s: Stream) -> bool

/// What a voice is doing. A voice that is over keeps its answer, so a game can ask late why a song
/// stopped.
pub fn Mixer.state(m: Mixer, v: Voice) -> State

/// The bytes that streams of files in parts need next. Ask once a frame, outside the game, read each from
/// its file, and hand it back:
///
/// `for w in mixer.take_wants() { mixer.supply(w, read(path_of(w.clip), w.from, w.count)) }`
///
/// Each want is listed once. A stream has half a second in store, so the answer may take a few frames.
pub fn Mixer.take_wants(mut m: Mixer) -> Vec<Want>

/// Answers a want with the bytes of the file. Fewer bytes than were asked for mean that the file ends
/// there. An answer for a voice that is over is passed over, and so is one that does not begin where the bytes of
/// the stream end. That is a late answer to an older question, for example from before a run was taken back.
pub fn Mixer.supply(mut m: Mixer, w: Want, bytes: [u8])

/// Says that a want cannot be answered, for example because the file is gone. The voice plays what it has
/// and ends as `State.Failed`.
pub fn Mixer.supply_failed(mut m: Mixer, w: Want, why: str)
```

## `problems.blood`: What was refused, and why

```blood
/// What went wrong so far, oldest first, at most 32 of them: each command that was refused, and each
/// stream that failed. A game without mistakes has none, so a test can say
/// `assert mixer.problems() == []`.
pub fn Mixer.problems(m: Mixer, how: ProblemHow = ProblemHow {}) -> Vec<str>

/// Which optional checks to include in `Mixer.problems`. The usual checks stay as they were.
@derive(Copy)
pub struct ProblemHow { pub captions: bool = false }

/// Forgets the problems, for a tool that has shown them.
pub fn Mixer.clear_problems(mut m: Mixer)

/// Why a mixer cannot use this clip. It does not fail for one that `Mixer.add` takes.
///
/// `clip.check()?` in a loader finds a bad file early, by its name. `Mixer.add` checks as well.
pub fn Clip.check(c: Clip) fails { BadSound }
```

## `bus.blood`: Buses, effects and ducking

```blood
/// Names a bus of a mixer. Every mixer has the five below. `Mixer.add_bus` makes more, and those belong to
/// the mixer that made them.
@derive(Copy, Eq, Show, sack.Saved)
pub struct Bus {
    // private state
}

/// Everything ends here. The limiter sits at its end.
pub const Bus.MASTER: Bus = Bus { at: 0 }

/// A room. Sounds and buses send a part of themselves to it.
pub const Bus.REVERB: Bus = Bus { at: 1 }

/// Music. It goes down by 12 dB while `Bus.SPEECH` sounds.
pub const Bus.MUSIC: Bus = Bus { at: 2 }

/// Where a sound goes unless it says otherwise.
pub const Bus.EFFECTS: Bus = Bus { at: 3 }

/// Voices that must be understood.
pub const Bus.SPEECH: Bus = Bus { at: 4 }

/// The effects on a bus, in the order the sound passes them. Each one is off until it is set.
@derive(Copy, sack.Saved)
pub struct Effects {
    /// Takes away what lies below this many hertz. 0 is off.
    pub low_cut: f32 = 0.0
    /// Takes away what lies above this many hertz. 20000 is off.
    pub high_cut: f32 = 20000.0
    pub compress: Option<Compress> = Option.None
    pub echo: Option<Echo> = Option.None
    pub room: Option<Room> = Option.None
}

/// Turns one bus down while another one sounds, such as music under speech.
@derive(Copy, sack.Saved)
pub struct Duck {
    pub bus: Bus = Bus.MUSIC
    /// The bus that must be heard.
    pub under: Bus = Bus.SPEECH
    pub by_db: f32 = -12.0
    /// The level at which `under` counts as sounding.
    pub above_db: f32 = -45.0
    /// Seconds to go down.
    pub attack: f32 = 0.08
    /// Seconds to stay down after the last sound, so that pauses between words do not pump.
    pub hold: f32 = 0.35
    /// Seconds to come back.
    pub release: f32 = 0.6
}
```

## `dynamics.blood`: The compressor and the limiter

```blood
/// Makes loud parts quieter, so quiet parts can be turned up.
@derive(Copy, Eq, Show, sack.Saved)
pub struct Compress {
    /// Levels above this get squeezed.
    pub above_db: f32 = -18.0
    /// 4 lets one dB through for each four that go in.
    pub ratio: f32 = 3.0
    /// Seconds to turn down.
    pub attack: f32 = 0.01
    /// Seconds to come back up.
    pub release: f32 = 0.15
    /// The width of the bend at the threshold.
    pub knee_db: f32 = 6.0
    /// Added to everything afterwards.
    pub makeup_db: f32 = 0.0
}

/// How many dB a compressor adds at a steady level. It is 0 or less.
pub fn Compress.change_db(c: Compress, level_db: f32) -> f32

/// Frames by which the limiter delays everything.
pub const LIMITER_DELAY: u64 = 127

/// Keeps the sound at or below a ceiling, and turns it down before a peak arrives.
///
/// For each frame it finds the gain that frame needs. It takes the smallest gain of the last 128
/// frames, lets it rise slowly, and averages it over 128 frames. Every value in that average is at
/// or below what the frame leaving the delay needs, so the average is too.
@derive(sack.Saved)
pub struct Limiter {
    pub ceiling: f32
    // private state
}

/// A limiter with this ceiling, 0 dB at most.
pub fn Limiter.new(ceiling_db: f32) -> Limiter

/// The gain it applies now. 1 means it does nothing.
pub fn Limiter.gain(l: Limiter) -> f32

/// Limits a pair of channels in place.
pub fn Limiter.run(mut l: Limiter, mut left: [f32], mut right: [f32])
```

## `reverb.blood`: Rooms and echoes

```blood
/// How a room sounds.
@derive(Copy, Eq, Show, sack.Saved)
pub struct Room {
    /// Seconds until the sound has dropped by 60 dB.
    pub decay: f32 = 1.4
    /// 0.3 is a closet, 1 is a hall, 2 is a cathedral.
    pub size: f32 = 1.0
    /// How much faster high sounds die, 0 to 1.
    pub damping: f32 = 0.5
    /// Seconds before the first reflection.
    pub gap: f32 = 0.01
    /// 1 gives only the room, which is right for a bus that others send to.
    pub mix: f32 = 1.0
}

/// Repeats the sound after a while, again and again.
@derive(Copy, Eq, Show, sack.Saved)
pub struct Echo {
    /// Seconds between repeats, up to 2.7. A longer time than the one that sounds comes in once the echo has listened
    /// for that long, and at once when the echo is silent.
    pub time: f32 = 0.375
    /// How much of each repeat comes back, 0 to 0.95.
    pub feedback: f32 = 0.35
    /// Repeats lose what lies above this many hertz.
    pub high_cut: f32 = 5000.0
    /// Repeats change sides.
    pub cross: bool = true
    /// How loud the repeats are beside the dry sound.
    pub mix: f32 = 0.35
}
```

## `filter.blood`: Filters

```blood
/// One filter for one channel: 12 dB for each octave past its cutoff.
@derive(Copy, sack.Saved)
pub struct Filter {
    // private state
}

/// A filter that has heard nothing yet.
pub fn Filter.new() -> Filter

/// Keeps what lies below `hz`.
pub fn Filter.low_pass(mut f: Filter, mut xs: [f32], hz: f32)

/// Keeps what lies above `hz`.
pub fn Filter.high_pass(mut f: Filter, mut xs: [f32], hz: f32)
```

## `space.blood`: Places, the listener, and what it hears

```blood
/// The speed of sound in units a second. A unit is a metre here.
pub const SOUND_SPEED: f32 = 343.0

/// The radius of the head in the headphone model, in metres.
pub const HEAD_RADIUS: f32 = 0.0875

/// Who hears. A game has one, or one for each player in a split window: see `Mixer.set_listeners`.
@derive(Copy, sack.Saved)
pub struct Listener {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub velocity: math.Vec3 = math.Vec3.ZERO
    pub rotation: math.Quat = math.Quat.IDENTITY
}

/// A listener for a 2D game, `depth` units in front of the picture. The depth keeps a sound that
/// passes the middle from jumping from one side to the other. About half the view's width works well.
pub fn Listener.flat(pos: math.Vec2, depth: f32) -> Listener

/// How a sound gets quieter between its `near` and its `far` distance.
@derive(Copy, Eq, Show, sack.Dump, sack.Saved)
pub enum Falloff {
    /// Half as loud at twice the distance, as in the open air. It reaches silence at `far`.
    Natural
    /// Evenly down to silence at `far`.
    Straight
    /// Fast at first and then slowly, down to silence at `far`.
    Steep
    /// Always the same. The sound still has a direction.
    Flat
}

/// Where a sound comes from and how it travels.
@derive(Copy, sack.Saved)
pub struct Place {
    pub pos: math.Vec3 = math.Vec3.ZERO
    pub velocity: math.Vec3 = math.Vec3.ZERO
    /// At this distance and closer it has its full volume.
    pub near: f32 = 1.0
    /// At this distance and beyond nobody hears it.
    pub far: f32 = 60.0
    pub falloff: Falloff = Falloff.Natural
    /// Where the source points, for a cone.
    pub facing: math.Vec3 = math.Vec3.Z
    /// The full angle in radians that gets the full volume. The default is all around.
    pub cone_inner: f32 = 6.2831855
    /// The full angle beyond which the volume is `cone_volume`.
    pub cone_outer: f32 = 6.2831855
    pub cone_volume: f32 = 0.0
    /// How strongly speed changes the pitch. 0 turns that off, and 1 is real when a unit is a metre.
    pub doppler: f32 = 1.0
    /// How much stands between the source and the listener, 0 to 1. The game sets it, for example
    /// from a ray cast. It makes the sound quieter and duller.
    pub occlusion: f32 = 0.0
}

/// What one ear gets.
@derive(Copy, Show, sack.Saved)
pub struct Ear {
    /// Seconds later than the earliest that any direction gives.
    pub delay: f32
    /// The gain for high sounds, from 0.1 in the head's shadow to 2 at the ear. Low sounds pass the
    /// head unchanged.
    pub shade: f32
}

/// What a listener gets from a place.
@derive(Copy, Show, sack.Saved)
pub struct Heard {
    pub gain: f32
    /// How much faster it plays because of movement.
    pub speed: f32
    /// From -1 at the left to 1 at the right.
    pub side: f32
    /// It loses what lies above this many hertz.
    pub high_cut: f32
    pub left: Ear
    pub right: Ear
    /// The rising angle in radians, for headphones: 0 in front, a quarter turn above, half a turn behind,
    /// and negative below.
    pub rise: f32 = 0.0
    /// How clearly the outer ear shows that angle: 1 in the middle, and 0 straight to one side.
    pub cue: f32 = 0.0
}

/// How loud a sound is at a distance, from its falloff alone.
pub fn Place.gain_at(p: Place, distance: f32) -> f32

/// The part of the volume that a cone leaves, for the angle between where the source points and the
/// listener.
pub fn Place.cone_at(p: Place, angle: f32) -> f32

/// The delay and the shadow for one ear, by the angle between the ear and the source.
///
/// This is the head of Brown and Duda, "A Structural Model for Binaural Sound Synthesis" (IEEE
/// Transactions on Speech and Audio Processing, 1998). The path is straight for a source on the
/// ear's side and bends around the head for one on the other side. The difference between the two
/// ears is Woodworth's formula, `(radius / speed) * (angle + sin(angle))`.
pub fn ear_at(angle: f32) -> Ear

/// The equal-power gains for a side from -1 to 1. Their squares add up to 1.
pub fn pan_gains(side: f32) -> (f32, f32)

/// What `who` hears from `p`.
pub fn hear(who: Listener, p: Place) -> Heard
```

## `pinna.blood`: The outer ear, for headphones

```blood
/// The first notch in front, in hertz: the average of 76 ears.
pub const NOTCH_ONE: f32 = 7540.0

/// The second notch in front.
pub const NOTCH_TWO: f32 = 10540.0

/// The centres of the two notches in hertz for a rising angle in radians: 0 is in front, a quarter turn is
/// above, half a turn is behind, and below the horizon it is negative.
pub fn notches_at(rise: f32) -> (f32, f32)

/// How deep the notches are in decibels. They are deepest on the horizon and shallow overhead, as in
/// figure 8 of the same paper.
pub fn notch_depths(rise: f32) -> (f32, f32)
```

## `event.blood`: Events: one name for many recordings

```blood
/// A sound that a game asks for by what happens, such as a footstep.
@derive(sack.Saved)
pub struct Event {
    /// Recordings of the same thing. Each is played once before any comes again, and the same one
    /// never plays twice in a row.
    pub clips: Vec<ClipId>
    /// How to play it, before chance changes it.
    pub how: Play = Play {}
    /// The volume moves up or down by up to this many dB.
    pub volume_spread: f32 = 0.0
    /// The pitch moves up or down by up to this many semitones.
    pub pitch_spread: f32 = 0.0
    /// Seconds in which asking again does nothing.
    pub cooldown: f32 = 0.0
    /// How many may sound at once. The oldest fades out for a new one. 0 is no limit.
    pub most: u64 = 0
}

/// Names an event of one `Events`.
@derive(Copy, Eq, Show, sack.Saved)
pub struct EventId {
    // private state
}

/// Every event of a game, and the chance that varies them. The same seed gives the same choices.
@derive(sack.Saved)
pub struct Events {
    // private state
}

/// An empty list of events. The seed decides every choice that is left to chance.
pub fn Events.new(seed: u64) -> Events

/// Adds an event. The answer names it, in this list and in no other.
pub fn Events.add(mut e: Events, move event: Event) -> EventId

/// What a caller changes about one use of an event.
@derive(Copy, sack.Saved)
pub struct Use {
    /// Where it happens. Without it the event's own `how.place` counts.
    pub place: Option<Place> = Option.None
    /// Multiplies the event's volume.
    pub volume: f32 = 1.0
    /// Multiplies the event's pitch.
    pub pitch: f32 = 1.0
    /// Seconds into the sound to start at, for one that begins late. A FLAC or OGG file of `File.parts` starts at its
    /// beginning.
    pub skip: f32 = 0.0
}

/// Plays an event. `.None` when it is cooling down or has no clips, or when the mixer refuses it, which
/// `Mixer.problems` tells.
pub fn Events.play(mut e: Events, mut m: Mixer, id: EventId, use_as: Use = Use {}) -> Option<Voice>
```

## `music.blood`: Songs, layers, and changes on the beat

```blood
/// One layer of a song, such as the drums. All layers start together and stay together, also when one of
/// them has to wait for its file.
@derive(Copy, sack.Saved)
pub struct Stem {
    /// A sound of `Mixer.load`, a clip, or a file of `Mixer.add_file`.
    pub clip: ClipId
    pub volume: f32 = 1.0
    /// The intensity at which it starts to be heard. With `full` at 0 it is always heard.
    pub from: f32 = 0.0
    /// The intensity from which it has its whole volume.
    pub full: f32 = 0.0
}

/// How loud a layer is at an intensity from 0 to 1.
pub fn Stem.volume_at(s: Stem, intensity: f32) -> f32

/// Layers that play together, with the tempo that changes wait for.
@derive(sack.Saved)
pub struct Song {
    pub stems: Vec<Stem>
    /// Beats in a minute.
    pub tempo: f32 = 120.0
    /// Beats in a bar.
    pub beats: u32 = 4
    /// Repeats until something else is asked for.
    pub looped: bool = true
}

/// Names a song that one `Music` knows.
@derive(Copy, Eq, Show, sack.Saved)
pub struct SongId {
    // private state
}

/// Where in the song that plays now a change may fall.
@derive(Copy, Eq, Show, sack.Saved)
pub enum When { Now, Beat, Bar, End }

/// How one song gives way to another.
@derive(Copy, sack.Saved)
pub struct Change {
    pub when: When = When.Bar
    /// Seconds in which the old song fades, from the moment of the change on.
    pub fade_out: f32 = 0.3
    /// Seconds in which the new song fades in. 0 keeps its first beat sharp.
    pub fade_in: f32 = 0.0
}

/// Which song plays, which come after it, and how intense the game is.
@derive(sack.Saved)
pub struct Music {
    // private state
}

/// Music without songs.
pub fn Music.new() -> Music

/// Adds a song. The answer names it, in this `Music` and in no other.
pub fn Music.add(mut music: Music, move song: Song) -> SongId

/// Changes to a song. Silence gives way at once. Otherwise the change waits for the next bar, or for
/// what `how.when` says. Asking again before it happens replaces it.
pub fn Music.change(mut music: Music, mut m: Mixer, song: SongId, how: Change = Change {})

/// Plays a song after the one that plays now has reached its end. A looped song finishes the round it
/// is in. Call `update` once a frame, and the queue moves on by itself.
pub fn Music.queue(mut music: Music, song: SongId)

/// Moves on to the next song in the queue at the next bar. False when the queue is empty.
pub fn Music.skip(mut music: Music, mut m: Mixer, how: Change = Change {}) -> bool

/// Stops the music and forgets the queue.
pub fn Music.stop(mut music: Music, mut m: Mixer, seconds: f32 = 0.5)

/// Sets how intense the game is, 0 to 1. Layers fade in and out over `seconds` and stay in time.
pub fn Music.set_intensity(mut music: Music, mut m: Mixer, intensity: f32, seconds: f32 = 1.0)

/// Keeps the queue moving. Call it once a frame.
pub fn Music.update(mut music: Music, mut m: Mixer)

/// The song that plays now.
pub fn Music.playing(music: Music, m: Mixer) -> Option<SongId>

/// Beats since the song began, for things that move with the music.
pub fn Music.beat(music: Music, m: Mixer) -> f64

/// The next mixer frame at which a beat, a bar or the end of the song falls. A sound played at that
/// frame is in time: `mixer.play(STING, at: music.boundary(mixer, .Beat))`. Without music it is now, and
/// so is the end of a song whose files do not say how long they are.
pub fn Music.boundary(music: Music, m: Mixer, when: When) -> u64
```

## `once.blood`: Copies, and games that take steps back

```blood
/// One thing that a step wants to be heard.
@derive(Copy, sack.Saved)
pub struct Wish {
    /// What makes the sound, such as `id.index()`. Two enemies that are hit in one step make two sounds.
    pub who: u64 = 0
    pub place: Option<Place> = Option.None
    /// Multiplies the event's volume.
    pub volume: f32 = 1.0
    /// Multiplies the event's pitch.
    pub pitch: f32 = 1.0
}

/// What the running step wants to be heard. It lives in the world, and copying it costs next to nothing.
@derive(sack.Saved)
pub struct Asks {
    // private state
}

/// Asks for an event. Nothing sounds before the list is handed to `Once.step`.
pub fn Asks.play(mut a: Asks, event: EventId, wish: Wish = Wish {})

/// Forgets the last step. Call it where a step begins.
pub fn Asks.clear(mut a: Asks)

/// How many sounds the step asked for.
pub fn Asks.len(a: Asks) -> u64

/// Steps that a `Once` remembers. A game that takes back more than two seconds may hear a sound twice.
pub const REMEMBERED: u64 = 128

/// Remembers which step has been heard. It stays outside the world, beside the mixer.
pub struct Once {
    // private state
}

/// One that has heard nothing yet. A game needs one beside each mixer.
pub fn Once.new() -> Once

/// Plays what step number `tick` asks for, unless it was played when that step ran before. Call it after
/// every step, with the number of the step and not of the run.
pub fn Once.step(mut o: Once, mut m: Mixer, mut events: Events, tick: u64, asks: Asks)

/// Everything about a mixer that changes while it plays: voices, buses, echoes, and streams with what they
/// have decoded. The samples and files stay in the mixer.
pub struct Moment {
    // private state
}

/// Remembers this moment, however many clips there are. It takes about 40 KB, and 0.2 MB more for a room of the usual
/// size while it sounds. An echo takes 0.4 MB for each second of the longest time it has had since it was switched on,
/// and a stream what it has decoded.
pub fn Mixer.moment(m: Mixer) -> Moment

/// Goes back to a moment of this mixer. The same commands then give the same samples again.
///
/// Clips that were added since then stay, and their names stay good. A voice whose clip was removed since
/// then is gone. Add and remove clips when a level loads, not in steps that are taken back.
pub fn Mixer.back_to(mut m: Mixer, at: Moment)
```

## `part.blood`: Sound on entities

```blood
/// Makes its entity sound for as long as it has this component. When the component is removed, `on` is set to
/// false, or the entity dies, the sound fades out in 50 ms. Its voice is gone after four steps.
@derive(Copy, sack.Component)
pub struct Source {
    /// What it plays. The event says how: the bus, the reverb, whether it loops.
    pub event: EventId
    pub volume: f32 = 1.0
    pub pitch: f32 = 1.0
    /// At this distance and closer it has its full volume.
    pub near: f32 = 1.0
    /// At this distance and beyond nobody hears it.
    pub far: f32 = 60.0
    pub falloff: Falloff = Falloff.Natural
    /// How strongly speed changes the pitch. 0 turns that off.
    pub doppler: f32 = 1.0
    /// The full angle in radians around where the entity points that gets the full volume.
    pub cone_inner: f32 = 6.2831855
    pub cone_outer: f32 = 6.2831855
    pub cone_volume: f32 = 0.0
    /// How much stands between it and the listener, 0 to 1. A system of the game sets it.
    pub occlusion: f32 = 0.0
    /// Set it to false to fade the sound out, and to true to start the event again.
    pub on: bool = true
}

/// Marks the entity that hears. In a split window each player has one with `Ears`.
///
/// There is one pair of loudspeakers for all of them. So each sound is played once, as whoever hears it loudest gets it: a crash beside the second
/// player is loud, however far away the first one is.
@derive(Copy, sack.Component)
pub struct Ears {
    /// How far in front of a 2D picture the listener is. About half the view's width works well.
    pub depth: f32 = 10.0
}

/// The voice of a source. `sound.step2` and `sound.step3` keep it.
@derive(Copy, sack.Component)
pub struct Sounding {
    pub voice: Voice
    /// Where the source was one step ago, which gives its speed.
    pub was: math.Vec3
}

/// Where all the ears were one step ago.
@derive(sack.Dump)
pub struct Hearing {
    // private state
}

/// The samples of the last step, for the platform to play: interleaved stereo at 48000 frames a second.
@derive(sack.Saved)
pub struct Block {
    pub samples: Vec<f32> = []
    /// Frames made since the start.
    pub frames: u64 = 0
}

/// Everything this module stores. A game puts one in its world.
@derive(sack.Part)
pub struct Part {
    pub source: sack.Store<Source> = sack.Store.new()
    pub ears: sack.Store<Ears> = sack.Store.new()
    pub sounding: sack.Store<Sounding> = sack.Store.new()
    pub mixer: Mixer = Mixer.new()
    pub events: Events = Events.new(1)
    pub music: Music = Music.new()
    pub hearing: Hearing = Hearing {}
    pub block: Block = Block {}
}

/// This module's systems that need nothing but the part and the context.
@deriver(sack.derive_wired)
pub trait System {
    fn run(mut w: Part, mut cx: sack.Ctx)
}

/// Follows 2D sources and the 2D ears.
pub fn follow2(
    transform: sack.Store<sack.Transform2>, source: sack.Store<Source>, ears: sack.Store<Ears>,
    mut sounding: sack.Store<Sounding>, mut hearing: Hearing, mut mixer: Mixer, mut events: Events, time: sack.Time,
)

/// Follows 3D sources and the 3D ears.
pub fn follow3(
    transform: sack.Store<sack.Transform3>, source: sack.Store<Source>, ears: sack.Store<Ears>,
    mut sounding: sack.Store<Sounding>, mut hearing: Hearing, mut mixer: Mixer, mut events: Events, time: sack.Time,
)

/// Moves the music on, mixes the samples of this step and hands them to the engine, which plays them.
pub fn mix(mut mixer: Mixer, mut music: Music, mut block: Block, mut audio: sack.Audio, time: sack.Time)

/// Runs this module's systems for a 2D game. A game calls it from `fixed_update`, after its own.
pub fn step2(mut part: Part, transform: sack.Store<sack.Transform2>, mut cx: sack.Ctx)

/// Runs this module's systems for a 3D game. A game calls it from `fixed_update`, after its own.
pub fn step3(mut part: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx)

/// `step2` for a game that takes steps back: the part stays outside the world, and the world only lends its
/// stores. Call it once for each frame that is shown, and hand what happens once to a `Once`.
pub fn hear2(mut part: Part, transform: sack.Store<sack.Transform2>, source: sack.Store<Source>, ears: sack.Store<Ears>, mut cx: sack.Ctx)

/// `hear2` for a 3D game.
pub fn hear3(mut part: Part, transform: sack.Store<sack.Transform3>, source: sack.Store<Source>, ears: sack.Store<Ears>, mut cx: sack.Ctx)
```

## `level.blood`: Loudness, time and fades

```blood
/// Frames in a second. The mixer always works at this rate, and clips are converted to it.
pub const RATE: u32 = 48000

/// Frames in one inner step of the mixer. A command takes effect at the start of the next step.
pub const BLOCK: u64 = 64

/// Seconds as whole frames.
pub fn frames_in(seconds: f32) -> u64

/// The gain that decibels stand for: 0 is 1, and -6 is about a half.
pub fn gain_of(db: f32) -> f32

/// The decibels a gain stands for. Silence is -200.
pub fn db_of(gain: f32) -> f32

/// How a `Ramp` moves between its ends.
@derive(Copy, Eq, Show, sack.Saved)
pub enum Shape {
    /// In equal steps. For volumes a game sets.
    Straight
    /// Slow at both ends. For fades to and from silence.
    Soft
    /// Two of these in opposite directions keep the total power the same. For crossfades.
    Power
}

/// A value that moves from one level to another over a stretch of frames.
@derive(Copy, sack.Saved)
pub struct Ramp {
    pub from: f32
    pub to: f32
    /// The frame it starts to move.
    pub at: u64 = 0
    pub frames: u64 = 0
    pub shape: Shape = Shape.Straight
}

/// A ramp that stays where it is.
pub fn Ramp.still(x: f32) -> Ramp

/// Whether it has arrived at this frame.
pub fn Ramp.done(r: Ramp, frame: u64) -> bool

/// Its value at a frame.
pub fn Ramp.value(r: Ramp, frame: u64) -> f32

/// The largest sample, whatever its sign.
pub fn peak(xs: [f32]) -> f32
```

## `resample.blood`: Changing the rate of a clip

```blood
/// Converts a whole clip to another rate. For tools and for loading: a mixer converts while it plays.
pub fn Clip.at_rate(c: Clip, rate: u32) -> Clip
```

## `measure.blood`: Measuring sound

```blood
/// What is left of a recording once one sine is taken out of it.
@derive(Copy, Show)
pub struct Tone {
    /// The sine's size.
    pub level: f32
    /// Its phase in radians at the first sample, where a sine that starts at zero has phase 0.
    pub phase: f32
    /// How far everything else lies below the sine, in dB.
    pub clean_db: f32
}

/// Fits a sine of `hz` to the samples, with a constant offset, and measures the rest.
pub fn measure_tone(xs: [f32], hz: f64, rate: u32) -> Tone

/// The frequency of a clean tone, from how fast its phase turns.
pub fn measure_hz(xs: [f32], near: f64, rate: u32) -> f64

/// The largest jump between two samples in a row of one channel. `before` is the sample that came
/// before the first one, which is silence unless the samples are a part of something longer.
pub fn largest_step(xs: [f32], before: f32 = 0.0) -> f32

/// The average power of the samples.
pub fn power(xs: [f32]) -> f64

/// One channel of interleaved stereo: 0 is left and 1 is right.
pub fn channel(stereo: [f32], which: u64) -> Vec<f32>

/// A sine that starts at zero, for tests and examples.
pub fn sine(hz: f64, level: f32, frames: u64, rate: u32) -> Vec<f32>
```

## `apart.blood`: What of the mix is music, and what is speech, beside the whole

```blood
/// Finished sound: interleaved stereo. `music` and `speech` are parts of `all`, as long as it, or empty while there was none so far.
pub struct Apart { pub all: Vec<f32>, pub music: Vec<f32>, pub speech: Vec<f32> }

/// Finished sound with its music and its speech beside it. `Mixer.take` gives the whole alone.
pub fn Mixer.take_apart(mut m: Mixer, frames: u64) -> Apart
```

## `captions.blood`: Descriptions travel with the named sound, and leave the mixer when its voice first plays

```blood
/// Captions made since the last call. `sound.mix` hands them to `cx.audio` by itself. A custom mixer does the same after rendering.
pub fn Mixer.take_captions(mut m: Mixer) -> Vec<sack.SoundCaption>
```

## `load.blood`: Sounds that the mixer reads itself, by the path of their file

```blood
/// Names a sound of the asset folder, and reads its file: WAV, FLAC or OGG Vorbis. The name is good at once, and what is
/// played before the file has come waits for it. The same sound again gives the same name. The top of `load.blood` says
/// how it is kept.
///
/// `let calm = w.sound.mixer.load(mut cx, sack.Sound { path: "music/calm.ogg" })`
///
/// A file that cannot be used is named in `problems`, and its sound is silent.
pub fn Mixer.load(mut m: Mixer, mut cx: sack.Ctx, sound: sack.Sound) -> ClipId

/// How many sounds of `load` are still on their way. Those that cannot be read are not among them.
pub fn Mixer.loading(m: Mixer) -> u64

/// Takes in the files that came for `load`. `step2`, `step3`, `hear2` and `hear3` do it. A game that has a mixer and no
/// `Part` calls it once in each step.
pub fn Mixer.fetch(mut m: Mixer, mut cx: sack.Ctx)
```

## `small.blood`: Small sounds from a few numbers, as clips for a mixer

```blood
/// A button, or a step in a menu.
pub fn click(how: sack.SmallHow = sack.SmallHow {}) -> Clip

/// Something was picked up: two notes, and the second one is higher and rings.
pub fn coin(how: sack.SmallHow = sack.SmallHow {}) -> Clip

/// Up it goes.
pub fn jump(how: sack.SmallHow = sack.SmallHow {}) -> Clip

/// Somebody was hit, or something fell on the ground.
pub fn hit(how: sack.SmallHow = sack.SmallHow {}) -> Clip

/// Something big broke.
pub fn boom(how: sack.SmallHow = sack.SmallHow {}) -> Clip

/// A round is won, or somebody is at the door: a long note.
pub fn chime(how: sack.SmallHow = sack.SmallHow {}) -> Clip

/// A tone that slides from one pitch to another and dies away. The others are made of it.
pub fn slide(how: sack.SlideHow) -> Clip

/// Left and right in turn at 48000 frames a second, as a device wants them.
pub fn Clip.for_device(c: Clip) -> Vec<f32>
```

## `walls.blood`: Bounded, repeatable questions about what stands between a sound and each listener

```blood
/// A line for the game's wall query. Return equivalent solid metres, zero for clear. Ignore the
/// source's own body and the listener's body in the adapter, using physics layers or its filter.
@derive(Copy)
pub struct WallPath {
    pub from: math.Vec3
    pub to: math.Vec3
    pub source: Option<sack.Id> = .None
    /// Index in `Mixer.listeners`, beginning with zero.
    pub listener: u32
}

/// Samples the game's geometry before mixing. The borrowed callback is never stored, so it may
/// capture a physics space or tile map. No pair is asked more often than four times a second.
/// New paths go first, at most sixteen callbacks in one mixer frame. An unanswered new voice waits
/// before its first sample. Steady refresh uses what remains of four calls. Call after following sources.
/// A callback returns finite equivalent solid metres in 0..1000. Bad answers are in `problems()`.
pub fn Mixer.muffled_by(mut m: Mixer, walls: (WallPath) -> f32) -> u32

/// Turns off automatic walls, retaining manual `Place.occlusion`. The return to clear is smoothed
/// by the voice's existing gain and cutoff slides. Ordinary `step2` and `step3` do this by themselves.
pub fn Mixer.clear_muffling(mut m: Mixer)

/// `step2` with a borrowed wall query. Replace one call in `fixed_update`, after the bodies move.
/// `walls` gets XY-plane endpoints and returns equivalent solid metres; zero leaves a clear line unchanged.
pub fn step2_with_walls<W>(mut part: Part, transform: sack.Store<sack.Transform2>, mut cx: sack.Ctx, geometry: W, walls: (W, WallPath) -> f32)

/// `step3` with a borrowed wall query. The mixer knows no physics package; the game chooses what blocks sound.
pub fn step3_with_walls<W>(mut part: Part, transform: sack.Store<sack.Transform3>, mut cx: sack.Ctx, geometry: W, walls: (W, WallPath) -> f32)

/// `hear2` with walls, for a sound part outside a rollback world. Query the world that this picture hears.
pub fn hear2_with_walls<W>(mut part: Part, transform: sack.Store<sack.Transform2>, source: sack.Store<Source>, ears: sack.Store<Ears>, mut cx: sack.Ctx, geometry: W, walls: (W, WallPath) -> f32)

/// `hear3` with walls and the sound part outside a rollback world.
pub fn hear3_with_walls<W>(mut part: Part, transform: sack.Store<sack.Transform3>, source: sack.Store<Source>, ears: sack.Store<Ears>, mut cx: sack.Ctx, geometry: W, walls: (W, WallPath) -> f32)
```
