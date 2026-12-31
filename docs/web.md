# Put a 2D game on the web

Install the pinned Blood toolchain, clang and wasm-ld, and put them on PATH.
From the Bloodsack repository:

```sh
blood run sack_tool.main -- new my_game
cd my_game
blood run sack_tool.main -- build --web
python -m http.server 8000 --directory build/web/my_game
```

Open `http://localhost:8000` in a browser with WebGPU.
Upload the whole `build/web/my_game` folder to any static HTTPS server.
Game source stays the same; the build generates the browser exports.
Files come from `assets/`; saves stay in this browser, scoped to the page.
The first key or pointer press enables sound. Touch and gamepads also work.
The host draws unlit 2D sprites, shapes, text, and the same menus as `screen.show`.
The generated game's title, pause and settings work unchanged; 3D is not drawn yet.
See [the browser proofs and limits](../tools/web/README.md).
