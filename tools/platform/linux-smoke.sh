#!/bin/sh
# Run from the workspace root after build-sdl.sh. SDL is linked into the test program.
set -eu
export SDL_VIDEODRIVER=offscreen SDL_AUDIO_DRIVER=dummy
# SDL's offscreen driver has no presentable Vulkan surface. This first check proves the window,
# Vulkan rendering and read-back separately. games.py --window checks presentation on X11/Wayland.
blood test engine/platform -k 'SDL Vulkan opens a hidden window and reads its rendered colour'
echo 'PASS SDL window, Vulkan device and 256 green pixels'
