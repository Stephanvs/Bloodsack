ISSUES

# The game's loading UI

SDL submits its existing wordless progress picture first. A lent `screen.Screen` painter comes first in the program inventory; once that complete specification is cached, the host draws the lent UI over a plain colour through the same painter used by captions. It leaves out the 3D scene until chosen preparation is complete. A game with no lent UI keeps the host bar and opens no menu state.

The loading hook is `render.Loading`, separate from `render.Passes`. Both renderer bundles supply its no-op bottom layer, and Screen joins that chain. Existing custom hosts that provide `render.Engine` or `render.Flat2` need no new provider. An old custom frame layer cannot hide the loading hook.

Loading asks for the UI's images through `Frame.image`; the desktop forwards those requests to its ordinary file reader. Arrivals are uploaded even after the program inventory was frozen. The screen's state, atlas, staging and quads stay with it and continue into normal drawing. Its pipeline is borrowed from the frame cache, rather than acquired again on every loading picture. The standalone painter also supplies neutral frame-uniform slot 0, required by the shared shader interface despite using no scene history.

The hook neither plans a frame nor consumes the lent picture. Tests put a refusing frame planner around it, preserve frame/seen/time/exposure values, repeat the same loan, and then draw normally using the same atlas and quad buffer. A malformed loan is restored after failure and may be replaced. The real desktop-loop test delays a UI image's file read by 150 ms and requires both the UI and that image to appear before the final chosen program is made.

Platform and screen passed 188 tests, with six Linux-only cases skipped on Windows; render passed 153, and first_use/gallery passed 30. The four inventory guards passed. Five restored negative controls detected early compilation, a missing frame uniform, a consumed loan, changed frame history, and disabled uploads of an image that arrives during preparation. Native picture/replay evidence and a fresh-program outdoor functional observation follow before handover. This is not a new accepted timing result; the repeated quiet results in [sdl-loading.md](sdl-loading.md) describe their pinned, earlier host-bar implementation. Full CI verification remains pending.
