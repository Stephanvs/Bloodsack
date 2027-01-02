# Sculpting paged ground in the stopped game
agreed in outline, not scheduled

Outline B, 2 January 2027, against `swarm/joined` at
`1d63a02cbc91ff63e98df375cd0b9464baa794985f111af4ca4e0e33f0cd9652`.
The coordinator agreed questions 1, 4 and 5 in outline. Questions 2 and 3 remain
with the paged-ground owner for when this work is needed. This document adds no
public call, wire format, host request or saved shape. B is not scheduled.

[Ordinary sculpting A](design-view-ordinary-sculpt.md) supplies the five brushes,
stopped preview, final sample packets, one Undo per drag and guarded Review/Save.
[World pages](../world-pages.md), [atomic gameplay edits](ground-edits.md) and
[durable gameplay storage](ground-saving.md) remain the paged contracts. Their
implemented limits take precedence over the older estimates retained in the plan.

## The author-facing change

Propose one optional binding on the existing constructors:

```blood
// Proposed, not implemented:
let land = worlds.GroundStream.open("valley/land.ground-index", edits: "valley/land.edits")
```

`with`, `open_saved` and `with_saved` would accept the same binding. Existing `follow`, `stand_on_pages` and
`ground.show` calls remain. A missing edits asset means the immutable base; an
unreadable, malformed or changed-base asset refuses readiness. The loader must
settle the binding before either collision or drawing adopts its source pages.

Shape ground offers the same Raise, Lower, Flatten, Smooth and Material tools.
Radius and Raise/Lower strength use world metres, with the existing supported
transform conversion. Final local heights use A's 0.0001-metre rounding and
exact-base restoration. Paint keeps the existing four eight-bit weights.
Holes remain gameplay operations in B; no new authoring brush is proposed.

For the first B delivery, propose sculpting only streams opened without a saved
gameplay slot. `open_saved`/`with_saved` may load authored assets for play, but
Shape ground names the active slot and asks for a fresh unsaved authoring run.
This avoids changing a durable slot's base beneath accepted player edits.
Supporting authoring in a live saved slot needs an explicit later migration
decision, not an implicit conversion or a call to `delete_saved`.

## What goes in Git

Keep authored text and gameplay storage separate. Propose a paged text header
with the original base asset path, its exact index checksum, dimensions, spacing and material rules.
Sorted records name final global fine-grid heights and owned cell weights.
Comments and unchanged records survive. Returning to the original base removes
the record. A shared vertex appears once by its global coordinate; decoding
uses the page owner's existing boundary rule, including the outermost edge.

The text also names a checksum-addressed generated `.ground-index`, together
with a digest of the semantic edit records, excluding comments and the generated
reference. This is a new immutable asset
revision beside the base index in the existing page format, not a gameplay save root. Unchanged page
entries reuse their existing files. Changed fine pages, halos, parents, bounds
and errors are rebuilt with the checked `assets` builders. Full wire pages are
187,008 bytes; a complete index is at most 699,104 bytes for 21,845 entries.
Neither quantity changes in B.

Ordinary games read and check the small text/index binding, then stream the
generated index with the normal reader. They do not reconstruct an explored
world from a text overlay on startup. A missing generated revision or mismatched
semantic digest names a rebuild command and refuses before publication. Propose
`sack terrain --edits PATH` as that bounded offline rebuild operation; its exact
command syntax and text header remain agreement questions.

Text edits therefore have a supported manual path: change records, rebuild,
review the text and generated index, then run. Changing comments alone needs
no rebuild. Packing includes the referenced immutable revision and pages.
The tool must not regenerate or overwrite the original base index.

## Save publishes one author asset

Review shows height/material counts and bounds by fine page and the complete
text difference. Save captures the exact draft revision and original text bytes.
A worker builds from the immutable authored base plus this draft alone, reading
bounded windows and writing immutable output. Runtime craters are never builder
input. Parent construction borrows at most the existing sixteen child pages.
Canonical reconstruction may reuse the 181,316-byte core and at most nine-neighbour
logic as pure builders; it must not invoke a saved slot or change its formats.

