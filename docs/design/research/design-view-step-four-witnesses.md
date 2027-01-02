# Design view, step four: build the same level again

The successor to the [step-three exercise](design-view-step-three.md) makes the
same [Hopper layout](../../../tools/core/fixtures/design-view-next.level) through
inspector controls. It adds ten things, removes two, moves three, and includes
four Undo/Redo activations. The example's shipped level is unchanged.

| Count | Step three | Step four |
|---|---:|---:|
| Button or canvas activations | 46 | 34 |
| Text edits | 7 | 6 |
| Shift placement batches | 3 | 0 |
| Shift selection additions | 0 | 3 |
| Escape | 3 | 1 |
| Ctrl+D | 2 | 1 |
| Arrow nudges | 0 | 2 |
| Trips through All | 7 | 4 |

The counted path uses one Place activation for five coins, two ledges and one
spike. Two added coins are selected in the picture and duplicated together.
The two original spikes are selected through All and deleted together; Undo
and Redo run twice. One original coin is nudged half a metre; the other two
are selected together and nudged one metre. Review, Save and Go finish it.

The 12 fewer activations are a 26.1 percent reduction. Counters wrap every ask
and canvas click in the authoring path; keyboard chords, text edits and modifier
selections have their own counters. The script does not measure focus clicks,
individual characters, startup Enter, restart, or the playing-picture input.
The Build picture uses the already-open panel, so adds no activation. These are
control counts, not a timed human usability trial.

The saved level matches every line and value of the accepted target, ignoring
only generated names on added kinds and the order of the single-line prop
declarations. The cave rows keep their order. Physics owners change from
14 to 22. Native Save and reopen pass. An ordinary game replays the original
asset and the arrangement to the same dump, restores the effects snapshot, and
plays the saved level for its picture.

```sh
# Supply the approved GPU runner through BLOODSACK_CARD_RUNNER.
python tools/core/design_build.py SACK --next --fixture .scratch/h4 --out .scratch/design-view-step-four-hopper
```

The output includes `work.json`, `result.json`, `before.level`, `after.level`,
`hopper.diff`, `review.txt`, recordings, world shape, and the Build and playing
PNGs. The `--next` switch leaves the earlier witness available for comparison.

## A terrain level with effects

`design_yard.py` creates an ordinary game with a 32-metre hill, a hole, and a
file-backed live torch. The game lends its loaded ground and picture effects
through the same presentation hooks before every native picture.

The inspector adds two centered crates, two centered balls, two foot-origin
posts and two torches. One Place activation stays armed across all four kinds.
Projection chooses canvas pixels; the inspector does the terrain raycast,
horizontal snap and support offset. Two balls then move half a metre together,
with Undo and Redo before Save and Go. Every collider bottom is checked against
the loaded terrain triangles, including after the move and after reopen.

```sh
python tools/core/design_yard.py SACK --fixture .scratch/y4 --out .scratch/design-view-step-four-yard
```

The fixture keeps its game, generated inspector and ordinary replay build in
scratch. Source templates are in `tools/core/design-yard*.blood.in`.

The native witness passes all eight placements, the group nudge and Undo/Redo,
Save, nine bottom checks, reopen and three live effects. After Go it advances
and renders 40 frames, lending the actual terrain and effects before each one.
The stopped picture shows both balls selected with one group handle. The
ordinary build replays the arrangement from the original asset to the exact
same dump and world shape, restores the inspector snapshot to that same dump,
and renders another 24 ordinary frames. Snapshot comparison gives both hosts
the same viewport: display size is deliberately not restored from game state.
The standalone game's one startup test passes too.

The initial native picture exposed an existing false missing-effects warning:
`Plan.has` asks whether a pass makes a named resource, not whether a pass has
that name. The joined renderer fix recognizes both `scenery effects` and
`scenery quads`. The witness passes on base `805afdd5`, with an empty renderer
problem list, and its ordinary picture visibly contains three flames.

Artifacts include `yard-stopped.png`, `yard-playing.png`, `yard-ordinary.png`,
the reviewed and saved level, the recording, snapshot, world shape, and both
ordinary replay/restore dumps. No GPU particles are part of the snapshot;
streaming effects fill the new card again through the normal presentation path.

Blood 0.0.30 and retained build data are used. No desktop input, window or
speaker audio is used. GPU preparation and native pictures use the supplied
runner. The required fresh-new-game inspector proof passes on the joined base:
its inspector copy compiles, and its inspector and live-effect tests pass.
Affected package signatures, the API listings and the final diff check pass.
Full verification remains pending CI.
