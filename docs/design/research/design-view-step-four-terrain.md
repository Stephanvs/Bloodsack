# Design view, step four: placement on loaded ground

A stopped 3D placement now compares model hits with loaded ordinary terrain and
the loaded paged presentation field. Ordinary terrain uses its triangle ray and
passes through holes. Paged terrain samples its current drawing field, including
loaded ancestor fallback; it requests no pages and advances no clock. Component
terrain follows the transform on the same entity. An empty terrain store keeps
the old plane fallback. A hole or an unread explicit ground never invents a
floor at zero.

The new prop's lowest transformed mesh bound or primitive collider is brought
to the hit surface. This also applies to a model box used as a platform. Alt
keeps the bare hit point as the prop's origin. Mesh bounds respect rotation,
uniform scale and stretch, including mirrored axes. Primitive collider support
handles balls, capsules, boxes and their local offsets. Collider size follows
the physics contract and does not inherit picture scale. A model whose origin
is at its feet needs no offset. Hull and mesh collider handles without a model
have no readable bounds here; the tool leaves their origin at the hit point.
Mesh bounds are conservative for models rotated away from their upright axis.

Horizontal arrow nudges and duplication preserve height above the terrain.
Moving from known ground into a hole or unread area refuses with an Alt hint;
Alt keeps the original height. Vertical edits and explicit numeric values keep
their existing meaning. Three-dimensional surface hits retain their true height
instead of rounding it to the placement grid. Two-dimensional placement keeps
its grid behavior.

The generated inspector alone contains the read-only surface bridge. Ordinary
world derives, terrain, snapshots and frame loops are unchanged. No author
registration is needed. The ordinary source-copy test checks that these files
remain byte-identical in a packed copy.

The session test begins with an empty file. This exposed a stale Build file list:
the site count stayed zero when the file finished loading. A lightweight file
revision query now invalidates that cache without rebuilding the kind form on
every frame.

Blood 0.0.30 was used with retained build data. No desktop input or speaker audio
was used. GPU preparation went through the supplied runner. The generated suite
checks a hill, slope, hole, transformed terrain, box hit, centered ball,
foot-origin model, loaded paged ground, unchanged paged snapshots, and real Add,
Duplicate, arrow nudge, Alt, Undo/Redo and recorded replay. Six generated tests
pass. The ordinary inspector package and copy regression pass all 88 tests
(86 executed, two compiler-cached). Deliberately disabling terrain hits, prop
support or clearance each fails its intended assertion; all three faults were
caught. The helper restores each source in `finally`.

```sh
blood build sack_tool.main --dev -o .scratch/sack-terrain.exe
# Supply the approved runner through BLOODSACK_CARD_RUNNER.
python tools/core/design_terrain.py .scratch/sack-terrain.exe --mutations
```

Full verification remains pending CI. These are correctness results, with no
timing claim.
