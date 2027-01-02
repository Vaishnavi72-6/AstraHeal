#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p build-arm

FLAGS=(
    -mcpu=cortex-m4
    -mthumb
    -mfloat-abi=soft
    -std=c11
    -Os
    -ffreestanding
    -ffunction-sections
    -fdata-sections
    -Wall
    -Wextra
    -Werror
    -Iembedded/include
)

for module in astraheal secded protected_memory controller mission ahv2_selector
do
    arm-none-eabi-gcc \
        "${FLAGS[@]}" \
        -c "embedded/src/${module}.c" \
        -o "build-arm/${module}.o"
done

arm-none-eabi-ar rcs \
    build-arm/libastraheal_arm.a \
    build-arm/astraheal.o \
    build-arm/secded.o \
    build-arm/protected_memory.o \
    build-arm/controller.o \
    build-arm/mission.o \
    build-arm/ahv2_selector.o

echo "===== ARM CORTEX-M4 BUILD COMPLETE ====="

arm-none-eabi-size build-arm/*.o

arm-none-eabi-readelf -h build-arm/secded.o
