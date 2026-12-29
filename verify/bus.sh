#!/bin/sh
# An unmodified NESDOOM ROM and a separate Nestopia CPU write observer.
set -eu
cd "$(dirname "$0")/.."
base="$PWD/deps/verify/nestopia"
obs="$PWD/deps/verify/bus"
patch="$PWD/verify/nestopia-bus.patch"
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
"${CC:-cc}" -O2 -std=c99 -I"$base/libretro/libretro-common/include" \
  verify/headless.c "$obs/libretro/nestopia_libretro.so" -o build/tools/bus-observer
