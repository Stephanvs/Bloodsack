#!/bin/sh
# Run from the workspace root. The optional argument names the SDL install folder.
set -eu
sdl=${1:-engine/platform/vendor/sdl3/linux}
export LD_LIBRARY_PATH="$sdl/lib:${LD_LIBRARY_PATH:-}"
export SDL_VIDEODRIVER=offscreen SDL_AUDIO_DRIVER=dummy
# SDL's offscreen driver has no presentable Vulkan surface. This first check proves the window,
# Vulkan rendering and read-back separately. linux-games.sh checks presentation on X11/Wayland.
blood test engine/platform -k 'SDL Vulkan opens a hidden window and reads its rendered colour'
echo 'PASS SDL window, Vulkan device and 256 green pixels'
