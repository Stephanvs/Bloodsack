ISSUES

# Author repairs after the newcomer trial

The requested repairs are on `feature/author-usability`, based on `fbfdf1f744b14b6da3ebc7183f4db14428bc04e918e7195a67afd58f257ca48c`. The compiler pin remains 0.0.30. Each numbered repair has its own commit; the search method and its ten documentation gaps have separate commits too. Nothing was pushed.

The search method, cache measurements, frozen questions and every miss remain in [the search report](author-usability-search.md). Its independent method result is still 19 useful top-three answers out of 30, below the requested aim of 24. The thirty questions are spent; there was no third scoring round or further ranking tuning. The next newcomer supplies the next independent measurement. Whole-game slow motion belongs to separate work.

## 2. A name explains what an author can call

`sack find worlds.Grid` prints the exact declaration, comment and associated function names. A type found by purpose lists its functions too. Optional packages say `sack add NAME` when absent from the game, accounting for both copied package files and the game's dependencies. Core `sack` never suggests adding itself. Copied optional names still answer in a moved project without its original engine checkout.

`sack find phys2.Shape.box` points to `phys2.Shape.rect` and explains that `phys3.Shape.box` is its 3D counterpart. The reverse guess works too. No new command was added, and Blood's own `blood show` was not changed.

Twenty focused search tests passed. Four deliberate breaks were caught: losing associated functions, omitting the add hint, disabling the dimensional correction and dropping copied optional names.

## 3. A check names its current work

After the tests, `sack check` announces terrain sources, package determinism, deterministic input, system reachability and assets before doing the relevant work. The inspector probe announces itself too. These immediate status lines go to stderr; existing compiler answers and final stdout retain their meaning. A phase with a reported problem still permits the later phases to name theirs.

Nineteen checker tests passed. Both deliberate removals of phase announcements were caught.

## 4. A browser delivery knows its files

One file list drives asset ownership, copying, `images.json` and the new `files.json`. The host reads that inventory alongside the wasm download, before instantiation and opening the game. It requests a preferred baked asset only when that name is in the delivered inventory. A raw-only build therefore makes no speculative `.color.baked` request. A listed bake that a server lost still falls back to its raw source. Existing path, redirect and size safeguards remain in the fetch path.

A missing or malformed inventory names the need to rebuild and serve the whole folder. Delivery-size reporting counts the new manifest when present and can still inspect historical deliveries.

Twelve focused browser-build tests and all 93 JavaScript tests passed. Four deliberate breaks were caught: ignoring inventory membership, reading it after game opening, losing raw fallback and omitting delivered files from the manifest. JavaScript tests call the actual Host loading and fetching code with mocked wasm and network responses. This repair stage did not rebuild and replay a real browser delivery or exercise a GPU.

## 5. The guide joins the author path together

The [small 2D cave](../../guide/levels.md#a-small-2d-cave) uses solid-colour tiles without an atlas, low ambient light, an 800-lumen lamp, tile erasure and a flat effect at one tenth of its authored size. Its test checks inclusive map endpoints, collision removal, scaled particle cards, darkness, the lamp and the opened shadow path. Integration prose names fixed stepping and refreshing tile collision after edits.

The earlier lookup catalogue incorrectly put `scale` in `fx.Params`. It is corrected to `Transform3.scale` for the whole run; `fx.Params.size` changes particle sizes alone. The cave program checks the same whole-run expression.

The [file-loading helper](../../guide/testing.md#a-helper-for-tests-that-load-files) collects assets for a headless simulation and proves that a game reads the named file. Its example uses an in-memory asset folder. Guide workspaces grant `headless` only through test capabilities and test dependencies when an example uses it; ordinary package capabilities stay empty.

The guide also states that both ends of `TileMap.fill` are included and that `--replay` begins with the recording's saved entries. Its [engine-update path](../../guide/testing.md#bring-a-game-to-a-newer-engine) uses a fresh project from the desired checkout and deliberately merges authored game files and manifest settings while retaining the fresh engine, tools and compiler pin. `sack add` fills missing packages without replacing old copies. A future `sack update --from ENGINE` is proposed in prose only.

The three focused guide programs passed three tests. Six separate changes failed their intended Blood tests: whole-effect scale, erasing the dug tile, the fill endpoint, the lamp, shadow casting and asset collection. Removing the guide checker's test-only capability setup failed its Python regression test. Every mutation restored its source before validation continued.

## Handover validation

- `blood test sack_tool web --timeout 120`: 233 passed, zero failed, one Linux-only skip.
- `node --test tools/web`: 93 passed, zero failed.
- `python -m unittest discover -s docs -p guide_pages_tests.py`: eight passed.
- `python docs/api.py --check`: passed.
- `JOBS=2 python docs/guide.py`: 41 programs and 62 tests passed, three window programs compiled, and all five intended compiler refusals matched.
- `git diff --check`: passed.

The complete guide checker runs with two lanes, separately from the changed-package test run. No repository-wide build, test or verification script was run. Full verification remains pending until CI reports it. The known search coverage and the unexercised real-browser delivery above are limits of this handover.
