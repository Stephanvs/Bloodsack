# sack

The command line. `blood build sack_tool.main -o sack` makes the program, and `sack help` lists its commands. Without the program, write `blood run sack_tool.main -- help`.

```sh
sack new my_game
cd my_game
sack run
sack pack
```

`new` copies the engine into the project, so the game builds the same next year. It finds the engine above the program or the working folder, or where `BLOODSACK` says. `BLOOD` names the compiler when it is not on the `PATH`.

`sack add gui` copies the UI kit into the project, and with it `screen`, which draws it. It then prints the lines that a menu needs in the manifest, the world, `update` and `main`.

`sack run --record run.txt` writes down what the player does, and `sack run --replay run.txt` does it again. `sack run --keep moments` saves the last 30 seconds when the player presses F9. All of them are the same kind of file, a `sack.Recording`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done |
| 1 | The game, a test, a build or an asset failed |
| 2 | Wrong arguments |
| 3 | The folder has no game, or is not empty |
| 4 | The compiler or the engine is missing |

## What `pack` puts in the folder

The program built for release, `SDL3.dll` with its licence, and the assets with the baked form of every model and picture. The program also needs Microsoft's `VCRUNTIME140.dll`, which a new Windows does not have. `sack pack --with-vcruntime` copies it from this computer. Without the switch, `pack` says that the player has to install it. Read Microsoft's terms for redistributing it before you use the switch. It then starts the program once from another folder.

It also writes `sack-pack.txt`, a list of the files that it has put there. The next pack replaces the files on that list and nothing else, so what you add to the folder stays. `pack` refuses a folder that has something in it and no such list, a folder that holds the project, and one that holds or lies in `game`, `assets`, `engine`, `tools` or `build/assets`. A pack from before this list has none, so delete that folder yourself before you pack again.

`pack` works on Windows only so far. The other systems need this first:

- **Linux.** The engine's own build of `libSDL3.so.0` in `engine/platform/vendor`, and a `linux` link entry in `engine/platform/package.blood`. Blood refuses `$ORIGIN` in link flags, so the folder needs a start script that sets `LD_LIBRARY_PATH`. The program must be built on an old enough system, because it uses the C library of the player's.
- **macOS.** `libSDL3.dylib` beside the program, found through `-Wl,-rpath,@loader_path`, and a `macos` link entry. A game that others can open also needs an `.app` folder, a signature and Apple's notarization.
- **Both.** `platform.start` loads the library through `LoadLibraryA`, so it needs a branch for each system. The shaders for Vulkan exist, and the ones for Metal do not.

## Checks

`blood test tools/sack` covers the commands on a disk in memory. `sh tools/sack/check.sh` runs all of them with the real compiler and takes a few minutes.
