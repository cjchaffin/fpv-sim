#!/bin/bash
# From a verified iOS project, compile only for the requested SDK.
# The native flight library is built separately and staged alongside out/.
set -euo pipefail
root=$PWD
sdk=$2
[[ $sdk = iphoneos || $sdk = iphonesimulator ]]
cd "$1/out"
test -s Kiln.pck
test -f Kiln.xcodeproj/project.pbxproj
plist=$(find Kiln -name '*Info.plist' -type f | head -1)
test -f "$plist"
if ! /usr/libexec/PlistBuddy -c 'Print :NSLocalNetworkUsageDescription' "$plist" >/dev/null 2>&1; then
    /usr/libexec/PlistBuddy -c 'Add :NSLocalNetworkUsageDescription string Kiln connects to your selected Wi-Fi transmitter for local flight controls.' "$plist"
fi
if [[ $sdk = iphonesimulator ]]; then source "$root/tests/ios/engine.sh"; fi
xcodebuild -project Kiln.xcodeproj -target Kiln -configuration Release -sdk "$sdk" ARCHS=arm64 ONLY_ACTIVE_ARCH=YES CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CONFIGURATION_BUILD_DIR="$PWD/bin" > build.log 2>&1 || {
    if [[ $sdk = iphonesimulator ]]; then inspect bin/libgodot.a || true; fi
    grep -E "error:|undefined|Undefined" build.log | tail -20 || true
    tail -20 build.log
    exit 1
}
if [[ $sdk = iphonesimulator ]]; then
    inspect bin/libgodot.a
else
    cd ..
    app="$PWD/out/bin/Kiln.app"
    source "$root/tests/ios/embed.sh"
    cmp out/Kiln.pck "$app/Kiln.pck"
fi
