#!/bin/bash
# From anywhere: bash run-apple.sh macosx|iphonesimulator /absolute/GateB/build /absolute/NEW-output
set -euo pipefail
sdk=$1
stage=$2
out=$3
here=$(cd "$(dirname "$0")" && pwd)
test "$(uname -m)" = arm64
[[ "$stage" = /* && "$out" = /* && ! -e "$out" ]]
case "$sdk" in
    macosx) triple=arm64-apple-macos13; run(){ "$@"; } ;;
    iphonesimulator) triple=arm64-apple-ios17.0-simulator; test -n "$UDID"; run(){ xcrun simctl spawn "$UDID" "$@"; } ;;
    *) exit 2 ;;
esac
lib="$stage/$sdk-core.a"
bridge="$stage/$sdk-core/bridge.o"
test -s "$stage/bf_flight.h" && test -s "$lib" && test -s "$bridge" || exit 2
mkdir "$out"
export TMPDIR="$out"
xcrun --sdk "$sdk" clang++ -std=c++20 -target "$triple" -isysroot "$(xcrun --sdk "$sdk" --show-sdk-path)" \
    -O2 -ffp-contract=off -fno-fast-math -fmodules-cache-path="$out/modules" -I"$stage" \
    "$here/closed_loop.cpp" "$bridge" -Xlinker -force_load -Xlinker "$lib" -o "$out/probe"
xcrun vtool -show-build "$out/probe" > "$out/platform.txt"
cat "$out/platform.txt"
if [ "$sdk" = iphonesimulator ]; then
    grep -Eq 'platform[[:space:]]+IOSSIMULATOR' "$out/platform.txt"
else
    grep -Eq 'platform[[:space:]]+MACOS' "$out/platform.txt"
fi
xcrun nm "$out/probe" > "$out/symbols.txt"
if grep -E '(_bind$|_listen$|_socket$|_connect$|_lws_|_dyad_)' "$out/symbols.txt"; then
    echo "Unexpected networking symbols. Stop before replay." >&2
    exit 3
fi
for sym in _bf_step _configLock _configUnlock _loadEEPROMFromFile; do
    grep -E "[[:space:]]T[[:space:]]+$sym$" "$out/symbols.txt"
done
xcrun size -m "$out/probe" > "$out/sections.txt"
grep '__pg_registry' "$out/sections.txt"
for case_id in 0 1 2; do
    for n in 1 2; do
        run "$out/probe" "$case_id" "$out/case$case_id-$n.bin"
    done
done
python3 -B "$here/compare.py" "$out" | tee "$out/summary.json"
