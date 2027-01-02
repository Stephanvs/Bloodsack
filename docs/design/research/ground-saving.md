# Durable paged ground

Part B adds desktop overlays to [atomic in-memory strokes](ground-edits.md).
Browser transactions are Part C. The ordinary `GroundStream.open` and `with` send no storage requests.
Only `open_saved(path, slot)` or `with_saved` opts into this store.

## Author calls

Keep the existing follow and fixed-step calls. Brushes apply in memory without waiting for storage.
`edit_status(ticket).Done` means applied; `save_status(ticket).Saved` means durable. The ticket
query has the existing bounded result window. `saved()` asks whether the complete source is saved.

Call `flush()` once for Save and quit, continue updating/following, and leave when `saved()` is
true. The call is nonblocking. A failure names its cause in `save_problem()` and `problems()`;
accepted dirty pages stay pinned. Another `flush()` retries the identical immutable transaction
first, even if its head was committed and only the acknowledgement was lost. Later strokes still
apply while the retry waits, subject to the same explicit memory and dirty-page reservations.

There is one outstanding write per source. When dirty, a group starts every 30 update frames,
or immediately for flush. Its root represents the world after a complete prefix of strokes;
each dirty page appears once in its newest version. Further strokes modify live pages while
the worker owns immutable captured cores. An acknowledgement cleans only matching captured
key/checksum pairs. A crash loses strokes after the last durable head, usually less than a
second of digging at ordinary frame rates plus the store's delay. This is not a wall-clock deadline.

`copy_saved("slot-2")` copies the current durable world to an empty slot. `delete_saved()` waits
for reads/writes to finish, then resets the source to its original asset. Both are asynchronous;
poll `saved()` and `save_problem()`. New strokes are refused while deletion is pending.

## Canonical data and atomic publication

A durable core is exactly 181,316 bytes: its checked header, 129 by 129 shared heights and
128 by 128 owned hole/material cells. It contains no halo. Coarse cores cache the existing
checked parent reduction. A reload combines the immutable asset page with at most nine
canonical neighbour cores, regenerates every halo and checks the complete page checksum,
bounds and error against its manifest. The test oracle compares every resulting wire byte.

An immutable root contains a source-index checksum, stroke-prefix sequence and sorted page
entries naming canonical object checksums plus complete-page identities/bounds. It has at most
21,845 entries and 873,840 bytes. Root names checksum their complete bytes. Shared objects
are immutable; reusing a name with different bytes is refused.

Desktop writes, in order:

1. A durable inventory records ownership before any new object can appear.
2. Canonical objects and the immutable root are written with `Fs.write`, which flushes file
   data, atomically replaces its target and syncs the containing directory.
3. One small durable head record publishes the complete group. A compare-and-swap token
   rejects another run's head or an obsolete write. Retrying an already published root is idempotent.
4. Collection removes only inventory-owned, unreachable objects/roots, then syncs the inventory.
   A failed collection remains a named retryable failure, even when the new head is already durable.

Atomic rename without durability is insufficient: substituting `Fs.write_atomic` makes the
power-cut test fail. The old or new head and all of its referenced pages must survive together.
Per-slot nonblocking file locks refuse concurrent writers. Resolved slot paths must remain their
own folder under the game's save root; redirected slots and oversized/symlinked objects are refused.
Slots use portable lowercase names; Windows device names are refused too.

## Bounds and checkpoints

The source's existing `limit` includes dirty versions, root metadata, packet copies, host scratch,
page replies, reconstruction and checkpoint scratch. There are at most 64 dirty page keys,
one pending commit and four bounded page reads. A pending group and newer dirty versions are
reserved separately. Exhaustion refuses the whole next stroke by name and retains accepted edits.
The desktop admits at most eight store jobs and 32 MiB of request/reply reservations across all
sources. The worker visits one manifest/object at a time; it does not load a whole explored world.

