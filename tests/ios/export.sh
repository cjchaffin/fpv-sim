#!/bin/bash
set -euo pipefail
root=$PWD
sdk=${2:-iphonesimulator}
[[ $sdk = iphoneos || $sdk = iphonesimulator ]]
cd "$1"
mkdir project out
cp "$root"/tests/ios/app/* project/
cp "$root/game/input/UdpJoystick.gd" project/
# Godot disables Vulkan and Metal in Simulator. Keep device defaults in source.
if [[ $sdk = iphonesimulator ]]; then
    sed -i '' 's/="mobile"/="gl_compatibility"/g' project/project.godot
fi
url=https://github.com/godotengine/godot-builds/releases/download/4.8-stable/Godot_v4.8-stable
fetch(){
    curl -fsSL --retry 3 "$url$1" -o "$2"
    echo "$3  $2" | shasum -a 256 -c -
}
fetch _macos.arm64.zip editor.zip dfeed8673bc0795672fd895cec7ec0b0a7fe11185b1bff75cfe9883af6f1868a
unzip -q editor.zip
editor="$PWD/Godot.app/Contents/MacOS/Godot"
touch _sc_
export HOME="$PWD/home"
mkdir -p "$HOME"
if [[ $sdk = iphonesimulator ]]; then
    cp "$root/tests/ios/Gestures.gd" .
    "$editor" --headless --path project --script "$PWD/Gestures.gd"
    mkdir radio
    cp -R "$root/game/." radio/
    cpp=$(cat cpp-path)
    "$PWD/env/bin/scons" -C "$cpp" -j3 api_version=4.8 platform=macos arch=arm64 target=template_release \
        build_profile="$(dirname "$cpp")/profile.json" > mac-build.log 2>&1 || { tail -40 mac-build.log; exit 1; }
    xcrun --sdk macosx clang++ -std=c++20 -arch arm64 -DTHREADS_ENABLED -DUNIX_ENABLED -dynamiclib \
        -I"$root" -I"$cpp/include" -I"$cpp/gen/include" -I"$cpp/gdextension" \
        "$root/tests/ios/RadioCheck.cpp" "$cpp"/bin/*macos*.a -o radio/radio.dylib
    cp "$root/tests/input/TangoInterlock.gd" "$root/tests/ios/radio.gdextension" radio/
    mkdir -p radio/.godot
    echo res://radio.gdextension > radio/.godot/extension_list.cfg
    echo config_version=5 > radio/project.godot
    cp "$root/tests/input/UdpInputCheck.gd" radio/
    "$editor" --headless --path radio --script UdpInputCheck.gd
    "$editor" --headless --path radio --script TangoInterlock.gd
fi
"$editor" --headless --path project --import
fetch _export_templates.tpz templates.zip b8469c093e25fab3b78c8e3e12474cd962550116ba363eac7bb83adc9c730c78
unzip -Z1 templates.zip | grep -Ei 'ios|apple'
unzip -jo templates.zip templates/ios.zip
echo "custom_template/release=\"$PWD/ios.zip\"" >> project/export_presets.cfg
"$editor" --headless --path project --export-release iOS "$PWD/out/Kiln.ipa"
cd out
plist=$(find Kiln -name '*Info.plist' -type f | head -1)
test -f "$plist"
/usr/libexec/PlistBuddy -c 'Add :NSLocalNetworkUsageDescription string Kiln connects to your selected Wi-Fi transmitter for local flight controls.' "$plist" || \
    /usr/libexec/PlistBuddy -c 'Set :NSLocalNetworkUsageDescription Kiln connects to your selected Wi-Fi transmitter for local flight controls.' "$plist"
if [[ $sdk = iphonesimulator ]]; then source "$root/tests/ios/engine.sh"; fi
xcodebuild -project Kiln.xcodeproj -target Kiln -configuration Release -sdk "$sdk" ARCHS=arm64 ONLY_ACTIVE_ARCH=YES CODE_SIGNING_ALLOWED=NO CONFIGURATION_BUILD_DIR="$PWD/bin" > build.log 2>&1 || {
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
fi
