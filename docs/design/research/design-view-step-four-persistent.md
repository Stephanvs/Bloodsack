# Design view, step four: keep building

One Place activation keeps the tool armed across clicks and kind changes.
Each kind remembers its own form values and explicit choices; a crate does not
inherit a coin's optional numbers. Optional values are available in a folded
section. Required values still need an explicit choice, including when a new
kind is selected while the tool is armed. The input path and the final authoring
path both check readiness, so an old panel state cannot bypass that choice.

Escape, lost focus, Go or Step ends placement. Go keeps the authored arrangement
and the form preferences but clears the active placement mode and pending Delete
confirmation. These preferences belong to the inspector, not to the world,
snapshots or recordings.

Shift-click and Shift-list selection toggle membership. Clicking a handle without
dragging has the same behavior; Shift does not cycle to a different thing behind
the hit. Shift-frame continues to add the framed group, without removing members
already selected. The last selected member can be removed without producing an
edit or advancing the game.

Blood 0.0.30 was used with retained build data. The ordinary inspector package
passes 97 tests. Eight focused form, readiness, toggle and group cases pass. The
actual generated suite passes 12 cases, including level batches and active-effect
owner retirement from the previous point. Its real placement case uses one Arm
for coins, a crate and a lift, remembers a coin's optional value of 17, keeps the
crate's default of 15, blocks an unchosen lift duration, then places it after the
choice and replays the arrangement after Go.

Six deliberate faults were caught: ending the tool after a click, ending it on
a kind change, forgetting the per-kind form, ignoring required choices, failing
to remove a Shift-selected member, and leaving placement armed after Go. Every
mutated source is restored in `finally`.

```sh
blood build sack_tool.main --dev -o .scratch/sack-persistent.exe
# Supply the approved runner through BLOODSACK_CARD_RUNNER.
python tools/core/design_persistent.py .scratch/sack-persistent.exe --mutations
python tools/core/prove.py .scratch/sack-persistent.exe inspector
```

No desktop input or speaker audio was used. GPU preparation used the supplied
runner. These are correctness results, with no timing claim. Full verification
remains pending CI.
