# Square tile streams: reading, drawing and making pages

Delivery one, 2027-01-02. Source measured: `817c7718` (the full hash is in each JSON reading). The reader and both maker paths are in `engine/worlds` and `tools/sack`. Ordinary `TileMap.draw`, collision and cell edits keep their existing code. A stream is an optional resource or an author-owned component store; it does not replace `worlds.Part.tile_map`.

`sack tiles --function mine.source --out assets/mine` asks a pure `TileMaker` function for metadata, then asks its function for one global 32-cell chunk at a time. `sack tiles --level assets/mine.level --entity room.floor --set mine.tiles` reads the existing `TilePlan` after prefab expansion, without starting the game. It validates signs and metadata before making pages. Local auto-tile replay keeps the original top-to-bottom, left-to-right paint order and global coordinates. Automatic grounds with shared tile membership need a custom pure chunk function.

Each page packs sixteen chunks and a neighbour halo. The maker holds at most 36 normalized chunks for a page neighbourhood, validates returned keys and cells, checks neighbour halos, retains old immutable files and publishes the index last. `sack check` and `sack bake` validate each source with bounded page reads; baking copies these files without retaining them in the asset store. Version one permits square grids, 16 layers, 4,096 tiles and 21,845 layer pages, with separately bounded metadata and index bytes.

The live source selects the union of whole or split cameras, per-layer parallax and placement, current/next/target camera positions, presentation nudge and a conservative standing-tile caster margin. `Camera2.ahead` calls the engine's existing movement rule, including hold and stay_in. It avoids duplicating those rules in a page reader. Sent cancelled requests keep their slot and byte reservation until their exact answer is consumed. Owner, generation, request ID, key, path and immutable content must all agree. A page is checked before any draw core is published. Unknown present cells remain Waiting, rather than becoming empty.

Write `map.follow(mut cx, how)` after cameras in update or late_update, then `map.draw(mut cx, how)` in draw. The full context is the one difference from ordinary drawing. Missing or early follow, invalid views, or a refused complete camera union give visible, actionable diagnostics and `cx.problems` lines. Pending prefetch alone does not put Loading tiles over an already complete picture. `ready()` still covers the complete selection, including prefetch. It stays false after index adoption until cameras have actually selected pages.

## Repeated native picture walk

The proof opens SDL video and D3D12 without a window or an audio device. Each frame runs `sack.advance`, builds the ordinary tile draws, renders a 480 by 270 target, and submits and waits. The drive generates valid encoded packets only when requested. It holds a bounded sparse index, not a complete cell raster or all page files. Nine periodic payload checksums build that index cheaply; pages still carry their actual key, metadata binding and complete checked payload.

Two consecutive runs used the shared graphics-card turn, after building the binary. Each run warmed 48 frames, then drew 3,840 frames. The cameras move in opposite directions from x=-7,680 to x=7,680 and back, at y=64 and y=3,459. Each advances eight cells per frame. The route covers 30,720 metres per view. This is an accelerated streaming stress route, not a claim about a person's walking speed. Every cell in both visible 13 by 13 rectangles is checked against the source in every measured frame. No visible query was Waiting, Failed, Outside or wrong.

| Reading | Run 1 | Run 2 |
|---|---:|---:|
| Logical cells | 268,435,456 | 268,435,456 |
| Maximum resident cell units | 2,131,200 | 2,131,200 |
| Logical / resident ratio | 125.96 | 125.96 |
| Maximum charged source bytes | 42,482,688 | 42,482,688 |
| Longest measured frame | 4.4537 ms | 7.5754 ms |
| Complete-selection waits | 1,638 | 1,638 |
| Equal RGBA bytes, small-map comparison | 518,400 | 518,400 |

Cell units include packed halo capacity and duplicate draw-core capacity, including header bytes rounded to cells. The 40.51 MiB source charge includes conservative cross-host metadata/table envelopes, all pending read/adoption room and two checkpoint copies. Admission uses fixed bounds, independent of pointer sizes or allocator rounding. Layout/allocation tests verify those envelopes against native allocations. This number is a source reservation, not process RSS; atlas images, frame targets, the proof's oracle index and unrelated host state have separate costs.

