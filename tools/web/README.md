# Web target experiment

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
