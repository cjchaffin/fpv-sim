# Sourced in the exported Xcode directory. Never substitute an iphoneos slice.
engine=$(find . -path '*simulator/libgodot.a' -print -quit)
test -f "$engine"
inspect(){
    file "$1"
    xcrun lipo -archs "$1"
    xcrun nm -arch arm64 -g "$1" > "$PWD/symbols" 2>/dev/null || return 1
    grep ' T _main$' "$PWD/symbols"
}
find . -path '*simulator*' -name '*MoltenVK*' -type f -exec file {} \;
if ! inspect "$engine"; then
    echo "Official template lacks ARM64 Simulator entry point. Building Godot 4.8."
    src="$PWD/../godot-src"
    git init -q "$src"
    git -C "$src" fetch --quiet --depth=1 https://github.com/godotengine/godot.git 6b1d9928daae3867beddb1110a99468b4b09cf34
    git -C "$src" checkout -q FETCH_HEAD
    "$PWD/../env/bin/scons" -C "$src" -j3 platform=ios simulator=yes arch=arm64 \
        target=template_release optimize=none debug_symbols=no vulkan=no metal=no opengl3=yes \
        modules_enabled_by_default=no module_gdscript_enabled=yes module_freetype_enabled=yes \
        module_text_server_fb_enabled=yes module_svg_enabled=yes module_webp_enabled=yes \
        module_godot_physics_3d_enabled=yes module_godot_physics_2d_enabled=yes \
        > engine.log 2>&1 || { tail -60 engine.log; exit 1; }
    cp "$src"/bin/libgodot.ios.template_release.arm64*.a "$engine"
    inspect "$engine"
fi
