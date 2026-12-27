#!/bin/bash
# Reuse an offline Gate B build and the original frozen Gate C comparator.
set -euo pipefail
if [[ $# != 4 ]]; then
    echo "Usage: bash apple-preview.sh macosx|iphonesimulator /GateB/build /GateC /new-output" >&2
    exit 2
fi
sdk=$1
stage=$2
reference=$3
out=$4
root=$(cd "$(dirname "$0")/../.." && pwd)
[[ $(uname -m) = arm64 && "$stage" = /* && "$reference" = /* && "$out" = /* && ! -e "$out" ]]
case "$sdk" in
    macosx)
        platform=MACOS
        triple=arm64-apple-macos13
        run(){ "$@"; } ;;
    iphonesimulator)
        platform=IOSSIMULATOR
        triple=arm64-apple-ios17.0-simulator
        test -n "$UDID"
        run(){ xcrun simctl spawn "$UDID" "$@"; } ;;
    *) exit 2 ;;
esac
lib="$stage/$sdk-core.a"
bridge="$stage/$sdk-core/bridge.o"
test -s "$bridge" && test -s "$lib" && test -s "$reference/compare.py" || exit 2
mkdir "$out"
export TMPDIR="$out"
xcrun --sdk "$sdk" clang++ -std=c++20 -target "$triple" \
    -isysroot "$(xcrun --sdk "$sdk" --show-sdk-path)" \
    -O2 -ffp-contract=off -fno-fast-math -fmodules-cache-path="$out/modules" \
    -DBF_STATIC -DKILN_FLIGHT_ONLY -I"$root" -I"$root/firmware" \
    "$root/tests/flight/ClosedLoop.cpp" "$root/tests/flight/FlightOnly.cpp" \
    "$bridge" -Xlinker -force_load -Xlinker "$lib" -o "$out/probe"
xcrun vtool -show-build "$out/probe" > "$out/platform.txt"
grep -E "platform[[:space:]]+$platform$" "$out/platform.txt"
xcrun nm "$out/probe" > "$out/symbols.txt"
if grep -E '(_bind$|_listen$|_socket$|_connect$|_lws_|_dyad_)' "$out/symbols.txt"; then
    echo "Unexpected network symbols" >&2
    exit 3
fi
for sym in _bf_step _configLock _configUnlock _loadEEPROMFromFile; do
    grep -E "[[:space:]]T[[:space:]]+$sym$" "$out/symbols.txt"
done
xcrun size -m "$out/probe" > "$out/sections.txt"
grep '__pg_registry' "$out/sections.txt"
for scenario in 0 1 2; do
    for repeat in 1 2; do
        run "$out/probe" "$scenario" "$out/case$scenario-$repeat.bin"
    done
done
python3 -B "$reference/compare.py" "$out" | tee "$out/summary.json"
python3 -B - "$out/summary.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf8") as stream:
    rows = json.load(stream)
if len(rows) != 3 or not all(row["windows_equal"] and row["repeat_equal"] for row in rows):
    raise SystemExit("The 1.6 host differed from the frozen Gate C replay")
print("K5_PREVIEW PASS 6 exact traces on this SDK")
PY
