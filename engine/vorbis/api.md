# API of `vorbis`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Decodes OGG Vorbis files in plain Blood. The comment in [`package.blood`](package.blood) says how to begin. These are the 6 types and 17
functions of the package, in the namespace `vorbis`.

| File | What it holds |
|---|---|
| `vorbis` | The decoder |
| `headers` | What a file says about itself |
| `fixtures` | A small file for tests |
| `ogg` | The Ogg pages that carry the packets (RFC 3533) |

## `vorbis.blood`: The decoder

```blood
/// The most frames `decode` makes when asked for `MOST`: 45 minutes at 48000 frames a second.
pub const MOST: u64 = 129600000

/// A whole file, decoded.
pub struct Audio {
    pub rate: u32
    /// The samples of each channel, from -1 to 1. A loud file goes a little beyond that.
    pub channels: Vec<Vec<f32>>
}

/// What `Decoder.next` did.
@derive(Copy, Eq, Show)
pub enum Step {
    /// It made this many frames. `Decoder.channel` lends them until the next step.
    Samples { frames: u64 }
    /// It needs more of the file than it was given.
    Hungry
    /// The song is over.
    Done
}

/// Bytes that one Ogg page can take at most. A caller that hands over this many always moves on.
pub const PAGE_MOST: u64 = 65307

/// Decodes a file one packet at a time, in memory that does not depend on the file's length.
pub struct Decoder {
    // private state
}

/// A decoder at the start of a file.
pub fn Decoder.new() -> Decoder

/// How many bytes of the file it has taken in. The next step wants the file from there on.
pub fn Decoder.at(d: Decoder) -> u64

/// What the file holds, once the headers have been read.
pub fn Decoder.info(d: Decoder) -> Option<Info>

/// The samples of one channel from the last step.
pub fn Decoder.channel(d: Decoder, which: u64) -> [f32]

/// Goes back to the first sound without reading the headers again.
pub fn Decoder.rewind(mut d: Decoder)

/// A place in the file to come back to, for a loop that does not begin at the start.
pub struct Mark {
    // private state
}

/// Remembers where the decoder is now.
pub fn Decoder.mark(d: Decoder) -> Mark

/// Moves a mark of the same file to where the decoder is now. It asks for no memory.
pub fn Decoder.mark_to(d: Decoder, mut m: Mark)

/// Goes back to a mark of the same file. It asks for no memory.
pub fn Decoder.back_to(mut d: Decoder, m: Mark)

/// Writes a mark down, for a game that is saved in the middle of a song. `Decoder.read_mark` reads it.
pub fn Mark.to_bytes(m: Mark) -> Vec<u8>

/// Reads what `Mark.to_bytes` wrote. The decoder has read the headers of the same file. Bytes that are cut
/// off, or are from a file with another number of channels, are refused.
pub fn Decoder.read_mark(d: Decoder, bytes: [u8]) -> Mark fails { Bad }

/// Decodes the next packet that makes sound. `input` is the file from byte `d.at()` on, as far as it is
/// there, and `last` says that nothing comes after it. `PAGE_MOST` bytes are always enough.
///
/// A damaged file fails at the first damage. What was decoded before it stays good.
pub fn Decoder.next(mut d: Decoder, input: [u8], last: bool) -> Step fails { Bad }

/// Decodes a whole file. It fails when the file is damaged or cut off, and when it has more than
/// `max_frames` frames.
pub fn decode(data: [u8], max_frames: u64) -> Audio fails { Bad }

/// How many frames a whole file has, from its last page alone. `.None` when no page says it.
pub fn count_frames(data: [u8]) -> Option<u64>
```

## `headers.blood`: What a file says about itself

```blood
/// Why a file cannot be decoded.
@derive(Eq, Show)
pub struct Bad {
    /// What is wrong, and what to do about it.
    pub why: str
    /// The byte of the file at which it was noticed.
    pub at: u64
}

/// The whole message: `byte 58: ..`.
pub fn Bad.text(e: Bad) -> str

/// What the first header says.
@derive(Copy, Eq, Show)
pub struct Info {
    pub channels: u64
    /// Frames in a second.
    pub rate: u32
    /// Samples in a short and in a long block.
    pub short: u64
    pub long: u64
}
```

## `fixtures.blood`: A small file for tests

```blood
/// A small OGG Vorbis file for tests: 6615 frames of a tone, one channel at 22050 frames a second.
pub fn sample_file() -> Vec<u8>

/// A longer OGG Vorbis file for tests: ten packets of sound `rounds` times over, two channels at 44100 frames a second. Each
/// packet makes 1024 frames, but for the first one, which only prepares the second. A page holds `laces` pieces of up to 255
/// bytes. With few of them a packet goes on in the next page, as in the files of some encoders.
pub fn long_file(rounds: u64, laces: u64) -> Vec<u8>
```

## `ogg.blood`: The Ogg pages that carry the packets (RFC 3533)

```blood
/// Goes to a place in a whole file from which `frame` can be decoded, and answers which frame comes next. That is `frame` or
/// one before it, by less than two pages. Pass over the frames in between: what follows is the same to the last bit as without
/// the jump. The decoder has read the headers. In a file that it cannot find its way in, it goes to the beginning.
pub fn Decoder.seek(mut d: Decoder, data: [u8], frame: u64) -> u64
```
