# Working in this repository

Bloodsack is a game engine written in [Blood](https://blood-lang.org). The repository is a Blood workspace (`workspace.blood`) that also holds documentation and, later, a website.

The engine's core is in `engine/sack`, and every other folder under `engine/` is a package that a game adds when it needs it. `engine/platform` runs games in a window on Windows. `tools/sack` makes, runs, checks and packs a game. [`docs/guide.md`](docs/guide.md) shows how to write one, in short programs. Read [`docs/design/engine-design.md`](docs/design/engine-design.md) before proposing or changing engine code. [`docs/api.md`](docs/api.md) has a table of all packages, each with the list of its public types and functions. `blood show phys3.Body` prints one of them with its comment.

## Blood

- Read Blood's own agent skill before you write Blood: `skills/blood/SKILL.md` in the [Blood repository](https://github.com/anomalyco/blood).
- `blood guide` prints the syntax and core rules for the installed compiler. `blood guide list` shows every topic.
- The compiler version is pinned in `workspace.blood`. Blood promises no backward compatibility before 1.0, so change the pin on purpose and in its own change.

## Checks

- During normal development, review the changed source and diff. Add or update tests alongside the code. Skip routine builds, `blood check`, `blood test`, and full verification after edits and before handoff.
- Use Mini for CPU-intensive work. Distribute independent jobs across Mini and the workstation when useful. High CPU usage is expected and is fine on its own. Avoid duplicating the same work across machines.
- If a specific failure or implementation question requires execution, batch edits first and run only the smallest relevant check, test, or build. Reuse existing build data. Do not repeat unchanged checks. Follow explicit user requests for additional verification.
- Reserve full verification for CI. Run `sh docs/design/verify.sh` once from the repository root in CI. It already checks and tests the root and sketch workspaces, validates generated documentation, and checks compiler refusals. Report verification as pending until a CI result is available.
- Regenerate affected documentation only when needed. Use a dedicated generator where available. Treat `verify.sh --write` as a full verification run.
- Add a case under `engine/refusals/` when the engine relies on the compiler refusing something. Its first line is `// expect: TEXT`.
