# API of `jpeg`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Reading JPEG pictures in steps, so that a large one does not hold up a frame. The comment in [`package.blood`](package.blood) says how to begin. These are the 2 types and 9
functions of the package, in the namespace `jpeg`.

| File | What it holds |
|---|---|
| `jpeg` | The reader |

## `jpeg.blood`: The reader

```blood
/// Why a file is no picture. `why` says what is wrong with it.
@derive(Eq, Show)
pub struct Error { pub why: str }

/// The whole message.
pub fn Error.text(e: Error) -> str

/// A picture on its way. Open it, call `step` until it says there is no more, then take the pixels.
pub struct Reader {
    pub w: u32
    pub h: u32
    // private state
}

/// Whether this package reads the file: a baseline JPEG of one or three planes.
pub fn Reader.reads(d: [u8]) -> bool

/// Reads the tables of a file, without its pixels.
pub fn Reader.open(move file: Vec<u8>) -> Reader fails { Error }

/// Hands over the file that `plan` looked at.
pub fn Reader.give(mut r: Reader, move file: Vec<u8>)

/// `open` for a caller who still needs the file when it fails. Hand the file over with `give` afterwards.
pub fn Reader.plan(file: [u8]) -> Reader fails { Error }

/// Decodes until about `pixels` more pixels are unpacked or turned into colours. Says whether there is more.
pub fn Reader.step(mut r: Reader, pixels: u64) -> bool fails { Error }

/// The memory it takes now.
pub fn Reader.size(r: Reader) -> u64

/// The pixels: four bytes each, the top row first. Complete once `step` has said there is no more.
pub fn Reader.into_rgba(move r: Reader) -> Vec<u8>

/// The file as it came, for another reader. Empty once the picture is complete.
pub fn Reader.into_file(move r: Reader) -> Vec<u8>
```
