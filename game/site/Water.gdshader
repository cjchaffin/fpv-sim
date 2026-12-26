shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Opaque harbor surface. The swell affects reflected light only. Leave
// vertices at the height of the collision mesh even at the waterline.
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sky_floor : filter_linear_mipmap, repeat_disable;
uniform sampler2D contact : filter_linear_mipmap, repeat_disable;
uniform bool harbor_bake = false;
uniform float sky_span = 512.;
varying vec2 harbor;
void vertex() {
    harbor = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}
void fragment() {
    // Crossing swell, wind waves and short chop, about 10, 3.6 and 1.3 m.
    // Fade each train before its phase spans half a cycle across a pixel.
    vec3 phase = vec3(dot(harbor, vec2(0.36, -0.49)),
                      dot(harbor, vec2(0.83, 1.51)),
                      dot(harbor, vec2(4.31, 1.92))) + TIME * vec3(2.4, 4.1, 6.8);
    vec3 span = fwidth(phase);
    span.y += 1.28 * span.x;
    span.z += 1.63 * span.x + 0.54 * span.y;
    vec3 resolved = 1.0 - smoothstep(vec3(0.72), vec3(2.72), span);
    float swell = sin(phase.x) * resolved.x;
    float wind = sin(phase.y + 1.28 * swell) * resolved.y;
    float chop = sin(phase.z + 1.63 * swell + 0.54 * wind) * resolved.z;
    vec2 slope = vec2(0.009, -0.012) * swell + vec2(0.012, 0.022) * wind
               + vec2(0.014, 0.006) * chop;

    vec2 a = harbor * vec2(0.105, 0.21) + TIME * vec2(0.013, 0.02);
    vec2 b = vec2(harbor.y - harbor.x, harbor.x + harbor.y) * 0.052
           + TIME * vec2(-0.022, 0.017);
    vec2 fine = texture(ripples, a).rg - 0.5;
    vec2 crosswind = texture(ripples, b).rg - 0.5;
    // Return the second scan's tilted axes to the harbor frame.
    vec2 detail = 0.39 * fine + 0.20 * vec2(crosswind.y - crosswind.x, crosswind.x + crosswind.y);
    slope += detail * (0.86 + 0.14 * wind);
    vec3 normal = normalize(vec3(slope.x, 1.0, slope.y));
    NORMAL = normalize(mat3(VIEW_MATRIX) * normal);
    float band = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
    ALBEDO = mix(vec3(0.013, 0.072, 0.086), vec3(0.084, 0.184, 0.206), band);
    // Let the environment supply the sky color. Broaden unresolved glints.
    ROUGHNESS = 0.16 + 0.055 * band + 0.048 * (1.0 - resolved.z);
    SPECULAR = 0.41;
    if (harbor_bake) {
        // The harbour bake includes the hull, pier and supports just above
        // this waterline. Reuse it to keep sheltered water out of the glare.
        vec2 tc = harbor / sky_span + .5;
        float mask = 1. - smoothstep(sky_span*.46875,sky_span*.49609375,max(abs(harbor.x),abs(harbor.y)));
        float open_water = texture(sky_floor,tc).r;
        float clear = texture(contact,tc).r;
        float shade = mix(1.,clamp(.12 + .68*open_water + .2*clear,0.,1.),mask);
        AO = shade;
        SPECULAR *= shade;
        ALBEDO *= .30 + .70 * shade;
    }
}
