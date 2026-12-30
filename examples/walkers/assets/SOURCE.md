# Where the character comes from

`rogue.glb` is a cut version of `Rogue.glb` from the KayKit Adventurers Character Pack 1.0, made and published by Kay Lousberg.

| | |
|---|---|
| Source | <https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0>, the repository of the author |
| Commit | `672074b73ba276876a19e8816ecdc5241817ab47`, 2023-09-16 |
| File | `addons/kaykit_character_pack_adventures/Characters/gltf/Rogue.glb`, 3,616,284 bytes |
| SHA-256 of that file | `e825437cd4d2ee9c1960b517a74a69101e33eb409ae7fa8cedc7134a998fbb7d` |
| Licence | Creative Commons Zero (CC0 1.0), stated by the author in `LICENSE.txt`, which is copied here |
| Fetched | 2026-12-30 |

[`trim.py`](../trim.py) made the cut. It keeps the body, the cape, the skeleton, and 6 of the 76 animations: `Idle`, `Walking_A`, `Running_A`, `Jump_Full_Short`, `Cheer` and `1H_Melee_Attack_Chop`. The weapons are left out. The numbers of what is kept are unchanged.

The animations play on the spot and carry no marks. `anim.find_steps` works out when each foot stands and how fast the character walks.
