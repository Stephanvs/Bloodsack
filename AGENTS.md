# Working in this repository

Bloodsack is a game engine written in [Blood](https://blood-lang.org). The repository is a Blood workspace (`workspace.blood`) that also holds documentation and, later, a website.

The project is in its design phase. No engine code exists yet. Read [`docs/design/engine-design.md`](docs/design/engine-design.md) before proposing or writing engine code.

## Blood

- Read Blood's own agent skill before you write Blood: `skills/blood/SKILL.md` in the [Blood repository](https://github.com/anomalyco/blood).
- `blood guide` prints the syntax and core rules for the installed compiler. `blood guide list` shows every topic.
- The compiler version is pinned in `workspace.blood`. Blood promises no backward compatibility before 1.0, so change the pin on purpose and in its own change.

## Checks

- Run `blood check` and `blood test` after every edit to Blood source, from inside the workspace you edited. Each sketch under `docs/design/sketches/` is its own workspace, and the root workspace has no members yet.
- Run `sh docs/design/verify.sh` from the repository root after you change a design document or a sketch. It checks that code quoted through include markers still matches the sketch sources, it runs every sketch's tests, and it checks that the compiler still refuses every fixture under `docs/design/sketches/refusals/`.
