PASS

# The game's loading UI

SDL submits its existing wordless progress picture first. A lent `screen.Screen` painter comes first in the program inventory; once that complete specification is cached, the host draws the lent UI over a plain colour through the same painter used by captions. It leaves out the 3D scene until chosen preparation is complete. A game with no lent UI keeps the host bar and opens no menu state.

The loading hook is `render.Loading`, separate from `render.Passes`. Both renderer bundles supply its no-op bottom layer, and Screen joins that chain. Existing custom hosts that provide `render.Engine` or `render.Flat2` need no new provider. An old custom frame layer cannot hide the loading hook.

Loading asks for the UI's images through `Frame.image`; the desktop forwards those requests to its ordinary file reader. Arrivals are uploaded even after the program inventory was frozen. The screen's state, atlas, staging and quads stay with it and continue into normal drawing. Its pipeline is borrowed from the frame cache, rather than acquired again on every loading picture. The standalone painter also supplies neutral frame-uniform slot 0, required by the shared shader interface despite using no scene history.

The hook neither plans a frame nor consumes the lent picture. Tests put a refusing frame planner around it, preserve frame/seen/time/exposure values, repeat the same loan, and then draw normally using the same atlas and quad buffer. A malformed loan is restored after failure and may be replaced. The real desktop-loop test delays a UI image's file read by 150 ms and requires both the UI and that image to appear before the final chosen program is made.

Platform and screen passed 188 tests, with six Linux-only cases skipped on Windows; render passed 153, and first_use/gallery passed 30. The four inventory guards passed. Five restored negative controls detected early compilation, a missing frame uniform, a consumed loan, changed frame history, and disabled uploads of an image that arrives during preparation.

## Native evidence

The optimized Windows SDL/D3D12 fixture was built from `06ab12d431925ccabef478f40f14642d909d160cddf0e6f1d706df00bc0ab1df`, on joined base `98b6d2004bfbb9227afa4aa8a2437e50a59853273288b86214dbc70f72c1793a`. Its executable SHA-256 is `91fb00c1c84f5b5fde360473e01bb38cecc17a5164720bb276b81d7ee6ee2dbd`. [The compact evidence](loading-ui.json) retains the build and fixture hashes, counts, observations and picture hashes. The fixture instruments private package copies; production source is unchanged during its build.

| Functional run | Chosen creations | Own-UI loading frames | On-demand gaps | Complete pictures against replay | Final state |
| --- | ---: | ---: | ---: | --- | --- |
| Starter, ordinary shader bytes | 55 | 4 | 0 | Eight, all byte-identical | Exact |
| Outdoor starter, fresh shader bodies | 74 | 62 | 0 | Eight, all byte-identical | Exact |

Neither run creates a program after the first complete game picture. The outdoor run's former nineteen gaps are all gone. A preliminary 240-frame outdoor run with ordinary shader bytes also reached Play in 178 frames, with 58 own-UI loading frames and zero gaps. The two retained first-UI readbacks show the actual lent game UI over plain colour, with 955 distinct colours; their hashes differ from the host-bar readbacks. No window is visible and sound uses the dummy device.

Outdoor set 807 contains 146 newly compiled DXIL bodies. Their inactive guards remain in optimized assembly, and every body differs from its original. The capture substituted 141 bodies with no missing mapping, then replayed the same recorded inputs using the original shader bytes. Both runs keep default quality and jitter. The eight outdoor pictures and eight starter pictures have zero channel difference, stricter than the repository's per-channel tolerance of six.

The single fresh outdoor capture observed its own UI at 576.894 ms and its completed Title at 9973.058 ms after the window opened. These are functional observations with readbacks and other builds running, not quiet timing samples or a comparison of UI overhead. A single driver call still cannot be divided; this run's longest loading gap was 1305.276 ms. No quiet interval or GPU timing turn was requested or held. Set 807 is now submitted and cannot be reused as fresh. The repeated quiet results in [sdl-loading.md](sdl-loading.md) remain the accepted timing table for their pinned, earlier host-bar implementation.

Reproduce the fixture with `python tools/platform/fresh_use.py --loading --ui`, then run `loading_use_prove.py starter3 --ui` and `loading_use_prove.py outdoor3 --ui --body BODY_DIRECTORY`. `fresh_shaders.py outdoor3 NONCE --inventory INVENTORY_JSON` makes a separate body set with the pinned Slang/DXC environment; a new timing run needs an unused nonce. `loading_ui_report.py` checks the retained 807 evidence and writes the compact report. Raw reports and pictures stay under `.scratch/sdl-ui`. Full CI verification remains pending. Browser loading behaviour is outside this SDL change.
