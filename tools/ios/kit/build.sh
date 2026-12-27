#!/bin/bash
# Kiln Northbank NB4-R1. Run from the extracted private kit on Apple silicon.
set -euo pipefail
umask 077
kit=$(cd "$(dirname "$0")" && pwd -P)
cd "$kit"
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || {
    echo "Requires macOS on Apple silicon and the iPhoneOS SDK." >&2
    exit 2
}
for tool in git python3 cmake xcodebuild xcrun shasum zip plutil; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 2; }
done
unset APP_STAGE GITHUB_STEP_SUMMARY KILN_DEMO KILN_CHECK KILN_SOURCE_PACKS
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_CONFIG_COUNT
unset CMAKE_GENERATOR SDKROOT ARCHS CFLAGS CXXFLAGS CPPFLAGS LDFLAGS
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 COPYFILE_DISABLE=1
shasum -a 256 -c SHA256SUMS > /dev/null
python3 -B -c 'import sys, venv, ensurepip
if sys.version_info < (3,9): sys.exit("Requires Python 3.9+ with venv and pip")'
python3 -B verify.py
mode=$(python3 -B -c 'import json; print(json.load(open("build.json"))["mode"])')
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-version
base=$(mktemp -d "${TMPDIR:-/tmp}/kiln-nb4.XXXXXXXX")
echo "Temporary workspace $base"
mkdir "$base/stage" "$base/home" "$base/return"
export TMPDIR="$base/" RUNNER_TEMP="$base/stage" HOME="$base/home"
export XDG_CACHE_HOME="$HOME/.cache" GIT_TERMINAL_PROMPT=0 GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null PIP_CONFIG_FILE=/dev/null PIP_NO_CACHE_DIR=1
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 KILN_WHEELS="$kit/inputs"
cp -R "$kit/Xcode" "$RUNNER_TEMP/out"
cp -R "$kit/source" "$base/source"

if [[ $mode == offline ]]; then
    export KILN_SOURCE_PACKS="$kit/inputs" GIT_ALLOW_PROTOCOL=file
elif [[ $mode == compact ]]; then
    export GIT_ALLOW_PROTOCOL=https
    template=${KILN_IOS_TEMPLATE:-}
    if [[ -z "$template" ]]; then
        for tool in curl unzip; do command -v "$tool" >/dev/null; done
        url=https://github.com/godotengine/godot-builds/releases/download/4.8-stable/Godot_v4.8-stable_export_templates.tpz
        curl -fsSL --retry 3 "$url" -o "$base/templates.tpz"
        echo "b8469c093e25fab3b78c8e3e12474cd962550116ba363eac7bb83adc9c730c78  $base/templates.tpz" | shasum -a 256 -c -
        template="$base/ios.zip"
        unzip -p "$base/templates.tpz" templates/ios.zip > "$template"
    fi
    python3 -B "$kit/verify.py" --restore "$template" "$RUNNER_TEMP/out"
else
    exit 2
fi

cd "$base/source"
bash tests/ios/native.sh iphoneos "$RUNNER_TEMP"
bash tests/ios/xcode.sh "$RUNNER_TEMP" iphoneos
cd "$RUNNER_TEMP/out/bin"
test -s Kiln.app/Frameworks/Pilot.framework/Pilot
mkdir Payload
cp -R Kiln.app Payload/
archive="$base/return/Kiln-Northbank-NB4-R1-unsigned.ipa"
zip -q -r "$archive" Payload
cd "$base/return"
{
    echo "Kiln Northbank Works NB4-R1 / $mode / NB1 base 232be5ab176c68e0b530d3c42b8b6f1fe8077bfd"
    xcodebuild -version
    echo "iPhoneOS SDK $(xcrun --sdk iphoneos --show-sdk-version)"
    python3 -B "$kit/verify.py" --ipa "$archive"
} | tee result.txt
echo "Private output folder $PWD"