A complete-selection wait includes future prefetch pages, even when every visible cell is ready. Both runs had the same waits and resident counts. Frame timing starts before synthetic reply generation, includes advance, adoption, drawing, command submission and GPU completion, and ends after the wait. PNG encoding and readback are outside the measured frames. These are repeated offscreen native measurements on shared hardware, with synthetic immediately available page data. They do not measure real disk latency, browser compilation, live presentation or a different graphics backend. The two longest-frame values are reported separately.

The small comparison uses the same scene cameras and animation time, a finite map spanning negative page/chunk borders, all cell flips and turns, two split views and two layers, with offset, opacity, parallax and standing-tile flags. Both ordinary and streamed paths render exactly the same 129,600 pixels. The two PNGs are also retained separately so the raw-pixel assertion is reviewable.

![Two independently moving views at the middle of the route](tile-stream-reading/middle.png)

![The ordinary small map](tile-stream-reading/ordinary.png)

![The streamed small map with equal pixels](tile-stream-reading/streamed.png)

The machine-readable readings are [run 1](tile-stream-reading/first.json) and [run 2](tile-stream-reading/second.json). `examples/tile_walk_proof` reproduces the pictures and readings. The [interactive reading](tile-stream-reading.html) compares both runs. The [guide](../../guide/tile-streams.md) starts with a new project and a two-pixel atlas.

## Boundaries

This delivery does not implement streamed collision, runtime tile editing or persistent tile overlays. Those remain the following deliveries in [the plan](../world-pages.md#square-tile-streams-next-deliveries). Ordinary maps allocate no stream state, send no new requests, and keep their original drawing and collision paths. This change adds one unused pure camera helper to the core; it adds no core loop call or state. No before/after ordinary-game timing claim is made here.

Snapshots save bounded immutable pages and source state, then reconstruct draw cores and tables on restore. They do not serialize cache allocation histories or duplicate those derived cores into the saved source bytes. Tests compare restored continuation and exact source bytes. Untrusted metadata lengths are checked before allocating their requested vectors, with a total decoding envelope as well as per-field bounds.

## Guard mutations

Three guards were deliberately broken one at a time: neighbour halo agreement was bypassed, ready() stopped waiting for the first camera selection, and the maker published a new index before generation finished. The selected tests failed at runtime in all three cases, with no compiler refusal. Each source file was restored byte for byte in a finally block. The third test checks that an existing good index remains unchanged after a later generator fails. [Results](tile-stream-reading/mutations.json).

## Delivery checks

- Complete `worlds` package: 150 native tests passed.
- Complete `sack` package: 496 native tests passed; the 13 tests that require deterministic fibers passed in VM mode (30 VM tests, including their neighbours, passed). This covers all 509 distinct package tests.
- Complete `sack_tool` package: 200 native tests passed; one Linux-only case was skipped on Windows.
- This branch's built sack binary passed `check examples/tile_walk --quick`: one game test, deterministic hooks and no forgotten systems. Its initial root compilation passed too.
- The real function CLI made 16 pages from `tile_walk.small_source`; the real level CLI made two pages from the named TilePlan and `tile_walk.tiles`. Neither started a game.
- The guide's one test passed, and its complete window entry passed compilation without being launched.
- Root `blood check`, `python docs/api.py --check` and the focused stream/Scene compiler refusal passed. The refusal fixture includes the complete local dependency closure.
- All three deliberate guard mutations were caught at runtime, and source bytes were restored.

Full `verify.sh` remains for CI. No physics names changed, so the conditional physics vocabulary check was not needed. The complete 1.1 GB disk source was not generated in this checkout; its logical size and reader behaviour were exercised by the bounded synthetic drive. Native pixel equivalence is proven here; a browser pixel or real-disk latency claim is not made.
