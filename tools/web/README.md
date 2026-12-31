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

The build asks Blood which generated shader factories reach the browser's
renderer, and writes only those registry entries into its private copy. Swarm
uses 11 entries with the shared renderer; the last uncompressed startup was
1,522,304 bytes (1,480,551 bytes of wasm). `node tools/web/sizes.mjs FOLDER` repeats this calculation.

`render.Renderer` and its shared `render.Flat2` passes draw sprites, shapes, world
text and the HUD through `wgpu.Driver` and the engine's Slang/WGSL shaders. There is no separate browser
painter. PNG/JPEG/WebP images load before the first frame when listed in the
delivery, and later images load when first seen. Swarm's three PNGs are made
from its existing procedural sprites by `examples/swarm/assets/make.py`.
PNGs use Blood's decoder: a canvas round trip changes the RGB of transparent
texels and therefore the filtered edge of a sprite.
Built-in cues, file cues decoded by Web Audio, and game-mixed samples reach the
audio context after a press. The current host draws unlit 2D; 2D lighting,
3D and recovery after a lost GPU are not implemented. Physical gamepad
hardware is unproven; its mapping is tested with simulated browser devices.

`screen.show` menus use the same `screen.Screen` pass, font atlas and shaders.
The generated entry retains its layer state across exported frame calls.
The build reads the UI field lent by the game's main, just as `sack shot` does.
To prove the unchanged `sack new` template, generate a project and build it for
the web, then prepare the separate native test driver:

```
node tools/web/prepare-menu.mjs PROJECT
cd PROJECT
blood build menu_proof.main --dev -o menu-proof.exe
./menu-proof.exe
cd ..
node tools/web/menu-prove.mjs PROJECT/build/web/NAME PROJECT/menu-proof
```

The native driver uses Direct3D12 without a window or sound. It records both
Enter and mouse starts, pause and settings. Edge must reach the same complete
state at all six checkpoints, and its 1280x720 screenshots must agree with the
native pictures. `--omit-menu` deliberately drops screen draws in the test
server and must fail the title comparison. `--canvas-png` restores canvas
decoding and must fail on the star's transparent edge. Neither changes files.

`node tools/web/blocks-prove.mjs DELIVERY` validates light2's WGSL mask shader
in Edge and compares all 128 block bits of an 8192-pixel sparse mask with the
CPU definition, including patch boundaries and both 32-bit words. Its WGSL
workgroup gather avoids the unsupported plain-integer atomic translation;
native DXIL and SPIR-V bytes stay unchanged. `--omit-upper` deliberately loses
the second word of each patch and must fail. This is a shader proof, not a
claim that the browser host draws the complete lighting pass yet.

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
share a card; a functional proof alone is not a timing measurement. Set `EDGE`
to the absolute path of Microsoft Edge or Chrome when it is elsewhere.
`--gpu` also checks ordered uploads, distinct uniform snapshots and asynchronous
packed readbacks. For the matching native picture fixtures, build
`examples/web_picture_check` and pass `--pictures NATIVE_PNG_FOLDER`; the proof
compares the loaded Swarm and full flat gallery against `swarm-direct3d12.png`
and `flat-direct3d12.png`, allowing at most one pixel in a thousand over six
levels per channel. The initial result was exact agreement on both 480x270
pictures. Reusing the first uniform offset deliberately makes the GPU proof fail.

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
