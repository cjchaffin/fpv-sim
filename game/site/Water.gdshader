shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Opaque harbor surface. The swell affects reflected light only. Leave
// vertices at the height of the collision mesh even at the waterline.
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec2 harbor;
void vertex() {
    harbor = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}
void fragment() {
    vec2 a = harbor * vec2(0.105, 0.21) + TIME * vec2(0.013, 0.02);
    vec2 b = vec2(harbor.y - harbor.x, harbor.x + harbor.y) * 0.052
           + TIME * vec2(-0.022, 0.017);
    vec2 detail = (texture(ripples, a).rg - 0.5) * 0.52
                + (texture(ripples, b).rg - 0.5) * 0.36;
    vec2 wind = vec2(0.7, 1.0) * sin(dot(harbor, vec2(0.83, 1.51)) + TIME * 1.3);
    vec2 slope = detail + wind * 0.027;
    vec3 normal = normalize(vec3(slope.x, 1.0, slope.y));
    NORMAL = normalize(mat3(VIEW_MATRIX) * normal);
    float band = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
    ALBEDO = mix(vec3(0.015, 0.078, 0.092), vec3(0.104, 0.22, 0.235), band);
    ROUGHNESS = 0.19 + 0.09 * band;
    SPECULAR = 0.50;
}
