#!/bin/bash
# Run from clone root. Only use a fresh, external staging directory.
set -euo pipefail
sdk=$1
stage=$2
mode=$3
test "$(uname -m)" = arm64
case "$sdk" in
  macosx) triple=arm64-apple-macos13; run() { "$@"; } ;;
  iphonesimulator) triple=arm64-apple-ios17.0-simulator
    udid=$4; run() { xcrun simctl spawn "$udid" "$@"; } ;;
  *) exit 2 ;;
esac
src="$PWD/tests/ios"
build="$stage/$sdk-$mode"
mkdir "$build"
export TMPDIR="$build"
flags=(-isysroot "$(xcrun --sdk "$sdk" --show-sdk-path)" -target "$triple"
       -I"$stage" -O2 -ffp-contract=off -fno-fast-math -fmodules-cache-path="$build/modules")
cc() { xcrun --sdk "$sdk" clang "${flags[@]}" -std=c11 "$@"; }
cxx() { xcrun --sdk "$sdk" clang++ "${flags[@]}" -std=c++20 "$@"; }
case "$mode" in
  fixture)
    cc "$src/probe.c" -o "$build/probe"
    run "$build/probe" fixture "$src/inputs.bin" "$src/desktop.bin" ;;
  core)
    # Archive must contain the patched core and config/log dependencies for this SDK.
    lib="$stage/$sdk-core.a"
    test -s "$lib"
    fpv="$LIBFPV_ROOT"
    cc -DKILN_CORE -c "$src/probe.c" -o "$build/probe.o"
    cc -c "$stage/replay.c" -o "$build/replay.o"
    cxx -DFMT_HEADER_ONLY=1 -I"$fpv/include" -I"$fpv/src/server" -I"$fpv/src/shared" \
      -I"$fpv/src/client" -I"$fpv/third_party/SimITL/src" -I"$fpv/third_party/SimITL/lib" \
      -I"$fpv/third_party/fmt/include" -c "$stage/apple_bridge.cpp" -o "$build/bridge.o"
    cxx "$build/"*.o -Xlinker -force_load -Xlinker "$lib" -o "$build/probe"
    for run in 1 2; do
      run "$build/probe" core "$src/inputs.bin" "$build/$run.bin"
      python3 -B "$src/parity.py" compare "$build/$run.bin"
    done
    cmp "$build/1.bin" "$build/2.bin" ;;
  *) exit 2 ;;
esac
