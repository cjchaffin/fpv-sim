#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
cd "$1"
udid=$(cat udid)
xcrun simctl bootstatus "$udid" -b
app="$PWD/out/bin/Kiln.app"
id=org.kiln.practice
mkdir -p evidence
sdk=iphonesimulator
source "$src/embed.sh"
# Local Simulator ad hoc signatures only. No identity, provisioning or device.
codesign --force --sign - "$fw"
codesign --force --sign - "$app"
sim(){ xcrun simctl "$@"; }
sim install "$udid" "$app"
data=$(sim get_app_container "$udid" "$id" data)
trap 'tail -60 "$PWD"/app*.txt || true' EXIT
wait_for(){
    for _ in {1..90}; do
        file=$(find "$data" -name "$1.json" -size +0c | head -1)
        if [[ -n "$file" ]]; then
            cp "$file" "evidence/$2.json"
            cat "$file"
            return
        fi
        sleep 1
    done
    sim io "$udid" screenshot evidence/failure.png
    exit 1
}
SIMCTL_CHILD_KILN_DEMO=1 sim launch --stdout="$PWD/app.txt" --stderr="$PWD/app-error.txt" "$udid" "$id"
wait_for start first
wait_for flight flight
wait_for range_rendered range_rendered
sim io "$udid" screenshot evidence/k5.png
find "$data" -name range.png -type f -exec cp {} evidence/ \;
sim launch "$udid" com.apple.Preferences
wait_for suspended suspended
sim launch "$udid" "$id"
wait_for resumed resumed
sim terminate "$udid" "$id"
SIMCTL_CHILD_KILN_CHECK=1 sim launch "$udid" "$id"
wait_for gestures gestures
wait_for radio radio
wait_for start second
wait_for radio_flight radio_flight
wait_for setup_rendered setup_rendered
find "$data" -name setup.png -type f -exec cp {} evidence/ \;
test -s evidence/range.png
test -s evidence/setup.png
sim io "$udid" screenshot evidence/menu.png
python3 - <<'PY'
import json
def read(key):
    with open("evidence/" + key + ".json") as f:
        data = json.load(f)
    assert data["ok"]
    return data
assert read("first")["launch"] == 1
r = read("radio_flight")
assert r["launch"] == 2 and r["armed"] and r["peak"] > .2
f = read("flight")
assert f["ticks"] >= 1600 and f["peak"] > 1 and f["armed"]
for key in ("suspended","resumed","second","gestures","radio"):
    d = read(key)
    assert d["paused"] and not d["armed"]
assert read("second")["launch"] == read("gestures")["launch"] == 2
print("PASS Simulator K5 flight, suspension, resume and cold load")
PY
