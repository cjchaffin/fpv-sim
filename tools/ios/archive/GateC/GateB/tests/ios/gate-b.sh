#!/bin/bash
# Offline Apple ARM64 Gate B. Run from the kit root after the six pinned
# checkouts exist under FPV. Does not download anything.
set -euo pipefail
FPV=${FPV:?set FPV to the pristine libfpv checkout}
UDID=${UDID:-}
stage=${STAGE:-$(mktemp -d "${TMPDIR:-/tmp}/kiln-gateb.XXXXXXXX")}
export TMPDIR="$stage"
python3 -B tests/ios/prepare.py "$stage/build"
stage="$stage/build"

build_sdk() {
  local sdk=$1
  local deploy=$2
  python3 -B tests/ios/stage_core.py "$stage" "$FPV" "$sdk"
  export LIBFPV_ROOT="$stage/$sdk-src"
  local system_name=()
  if [ "$sdk" = iphonesimulator ]; then
    system_name=(-DCMAKE_SYSTEM_NAME=iOS)
  fi
  cmake -S "$LIBFPV_ROOT" -B "$stage/$sdk-build" \
    -DKILN_STAGE="$stage" -DKILN_SDK="$sdk" -DCMAKE_OSX_ARCHITECTURES=arm64 \
    -DCMAKE_OSX_SYSROOT="$sdk" -DCMAKE_OSX_DEPLOYMENT_TARGET="$deploy" \
    -DCMAKE_BUILD_TYPE=Release -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
    -DLIBFPV_WITH_SDL=OFF -DLIBFPV_WITH_OVERLAY=OFF \
    -DLIBFPV_BUILD_EXAMPLES=OFF -DLIBFPV_BUILD_TESTS=OFF \
    ${system_name[@]+"${system_name[@]}"}
  cmake --build "$stage/$sdk-build" --target kiln_archive --parallel 2
  if [ "$sdk" = iphonesimulator ]; then
    bash tests/ios/apple.sh "$sdk" "$stage" core "${UDID:?select booted simulator}"
  else
    bash tests/ios/apple.sh "$sdk" "$stage" core
  fi
}

build_sdk macosx 13.0
build_sdk iphonesimulator 17.0
echo "Gate B complete: $stage"
