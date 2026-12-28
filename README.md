# Bloodsack
An easy way to write 2D and 3D games in Blood.

Bloodsack is a 2D and 3D game engine written in [Blood](https://blood-lang.org). Games are Blood source and assets, with no editor.

## Status

The project is in its design phase. No engine code exists yet. The design, with the options weighed for each decision and what the owner decided, is in [`docs/design/engine-design.md`](docs/design/engine-design.md).

## Layout

This repository is one Blood workspace that also holds the documentation and, later, the website.

| Path | Contents |
|---|---|
| `workspace.blood` | The workspace root and the pinned compiler version |
| `docs/design/` | Design documents, type-checked API sketches, and research notes |
| `engine/` | Engine packages (planned) |
| `examples/` | Example games, one package each (planned) |
| `tools/` | Command-line tools written in Blood (planned) |
| `website/` | The public site (after the first playable milestone) |

## Check the repository

You need the `blood` compiler, version 0.0.25, on your `PATH`.

```sh
blood check
sh docs/design/verify.sh
```
