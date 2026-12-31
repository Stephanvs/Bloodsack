#!/bin/sh
# Build our pinned SDL in one private folder. Nothing is installed into the system.
# Usage: sh tools/platform/build-sdl.sh /absolute/folder [--bootstrap]
# --bootstrap unpacks Debian/Ubuntu development packages there, without sudo.
set -eu
[ "$#" -ge 1 ] && [ "$#" -le 2 ] || { echo "usage: $0 /absolute/folder [--bootstrap]" >&2; exit 2; }
case "$1" in /*) ;; *) echo "give an absolute output folder" >&2; exit 2 ;; esac
case "${2:-}" in ''|--bootstrap) ;; *) echo "unknown option: $2" >&2; exit 2 ;; esac
mkdir -p "$1"
root=$(cd "$1" && pwd -P)
[ "$root" != / ] || { echo "the output folder cannot be /" >&2; exit 2; }
mkdir -p "$root/tmp" "$root/downloads"
export TMPDIR="$root/tmp"
case "$(uname -s)" in Linux) ;; *) echo "this script builds SDL for Linux" >&2; exit 2 ;; esac

if [ "${2:-}" = --bootstrap ]; then
    # apt authenticates against the machine's package lists; download and extraction change no system files.
    mkdir -p "$root/debs" "$root/sysroot"
    cd "$root/debs"
    apt-get download cmake cmake-data make pkgconf pkgconf-bin libpkgconf3 \
        libjsoncpp26 librhash1 libuv1t64 libarchive13t64 \
        libc6 libc6-dev linux-libc-dev libgcc-s1 libgcc-14-dev \
        libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev \
        libxi-dev libxss-dev libxtst-dev libxkbcommon-dev libwayland-dev libwayland-bin \
        x11proto-dev xtrans-dev libxcb1-dev libffi-dev \
        wayland-protocols libdecor-0-dev libegl-dev libasound2-dev \
        libpulse-dev libudev-dev libdbus-1-dev \
        libx11-6 libxext6 libxrandr2 libxcursor1 libxfixes3 libxi6 libxss1 libxtst6 \
        libxkbcommon0 libxcb1 libffi8 libwayland-client0 libwayland-cursor0 \
        libwayland-egl1 libwayland-server0 libdecor-0-0 libegl1 libasound2t64 \
        libpulse0 libudev1 libdbus-1-3
    for package in ./*.deb; do dpkg-deb -x "$package" "$root/sysroot"; done
    export PATH="$root/sysroot/usr/bin:$PATH"
    export LD_LIBRARY_PATH="$root/sysroot/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
    export PKG_CONFIG_PATH="$root/sysroot/usr/lib/x86_64-linux-gnu/pkgconfig:$root/sysroot/usr/share/pkgconfig"
    export PKG_CONFIG_SYSROOT_DIR="$root/sysroot"
    export CMAKE_PREFIX_PATH="$root/sysroot/usr"
    export CFLAGS="${CFLAGS:-} --sysroot=$root/sysroot"
    export LDFLAGS="${LDFLAGS:-} --sysroot=$root/sysroot -L$root/sysroot/usr/lib/gcc/x86_64-linux-gnu/14"
fi
for tool in curl sha256sum tar cmake make; do command -v "$tool" >/dev/null || { echo "missing $tool; use --bootstrap on Debian 13" >&2; exit 1; }; done

version=3.4.22
archive="$root/downloads/SDL3-$version.tar.gz"
if [ ! -f "$archive" ]; then
    curl -fL "https://github.com/libsdl-org/SDL/releases/download/release-$version/SDL3-$version.tar.gz" -o "$archive"
fi
echo "60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427  $archive" | sha256sum -c -
[ -d "$root/SDL3-$version" ] || tar -xzf "$archive" -C "$root"
cmake -S "$root/SDL3-$version" -B "$root/build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$root/install" -DCMAKE_INSTALL_LIBDIR=lib \
    -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF \
    -DSDL_CAMERA=OFF -DSDL_RENDER=OFF -DSDL_VULKAN=ON -DSDL_OFFSCREEN=ON \
    -DSDL_X11=ON -DSDL_WAYLAND=ON -DSDL_UNIX_CONSOLE_BUILD=ON
cmake --build "$root/build" --parallel "${JOBS:-4}"
cmake --install "$root/build"
echo "PASS SDL $version: $root/install/lib/libSDL3.so.0"
echo "Copy install/lib and install/include into engine/platform/vendor/sdl3/linux before building a game."
