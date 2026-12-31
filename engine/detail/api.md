# API of `detail`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Simpler versions of a model, for wherever it is far away. The comment in [`package.blood`](package.blood) says how to begin. These are the 0 types and 1
functions of the package, in the namespace `detail`.

| File | What it holds |
|---|---|
| `detail` | Levels for the meshes of a loaded model |

## `detail.blood`: Levels for the meshes of a loaded model

```blood
/// The levels of every surface: by mesh, then by surface, as `Assets.set_levels` takes them. All surfaces of a mesh have the
/// same number of levels with the same errors, because they were made simpler together. So no gap opens where two of them meet.
/// The model must be ready in the store, and its pictures with it.
///
/// A model of a million triangles takes some seconds. `go_on` is asked meanwhile, and when it says no there are no levels.
pub fn levels(store: assets.Assets, model: assets.Handle<assets.Model>, go_on: () -> bool) -> Vec<Vec<Vec<assets.Level>>>
```
