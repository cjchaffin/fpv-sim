#!/bin/bash
# Offline simulator-only prototype. Use the existing verified Apple bridge.
set -euo pipefail
if [[ $# != 2 || "$1" != /* || "$2" != /* || -e "$2" ]]; then
    echo "Usage: UDID=... bash simulator.sh /existing/GateB/build /new/output" >&2
    exit 2
fi
: "${UDID:?Set UDID to a booted iPhone Simulator}"
[[ $(uname -m) = arm64 ]]
stage=$1
out=$2
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
archive="$stage/iphonesimulator-core.a"
bridge="$stage/iphonesimulator-core/bridge.o"
[[ -s "$bridge" && -s "$archive" ]] || { echo "Missing Gate B Simulator bridge or archive" >&2; exit 2; }
mkdir "$out"
export TMPDIR="$out"
app="$out/KilnK5.app"
mkdir "$app"
sdk=$(xcrun --sdk iphonesimulator --show-sdk-path)
common=(-std=c++20 -target arm64-apple-ios17.0-simulator -isysroot "$sdk"
    -O2 -ffp-contract=off -fno-fast-math -fmodules-cache-path="$out/modules"
    -DBF_STATIC -DKILN_FLIGHT_ONLY -I"$root" -I"$root/firmware"
    "$here/Pilot.cpp" "$root/tests/flight/FlightOnly.cpp"
    "$bridge" -Xlinker -force_load -Xlinker "$archive")
build() { xcrun --sdk iphonesimulator clang++ "${common[@]}" "$@"; }
inspect() {
    xcrun vtool -show-build "$1" > "$2.platform"
    grep -E 'platform[[:space:]]+IOSSIMULATOR' "$2.platform"
    xcrun nm "$1" > "$2.symbols"
    if grep -E '(_bind$|_listen$|_socket$|_connect$|_lws_|_dyad_)' "$2.symbols"; then
        echo "Unexpected transport symbols" >&2
        exit 3
    fi
    xcrun size -m "$1" > "$2.sections"
    grep '__pg_registry' "$2.sections"
}
build "$here/PilotCheck.cpp" -o "$out/pilotcheck"
inspect "$out/pilotcheck" "$out/check"
xcrun simctl spawn "$UDID" "$out/pilotcheck" | tee "$out/check.log"
grep -q 'PilotCheck PASS' "$out/check.log"
build -fobjc-arc -fblocks "$here/Cockpit.mm" -framework Foundation -framework UIKit \
    -framework SceneKit -framework QuartzCore -framework CoreGraphics -o "$app/KilnK5"
inspect "$app/KilnK5" "$out/app"
cp "$here/Info.plist" "$app/Info.plist"
plutil -lint "$app/Info.plist"
# Local ad hoc signature for the Simulator only. No identity or team.
codesign --force --sign - --timestamp=none "$app"
codesign --verify --strict "$app"
bundle=org.kilnfpv.prototype.k5sim
if xcrun simctl get_app_container "$UDID" "$bundle" app >/dev/null 2>&1; then
    echo "Prototype already installed. Use a fresh simulator to preserve it." >&2
    exit 4
fi
xcrun simctl install "$UDID" "$app"
xcrun simctl launch "$UDID" "$bundle" --kiln-demo
data=$(xcrun simctl get_app_container "$UDID" "$bundle" data)
for ((i=0; i<60; ++i)); do
    if [[ -s "$data/Documents/demo.json" ]]; then break; fi
    sleep 0.5
done
[[ -s "$data/Documents/demo.json" ]] || { echo "No live demo receipt after 30 s" >&2; exit 5; }
cp "$data/Documents/demo.json" "$out/demo.json"
python3 -B - "$out/demo.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding='utf8') as f:
    evidence = json.load(f)
print(evidence)
if not (all(evidence.get(k) is True for k in ('armed','disarmed','reset'))
        and 2800 <= evidence['ticks'] <= 3000 and evidence['peak_y'] > 1):
    raise SystemExit('Incomplete flight')
print('K5_SIM_DEMO PASS')
PY
echo "Check the field, touch controls, reset and background recovery manually."