Write and validate all referenced immutable pages and the generated index first.
Recheck the original base-index identity before publication. Only then compare
and atomically replace the text asset, using A's source lock
and exact-byte conflict check; first Save creates it exclusively. The text is
the sole mutable publication point. Failure before its replacement keeps the
old whole authored revision. A crash or refused comparison may leave unused
immutable files, which are retained; B adds no collection policy.

Save completion belongs to the captured draft revision. A newer draft is not
marked saved by an older reply. External changes retain both the draft and the
external file, with Reload as the explicit recovery. The host resolves every
input/output beneath assets and checks lengths before reading a complete body.
The authoring transaction and its scratch count separately from gameplay store
requests. Exact request bounds must be agreed before adding a host operation.

## Stopped preview without a game step

The public gameplay queue keeps its current boundary: `edit` only queues;
`stand_on_pages` or fixed-step `finish_edits` commits. Polling remains read-only.
The inspector must not call `fixed_update`, advance a tick, drain that queue or
start its save worker to make a brush visible.

Propose extracting the existing reservation, final-sample staging, parent
reduction and atomic replacement logic into a private builder shared by the
gameplay commit and an explicit authored-preview transaction. The gameplay path
continues to supply its FIFO brush input. The preview supplies already rounded
final values, an expected source/authored revision and expected chunk marks.
This is not a public immediate form of `GroundStream.edit`.

Before a dab, reserve every affected fine page, shared vertex, smoothing halo,
parent dependency, old/new payload, reduction, upload and collision refresh.
Smooth reads an immutable input for that dab. A coarse visible parent never
answers a missing fine sample. Stopped page exchange may request and receive
recorded file replies; an unavailable footprint displays its keys and cannot
apply pressure later at an obsolete pointer position.

Propose cancelling an in-progress drag back to its starting preview when a
required read fails or its complete reservation cannot fit. Earlier completed
drags remain. This keeps one accepted drag, one packet and one Undo. The rings
show readiness separately from the visible coarse surface. Lost focus, Escape
and a changed source revision cancel the in-progress drag too.

Each accepted preview publication updates geometry/material identities, bounds,
parents, collision and history together. Paint preserves collision identity.
GPU payloads and mapping wait for their existing fence and publish together;
old complete pictures remain visible while waiting. The stopped collision hook
refreshes the held world without running the solver or the queue-commit part of
`stand_on_pages`. Stopped file exchange must likewise avoid invoking the game's
update hook or its gameplay save worker. Existing distant-shadow
rounds and their documented error limitations remain; B makes no new shadow
quality guarantee.

## Gameplay changes, Go and old runs

Compare current runtime geometry and paint marks with the authored baseline for
the candidate 32-cell chunks and their sampling halo. Obtain both checked page
versions under the same reservation when needed. This comparison uses immutable
page identities and bounded temporary chunks, not a growing map of every visited
chunk. An unread comparison waits; a conflict names its chunk and refuses.
Never subtract a crater from an authored result or copy a runtime core into Save.

Go applies the guarded final authored packets to the paused branch. Play's
accepted craters, pending gameplay tickets and unrelated state remain. The live
branch keeps its exact original asset identity plus accepted authored packets;
Save does not silently reopen it from a new on-disk head. Reload and restart
opens the newly published authored asset without the old run's craters/history.

Gameplay saved slots bind to the effective authored index checksum. Changing
that authored revision makes an old slot refuse by source identity. Keep the
old immutable authored revision to reopen that slot, or explicitly choose a new
slot with the new authored base. B neither migrates nor deletes old slots.

Packets, recordings and checkpoints name exact source and authored revisions,
not a mutable latest path. Replay includes required bounded file replies and
final values. Restore requests the old immutable authored pages; it must never
read a later text head into that checkpoint. Retain the current snapshot rule:
source text and Save authority are unavailable until Reload and restart.

