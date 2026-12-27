#!/bin/bash
# Build V37 actual native variants from authorized prior generated data.
# No original game materials generated from elsewhere.
set -euo pipefail
[ "$#" = 8 ] || { echo "usage: $0 OWNER_WAD V31G_ROM V30_GENERATED V31G_GENERATED V34_ROOT V35_ROOT V36_ROOT OUT";exit 2; }
WAD="$(realpath "$1")";ROM="$(realpath "$2")";GB="$(realpath "$3")";FB="$(realpath "$4")";V34="$(realpath "$5")";V35="$(realpath "$6")";V36="$(realpath "$7")";O="$(realpath -m "$8")";ROOT="$PWD";mkdir -p "$O"
export OPENBLAS_NUM_THREADS=2
P="$V35/path8";D="$V35/data-fast";ST="$V36/study4";V="$V36/vocab-sparse";DB="$V36/data-translation"
python3 intervalcold/src/compile_intervals.py "$P" "$D" "$ST" "$V" "$O/compiled" >"$O/compile.log"
python3 intervalcold/src/pack_intervals.py "$O/compiled" "$DB" "$O/data" >"$O/pack.log"
build(){
 local n="$1" dir="$2" asm="$3" patch="$4";local N="$O/native-$n"
 cat >"$dir/native.cfg" <<'CFG'
MEMORY { B: start=$8000,size=$2000,file=%O,fill=yes,fillval=$ff; }
SEGMENTS { CODE: load=B,type=ro,align=$100; }
CFG
 (cd "$dir";ca65 -I . "$ROOT/intervalcold/src/$asm" -o renderer.o -l renderer.lst;ld65 -C native.cfg renderer.o -o renderer.bin -m renderer.map -Ln renderer.lbl)
 if [ -e "$dir/microprogram-relocations.json" ];then python3 intervalcold/src/link_executable.py "$dir" "$dir/renderer.lbl";fi
 python3 "$patch" "$ROM" "$dir" "$V34/labels.lbl" "$N" >"$O/$n-rom.log"
}
plane_install(){
 local n="$1" dir="$2" asm="$3" target="$4";local N="$O/native-$n"
 cat >"$dir/sparse.cfg" <<'CFG'
MEMORY { B: start=$fe60,size=$160,file=%O; }
SEGMENTS { CODE: load=B,type=ro; }
CFG
 (cd "$dir";ca65 -I . "$ROOT/intervalcold/src/$asm" -o sparse.o -l sparse.lst;ld65 -C sparse.cfg sparse.o -o sparse.bin)
 python3 intervalcold/src/relocate_nmi.py "$N/segment.nes" "$N/relocated.nes"
 python3 intervalcold/src/install_sparse_plane.py "$N/relocated.nes" "$dir/sparse.bin" "$N/$target"
}
build intervals "$O/data" native_intervals.s hardwarecolumn/src/patch_direct.py
python3 intervalcold/src/relocate_nmi.py "$O/native-intervals/segment.nes" "$O/native-intervals/relocated-control.nes"
python3 intervalcold/src/pack_scalar_lut.py "$O/data" "$ST" "$O/data-lut"
build lut "$O/data-lut" native_scalar_lut.s hardwarecolumn/src/patch_direct.py
python3 intervalcold/src/relocate_nmi.py "$O/native-lut/segment.nes" "$O/native-lut/independent.nes"
python3 intervalcold/src/pack_executable.py "$O/compiled" "$O/data" "$ST" "$D" "$O/data-exec"
build exec "$O/data-exec" native_executable.s hardwarecolumn/src/patch_direct.py
python3 intervalcold/src/relocate_nmi.py "$O/native-exec/segment.nes" "$O/native-exec/independent.nes"
python3 intervalcold/src/pack_executable.py "$O/compiled" "$O/data" "$ST" "$D" "$O/data-plane"
python3 intervalcold/src/pack_planes.py "$O/data-plane" "$V" "$ROM" "$GB" "$FB"
build plane "$O/data-plane" native_plane.s intervalcold/src/patch_plane_rom.py
plane_install plane "$O/data-plane" sparse_plane_publish.s sparse-plane.nes
for n in scripts scripts-direct;do
 python3 intervalcold/src/pack_executable.py "$O/compiled" "$O/data" "$ST" "$D" "$O/data-$n" --no-scalar-lut
 opt=();asm=script_plane_publish.s;target=compiled-plane.nes
 if [ "$n" = scripts-direct ];then opt=(--direct-binding 4);asm=direct_script_publish.s;target=direct-plane.nes;fi
 python3 intervalcold/src/pack_plane_scripts.py "$O/data-$n" "$O/compiled" "$V" "$O/data-plane" "$FB" "${opt[@]}"
 build "$n" "$O/data-$n" native_plane_scripts.s intervalcold/src/patch_plane_rom.py
 plane_install "$n" "$O/data-$n" "$asm" "$target"
done
for n in native-intervals/segment native-intervals/relocated-control native-lut/independent native-exec/independent native-plane/sparse-plane native-scripts/compiled-plane native-scripts-direct/direct-plane; do sha256sum "$O/$n.nes";done
