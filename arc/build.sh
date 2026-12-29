#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
dir="${ARC_BUILD:-build/arc}"
mkdir -p "$dir"
if [ "${1:-full}" != asm ]; then
    "${PYTHON:-python3}" arc/compile.py "$dir"
    "${PYTHON:-python3}" arc/fleet.py "$dir"
fi
targets="paced fast free compact still lit20 lit25 lit30 meter vault"
if [ "${ARC_CONTROL:-0}" = 1 ]; then targets="$targets control meter-control vault-control"; fi
for target in $targets; do
    flags=
    if [ "$target" = free ]; then flags='-D UNCAPPED'; fi
    if [ "$target" = fast ]; then flags='-D PACE25'; fi
    if [ "$target" = compact ]; then flags='-D COMPACT'; fi
    if [ "$target" = still ]; then flags='-D STILL'; fi
    if [ "$target" = lit20 ]; then flags='-D LIGHTING'; fi
    if [ "$target" = lit25 ]; then flags='-D LIGHTING -D PACE25'; fi
    if [ "$target" = lit30 ]; then flags='-D LIGHTING -D UNCAPPED'; fi
    if [ "$target" = control ]; then flags='-D LIGHTING -D UNCAPPED -D NO_AMBIENCE'; fi
    if [ "$target" = meter ]; then flags='-D LIGHTING -D UNCAPPED -D INSTRUMENTS'; fi
    if [ "$target" = meter-control ]; then flags='-D LIGHTING -D UNCAPPED -D INSTRUMENTS -D NO_AMBIENCE'; fi
    if [ "$target" = vault ]; then flags='-D LIGHTING -D UNCAPPED -D INSTRUMENTS -D VAULT'; fi
    if [ "$target" = vault-control ]; then flags='-D LIGHTING -D UNCAPPED -D INSTRUMENTS -D VAULT -D NO_AMBIENCE'; fi
    "${CA65:-ca65}" $flags -g -I src -I "$dir" -I arc --bin-include-dir "$dir" -l "$dir/$target.lst" -o "$dir/$target.o" arc/main.s
    "${LD65:-ld65}" -C arc/cart.cfg -m "$dir/$target.map" -Ln "$dir/$target.lbl" -o "$dir/$target.nes" "$dir/$target.o"
done
