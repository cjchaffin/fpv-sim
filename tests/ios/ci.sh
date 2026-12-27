#!/bin/bash
# Run from repository root. All generated files live under a fresh external directory.
set -euo pipefail
sdk=$1
src="$PWD/tests/ios"
stage=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/kiln.XXXXXXXX")/build
test "$(uname -m)" = arm64
uname -m
xcodebuild -version
xcrun --sdk "$sdk" --show-sdk-version
cmake --version
summary() { echo "- $sdk / $*" | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"; }
case "$sdk" in
  macosx)
    triple=arm64-apple-macos13
    deploy=13.0
    platform=MACOS
    # Start each native probe with only its standard streams, like the timing runs.
    run() { python3 -c 'import subprocess, sys; sys.exit(subprocess.call(sys.argv[1:], close_fds=True))' "$@"; }
    set -- ;;
  iphonesimulator)
    triple=arm64-apple-ios17.0-simulator
    deploy=17.0
    platform=IOSSIMULATOR
    udid=$(xcrun simctl list devices available -j | python3 -c '
import json, sys
choices = [(tuple(map(int, runtime.split(".iOS-")[1].split("-"))), device["udid"])
           for runtime, devices in json.load(sys.stdin)["devices"].items()
           if ".iOS-" in runtime for device in devices if device["name"].startswith("iPhone")]
if not choices:
    sys.exit("No available iPhone Simulator")
print(max(choices)[1])')
    if [[ -z "${APP_STAGE:-}" ]]; then
        xcrun simctl bootstatus "$udid" -b
        xcrun simctl list devices booted
    fi
    run() { xcrun simctl spawn "$udid" "$@"; }
    set -- -DCMAKE_SYSTEM_NAME=iOS ;;
  iphoneos)
    triple=arm64-apple-ios17.0
    deploy=17.0
    platform=IOS
    test -n "${APP_STAGE:-}"
    set -- -DCMAKE_SYSTEM_NAME=iOS ;;
  *) exit 2 ;;
esac

python3 -B "$src/prepare.py" "$stage"
flags=(-isysroot "$(xcrun --sdk "$sdk" --show-sdk-path)" -target "$triple"
       -I"$stage" -O2 -ffp-contract=off -fno-fast-math -fmodules-cache-path="$stage/modules")
cc() { xcrun --sdk "$sdk" clang "${flags[@]}" -std=c11 "$@"; }
cxx() { xcrun --sdk "$sdk" clang++ "${flags[@]}" -std=c++20 "$@"; }

if [[ -z "${APP_STAGE:-}" ]]; then
echo "::group::Gate A input fixture"
python3 -B "$src/vectors.py" inputs "$stage/inputs.bin"
cc "$src/probe.c" -o "$stage/fixture"
if [ "$sdk" = macosx ]; then
    # The hosted shell may have an unlimited soft open-file limit.
    echo "Original soft file limit: $(ulimit -Sn)"
    if [ "$(ulimit -Sn)" = unlimited ] || [ "$(ulimit -Sn)" -gt 1024 ]; then
        ulimit -Sn 1024
    fi
fi
run "$stage/fixture" inputs "$stage/inputs.bin" -
summary "ABI 1 and 2,000 frozen inputs passed. Output fixture pending Gate B."
echo "::endgroup::"

fi
echo "::group::Build pinned firmware"
export GIT_COMMITTER_NAME="Kiln CI" GIT_COMMITTER_EMAIL="github-actions[bot]@users.noreply.github.com"
python3 -B "$src/stage_core.py" "$stage" "$sdk"
fpv="$stage/$sdk-src"
cmake -S "$fpv" -B "$stage/core" \
  -DKILN_STAGE="$stage" -DKILN_SDK="$sdk" -DCMAKE_OSX_ARCHITECTURES=arm64 \
  -DCMAKE_OSX_SYSROOT="$sdk" -DCMAKE_OSX_DEPLOYMENT_TARGET="$deploy" \
  -DCMAKE_BUILD_TYPE=Release -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
  -DLIBFPV_WITH_SDL=OFF -DLIBFPV_WITH_OVERLAY=OFF \
  -DLIBFPV_BUILD_EXAMPLES=OFF -DLIBFPV_BUILD_TESTS=OFF "$@"
