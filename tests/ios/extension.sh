# Sourced after an independent SDK-specific firmware build.
cpp="$stage/cpp"
python3 -B "$src/pinned.py" "$cpp" https://github.com/godotengine/godot-cpp.git 7d69bf214ce5f4bd2a75ce9047f606bdd536e679
echo '{"enabled_classes":["RefCounted","OS"]}' > "$stage/profile.json"
sim=no
if [[ $sdk = iphonesimulator ]]; then
    sim=yes
    echo "$udid" > "$APP_STAGE/udid"
fi
"$APP_STAGE/env/bin/scons" -C "$cpp" -j3 api_version=4.8 platform=ios arch=arm64 target=template_release \
    ios_min_version=17.0 ios_simulator="$sim" build_profile="$stage/profile.json" > "$stage/cpp.log" 2>&1 || {
    tail -40 "$stage/cpp.log"
    exit 1
}
binary="$APP_STAGE/$sdk"
cxx -DIOS_ENABLED -DUNIX_ENABLED -DTHREADS_ENABLED -DBF_STATIC -I"$PWD" -I"$PWD/src" -I"$cpp/include" -I"$cpp/gen/include" -I"$cpp/gdextension" \
    -dynamiclib -Wl,-install_name,@rpath/Pilot.framework/Pilot -Wl,-no_adhoc_codesign \
    "$src/Pilot.cpp" "$stage/bridge.o" "$cpp"/bin/*.a -Xlinker -force_load -Xlinker "$lib" -o "$binary"
xcrun vtool -show-build "$binary" | grep -E "platform[[:space:]]+$platform$"
xcrun nm "$binary" > "$stage/nm"
grep ' T _kiln_init$' "$stage/nm"
grep ' T _bf_step$' "$stage/nm"
grep ' T _bf_step_mode$' "$stage/nm"
grep ' T _bf_get_settings$' "$stage/nm"
# Match the complete POSIX symbol, never Godot classdb_get_method_bind.
if grep -E '[[:space:]](_bind$|_listen$|_socket$|_connect$|_lws_|_dyad_)' "$stage/nm"; then exit 3; fi
xcrun size -m "$binary" | grep __pg_registry
summary "Linked ARM64 native flight extension for $platform."

if [[ $sim = yes ]]; then
    echo "$cpp" > "$APP_STAGE/cpp-path"
fi
