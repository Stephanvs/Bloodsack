# Design view, step four: stopped cameras and shorter forms

The inspector keeps a separate camera for each player view while the game is
stopped. MMB or Space with a left drag pans. The wheel zooms toward the pointer:
its world point remains under the same pixel in 2D and on the target plane in
3D. RMB looks around in 3D, and WASD flies. F centers the selected transform.
Go restores the game's cameras. Typing, panel input and lost focus keep their
usual ownership; a camera drag keeps its release even outside its player view.

These cameras live in `Inspector`, and change only the returned scene. They
never enter the game world, context, edit queue, saved shape or recordings. The
session regression compares complete snapshot bytes before and after navigation,
then checks that Go restores the original eye and no navigation presses or wheel
events enter the recording.

Component sections after the first begin folded. Their headers open them, and a
field being edited stays visible. System activity summaries stay visible even
when a component's fields are folded. Unchanged level-file controls begin folded;
changes open them for review. Inactive kind cards show their names without their
long comments. Section choices stay in the inspector alone. F1 still hides the
panel and F6 moves it to the other edge.

This point also keeps the horizontal placement grid in 3D. Terrain and box-top
hits snap X and Z first, then sample the surface there without rounding its Y.
Box side hits remain the ray hit so snapping cannot move through the wall. Alt
retains the bare ray hit. A grid point over a terrain hole has no surface.

Blood 0.0.30 was used with retained build data. Focused tests cover pointer-anchor
zoom in 2D and 3D, pan, look, flight, focus, complete snapshot equality, recorded
input isolation, Go, typing, panel ownership, lost focus and a second player
view. The generated terrain suite passes seven tests, including X/Z snapping,
true slope height and Alt. Deliberately disabling camera painting or pointer
anchoring fails its intended assertion; both faults were caught and restored.

The effects and terrain proofs were also prepared from separate empty folders
after the repository-proof boundary was added. Optional test fixtures are copied
only for the repository's marked proof games, and those games explicitly receive
their optional packages. Ordinary game copies retain only the packages they use.

| Check | Result |
|---|---|
| Ordinary inspector package | 91 passed |
| Final camera and panel regressions, after retaining activity summaries | 17 passed |
| Effects from an empty proof folder | 31 passed, replay and bidirectional snapshots passed |
| Terrain and grid from an empty proof folder | 7 passed |
| Disabled camera painting and pointer anchoring | Both caught |
| `python tools/core/prove.py SACK inspector` | New game copy checked; copied inspector and live-effect suites passed |

The new-game proof caught folded system activity summaries that the unmeasured
ordinary suite did not show. Those summaries now stay visible. The final focused
run and new-game proof include that correction and standalone WASD flight.

No desktop input or speaker audio was used. GPU preparation used the supplied
runner. These are correctness results, with no timing claim. Full verification
remains pending CI.
