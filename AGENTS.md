# Working in this repository

Bloodsack is a game engine written in [Blood](https://blood-lang.org). The repository is a Blood workspace (`workspace.blood`) that also holds documentation and, later, a website.

The engine's core is in `engine/sack`, and every other folder under `engine/` is a package that a game adds when it needs it. `engine/platform` runs games in a window on Windows. `tools/sack` makes, runs, checks and packs a game. [`docs/guide.md`](docs/guide.md) shows how to write one, in ten short programs. Read [`docs/design/engine-design.md`](docs/design/engine-design.md) before proposing or changing engine code. [`docs/api.md`](docs/api.md) lists every public signature of the engine.

## Blood

- Read Blood's own agent skill before you write Blood: `skills/blood/SKILL.md` in the [Blood repository](https://github.com/anomalyco/blood).
- `blood guide` prints the syntax and core rules for the installed compiler. `blood guide list` shows every topic.
- The compiler version is pinned in `workspace.blood`. Blood promises no backward compatibility before 1.0, so change the pin on purpose and in its own change.

## Checks

- Run `blood check` and `blood test` after every edit to Blood source, from inside the workspace you edited. The root workspace holds the engine, the examples, and the tools. Each sketch under `docs/design/sketches/` is its own workspace.
- Run `sh docs/design/verify.sh` from the repository root after you change the engine's public API, a design document, or a sketch. It checks that `docs/api.md` matches the engine and that code quoted through include markers still matches its source. It runs every test in the root workspace and in each sketch. It checks that the compiler still refuses every case under `engine/refusals/` and every fixture under `docs/design/sketches/refusals/`. Run it with `--write` to regenerate `docs/api.md` and the quoted code.
- Add a case under `engine/refusals/` when the engine relies on the compiler refusing something. Its first line is `// expect: TEXT`.