`GroundSaveOptions.history_bytes` is zero for the host default, or 1 MiB through 16 GiB.
Desktop defaults to 64 MiB. The allowance includes retained roots/objects and bounded metadata;
one new group and an atomic replacement's temporary file can exist beside it while committing.
There are at most 64 retained roots. Oldest unprotected roots go first. The present head, its
predecessor and one explicitly held run root are protected. If those alone do not fit, saving
refuses before advancing the head and names the option to raise. Cleanup uses the source's
inventory, never a directory-wide deletion or another slot's files.

An opened source's saved state names its exact immutable root, bounded resident simulation pages,
dirty keys, generations and pending packet. Restore first cancels obsolete request identities
and verifies that exact root. A cold checkpoint still selects its first root when it opens.
Store-request generations come from live Files state outside snapshots, so an older branch's
late or duplicate reply cannot enter the restored source. A root that expired refuses by name and says to raise history_bytes
before keeping older checkpoints. Later heads cannot silently replace an older snapshot's world.
An oversized complete source checkpoint is refused before encoding its payload copies.

`hold_saved()` protects the current durable root for one kept run. Pause editing, flush, wait for
saved(), request the hold, wait for its acknowledgement, then call `save.keep_run`. Replacing the
hold releases its predecessor. Automatic `keep_run` and browser checkpoint paths do not yet
request this hold themselves; their unheld roots have the same expiry limit as manual checkpoints.

Store packets/replies use normal frame file exchange and checksum-bearing request names.
Recordings embed bounded overlay reply bytes and failures; replay needs no storage host or later
disk state. Ordinary asset recordings retain their existing checksum/file lookup. The snapshot
envelope and ordinary FileWant shape/bytes stay unchanged; the owning GroundStream saves its
own transaction. GroundStream shape 6 refuses earlier source shapes before loading.

## Evidence

The focused CPU suite passes 53 of 53 checks: 14 persistence checks and 39 existing edit,
selection, residency and reduction regressions. Persistence includes real desktop packets/slot copying,
power cuts before/after every mutating write edge, protected bounded history, canonical fine/coarse
halo bytes, twenty strokes during a stalled write, stale cleaning acknowledgements, a stopped
store reaching its dirty bound, failures/retry, lost acknowledgements, old/expired roots and a
complete recorded-input replay with storage removed. Cold checkpoints and obsolete live replies
are checked too. The replay's final snapshot bytes match.

Four deliberate faults each fail a behaviour test: unsynced atomic replacement, an older
acknowledgement clearing newer dirty pages, reconstruction omitting neighbouring cores, and
reusing an old live request generation after restore. Each was restored byte for byte.
The built tool's `check --quick engine/assets engine/worlds engine/ground engine/phys3` passes:
all code compiles and none of these four packages without a game reads a clock or performance counter.
No window, speakers or graphics-card timing was used.

The final no-save release comparison uses Blood 0.0.30, four runs per version in ABBA BAAB order,
8,192 warmup steps and 65,536 measured complete steps per run, with one resting body. Its source
is `74b255f75305dad41daa62ddfdbccb1e5ffd571dc514a85bff8a5847bb3a02e2`; the Part A binary is
`f152414c27e5e1f8bc1bd4a33347652a83cd3728cf1f7b09410513e2c9cfce6c`.
Median of run medians is **10.1 microseconds before, 10.4 after**, a measured 0.3 microsecond
difference. Run medians span 9.9 to 10.9 before and 9.7 to 11.0 after. Earlier comparisons and the
one lazy-layout attempt are retained in the [raw runs](ground-saving.json); no zero-cost timing
claim is made. The coordinator accepted reporting this difference after that single attempt.
Both versions retain exactly 1,223,512 source bytes, identical source/body identities, zero
diagnostics and the same 131,072 allocations (the existing two per update). The ordinary source
retains its old layout and allocates no save workspace or storage jobs.

Full verification belongs to CI and remains pending. Browser storage, automatic kept-run holds,
and general storage-latency or throughput guarantees are not claimed by Part B.