## Bounds to preserve and prove

Keep the 384 source slots, configured source memory limit (384 MiB by default),
four page reads, 64-ticket FIFO/result window, 128 page-brush applications and
64 distinct replacement pages per accepted gameplay call. Preview must share
the source's admission account, including held/live page copies, pins, parents,
Undo, packets, host bodies, builder scratch, fenced GPU lifetimes and checkpoint
encoding. Copy-on-write memory is charged when retained or copied, not treated
as a free second cache. Games without a binding or sculpting allocate no new
editor state and send no new requests.

Propose A's 65,536 changed samples, 65,536 moves and 8 MiB final packet per
gesture, plus at most 64 distinct replacement pages across its whole drag.
Keep the 16 MiB text/1,048,576-record bound initially. Undo history and all staged
author revisions need an explicit byte reservation and refusal; evicting an
unsaved authored page is forbidden. Long authoring sessions may require Save
and Reload to free the bounded draft. Saved gameplay's 64 dirty pages, one
pending commit, immutable roots and history policy remain unchanged.

Before implementation, add a reservation table for these additional retained
bytes against the existing worst collision/drawing set. Refuse an unavailable
brush footprint before allocation; do not raise defaults to hide the cost.

Some existing bounds already rule out promising a 64-page drag everywhere:

| Reservation example | Bytes |
|---|---:|
| Default source limit | 402,653,184 |
| Complete terrain admission in the retained rough walking proof | 386,344,904 |
| Remaining room at that recorded peak | 16,308,280 |
| Existing 64-page CPU edit stage, `(2 * 64 + 20) * 187008 + 32768` | 27,709,952 |
| One maximum final authored packet, additional to page staging | 8,388,608 |

These are existing reservation arithmetic and a historical proof peak, not a
measurement of B. They exclude additional Undo, text, host and preview lifetimes.
Even the existing largest stage exceeds that remaining room. B must compute
its complete reservation against the current set, evict only optional clean
pages when legal, and refuse a brush that still cannot fit. A small successful
brush at the default limit and a named whole-gesture refusal under maximum
pins are both acceptance cases; a 64-page transaction is a ceiling, not a
guaranteed available footprint.

Proof should compare B with A on interiors, page edges, four-page corners and
outer borders: final bits, text, rounding, Undo/Redo, normals, parents, bounds,
paint-only collision, stopped rays/riders, pictures and history. Add delayed,
reordered, failed and oversized replies, busy GPU fences, runtime conflicts,
bounded long drags, stale Save replies, external text edits, partial writes and
old-source replay/restore. Deliberately break ownership, halo/parent update,
source guarding, runtime separation and final publication; each must fail an
executed behaviour assertion. Measure repeated complete stopped CPU frames and
peak admitted bytes, with cold/warm work separated. Full verification remains CI.

## Questions for the paged-ground owner

1. Is a text asset that atomically selects a new immutable ordinary page index
   the right author publication point? This keeps gameplay durable roots and
   their storage host unchanged. Agree the header/digests and rebuild command.
2. Which private builder boundary can accept guarded final samples while
   preserving gameplay's fixed-step-only queue? Confirm exact shared-vertex
   ownership and the complete halo/parent dependency set before extraction.
3. Can the complete preview, Undo and host-builder reservation fit the existing
   allowance? Agree concrete byte caps and whether B needs a smaller footprint
   than the existing 64-page transaction ceiling.
4. Is refusing Shape ground for an active saved slot acceptable for B, while
   still loading authored revisions in `open_saved` for play? A live-slot
   authoring policy must be agreed separately if it is required now.
5. Agree whole-drag cancellation on unavailable/failed dependencies, and the
   exact immutable authored identity retained by Go, recordings and snapshots.

The coordinator carries the remaining questions to the paged-ground owner when
this work is needed. No B code should start until the remaining choices are
agreed and the work is scheduled.
