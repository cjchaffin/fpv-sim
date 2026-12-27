# Source in the build stage after selecting the matching native SDK output.
fw="$app/Frameworks/Pilot.framework"
mkdir -p "$fw"
cp "$sdk" "$fw/Pilot"
cat > "$fw/Info.plist" <<'PLIST'
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>org.kiln.practice.northbank4.pilot</string>
<key>CFBundleExecutable</key><string>Pilot</string>
<key>CFBundlePackageType</key><string>FMWK</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
</dict></plist>
PLIST

plutil -lint "$fw/Info.plist"
platform=IOSSIMULATOR
if [[ $sdk = iphoneos ]]; then platform=IOS; fi
exe=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$app/Info.plist")
/usr/libexec/PlistBuddy -c 'Print :NSLocalNetworkUsageDescription' "$app/Info.plist" | grep 'selected Wi-Fi transmitter'
for bin in "$app/$exe" "$fw/Pilot"; do
    file "$bin"
    test "$(xcrun lipo -archs "$bin")" = arm64
    xcrun vtool -show-build "$bin" | grep -E "platform[[:space:]]+$platform$"
    if [[ $sdk = iphoneos ]]; then
        xcrun otool -l "$bin" > commands.txt
        if grep -q LC_CODE_SIGNATURE commands.txt; then exit 1; fi
    fi
done
cmp "$sdk" "$fw/Pilot"
test -n "$(find "$app" -name '*.pck' -type f -size +0c -print)"
echo "Verified $platform K5 bundle and native framework"
