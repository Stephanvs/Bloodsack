#!/bin/sh
# Prepared for macOS arm64; never run on a Mac yet. Uses installed Xcode tools and CMake.
set -eu
repo=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd -P)
[ "$(uname -sm)" = 'Darwin arm64' ] || { echo 'this script needs an Apple Silicon Mac' >&2; exit 2; }
case "${1:-}" in /*) ;; *) echo "usage: $0 /absolute/private-build-folder" >&2; exit 2 ;; esac
for tool in curl shasum tar cmake xcrun; do command -v "$tool" >/dev/null || { echo "missing $tool" >&2; exit 1; }; done
xcrun --sdk macosx --show-sdk-path >/dev/null
mkdir -p "$1"
root=$(cd "$1" && pwd -P)
[ "$root" != / ] || exit 2
mkdir -p "$root/tmp"
export TMPDIR="$root/tmp"
archive="$root/SDL3-3.4.22.tar.gz"
[ -f "$archive" ] || curl -fL 'https://github.com/libsdl-org/SDL/releases/download/release-3.4.22/SDL3-3.4.22.tar.gz' -o "$archive"
echo "60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427  $archive" | shasum -a 256 -c -
[ -d "$root/SDL3-3.4.22" ] || tar -xzf "$archive" -C "$root"
cmake -S "$root/SDL3-3.4.22" -B "$root/build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0 \
    -DCMAKE_INSTALL_PREFIX="$root/install" -DCMAKE_INSTALL_LIBDIR=lib \
    -DSDL_STATIC=ON -DSDL_SHARED=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_CAMERA=OFF -DSDL_RENDER=OFF
cmake --build "$root/build" --parallel "${JOBS:-4}"
cmake --install "$root/build"
dest="$repo/engine/platform/vendor/sdl3/macos-arm64"
mkdir -p "$dest/lib" "$dest/include"
cp -L "$root/install/lib/libSDL3.a" "$dest/lib/libSDL3.a"
cp -rL "$root/install/include/." "$dest/include/"
echo 'PASS SDL archive built for macOS arm64; a game must still be run and checked on this Mac'
