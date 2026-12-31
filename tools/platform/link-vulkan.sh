#!/bin/sh
# Copy the system Vulkan loader's regular file for linking only. A game loads libvulkan.so.1 from
# its player's system, never this copy. No Vulkan SDK, headers, sudo or system changes are needed.
set -eu
repo=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd -P)
[ "$(uname -sm)" = 'Linux x86_64' ] || { echo 'this script is for Linux x86-64' >&2; exit 2; }
loader=${VULKAN_LOADER:-}
if [ -z "$loader" ]; then
    for path in /usr/lib/x86_64-linux-gnu/libvulkan.so.1 /lib/x86_64-linux-gnu/libvulkan.so.1 /usr/lib64/libvulkan.so.1 /usr/lib/libvulkan.so.1; do
        if [ -f "$path" ]; then loader=$path; break; fi
    done
fi
[ -n "$loader" ] && [ -f "$loader" ] || { echo 'no system libvulkan.so.1; install a Vulkan loader and driver' >&2; exit 1; }
mkdir -p "$repo/engine/vulkan/vendor/linux"
cp -L "$loader" "$repo/engine/vulkan/vendor/linux/libvulkan.so"
echo 'PASS native Vulkan link library (system libvulkan.so.1)'
