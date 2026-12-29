#!/bin/sh
# Build a dedicated read-only instruction observer, separate from the original
# Nestopia frontend and the isolated register logger. Run verify/tools.sh test first.
set -eu
cd "$(dirname "$0")/.."
base="$PWD/deps/verify/nestopia"
obs="$PWD/deps/verify/profile"
patch="$PWD/check/cycles.patch"
test "$(git -C "$base" rev-parse HEAD)" = f7f5868259ded630f4d6a6cb5837d11425b37864
if [ ! -e "$obs" ]; then
    git -C "$base" worktree add -q --detach "$obs" HEAD
fi
test -f "$obs/.git"
test "$(git -C "$obs" rev-parse HEAD)" = "$(git -C "$base" rev-parse HEAD)"
if git -C "$obs" diff --quiet HEAD --; then
    git -C "$obs" apply "$patch"
fi
git -C "$obs" apply --reverse --check "$patch"
make -j"${JOBS:-2}" -C "$obs/libretro"
mkdir -p build/tools
lib="$base/libretro/libretro-common/include"
"${CC:-cc}" -O2 -std=c99 -I"$lib" verify/headless.c \
    "$obs/libretro/nestopia_libretro.so" -o build/tools/profile
for tool in poses equivalence; do
    "${CC:-cc}" -std=c11 -Wall -Wextra -O3 -fopenmp -Iverify -Ideps/verify/chips/chips \
        "check/$tool.c" -o "build/tools/arc-$tool"
done
# Optional input authoring tool. It is never loaded during replay.
if [ -e "$base/libretro/nestopia_libretro.so" ]; then
    "${CC:-cc}" -O2 -std=c99 -fPIC -shared -I"$lib" check/driver.c \
        "$base/libretro/nestopia_libretro.so" -o build/driver.so
fi
