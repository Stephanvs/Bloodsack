#!/bin/sh
# Run from the workspace root after build-sdl.sh. SDL is linked into the test program.
set -eu
# Exercise the automatic fallback, without a display or an externally selected video driver.
unset DISPLAY WAYLAND_DISPLAY SDL_VIDEO_DRIVER SDL_VIDEODRIVER
export SDL_AUDIO_DRIVER=dummy
data=$(mktemp -d "${TMPDIR:-/tmp}/bloodsack-linux.XXXXXX")
export XDG_DATA_HOME="$data"
trap 'rmdir "$data/bloodsack_linux_check" "$data" 2>/dev/null || :' EXIT
# SDL's offscreen driver has no presentable Vulkan surface. This first check proves the window,
# Vulkan rendering and read-back separately. games.py --window checks presentation on X11/Wayland.
blood test engine/platform/linux_tests.blood
echo 'PASS SDL window, Vulkan read-back, keyboard, gamepad, dummy audio, files and XDG saves'
