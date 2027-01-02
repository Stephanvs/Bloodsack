# First order without selected scene families

Repair 2 unintentionally promoted default flat alternatives, paints, cards,
bands and puffs from Later to First. Their default flags describe the full
catalogue when a host has not selected a scene. They now keep the original
Later order. Unselected shared surface lighting also returns to Later unless
a provided surface layer asks for it. Flat covering remains First.

A chosen scene retains its First/Last selection. Live flat requests explicitly
select their actual blend list, including callers without model metadata.
Lit paint retains its original First order for an unselected lit inventory.

An offscreen SDL Direct3D12 probe used the fresh `sack new --3d` game's unchanged
template, `platform.Native` and `screen.Screen`. It opened no window or audio
device. The reference substitutes the pre-repair-2 `prepare_flat` and
`prepare_standard` bodies into the current engine, keeping compatible signatures
and unrelated fixes constant. Every First job's order, name, shader entries,
samples, outputs, depth and culling were compared.

| Inventory | Pre-repair rules | Regressed rules | Corrected rules |
| --- | ---: | ---: | ---: |
| Without scene hints: `Renderer.preparation` | 38 | 51 | 38 |
| Fresh starter scene: `Renderer.preparation_for` | 24 | 24 | 24 |

Both corrected First descriptor lists match their reference exactly, including
order. The current desktop scene path already supplies scene hints; its 24
First jobs remain unchanged. The default inventory loses these 13 accidental
First promotions: flat multiply/screen, three paints, six card/band forms,
puffs and unused shared surface lighting.

[first.jsonl](desktop-first-order/first.jsonl) retains the method, reference
revision, starter hash and the complete First lists from SDL. This is an
inventory comparison, with no startup-time claim. All 196 render-package tests
pass, as do the whole root `blood check`, `python docs/api.py --check` and
`blood run tools/shaders/shaders.blood -- check`. Full cross-platform
verification remains pending CI.
