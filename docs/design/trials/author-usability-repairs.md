ISSUES

# Author repairs after the newcomer trial

The requested repairs are on `feature/author-usability`, originally based on `fbfdf1f744b14b6da3ebc7183f4db14428bc04e918e7195a67afd58f257ca48c`. The compiler pin remains 0.0.30. Each numbered repair has its own commit; the search method and its ten documentation gaps have separate commits too. Nothing was pushed. Sections 2 through 5 and the first validation below record the initial handover; the review follow-up records the current result.

The search method, cache measurements, frozen questions and every miss remain in [the search report](author-usability-search.md). Its independent method result is still 19 useful top-three answers out of 30, below the requested aim of 24. The thirty questions are spent; there was no third scoring round or further ranking tuning. The next newcomer supplies the next independent measurement. The coordinator supplied whole-game slow motion separately; it is now in the joined base.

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

The complete guide checker runs with two lanes, separately from the changed-package test run. No repository-wide build, test or verification script was run. Full verification remains pending until CI reports it. Real-browser validation was still pending at this initial handover; the review follow-up below supplies it.

## Review follow-up on the joined branch

The five commits after the search method were rebased onto `swarm/joined` at `f2709ef34d502fae4db185bfa0367c1b2ac1d886afe1d96c1761a3d09aef3c13`. The coordinator's slow-motion recipe, terrain-shaping guide and change entries are retained. The joined tile-source validation remains in `check_after_tests`, with its own immediate phase announcement.

The initial `files.json` was too broad for streamed worlds. It is replaced by `baked.json`, listing only delivered names ending in `.baked`. A raw-only build writes the two bytes `[]`. Full output ownership and copying still use the same complete asset list, and images retain their own list. A test supplies 21,845 world page names plus two bakes and proves that only the two bakes enter the startup inventory. The host still reads it before instantiation and keeps raw fallback for a listed bake that a server lost. Size reporting recognizes the new manifest and historical deliveries.

All 13 guide search hints now use `<!-- find: ... -->`. The index reads their vocabulary without HTML markup, preserving the previous text used for ranking. The guide checker refuses a visible `Find:` line even on an unselected page. Ranking weights and the recorded independent scores are unchanged.

A fresh unchanged 2D starter was generated with the current tool and built once for the browser. The delivered `baked.json` is `[]`, there is no `files.json`, and the game has no baked asset. [The real Edge report](author-usability-browser.json) records one functional run with a fresh muted headless Edge profile, real WebGPU and real CDP keyboard events. Title and Play appear, 30 fixed steps advance, and holding D moves the basket from 0 to 7.749999 metres. All nine HTTP responses are 200, including the raw star image; no `.baked` request occurs. There are no game problems, GPU errors, JavaScript exceptions or failed network loads.

The proof emits these browser console diagnostics after checking the corresponding state:

```text
delivery proof: Title reached
delivery proof: Play reached; 30 fixed steps; basket x 0 -> 7.749999
delivery proof: HTTP 404 responses=0; raw star.png loaded; baked.json=[]
delivery proof: game problems=0; GPU errors=0; JavaScript exceptions=0
```

Edge also emits its existing Windows warning that `powerPreference` is ignored. Every console line and HTTP answer is kept in the JSON report. The single first-picture timestamp there is a functional diagnostic, not a performance measurement.

Four focused deliberate breaks were caught: listing every page instead of just bakes, ignoring hidden-hint markup, allowing visible hints and requesting unlisted bakes. A fifth negative run changed only the disposable built host to restore the old unconditional bake request. Real Edge then requested `star.png.color.baked` twice, received two 404s and failed the browser proof. The built host and every source mutation were restored.

Review validation:

- The changed-package run passed 239 tests with one Linux-only skip. One new test was initially refused for a fixed-array annotation; after correcting it to `Vec<str>`, its focused rerun passed. All 240 selected tests therefore have passing results.
- All 93 JavaScript tests and nine Python guide-checker tests passed.
- `python docs/api.py --check` and the guide marker/link check passed.
- `JOBS=2 python docs/guide.py`: 43 programs and 65 tests passed, four window programs compiled, and all five intended compiler refusals matched.
- The current tool and real 2D browser starter build passed, followed by the positive and negative Edge proofs above.

Full repository verification still belongs to CI. The next newcomer remains the next independent search measurement.
