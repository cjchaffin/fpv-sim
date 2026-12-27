#!/bin/bash
# Local engineering build on an Apple silicon Mac. No signing account or phone.
set -euo pipefail
kit=$(cd "$(dirname "$0")" && pwd)
rev=65009b2dce798205468b2624da43949f5022b351
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || { echo "Requires Apple silicon macOS"; exit 2; }
for tool in git python3 cmake xcodebuild xcrun curl shasum unzip zip; do
    command -v "$tool" >/dev/null || { echo "Missing $tool"; exit 2; }
done
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
TMPDIR=${TMPDIR:-/tmp}
base=$(mktemp -d "$TMPDIR/kiln-phone.XXXXXXXX")
echo "Fresh workspace $base"
mkdir "$base/src" "$base/stage" "$base/home" "$base/return"
export TMPDIR="$base/" RUNNER_TEMP="$base/stage" HOME="$base/home"
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
unset APP_STAGE GITHUB_STEP_SUMMARY KILN_DEMO KILN_CHECK
cd "$base/src"
git init -q
git fetch --no-tags --depth=1 https://github.com/cjchaffin/fpv-sim.git "$rev"
git checkout --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$rev"
bash tests/ios/native.sh iphoneos "$RUNNER_TEMP"
bash tests/ios/export.sh "$RUNNER_TEMP" iphoneos
for script in transmitter.gd radio_menu.gd UdpJoystick.gd; do
    test -s "$RUNNER_TEMP/project/$script"
done
test -z "$(git status --porcelain --untracked-files=no)"
cd "$RUNNER_TEMP/out/bin"
test -f Kiln.app/Frameworks/Pilot.framework/Pilot
mkdir Payload
cp -R Kiln.app Payload/
archive="$base/return/Kiln-K5-unsigned.ipa"
COPYFILE_DISABLE=1 zip -q -r "$archive" Payload
cd "$base/return"
python3 -B "$kit/check_ipa.py" "$archive" | tee result.txt
echo "Source $rev" >> result.txt
echo "Private output folder $PWD"
