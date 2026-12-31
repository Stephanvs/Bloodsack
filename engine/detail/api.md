# API of `detail`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Simpler versions of a model, for wherever it is far away. The comment in [`package.blood`](package.blood) says how to begin. These are the 0 types and 2
functions of the package, in the namespace `detail`.

| File | What it holds |
|---|---|
| `detail` | Levels for the meshes of a loaded model |
| `dense` | Clusters for models of very many triangles |

## `detail.blood`: Levels for the meshes of a loaded model

```blood
/// The levels of every surface: by mesh, then by surface, as `Assets.set_levels` takes them. All surfaces of a mesh have the
/// same number of levels with the same errors, because they were made simpler together. So no gap opens where two of them meet.
/// The model must be ready in the store, and its pictures with it.
///
/// A model of a million triangles takes some seconds. `go_on` is asked meanwhile, and when it says no there are no levels.
pub fn levels(store: assets.Assets, model: assets.Handle<assets.Model>, go_on: () -> bool) -> Vec<Vec<Vec<assets.Level>>>
```

## `dense.blood`: Clusters for models of very many triangles

```blood
/// From how many triangles on a model gets clusters. Below, simpler versions of the whole model are faster in every scene that was
/// measured: `examples/levels_check` has the table.
pub const DENSE_FROM: u64 = 250_000

/// All solid surfaces of a model in one shape, cut into clusters and packed: `clusters.unbake` reads it, and `Assets.set_dense` takes it.
/// Material `i` in it is entry `i` of `assets.Model.solid_places`. Nothing for a model with fewer than `DENSE_FROM` such triangles, for
/// one whose numbers are no numbers, and when `go_on` says no. `least` is for tests, which have no time for so many.
///
/// It takes about 15 seconds for a million triangles.
pub fn dense(store: assets.Assets, model: assets.Handle<assets.Model>, go_on: () -> bool, least: u64 = DENSE_FROM) -> Vec<u8>
```
