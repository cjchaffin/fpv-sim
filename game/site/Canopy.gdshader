shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_disabled;

uniform sampler2D leaves : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float light_level = 1.48;
varying vec3 crown_normal;

void vertex() {
    // Alpha stores tip flexibility. Neighboring sprays share the gust while
    // their roots remain fixed to the woody branches.
    float gust = sin(dot(VERTEX.xz, vec2(0.19, 0.31)) + TIME * 1.27);
    float flutter = sin(VERTEX.y * 4.27 - VERTEX.x * 1.42 + TIME * 3.84);
    VERTEX.xz += vec2(0.054, 0.021) * COLOR.a * (gust + 0.25 * flutter);
    // A card is a volume of leaves. Its outward normal belongs to the
    // crown and stays the same when the pilot passes behind the branch.
    crown_normal = MODELVIEW_NORMAL_MATRIX * NORMAL;
}

void fragment() {
    vec4 texel = texture(leaves, UV, -0.18);
    // Preserve the fine sprays as mip levels average the silhouette.
    float far_lod = smoothstep(25.0, 192.0, length(VERTEX));
    if (texel.a < mix(0.43, 0.31, far_lod)) {
        discard;
    }
    NORMAL = normalize(crown_normal);
    ALBEDO = texel.rgb * COLOR.rgb * light_level;
    ROUGHNESS = 0.96;
    BACKLIGHT = ALBEDO * 0.42;
}
