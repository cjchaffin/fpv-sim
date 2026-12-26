shader_type spatial;
render_mode unshaded;

varying vec3 place;
varying vec3 wall;
void vertex() {
    place = VERTEX;
    wall = NORMAL;
}

float office(vec2 unit) {
    vec3 n = fract(vec3(unit.xyx) * vec3(.1031,.1030,.0973));
    n += dot(n, n.yzx + 33.33);
    return fract((n.x + n.y) * n.z);
}

// The mesh compiler has already converted the authored tints to linear RGB.
// Do not renormalize dim apartment windows to the energy of the route lights.
void fragment() {
    vec3 dye = COLOR.rgb;
    float intensity = max(dye.r, max(dye.g, dye.b));
    float facing = abs(dot(VIEW, NORMAL));
    float edge = mix(0.75, 1.0, smoothstep(0.0, 0.65, facing));
    vec3 lit = dye * mix(1.15, 3.0, smoothstep(0.28, 0.9, intensity)) * edge;
    // Darker lamps are recessed office bays. Vary the blinds, light level,
    // dividers and desks by bay, with frequency falloff for distant windows.
    vec2 panel = vec2(abs(wall.x) > .5 ? place.z : place.x, place.y);
    vec2 cell = panel / vec2(1.64, 4.);
    vec2 span = max(fwidth(cell), vec2(.0001));
    if (intensity < .69 && abs(wall.y) < .1 && place.y > .5) {
        vec2 uv = fract(cell);
        float rng = office(floor(cell) + floor(place.xz / 20.) * 79.);
        float bay = smoothstep(.019 - span.x, .045 + span.x, min(uv.x, 1. - uv.x));
        float slats = .5 + .5 * cos(cell.y * 182.);
        float blind = mix(1., .67 + .24 * slats, smoothstep(.38, .49, rng)
            * smoothstep(.33, .58, uv.y) * (1. - smoothstep(.002, .031, span.y)));
        float desk = smoothstep(.33, .36, uv.y + .09 * rng + .04 * step(.6, uv.x));
        float shade = mix(.06, .82, smoothstep(.06, .38, rng));
        float value = shade * bay * blind * mix(.28, 1., desk) * (.65 + .69 * uv.y);
        lit = dye * mix(value, .44, smoothstep(.15, .72, span.x));
        lit += .045 * vec3(.47,.76,1.);
    }
    ALBEDO = lit;
}
