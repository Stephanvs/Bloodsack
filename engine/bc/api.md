# API of `bc`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Block compression: pictures that a graphics card reads while they are packed. The comment in [`package.blood`](package.blood) says how to begin. These are the 4 types and 19
functions of the package, in the namespace `bc`.

| File | What it holds |
|---|---|
| `block` | Sizes and errors |
| `encode7` | Packing colours in BC7 |
| `decode7` | Unpacking BC7, and all formats by name |
| `one` | BC4 and BC5: single channels and normals |
| `light` | BC6H: light |

## `block.blood`: Sizes and errors

```blood
/// Why a packed picture cannot be read.
@derive(Eq, Show)
pub struct Error { pub why: str }

/// The whole message.
pub fn Error.text(e: Error) -> str

/// How many blocks a picture has.
pub fn block_count(w: u32, h: u32) -> u64

/// The bytes a packed picture takes. `size` is 8 for BC4 and 16 for the others.
pub fn packed_size(w: u32, h: u32, size: u64) -> u64

/// How close a picture is to its original.
@derive(Copy, Show)
pub struct Quality {
    /// Peak signal to noise ratio in decibels. Above 40 the difference is hard to see. 99 when there is none.
    pub psnr: f32
    /// The largest difference of one channel of one texel, of 255.
    pub worst: u32
}

/// Compares two pictures of the same size in their first `channels` channels.
pub fn compare(a: [u8], b: [u8], channels: u64) -> Quality
```

## `encode7.blood`: Packing colours in BC7

```blood
/// How much time packing may take.
@derive(Copy, Eq, Show)
pub enum Effort {
    /// One line per block. For a quick look while a picture is worked on.
    Fast
    /// Everything. For the files that players get.
    Best
}

/// Packs a picture of four channels of eight bits, the top row first.
pub fn encode_bc7(rgba: [u8], w: u32, h: u32, effort: Effort = Effort.Best) -> Vec<u8>

/// Packs the rows of blocks from `from` to `to` and adds them to `out`, so the work can be spread.
pub fn encode_bc7_rows(rgba: [u8], w: u32, h: u32, from: u32, to: u32, effort: Effort, mut out: Vec<u8>)
```

## `decode7.blood`: Unpacking BC7, and all formats by name

```blood
/// The 16 texels of the block at `at`. A block of no known mode is black and clear, as on the card.
pub fn decode_bc7_block(d: [u8], at: u64) -> [u8; 64]

/// Unpacks a BC7 picture to four channels of eight bits.
pub fn decode_bc7(blocks: [u8], w: u32, h: u32) -> Vec<u8> fails { Error }

/// The packed formats that hold eight bits per channel.
@derive(Copy, Eq, Show)
pub enum Kind { Bc7, Bc5, Bc4 }

/// Unpacks the rows of blocks from `from` to `to` into `out`, a picture of four channels of eight bits that has
/// those rows already. So the work can be spread.
pub fn decode_rows(kind: Kind, blocks: [u8], w: u32, h: u32, from: u32, to: u32, mut out: Vec<u8>) fails { Error }
```

## `one.blood`: BC4 and BC5: single channels and normals

```blood
/// Packs one channel of a picture of four channels: 0 for red, 1 for green, 2 for blue, 3 for alpha.
pub fn encode_bc4(rgba: [u8], w: u32, h: u32, channel: u64 = 0) -> Vec<u8>

/// Packs red and green, and leaves blue and alpha out. For normal maps: a shader finds `z` again from the
/// length of 1.
pub fn encode_bc5(rgba: [u8], w: u32, h: u32) -> Vec<u8>

/// Packs the rows of blocks from `from` to `to` and adds them to `out`, so the work can be spread.
pub fn encode_bc5_rows(rgba: [u8], w: u32, h: u32, from: u32, to: u32, mut out: Vec<u8>)

/// The 16 values of a BC4 block, rounded to eight bits.
pub fn decode_bc4_block(d: [u8], at: u64) -> [u8; 16]

/// Unpacks a BC4 picture. The one channel comes back in red, green and blue.
pub fn decode_bc4(blocks: [u8], w: u32, h: u32) -> Vec<u8> fails { Error }

/// Unpacks a BC5 picture of normals. Blue is the `z` that makes the length 1.
pub fn decode_bc5(blocks: [u8], w: u32, h: u32) -> Vec<u8> fails { Error }

/// The angle in degrees between the normals of two pictures: the mean and the largest.
pub fn normal_error(a: [u8], b: [u8]) -> (f32, f32)
```

## `light.blood`: BC6H: light

```blood
/// Packs a picture of light: three numbers per texel, red, green and blue, the top row first.
pub fn encode_bc6h(rgb: [f32], w: u32, h: u32) -> Vec<u8>

/// Packs the rows of blocks from `from` to `to` and adds them to `out`, so the work can be spread.
pub fn encode_bc6h_rows(rgb: [f32], w: u32, h: u32, from: u32, to: u32, mut out: Vec<u8>)

/// Unpacks a BC6H picture that this package packed: three numbers per texel. Blocks of the other thirteen
/// modes are refused.
pub fn decode_bc6h(blocks: [u8], w: u32, h: u32) -> Vec<f32> fails { Error }
```
