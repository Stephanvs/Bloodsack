# Building a level in the running game

Step three implements the approved [design view](../design-view.md). The
newcomer exercise builds Hopper's next layout with inspector controls, saves it,
starts a fresh run, and replays the arrangement in an ordinary game executable.
The example's shipped level is unchanged; the resulting layout is a
[test fixture](../../../tools/core/fixtures/design-view-next.level).

## The authoring path

Build level lists the world's declared kinds with their own comments and a
search. Required values start with the loader's defaults, with a unit start for
required duration or size fields that would otherwise be zero, and remain marked until
the author chooses them. Click places on the grid under the pointer in 2D; in
3D it meets the nearest model bounds or the ground plane. Shift repeats.

Duplicate or Ctrl+D preserves authored fields, named links, and pending poses,
including an unsaved addition that was moved. New source follows the last of its
kind in that kind's spacing and line-ending style, otherwise EOF. Delete names
the subtree; choosing a prefab member deletes that instance together. Dangling
source references refuse the transaction. Undo restores components and links.
Adoption writes current writable values of the chosen kind, including custom
transform defaults, and warns that its code spawn still needs removing in code.

Three colored Turn rings choose the nearest axis at the pointer. An edge-on
ring remains clickable. Hidden selected model bounds show faintly through the
nearer model; this is a bounds approximation. Save run has one line.

## Hopper exercise

Run `python tools/core/design_build.py SACK` with Blood 0.0.30 and the native
Windows renderer. It retains its build data and writes evidence under
`.scratch/design-view-step-three-proof/`. The witness uses the same inspector
messages as its buttons, plus real pointer and modifier events. It changes no
source text or live game entities directly, opens no desktop window, and sends
no samples to a speaker.

The exercise adds five coins, two ledges and one spike by eight canvas clicks,
then duplicates two of the added coins with Ctrl+D. It removes the original two
spikes and moves three original coins using Position and Apply. Each deletion
also exercises Undo and Redo before the next change. Save writes the reviewed
file through the native host; a fresh run reads it again. The ordinary replay
uses the original asset bytes and ends in the same dump, with eight more living
entities and physics bodies. A second ordinary replay starts the saved level,
accepts player movement, and renders the playing picture.

- [Git diff of the level](design-view-step-three.diff)
- [Inspector with Build open](../../../.scratch/design-view-step-three-proof/hopper-build.png)
- [Ordinary game playing the saved level](../../../.scratch/design-view-step-three-proof/hopper-playing.png)

The scripted authoring sequence takes 46 button or canvas activations, seven
text edits, three Shift placement batches, three Escapes and two Ctrl+D chords.
This includes four Undo/Redo activations; one extra Build activation makes the
panel picture. Startup Enter, restart and the playing-picture movement are
separate. Field focus clicks and individual typed character events are not
measured: this is a control-driven witness, not a timed human usability trial.

The tool gets in the way when selecting several distant things: this exercise
switches to All and picks a row seven times. A new kind needs another Place on
grid activation, and there is no multi-selection. Required values need an
explicit choice. Adoption still needs a code edit to remove the original spawn.
The first exercise also found missing tile-set context in source validation;
the adapter now validates against the game's registered sets.

## Owned data and Undo

Arrangement version 1 carries entity identities, component stores and their
motion history, links and the level stage. It checks exact starting bytes and
shape, loads into a copy, runs part ownership checks and commits atomically.
Unrelated resources, context and host state stay live. Source metadata remains
in the inspector copy. Stopped-session Undo rebuilds from the retained world and
the previous edit queue, restoring outside resources as well as entity data.

| Kind of ownership | Result |
|---|---|
| Components, children and hierarchy links | Delete retires the subtree; retained Undo restores the actual links and names. |
| Named source references | Duplicate preserves them; deleting a referenced target refuses by name. |
| 2D bodies and walkers | Retired immediately without another physics step; replay and body-to-entity queries agree. |
| 3D bodies | Retired immediately; surviving ray-query ownership remains correct. |
| Playing sound sources | Owned voices end immediately and pending samples clear. A duplicate starts a distinct voice on the normal step; retained Undo restores both voices without aliasing. |
| Level name rows | Dead names disappear; retained Undo restores them. |
| Cached 3D terrain | Deletion refuses by name with file editing and restart as the alternative. |
| Streamed levels | Structural authoring refuses by name because sleeping rows are outside the active arrangement. |
| Unknown reflected resource ownership | A resource whose saved shape contains entity references needs a part hook; otherwise deletion refuses by resource name. |
| Games with a playing effect and `fx.Stage` | Add, Duplicate and Delete refuse by name and leave the effect state unchanged. |

## Open point: FX snapshots

The FX inspector saves extra `fx.Stage` and `Act` fields, so its full world shape
differs from an ordinary game's and an ordinary snapshot restore refuses that state.
Structural authoring in such a world is refused by name with "edit its level file
and restart" until that format is compatible; this step does not change FX snapshots.

## Checks

Focused runs use Blood 0.0.30 on Windows, at most two compiler or test jobs at a
time, with retained data. No full verification run was made; CI remains pending.

| Scope | Passing tests |
|---|---:|
| Inspector package | 84, plus 2 new required-value/pointer cases |
| Physics 2D package | 254 |
| Physics 3D package | 282 |
| Sound package | 175, plus the distinct-voice duplicate case |
| Worlds package | 102 |
| Sack arrangement/resource cases | 6 |
| Generated arrangement source cases | 9 |
| Generated existing source-save cases | 12 |
| Generated native level-file host | 3 |
| Generated live Effects editor | 7 |
| Placement-copy generator | 4 |
| Effect-copy generator | 2 |

`design_build_mutations.py GENERATED_INSPECTOR` intentionally breaks the starting
world guard, body retirement, nearest-ring selection, unsaved duplicate pose and
automatic adapter injection. Each fault fails its intended assertion without a
compiler refusal. The first ring mutation survived the old test; overlapping
ring clicks were added and now catch it. Sources are restored in `finally`.

The rebased workspace signature check passes. The API lists are regenerated. The API reader now recognizes qualified
attributes, preserving comments above `@sack.Part` and `@sack.World`. The frame
pass-owner audit and guide-marker check pass.

## Ordinary game size

`design_build_size.py BASE SCRATCH_WORKSPACE` rebuilds both sides in one retained
ordinary starter, using the same game, unchanged sources, compiler and `--dev`
flags. Only this step's ordinary files differ. Each executable is measured once
from its PE headers; this is a size comparison with no timing claim.

| Bytes | Before | After | Change |
|---|---:|---:|---:|
| Executable | 16,023,040 | 16,025,600 | +2,560 |
| `.text`, virtual | 11,213,780 | 11,215,636 | +1,856 |
| `.text`, raw | 11,213,824 | 11,215,872 | +2,048 |

The before source is `dce4c963`; the arrangement boundary is `22345124`. File-level
worlds accept arrangements through their existing resource-inspection method.
Other worlds omit the decoder and generated arrangement bodies unless they opt
in with `@sack.World(arrangements: true)`. The measured unused starter grows by
0.016 percent in executable size; no authoring UI or source identities enter it.

Terrain or tile painting, shared prefab-definition editing, deleting only an
internal prefab child, reparenting, arbitrary code rewriting and Undo across
resumed sessions remain outside this step.
