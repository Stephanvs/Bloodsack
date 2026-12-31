Bloodsack's sound. It turns game state into blocks of samples. Namespace `sound`.

It has no capabilities, no FFI and no clock, and it opens no device. A mixer is a value that takes commands and gives samples: interleaved stereo at 48000 frames a second. The platform's host takes the samples and plays them. `engine/sound/api.md` lists every name.

# One sound

`decode` reads WAV, FLAC and OGG Vorbis. `add` hands a sound to the mixer and answers with its name, a `ClipId`. `play` answers with a `Voice`, which `stop`, `pause`, `set_volume` and the others take.

{{one sound}}

# Music that reacts

A song has layers that play together. Each is a clip, or a file that is decoded while it plays. The intensity of the game brings layers in, and a change of song waits for a beat, a bar or the end.

{{music that reacts}}

# A sound on a moving entity

A `Source` makes its entity sound, and the entity with the `Ears` hears it. Distance, direction and speed follow the transforms. In a split window each player has `Ears`, and each sound is heard by whoever is best placed.

{{a sound on a moving entity}}

# When something is wrong

Reading a file fails with `BadSound`, whose `why` says what is wrong and what to do. A command that makes no sense does nothing, and `Mixer.problems` tells it: which clip, voice or bus, what was wrong with it, and the fix. That is so for a name of another mixer, a number that is not finite, a loop that is no stretch of its clip, and a clip without a rate. A test can say `assert mixer.problems() == []`.

`Mixer.state` of a voice is `Playing`, `Waiting`, `Ended` or `Failed` with the reason. It answers for a voice that is over, too, so a game can ask late why a song stopped.

A command for a voice that has ended is no mistake and does nothing.

# Whose a name is

A `ClipId`, a `Voice` and a `Bus` from `add_bus` belong to the mixer that gave them out, and to copies of it. Every other mixer refuses them. Two mixers that did exactly the same since they were made are copies in this sense. The five buses such as `Bus.MUSIC` fit every mixer. In the same way an `EventId` belongs to its `Events`, and a `SongId` to its `Music`.

The mixer owns the samples. `remove` frees them once their voices have faded out.

# Timing, delay and fades

The mixer works in steps of 64 frames, 1.33 ms. A command takes effect at the first step that is not mixed yet. How many frames the host asks for at a time changes nothing.

- `Play.at` starts a sound on any frame, and `stop_at` begins its fade on any frame. `Mixer.now` is the frame that comes next, and `Music.boundary` gives the frame of a beat, a bar or the end.
- The limiter looks ahead. It delays everything by `LIMITER_DELAY`, 127 frames or 2.6 ms. In headphones each ear adds 0.2 to 0.8 ms.
- A game step is 800 frames, 16.7 ms. A sound that a step starts is in the samples of that step. What the device keeps waiting comes on top, and the host's documentation says how much that is.

| What | How long it fades |
|---|---|
| `stop` | 10 ms, or the seconds you give, and never under 2.7 ms |
| a source that is removed, switched off or whose entity died | 50 ms, so its voice is gone after four steps |
| `set_volume` | 20 ms, or the seconds you give |
| `pause`, `resume`, a voice beyond `Mixer.limit`, a stream that runs dry | 5.3 ms |
| a voice that gives way to a more important one | 4 ms |
| `Music.change` | the old song in 300 ms from the change on, the new one starts sharp |
| `mute`, `solo`, `set_bus_volume` | 90 percent of the way in 11 ms |
| a new place, pan or pitch | 90 percent of the way in 24 ms |
| a clip that begins or ends at full strength | rounded off over its first or last 64 frames |

No fade is a straight cut, so nothing clicks.

# Long files

`Mixer.add_file` takes a `File`, and its name works wherever a clip's does. A `File.whole` stays in memory as it is on the disk. A `File.parts` needs only the beginning. While it plays, the mixer asks for the rest:

`for w in mixer.take_wants() { mixer.supply(w, read(path_of(w.clip), w.from, w.count)) }`

Each playing stream takes at most 2 MB, however long the file is: 512 KB of samples, 256 KB of the file, and the decoder. OGG has the largest one, because of its codebooks. All streams together decode at most two pieces in a step of 64 frames, so no step takes long. A stream keeps half a second in store.

`skip` works for clips and WAV files. A FLAC or OGG file starts at its beginning.

# Headphones

With `mixer.output = .Headphones` each ear gets its own delay and shadow, from C. P. Brown and R. O. Duda, "A Structural Model for Binaural Sound Synthesis" (1998). The outer ear's two notches tell front from back and above from below. They come from the published formulas of K. Iida and Y. Ishii (2018), named in `pinna.blood`. They describe the average ear, so some people hear height better than others.

# Copies, saved games and steps that run again

A mixer is a value. A copy goes on like the original to the last bit. `moment` and `back_to` do the same without the samples.

In a game that takes steps back, such as a multiplayer game, keep the mixer outside the world. The world holds `Asks`, and a `Once` beside the mixer plays each of them once, however often its step runs. The doc of `once.blood` shows it. `hear2` and `hear3` do what `step2` and `step3` do, for a `Part` that lies outside the world.

# Where it comes from

Blood's `flac` package (MIT) decodes FLAC, and `engine/vorbis` decodes OGG Vorbis. Everything else is written here from the papers that the files name. Blood's `audio` package is not used: it asked for file access until 0.0.26.
