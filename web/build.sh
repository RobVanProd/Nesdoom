#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Run from the repository root with Emscripten 4.0.22 on PATH. Keep
# WebAssembly objects separate from those used in the native tests.
set -eu
d=${PLAY_BUILD:-build/player}
src="$d/nestopia"
mkdir -p "$src"
if [ ! -f "$src/libretro/Makefile" ]; then
    if [ ! -f "$d/Nestopia-f7f5868.tar.gz" ]; then
        if [ -f web/Nestopia-f7f5868.tar.gz ]; then
            cp web/Nestopia-f7f5868.tar.gz "$d/"
        else
            git -C deps/verify/nestopia archive --format=tar.gz f7f5868259ded630f4d6a6cb5837d11425b37864 > "$d/Nestopia-f7f5868.tar.gz"
        fi
    fi
    tar -xzf "$d/Nestopia-f7f5868.tar.gz" -C "$src"
fi
make -s -j"${JOBS:-2}" -C "$src/libretro" platform=emscripten CC=emcc CXX=em++ AR=emar \
    'GIT_VERSION=" f7f5868"' 'CPPFLAGS=-fexceptions'
emcc -O3 -std=c99 -Wall -Wextra -I "$src/libretro/libretro-common/include" \
    -c web/host.c -o "$d/host.o"
# Upstream emits an ar archive with a historical .bc extension.
cp "$src/libretro/nestopia_libretro_emscripten.bc" "$d/nestopia.a"
em++ -O3 -fexceptions "$d/host.o" "$d/nestopia.a" \
    --no-entry -sMODULARIZE -sEXPORT_NAME=CreateNestopia -sENVIRONMENT=web,node \
    -sSINGLE_FILE=1 -sSINGLE_FILE_BINARY_ENCODE=0 -sEXPORTED_RUNTIME_METHODS=HEAPU8,HEAP16 \
    -sINITIAL_MEMORY=33554432 -sSTACK_SIZE=2097152 -sALLOW_MEMORY_GROWTH=1 \
    -o "$d/nestopia.js"
