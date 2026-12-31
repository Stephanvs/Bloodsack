# API of `voice`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

The voice of Windows, for `engine/platform`: it reads a text into samples and plays nothing. The comment in [`package.blood`](package.blood) says how to begin. These are the 0 types and 7
functions of the package, in the namespace `voice`.

| File | What it holds |
|---|---|
| `windows` | Every call of the engine to the voices of Windows |

## `windows.blood`: Every call of the engine to the voices of Windows

```blood
/// Whether Windows let the thread use its voices. `voice_close` belongs to it only then.
pub fn open_voices() -> bool

/// Ends the calling thread's use of the voices. Pair with a successful `open_voices`.
pub fn close_voices()

/// Whether a voice reads this language. Never substitutes a voice of another language.
pub fn speaks(language: [u8]) -> bool

/// Reads `text` into `sound` and answers how many samples it has, at most as many as there is room for. Below 0 it says which step failed.
/// Nothing is ever played: without a place in memory for the sound it does not speak at all.
pub fn say(text: [u8], language: [u8], pace: f32, mut sound: [i16]) -> i32

/// Whether a screen reader runs. Most tell Windows. Narrator does not, and writes a number into the registry, which browsers read too.
/// Microsoft describes only the first of the two. What is missing or odd counts as no.
pub fn screen_reader() -> bool

/// The Windows rate for a speed. The host may compute it without opening a voice.
pub fn rate_for(pace: f32) -> i32

/// Stops a memory voice: synthesis is synchronous, so no sound is queued here. The host drops the unread samples and stale replies.
pub fn stop_voice()
```
