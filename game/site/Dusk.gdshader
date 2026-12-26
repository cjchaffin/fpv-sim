shader_type sky;

// Sky directions, including stars and the moon, stay fixed during a roll.
float grain(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float noise2d(vec2 p) {
    vec2 cell = floor(p);
    vec2 d = fract(p);
    d = d * d * (3.0 - 2.0 * d);
    return mix(mix(grain(cell), grain(cell + vec2(1.0, 0.0)), d.x),
        mix(grain(cell + vec2(0.0, 1.0)), grain(cell + vec2(1.0)), d.x), d.y);
}

void sky() {
    vec3 ray = EYEDIR;
    float height = max(0.0, ray.y);
    vec3 moon = normalize(vec3(-0.49, 0.34, -1.0));
    float arc = length(ray - moon);
    float side = 0.5 + 0.5 * dot(ray.xz, vec2(0.74, -0.67));
    vec3 haze = mix(vec3(0.16, 0.051, 0.245), vec3(0.42, 0.074, 0.205), side);
    vec3 upper = mix(vec3(0.034, 0.027, 0.112), vec3(0.004, 0.008, 0.034),
        smoothstep(0.1, 0.85, height));
    vec3 c = mix(upper, haze, exp(-height * 7.8));
    // A few distant, wind-sheared bands of vapour cross the city glow.
    vec2 p = ray.xz / (height + 0.11);
    p = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p;
    p *= vec2(1.15, 5.4);
    float bands = noise2d(p) * 0.57 + noise2d(p * 2.13) * 0.29 + noise2d(p * 4.3) * 0.14;
    float cloud = smoothstep(0.49, 0.86, bands) * exp(-height * 2.9);
    c += cloud * mix(vec3(0.064, 0.026, 0.073), vec3(0.032, 0.036, 0.09), side);
    vec2 star = ray.xz / (1.0 + height) * 142.0;
    float scale = grain(floor(star));
    float dot_mask = 1.0 - smoothstep(0.0, 0.18, length(fract(star) - 0.5));
    c += vec3(0.56, 0.72, 0.98) * dot_mask * smoothstep(0.968, 1.0, scale)
        * smoothstep(0.04, 0.36, height) * (1.0 - cloud);
    c += vec3(0.08, 0.15, 0.33) * exp(-arc * 7.5);
    c += vec3(0.34, 0.43, 0.67) * exp(-abs(arc - 0.056) * 95.0);
    if (arc < 0.058) {
        float surface = noise2d(ray.xy * 112.0) * noise2d(ray.xy * 41.0);
        vec3 ice = vec3(1.87, 2.20, 2.55) * (1.0 - 0.38 * surface);
        float shadow = smoothstep(0.047, 0.091, length(ray - moon - vec3(-0.078, 0.018, 0.04)));
        c = mix(c, ice * mix(0.19, 1.0, shadow), 1.0 - smoothstep(0.055, 0.058, arc));
    }
    COLOR = mix(vec3(0.012, 0.016, 0.032), c, smoothstep(-0.28, 0.015, ray.y));
}
