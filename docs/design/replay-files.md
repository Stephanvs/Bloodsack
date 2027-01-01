# File arrivals in a recording

The newcomer race finished after 1,200 ticks with raw assets, but its packaged playback ended after 1,199 ticks with 14 of 24 gates passed. The same packaged executable with the raw folder finished exactly. The game used models, a sound mixer and a loading page.

A sequential trace of its first 40 frames, using the original engine and recording in an isolated copy, found the first loading difference at frame 2. At frame 7 the raw run had reached Title while the baked run was still Loading. Both accepted Play at frame 14, but the new game's raw assets finished loading at frame 21 and the baked assets at frame 22. At frame 22 gameplay advanced to tick 2 with raw files and stayed at tick 1 with baked files. This is the first differing gameplay step. Raw was not slower in this case: the model loaders have different work slices and dependencies.

`Sim.record` had dropped every file reply and written an input script. Playback read whatever form its folder preferred, at that form's loading rate. The fix streams frames through `RecordingWriter`, which keeps file arrival frames, lengths and checksums without keeping the file bodies. Both windowed and headless recordings now use `files recorded`.

Playback must supply the recorded bytes. `Recording.frames_with` accepts whichever source or baked candidate matches the recorded length and checksum, preserving the request's original names. Both native hosts read the two literal paths separately before resolving these stamps. An incompatible package fails this preflight before `Game.start`. A raw file and its baked version can describe the same model while requiring different loader work, so substituting one for the other is unsafe. Record the packaged game again or supply its recorded files. Old recordings without file stamps remain authored input scripts; they cannot establish exact loading behavior retroactively.

The regressions cover file arrival retention, source selection beside a different preferred baked file, refusal before `Game.start`, and both native readers. The page integration loads two real glTF models and a WAV, waits for Title, presses Play, and runs eight gameplay steps. Source and baked recordings each end byte for byte like their original run when matching files are available, including a folder containing both forms. A source recording with baked-only files is refused during preflight.

These are correctness checks, not timing measurements. The witness trace ran once; its frame counts are simulation input. Full verification remains a CI task.
