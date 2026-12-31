# Web target experiment

Build a static page with the installed pinned Blood compiler, clang and wasm-ld:

```
blood run sack_tool.main -- build examples/swarm --web
```

Serve `build/web/swarm` over HTTP or HTTPS. `sack build --web` generates its
export wrapper in a copied workspace; `examples/swarm/swarm.blood` is unchanged. The page handles the
frame loop and physical keyboard, mouse, touch and up to eight gamepads. Touch
drags on the left move, and on the right aim and fire. Saves use a key scoped
to the page and game. Web Audio starts on the first key or pointer press and
drops samples until then, so it cannot build a backlog before a gesture.
File requests use fetch inside `assets/` and arrive as later-frame input.

This is an experimental host milestone. `engine/web/simple2d.mjs` is a temporary
WebGPU painter for shapes and colored placeholder sprites. Its HUD uses a
separate transparent canvas. It does not implement `gpu.Driver`, load image
art, render world text, lights or 3D, or play file-backed sound cues. Replacing
this one boundary with the shared WebGPU driver is pending. Built-in sound
cues and game-mixed samples already pass through Web Audio. Gamepad mapping
is tested with simulated browser devices; physical gamepad hardware is unproven.

```
node --test tools/web/host.test.mjs
blood test engine/web
node tools/web/prove.mjs build/web/swarm native.txt 3
```

`prove.mjs` serves the delivery, starts a headless Microsoft Edge with a fresh
temporary profile and its own debugging port for every sample, and closes
only what it started. It never uses an existing browser. It captures the first
picture, checks a sprite pixel, injects real keyboard and mouse events for
the 180-frame recording, compares the complete state with the native fixture,
and checks touch delivery, a fetched file, a stored save and audio activation.
All test sound is muted. It writes `proof.png` and `proof.json` into the
delivery. Startup measurements require the shared card turn when workers
share a card; a functional proof alone is not a timing measurement.

Blood stays pinned to 0.0.27. The first fixture uses the unchanged `swarm.Swarm`,
records 180 frames with movement, aiming, firing and pause, serializes and parses
the recording, and prints its complete final state. It also steps one `phys2`
body 60 times. `headless.read_arguments` is reached in the same executable.

```
blood build web_check.main --dev -o probe
./probe > native.txt
blood build web_check.main --dev --target wasm32-wasip1 -o probe.wasm
node tools/web/parity.mjs probe.wasm native.txt
node tools/web/parity.mjs --self-test
```

The comparison rejects any changed byte, and its self-test deliberately changes
the physics result. This proves these reachable parts of `sack`, `phys2`,
`headless` and Swarm compile for wasm and that this recorded run agrees across
native x86-64 and wasm. It does not claim that every public function in those
packages works on the web, or that floating point agrees across every target.

A machine without wasm-ld can emit the IR and compile its objects there. Copy
the IR directory and objects to a machine with wasm-ld for the final link:

```
blood build web_check.main --dev --target wasm32-wasip1 --emit ir -o probe.ll
python tools/web/link_ir.py probe.ll objects --objects
python tools/web/link_ir.py probe.ll objects --link probe.wasm
```

`link_ir.py` uses the exact compiler flags from Blood's manifest. It installs
nothing. This split is useful when the machine that does compilation has clang
but no wasm linker.
