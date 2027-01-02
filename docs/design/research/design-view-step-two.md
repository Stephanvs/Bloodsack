# Keeping a moved placement, step two

Implemented with Blood 0.0.30, following [the approved design](../design-view.md).
Step three remains separate: no Add, Delete, adoption or structural recording change.

Run `sack run --inspect`, Stop and choose a thing. Move, Turn and supported Scale
have handles and typed fields. Idle numbers show at most three decimals, turns
use degrees, and copied component values retain their exact floats. Three
typed pose fields apply as one undoable change. Invalid text remains visible
until Apply or Discard. Go and Step keep accepted edits as recorded input.

3D turning uses the existing field-edit format with four finite quaternion
components. The shared codec preserves those components; authoring controls
normalize the rotations they create. Uniform 3D scale and 2D Sprite picture
scale leave collider dimensions alone. Child edits also change local offsets,
so carrying the child on the next step preserves the authored pose.

## Source and file changes

Only the generated inspector copy retains original level text, its revision,
syntax-node ranges, instance path, parent basis and kind defaults. It uses the
existing resource-inspection interface. `worlds.open_file` authorizes its asset
path; inline `worlds.open`, including a diagnostic `.level` filename, does not.
The original parser, world and platform sources remain unchanged in a game.

The source panel offers Review changes, Save level, Save copy and Reload and
restart. Copy level file copies the complete patched document. A code-made
thing still offers Copy code. Repeated kinds are identified by their source
placement, rather than inferred from their components.

The writer patches only explicitly edited pose fields. Existing numeric lists
retain their delimiters, comments and spacing; unchanged numeric tokens retain
their spelling. Missing fields are inserted into the placement. Prefab-child
edits write instance overrides, preserving the shared definition. Kind defaults
are removed before calculating level pose values. Sprite scale uses the actual
declared component field name. No simulation-only change becomes a source edit.

Review shows old and new lines with context. It never supplies writer bytes.
A new edit invalidates review. Save sends the exact expected original and exact
patched bytes to a generated host adapter. The host checks an asset-relative
`.level` path and resolved containment, opens an existing file without following
a replacement link, locks it, and rechecks file identity and contents before an
atomic replacement. A missing original is never created. Failure retains the
draft. Save copy writes a separately numbered file in the recording folder.

Undo after Save changes the draft and leaves disk alone. Reload reads the file,
discards that file's unsaved edits and starts new game/recording history. It
refuses to discard changes in another level implicitly. Back never rewinds disk;
historical source after a disk save stays temporary until restart.

Source metadata is marked `@sack.Saved(skip: ...)`. Inspector and ordinary builds
therefore have the same world shape and snapshot layout. Back keeps cloned
metadata in memory. A restored snapshot without metadata can play normally;
source saving becomes available again when the game reloads its level.

## End-to-end evidence

`python tools/core/design_save.py SACK` creates an isolated project with `sack
new` and `sack add`, retaining the package manifests they generate. Build data is
reused. The native witness opens no window and plays no audio. It proves:

- Hopper's real coin moves from `(8.5, 3.5)` to `(9, 3.5)` in a stopped preview,
  without a tick or a mutation to the live world. Save is refused before review.
- The review contains one removed and one added coin line. Native Save changes
  exactly those bytes; `git diff --no-index --numstat` reports `1` added and `1`
  removed line. Reload starts at frame zero and the restarted coin is at `(9, 3.5)`.
- Undo after Save is dirty while disk stays saved; Redo is clean again.
- A real Windows read-only file and a file changed externally are preserved.
  The conflict retains the edited pose and Save copy exports its complete draft.
- Two things in separate levels are reviewed and saved separately, then both
  reopen at their changed positions. A sibling, comments, odd spacing and CRLF
  bytes remain exact.
- An ordinary Hopper executable accepts the inspector recording using the exact
  original recorded asset bytes and ends with an identical state dump. It also
  accepts the inspector snapshot and restores matching world state and time.
  Snapshot restore deliberately retains the current host state, as usual.

The proof writes `before.level`, `after.level`, `review.diff`, a machine-readable
result and the recording/snapshot interoperability artifacts to its output
folder. It preserves those artifacts and its build data for inspection.

## Focused checks

- The workspace signature check passes. Full verification remains pending CI.
- The inspector package passes 81 cases, with 79 executed and 2 cached. The added
  review-boundary regression then passes with the four source-review cases.
- Eleven copy-generator cases pass, including source-template isolation and
  the generated platform startup adapter.
- Fifteen generated source and native host cases pass, including comments inside
  coordinate lists, multiple missing fields, defaults, prefab instances, local
  children, picture scale, diagnostic filenames and filesystem guards.
- The four shared field-codec cases pass, including finite quaternion components
  and rejected invalid input.
- Five isolated intentional breaks fail at their expected assertions, with zero
  compiler refusals: coordinate-byte replacement, one new placement block,
  external-original protection, review-before-Save and metadata shape exclusion.
- After rebasing onto the joined branch, a fresh generated inspector copy passes
  its check, inspector tests and live-effect tests. The saved-placement and
  ordinary-replay witness passes again with the rebased generator.

`python tools/core/design_view.py SACK` generates native 1600 by 900 offscreen
captures: Hopper's reviewed source diff, the guide yard with a 3D Turn ring and
readable degrees, and Scale through two stacked player views. They use the normal
Direct3D 12 renderer and the real inspector UI, without desktop input or audio.

## Ordinary game size

One ordinary native `--dev` 3D starter was built before and after replacing only
`engine/sack/fields.blood`. Game, other engine sources, compiler, flags and build
data stayed the same. PE sizes were read once for each executable; this is a
size comparison, with no timing claim. The measured codec change was
`f79409f2c7539b0db3f2b8f0ae486f44ae5b29bcac0e0c6c50853924296f97e5`
before its rebase. Its field-codec source blob is identical to the final codec
commit `994c68e13c1159d3d7b08eadc76598bcb7968497fda76115e4ac0ae194e92e5c`.

| Bytes | Before | After | Change |
|---|---:|---:|---:|
| Executable | 16,022,016 | 16,021,504 | -512 |
| `.text`, virtual | 11,212,500 | 11,212,244 | -256 |
| `.text`, raw | 11,212,800 | 11,212,288 | -512 |

No growth was measured. All source tracking, controls and file adapters remain
in the inspector copy. The shared quaternion codec is the only ordinary-game
code change in this step.

## Limits

Automatic external-level detection and automatic merging are not included.
Source Save is for loaded file placements with supported engine transforms;
inline levels, custom transforms, distant origins and unnamed internal prefab
paths retain copying with an explanation. Terrain and tile painting, collider
resizing, changing shared prefab definitions, sleeping streamed regions,
reparenting and undo across resumed sessions remain outside this step.
