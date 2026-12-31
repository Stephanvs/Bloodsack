# Continuous integration

`.github/workflows/checks.yml` checks pushes to `main` and pull requests. It has read-only repository permissions, fetches the exact SHA-256 commit without credentials, and publishes no release or site. Pull requests cancel their superseded runs. Main finishes its active run and keeps only the newest waiting run. The website's Cloudflare Pages deployment is independent.

`sh docs/design/verify.sh` remains the complete command for a person. `--part NAME` runs one lane. The Linux native part also needs the SDL archive made by `tools/platform/build-sdl.sh` and an X11 display; `xvfb-run` supplies one in CI.

## What runs

- One Linux job builds the pinned, checksum-verified SDL release and caches its static archive and headers for the other jobs. It also copies the system Vulkan loader into its private link folder. Ubuntu uses its development packages; mini uses the script's private `--bootstrap` installation. Every Linux lane restores both libraries, so compiler, tool and start checks need no separate package installation.
- Four Linux root jobs check the workspace and run disjoint sets of tests. They read Blood's test inventory and use exact names: folder targets also select callers and are insufficient for excluding a native package. Packages stay together, with larger packages assigned first to the least populated shard. New packages are included by default.
- Other Linux jobs check documentation, shader stamps, guide programs, sketches, compiler refusals, every example's start, and the tool's eleven independent proofs. `shaders -- check` compiles no shaders and needs no Slang compiler.
- The software graphics job uses lavapipe with two workers and an Xvfb display. It runs the supported SDL tests, all WebGPU driver tests and the WebGPU picture comparisons against SDL Vulkan. It also checks rendered pixels, captures Swarm, Harbour and Cube, and presents two cube frames. Game captures check valid, nonempty pictures; they do not claim agreement with stored golden images.
- Three Windows jobs cover native packages, pure game tests and the physics examples. SDL video and audio use dummy drivers. CPU tests in mixed picture-test files remain selected by exact name.

`docs/design/coverage.json` is the coverage policy. Each affected job prints the omitted test names and count, also in its step summary. It distinguishes window or graphics requirements, compiler target exclusions and the exact RTX 3090 baseline. The Windows job probes symbolic-link permission instead of silently counting a test that would return early. WebGPU's pure uniform tests run on Windows; its adapter and picture tests run on Linux with software rendering.

Windows picture tests are not covered by WARP. The matching SDL 3.4.22 backend selects the highest-performance DXGI adapter and exposes no WARP selection through the engine's options. Real Direct3D, native Vulkan pictures, physical device loss and hardware-specific golden bits remain named omissions.

## Toolchain and caches

`workspace.blood` supplies the Blood version. `.github/scripts/install_blood.py` accepts only supported release and architecture pairs, verifies the official archive against a committed SHA-256 digest on every installation, and extracts it afresh. Only the download archive is cached, never an extracted compiler. Every Linux and Windows compile lane also fetches the pinned WebGPU release through `engine/wgpu/fetch.py`. Its archive shares the download cache and is verified before extraction on every run. Linux links its static archive, so programs need no extra shared-library search path.

Compiled caches include the operating system, architecture, runner image, manifests, locks, scripts, native libraries and non-Blood fixtures in their keys. A fallback permits only Blood source bodies to differ; Blood resynchronizes its content store. `BLOOD_NO_VERDICT_CACHE=1` ensures tests execute again. A retained-cache probe verifies pass, deliberate changed-source failure, and pass after restoration.

Only one Linux lane and one Windows lane save compiled state on main. They request a 1 GB prune before saving; the other lanes restore the shared state. This avoids one large cache per shard and reduces pressure on GitHub's 10 GB repository cache limit. SDL uses an exact source and runner-image key.

The final `all checks` job requires every Linux, software graphics and Windows lane to succeed. Its one-line summary gives each group's result and the remaining hardware gaps. A failure, timeout, cancellation or skipped prerequisite cannot produce a successful gate. Full verification remains pending until that job succeeds on GitHub.
