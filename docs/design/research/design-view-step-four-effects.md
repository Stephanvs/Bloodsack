# Design view, step four: games with effects

File-level games with `fx.Stage` can Add, Duplicate and Delete. Their inspector
and ordinary saved shapes are identical. A stopped arrangement has its own
render loan: deletion ends an emitter owner's particles there, and Undo restores
the retained arrangement without advancing the game. Numeric edits survive a
mixed sequence of numeric editing, placement, duplication, deletion, Undo and
Redo, and reach ordinary desktop replay as validated `flat1` input.

`EffectLive`, selection, preview clocks and preview stages are inspector-only
and skipped by snapshots. There are no preview flags in `Act`. A preview that
needs its own instance has an independent stage, seed stream, particle budget
and renderer. Preview, close, refresh and recovery commands never enter the
recording. An effect already playing in the game needs no duplicate preview.

The original asset names and checksums remain asset identities. A saved stage
with changed numbers adds a named `changed` extension containing named,
validated flat replacements and their numeric edits. An unchanged stage omits
the extension completely. Its marker is one above the largest possible u32
budget; it cannot be confused with the old stage body. The new reader accepts
the old bytes, and peeks without copying the snapshot. An unchanged restore
still swaps its asset arrays, without cloning or rehashing them.

Changed assets retain their originals in a normally empty, skipped vector.
Ordinary simulation has no editor descriptions, preview work or revision
checks. The GPU replacement pipeline is created on the first actual
replacement. Arrival rows replace only their named slots, including an empty
row when an owner is removed. An empty lent bank prepares its programs without
trying to draw an unwritten emitter buffer.

The proof uses Blood 0.0.30 and the source tree in this commit. No desktop input
or speaker audio was used. GPU commands went through the supplied `card.py`
runner. These are correctness and size results, with no timing claim.

| Check | Result |
|---|---|
| Ordinary FX package | 81 passed |
| Ordinary inspector package | 86 passed |
| VFX and scenery packages | 27 passed |
| Generic resource/arrangement regressions | 7 passed |
| Source-copy and automatic adapter regressions | 7 passed |
| Generated FX, effect tab, mixed gestures and source arrangements | 31 passed: 22 executed and 9 compiler-cached |
| Independent preview renderer, simulated driver | Passed |
| Ordinary numeric replacement, Direct3D12 and Vulkan | Both passed |
| Immediate owner retirement, Direct3D12 and Vulkan | Both passed |
| Inspector to ordinary snapshots, unchanged and changed | Both restored |
| Ordinary to inspector changed snapshot | Restored |
| Mixed numeric/Add/Duplicate/Delete ordinary replay | Identical world, 1,185 particles and digest |
| Whole-world legacy snapshot bytes | Identical |
| Cut and trailing bytes inside `changed` | Refused by name, world unchanged |
| Deliberate seed, owner-removal, GPU-reset and bank-continuation faults | All four caught |

The GPU witnesses hold two effects. Replacing one leaves every particle of the
other unchanged, including its trail handle, before another step runs. After
twenty more steps, 120 particles agree with the processor in every checked bit.
The retirement witness removes one of two active owners and checks the card
immediately: twenty particles disappear and the other twenty retain their
place, velocity, age and life. A later-frame comparison alone did not catch a
disabled reset; this immediate check does. The scenery queue also checks that
a numeric version change keeps its replacement arrivals, rather than treating
it as an unrelated bank. A stopped recovery sends one fresh, complete loan,
so a renderer that did not see an intermediate deletion can display Undo.

The comparison against joined baseline `d1ed5015` builds the same ordinary
starter twice with the same compiler, using baseline and current ordinary
engine files in that order. This starter has no effects or inspector. Its
executable is 16,052,224 bytes on both sides; `.text` is 11,239,732 virtual bytes
and 11,239,936 raw bytes on both sides. No instruction-size or executable-size
growth was observed for that unused path.

`tools/core/design_effects.py` prepares the real generated copy, emits the mixed
recording and snapshots, builds its ordinary reader and checks restoration in
both directions. `--tests` restores repository-only test fixtures after copying;
shipped game copies intentionally omit them. The proof was also run from an
empty `.scratch/fx4` folder. A longer scratch name reached a native linker
`errno 2`; the short path completed. The proof helper now prepares the engine
before writing extra packages and explicitly includes its FX dependency.

```sh
blood build sack_tool.main --dev -o .scratch/sack-effects.exe
# Supply the approved runner through BLOODSACK_CARD_RUNNER; its slice defaults to 3.
python tools/core/design_effects.py .scratch/sack-effects.exe --fixture .scratch/fx4 --tests
python tools/core/design_build_size.py d1ed5015 .scratch/plain-calls-starter --effects
```

Browser playback currently refuses changed-effect input, changed-effect
snapshots and retirement of an active GPU effect owner by name. Its ordinary
effect path remains available; this change does not create a replacement
program on the browser's synchronous path. Old ordinary snapshots are retained;
old inspector snapshots containing the former editor layout still have that
different shape. Full verification remains pending CI.
