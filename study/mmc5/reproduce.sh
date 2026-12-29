#!/bin/sh
# Build a temporary observer separately from the normal NTSC core.
set -eu
if [ "$#" != 2 ]; then
    echo "Usage: sh study/mmc5/reproduce.sh current.nes earlier.nes" >&2
    exit 2
fi
new=$(realpath "$1")
old=$(realpath "$2")
cd "$(dirname "$0")/../.."
out="$PWD/build/mmc5"
mkdir -p "$out"
ref=f7f5868259ded630f4d6a6cb5837d11425b37864
if [ -z "${NESTOPIA:-}" ]; then
    NESTOPIA="$PWD/deps/verify/nestopia"
    if ! test -d "$NESTOPIA/.git"; then
        NESTOPIA="$out/upstream"
        if ! test -d "$NESTOPIA/.git"; then
            git clone https://github.com/libretro/nestopia.git "$NESTOPIA"
        fi
    fi
fi
tmp=$(mktemp -d "$out/core.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
git -C "$NESTOPIA" archive "$ref" | tar -x -C "$tmp"
patch -p1 -d "$tmp" < study/mmc5/observe.patch
make -C "$tmp/libretro" -j"${JOBS:-2}" GIT_VERSION=f7f5868
"${CC:-cc}" -std=c11 -O2 -DTRACE_FRAME -I"$tmp/libretro/libretro-common/include" \
    verify/headless.c "$tmp/libretro/nestopia_libretro.so" -o "$tmp/trace"
for file in inspect_mmc5.py layers.py pages.py view.in.html; do
    cp "study/mmc5/$file" "$tmp/$file"
done
"${PYTHON:-python3}" "$tmp/inspect_mmc5.py" "$new" "$old"
for file in Inside-the-Light.html pages.json graphics.json; do cp "$tmp/$file" "$out/"; done
echo "Open build/mmc5/Inside-the-Light.html in your browser."
