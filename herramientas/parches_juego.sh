#!/bin/bash
# Compila los parches de Harvest Moon 64: Recompiled (los que lleva dentro el .exe) para
# que el emulador de pruebas los cargue debajo de los mods, como el juego de verdad.
# Desde la raíz del repositorio:
#   bash herramientas/parches_juego.sh <HarvestMoon64Recomp> mod/hm64-decomp tmp/parches.elf
set -e
R=$(realpath "$1") D=$(realpath "$2") SAL=$(realpath -m "$3") M=$(realpath mod/include)
C=${LLVM:-/usr/lib/llvm-18/bin}
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp "$R"/patches/*.[ch] "$R"/patches/*.ld "$T"; cd "$T"
# Los mismos avisos y rutas que patches/Makefile.
I="-I dummy_headers -I $D -I $D/src -I $D/include -I $D/lib/libmus/include/PR -I $D/lib -I $D/lib/libultra/include
   -I $D/lib/nusys-1/include -I $D/lib/libultra/include/PR -I $M"
mkdir -p dummy_headers
# Fuera: el volumen, la segunda pantalla de Android y dónde cae la lluvia en pantalla ancha.
rm audio_volume.c dualscreen.c weather.c
for f in *.c; do
    $C/clang -target mips -mips2 -mabi=32 -O2 -G0 -mno-abicalls -mno-odd-spreg -mno-check-zero-division -fomit-frame-pointer \
        -ffast-math -fno-unsafe-math-optimizations -fno-builtin-memset -w -nostdinc -DF3DEX_GBI_2 -D_LANGUAGE_C -DMIPS $I \
        -c "$f" -o "${f%.c}.o" &
done
mal=0; for p in $(jobs -p); do wait "$p" || mal=1; done; [ $mal = 0 ]
$C/ld.lld ./*.o -nostdlib -T patches.ld -T syms.ld --unresolved-symbols=ignore-all --emit-relocs -o patches.elf
cp patches.elf "$SAL"; ls -la "$SAL"
