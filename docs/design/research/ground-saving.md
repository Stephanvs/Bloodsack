# Durable paged ground

Part B adds desktop overlays to [atomic in-memory strokes](ground-edits.md), and Part C adds
browser transactions through the same author calls. The ordinary `GroundStream.open` and `with` send no storage requests.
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

## Browser transactions

The host loads `overlays.mjs` and starts its module worker only on the first saved-ground
request. Ordinary games open no ground database, start no worker and download neither new module.
The shared host script grows by 2,469 bytes, 693 with Node's default gzip, against Part B's
`e89a23c747362fca3ee9d59a969f2d921d94a4458c5005d85791077c990e7e19`.
The two lazy modules total 19,150 raw bytes (6,653 when each is gzipped separately).

Message 21 carries a binary packet and its reply reservation. The host copies Wasm's borrowed
bytes before awaiting the import, then transfers ownership to the worker. Requests keep the
desktop's eight-job and 32 MiB request/reply bounds, and their reservation lasts until delivery.
An identical pending request does not start twice. Graphics recovery neither cancels the worker
nor discards its reply; its lifetime belongs to the game, rather than a graphics-device generation.
All 64-bit bindings, roots, objects, sequences and tokens remain BigInts or decimal strings.
Native-generated bytes above JavaScript's safe integer limit are the protocol oracle.

Each operation uses one IndexedDB transaction. A commit writes canonical objects, its immutable
root, the head, ownership inventory and collection changes together. A failed operation aborts
the transaction, including failure after the head's put request succeeded. Success is reported
only at transaction completion. Writes request `durability: 'strict'`; this proof covers the
browser transaction boundary, not a physical power cut or browser eviction. History defaults
to 16 MiB and retains the same current, previous and explicitly held roots as desktop.

The database identity includes the page path and game name; slots remain separate inside it.
Two tabs serialize writes at IndexedDB and compare the latest head token in their transaction.
A stale writer refuses with an instruction to reopen the slot. Reading latest sees the newer
whole root, and exact-root reads cannot fetch objects belonging to a later group. An already
published identical commit is safe to retry without publishing a second head.

Unavailable or blocked storage and full quota have named messages; accepted edits remain in
memory and source limits still bound further digging. A database's version change or deletion
closes its live connection and refuses later requests until reload, rather than silently making
an empty store. A refused blocked open closes a late connection. The worker reports when
`navigator.storage.persisted()` says there is no permanent-storage grant. It does not try to
identify private browsing or ask for a storage grant. Private windows discard their storage
on close; clearing site data also removes it.

Losing focus asks a saved source to flush at its next ordinary follow. Before pagehide's
checkpoint, the browser delivers ready replies and invokes one zero-time unfocused update,
then sends its file requests. It opens no graphics service and emits no sound. This is best
effort: a closing page may terminate its worker before commit. Durable Save and quit still
means `flush()` and continued updating until `saved()`. Automatic checkpoint/run keeping does
not acquire the explicit root hold described above; a safe handoff between run storage and
ground storage needs a separate design, including what happens if either transaction fails.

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

Part C adds 32 passing JavaScript checks across store codec, host, lifecycle, files and saves,
and 30 focused Blood checks: 12 browser-bridge, seven saved-ground and 11 web-packer checks.
Its implementation is `dc8510f5a6455d377e614485111e0c0f4fc2330c4fcc24cf99e810a9d09b4aa9`;
the [browser results](ground-saving-browser.json) retain commands, counts and interrupted roots.
The real browser proof covers native wire bytes, one-transaction publication, injected quota
rollback, abort after head put, object reads, exact old roots, retry, stale connections, copying,
deletion and bounded history. A production module worker performs the same commit.

Two actual tabs first read token 1; one publishes group 2, the stale writer refuses, then reads
group 2 at token 2. A proof-only worker keeps an actual transaction alive while its owning page
is closed, once before head put and once after head put but before completion. The surviving
tab reads group 2 with both original page bodies; group 9's two objects and manifest are absent.
A real incognito profile also commits through the production worker and reports its lack of
a permanent-storage grant. A page without saved ground records zero workers, zero database
opens and zero overlay module downloads. No game, renderer or sound device is opened by these
proof pages. Injected quota and blocked-storage errors are explicit, not claims that a browser
profile's entire real quota was filled or its settings were changed.

Four Part C faults are detected and restored byte for byte: omitting transaction abort,
omitting the stale-writer comparison, keeping borrowed Wasm request bytes, and omitting the
focus-triggered flush. The final transaction proof and relevant tests pass after restoration.
The repeatable proof page is `node tools/web/overlay-server.mjs`; in its printed page, run
`await proof.prove()` and `await proof.cleanup()`. Two pages with the same `?proof=` use
`setup()`, `read()`, `write(n, token)` and `stale(n, token)` for concurrent-tab checks.
`cut('beforeHead')` or `cut('beforeComplete')` pauses the writer's transaction; close that page
and call `audit(2)` in its surviving reader. `privateWorker()` checks the real private-profile
worker and notice. `/idle` exposes its counts in `idle`. Cleanup deletes only these named proof
databases, and typing `stop` ends the loopback server.

Full verification belongs to CI and remains pending. Automatic kept-run holds, browser
power-cut survival, eviction protection and storage-latency or throughput guarantees are not claimed.
