#!/bin/sh
# Optional Linux tools. Keep upstream sources, the observer and binaries separate.
set -eu
cd "$(dirname "$0")/.."
case "${1:-}" in
    asm|test) ;;
    *) echo "usage: sh verify/tools.sh asm|test" >&2; exit 2 ;;
esac
src="$PWD/deps/verify"
out="$PWD/build/tools"
mkdir -p "$src" "$out"
jobs=${JOBS:-2}

checkout_pin() {
    dest="$src/$1"
    if [ ! -e "$dest" ]; then
        git init -q "$dest"
        git -C "$dest" remote add origin "https://github.com/$2.git"
    fi
    if [ ! -d "$dest/.git" ]; then
        echo "Expected a dedicated checkout at $dest" >&2
        exit 1
    fi
    if ! git -C "$dest" rev-parse --verify -q HEAD >/dev/null; then
        git -C "$dest" fetch -q --depth=1 origin "$3"
        git -C "$dest" checkout -q --detach "$3"
    fi
    if [ "$(git -C "$dest" rev-parse HEAD)" != "$3" ] || ! git -C "$dest" diff --quiet HEAD --; then
        echo "Unexpected revision or edited files under $dest. Expected $3." >&2
        exit 1
    fi
}

checkout_pin cc65 cc65/cc65 568b49d4794efd9e65b376452a2ea2883dde4363
# Both targets share an archive, so let make build them in order.
make -C "$src/cc65" ca65 ld65
cp "$src/cc65/bin/ca65" "$src/cc65/bin/ld65" "$out"
if [ "$1" = asm ]; then
    echo "Add $out to PATH for the assembler and linker"
    exit 0
fi

checkout_pin nestopia libretro/nestopia f7f5868259ded630f4d6a6cb5837d11425b37864
checkout_pin fceumm libretro/libretro-fceumm e13f3b02101e8e2a73633dd4f86c5a2ee2def8df
checkout_pin mesen libretro/Mesen db07fcfce64cb09e95b4c61bff39d94c457eeddb
checkout_pin chips floooh/chips 7ef8776f637a6424ac615da64de6b968b06de791
obs="$src/observer"
patch="$PWD/verify/nestopia-cycle-observer.patch"
if [ ! -e "$obs" ]; then
    git -C "$src/nestopia" worktree add -q --detach "$obs" HEAD
fi
test -f "$obs/.git"
test "$(git -C "$obs" rev-parse HEAD)" = "$(git -C "$src/nestopia" rev-parse HEAD)"
if git -C "$obs" diff --quiet HEAD --; then
    git -C "$obs" apply "$patch"
fi
git -C "$obs" apply --reverse --check "$patch"
make -j"$jobs" -C "$src/nestopia/libretro"
make -j"$jobs" -C "$src/fceumm"
make -j"$jobs" -C "$src/mesen/Libretro"
make -j"$jobs" -C "$obs/libretro"

frontend() {
    "${CC:-cc}" -std=c99 -O2 -I"$src/nestopia/libretro/libretro-common/include" \
        verify/headless.c "$2" -o "$out/$1"
}
frontend nestopia "$src/nestopia/libretro/nestopia_libretro.so"
frontend fceumm "$src/fceumm/fceumm_libretro.so"
frontend mesen "$src/mesen/Libretro/mesen_libretro.so"
frontend observer "$obs/libretro/nestopia_libretro.so"
for name in sector_poses poses; do
    "${CC:-cc}" -std=c11 -O3 -Wall -Wextra -fopenmp -I"$src/chips/chips" \
        "verify/$name.c" -o "$out/$name"
done
echo "Tools ready in $out. Keep deps/verify in place for the dynamically linked cores."
