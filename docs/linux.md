# Linux

Use Blood 0.0.27, Clang 16 or newer, CMake, make, pkg-config, and the development headers for X11 or Wayland and ALSA or PulseAudio. A Vulkan driver is needed; Mesa's lavapipe works without a graphics card. Build SDL once from the project root:

```sh
sh tools/platform/build-sdl.sh /absolute/private-build-folder
blood run first_light.cli.swarm.main -- --offscreen --frames 3 --png swarm.png
blood run harbour.main
```

On Debian 13, `--bootstrap` downloads and unpacks the build tools and headers into that private folder, without sudo or a system install. The script pins SDL 3.4.22 and checks its SHA-256. It copies a static library and regular headers to `engine/platform/vendor/sdl3/linux-static`; these generated files stay out of git. After changing SDL or moving to a different architecture, build it again. The Windows dependency and link settings are unchanged.

`sack new`, `sack run`, `sack check`, `sack run --inspect` and `sack pack` use the same commands as Windows. A new project includes the SDL build script. When its Linux archive is missing, `sack` says what to run. Packed Linux games are executable files with SDL linked into them, with its licence beside them. They need no SDL install, launch script or `LD_LIBRARY_PATH`. They still need a working system Vulkan loader and driver.

Saves use SDL's data folder: `$XDG_DATA_HOME/GAME` when set, otherwise `~/.local/share/GAME`. Files and assets keep their exact capitals. Sound goes through SDL's available audio driver. Runs with `--offscreen` or `--replay` do not alter the player's saves.

For a machine without a display, `--offscreen --frames N` automatically uses SDL's offscreen driver when the usual video drivers cannot start. No display environment variables are needed. An explicit `SDL_VIDEO_DRIVER` (or the older `SDL_VIDEODRIVER`) keeps its choice. A visible run without a display says to use `--offscreen`.

To check it:

```sh
sh tools/platform/linux-smoke.sh
python3 tools/platform/games.py /absolute/pictures
python3 tools/platform/no-display.py /absolute/pictures/cube
```

The first command opens a hidden SDL offscreen window and checks every pixel of a Vulkan render. The second runs Swarm, Harbour and the 3D cube for three fixed steps and saves their read-back PNGs. Run it on Windows too, then add `--against /folder/of/windows-pictures` on Linux. It compares RGB separately inside shapes and around edges; it also refuses empty pictures and damaged PNGs. `--window` explicitly adds two presented frames in a 320 by 180 window. X11 or Wayland is needed for presentation; SDL's `offscreen` driver has no presentable Vulkan surface.

The first tested builds use Debian 13 and require glibc 2.38. They also ran on Ubuntu 24.04 under WSLg with lavapipe. To distribute to older systems, build SDL and the game against an older sysroot or on the oldest supported system. Static SDL does not make glibc static. `readelf --version-info PROGRAM` lists the versions a release needs. `BLOOD_CPU=generic` builds for older x86-64 processors.

The engine's native Vulkan backend is optional. On Ubuntu, `sudo apt install libvulkan1 mesa-vulkan-drivers` supplies a loader and the software driver; `libvulkan-dev` also supplies the loader and its development link name. Run `sh tools/platform/link-vulkan.sh` once after adding the backend. Blood 0.0.27 keeps library search folders inside the package, so this copies a regular loader file into its private link folder. No system files change, and no Vulkan headers or SDK are needed. `sack run` and `sack pack` name this command when the copy is missing. A finished game still loads its player's `libvulkan.so.1`; a machine without it cannot start the program.

Both X11 and Wayland are supported. `blood run platform_probe.main -- native` presents two frames in a small window with SDL fallback disabled. WSLg with lavapipe has run that check through X11 and through Wayland.