cmake --build "$stage/core" --target kiln_archive --parallel 3 > "$stage/build.log" 2>&1 || {
    tail -100 "$stage/build.log"; exit 1;
}
lib="$stage/$sdk-core.a"
test -s "$lib"
cc -DKILN_CORE -c "$src/probe.c" -o "$stage/probe.o"
cc -I"$src" -c "$stage/replay.c" -o "$stage/replay.o"
cxx -DBF_STATIC -DFMT_HEADER_ONLY=1 -I"$fpv/include" -I"$fpv/src/server" -I"$fpv/src/shared" \
  -I"$fpv/src/client" -I"$fpv/third_party/SimITL/src" -I"$fpv/third_party/SimITL/lib" \
  -I"$fpv/third_party/fmt/include" -c "$stage/apple_bridge.cpp" -o "$stage/bridge.o"
echo "::endgroup::"

if [[ -n "${APP_STAGE:-}" ]]; then
    source "$src/extension.sh"
    exit 0
fi

link_probe() {
    local probe=$1
    shift
    cxx "$@" "$stage/bridge.o" -Xlinker -force_load -Xlinker "$lib" -o "$probe"
    xcrun vtool -show-build "$probe" | tee "$probe.platform"
    grep -Eq "platform[[:space:]]+$platform$" "$probe.platform"
    xcrun nm "$probe" > "$probe.symbols"
    if grep -E '(_bind$|_listen$|_socket$|_connect$|_lws_|_dyad_)' "$probe.symbols"; then
        echo "Unexpected networking symbols" >&2
        exit 3
    fi
    for sym in _bf_step _configLock _configUnlock _loadEEPROMFromFile; do
        grep -E "[[:space:]]T[[:space:]]+$sym$" "$probe.symbols"
    done
    xcrun size -m "$probe" | grep '__pg_registry'
}

echo "::group::Gate B open loop and Gate A output fixture"
link_probe "$stage/open" "$stage/probe.o" "$stage/replay.o"
for n in 1 2; do
    run "$stage/open" core "$stage/inputs.bin" "$stage/open-$n.bin"
    python3 -B "$src/vectors.py" open "$stage/open-$n.bin"
done
cmp "$stage/open-1.bin" "$stage/open-2.bin"
summary "Gate B passed. Two 2,000-tick Betaflight runs matched Windows exactly."
# Use only a digest-verified copy of the Windows output for the firmware-free fixture.
run "$stage/fixture" fixture "$stage/inputs.bin" "$stage/open-1.bin"
summary "Gate A passed. All 2,000 input and output records verified."
if [ "$sdk" = iphonesimulator ]; then
    python3 -B "$src/timing.py" "$stage" "$udid"
else
    python3 -B "$src/timing.py" "$stage"
fi
echo "::endgroup::"

echo "::group::Gate C closed loop"
link_probe "$stage/closed" -I"$PWD" "$src/closed_loop.cpp"
for id in 0 1 2; do
    for n in 1 2; do
        run "$stage/closed" "$id" "$stage/case$id-$n.bin"
        python3 -B "$src/vectors.py" "$id" "$stage/case$id-$n.bin"
    done
    cmp "$stage/case$id-1.bin" "$stage/case$id-2.bin"
    summary "Gate C case $id passed. Two 3,000-tick runs matched Windows exactly."
done
summary "Runtime transport passed. No IPv4 or IPv6 sockets at ticks 0, 1000 and 1850 in open and closed loop."
echo "::endgroup::"

echo "::group::Gate D shared static session"
link_probe "$stage/session" -I"$PWD" -I"$PWD/firmware" -DBF_STATIC -DKILN_FLIGHT_ONLY \
    -DKILN_APPLE_TRANSPORT tests/flight/{ClosedLoop,FlightOnly}.cpp
for id in 0 1 2; do
    for n in 1 2; do
        run "$stage/session" "$id" "$stage/session-case$id-$n.bin"
        python3 -B "$src/vectors.py" "$id" "$stage/session-case$id-$n.bin"
    done
    cmp "$stage/session-case$id-1.bin" "$stage/session-case$id-2.bin"
    summary "Gate D case $id passed. Two 3,000-tick runs matched Windows exactly."
done
summary "Runtime transport passed. No IPv4 or IPv6 sockets at ticks 0, 1000 and 1850 in open and closed loop."
echo "::endgroup::"
