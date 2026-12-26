shader_type sky;

// Use the sky scan for its cloud structure. A capped horizon removes the
// original low solar disc. The painted disc follows the actual shadow caster.
uniform sampler2D panorama : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 sun_dir = vec3(0.0, 0.7, 0.714);
uniform int period : hint_range(0, 2) = 0;

float grain(vec2 p) {
    vec3 a = fract(p.xyx * vec3(.1031, .103, .0973));
    a += dot(a, a.yzx + 33.33);
    return fract((a.x + a.y) * a.z);
}

float fleck(vec2 p) {
    vec2 cell = floor(p);
    vec2 u = fract(p);
    u = u * u * (3.0 - 2.0 * u);
    return mix(mix(grain(cell), grain(cell + vec2(1.,0.)), u.x),
        mix(grain(cell + vec2(0.,1.)), grain(cell + 1.), u.x), u.y);
}

void sky() {
    vec3 ray = EYEDIR;
    vec2 towards = normalize(sun_dir.xz);
    float h = max(0.0, ray.y);
    float pitch = acos(clamp(ray.y, -1.0, 1.0));
    float u = atan(dot(ray.xz, vec2(towards.y, -towards.x)), dot(ray.xz, towards) + 1.e-7);
    vec2 uv = vec2(.5996 + u / TAU, pitch / PI);
    // Sample level zero explicitly so there is no LOD seam opposite the sun.
    vec3 plate = textureLod(panorama, uv, 0.0).rgb;
    vec3 cloud = min(plate, vec3(4.0, 3.3, 2.75));
    float arc = length(ray - sun_dir);
    float facing = max(0.0, dot(ray, sun_dir));
    float veil = exp(-h * 5.9);
    vec3 sky_color;
    vec3 disc;
    float disc_size = 0.0065;
    if (period == 0) {
        vec3 noon = mix(vec3(.73, .89, 1.07), vec3(.075,.276,.673), pow(h, .53));
        sky_color = mix(noon, cloud * vec3(.97,.915,.90), .74);
        sky_color += vec3(.45,.209,.058) * facing * veil;
        sky_color += vec3(.44,.27,.08) * exp(-arc * 5.6);
        disc = vec3(19.,12.,5.6);
    } else if (period == 1) {
        // High, ragged banks. The domain is fixed in world space during rolls.
        vec2 st = ray.xz * vec2(2.7,4.3) / (h + .26);
        mat2 turn = mat2(vec2(1.86, .83), vec2(-.83, 1.86));
        float mass = .54 * fleck(st) + .27 * fleck(turn * st)
                  + .13 * fleck(turn * turn * st) + .06 * fleck(st * 8.2);
        float cover = smoothstep(.375, .65, mass) * smoothstep(.00, .22, h);
        vec3 blue = mix(vec3(1.04, 1.21, 1.48), vec3(.09,.342,.78), pow(h,.45));
        vec3 wisps = min(cloud * vec3(.75,.83,.92),vec3(1.65));
        vec3 edge = vec3(1.4,1.49,1.6) + vec3(.38,.31,.2) * facing;
        vec3 bank = mix(edge, vec3(.56,.66,.79), smoothstep(.54,.81,mass));
        sky_color = mix(mix(blue, wisps, .29), bank, cover * .91);
        sky_color += vec3(.78,.7,.53) * exp(-arc * 3.4);
        disc = vec3(5.,4.86,4.58);
        disc_size = .011;
    } else {
        vec3 haze = mix(vec3(.41,.375,.61),vec3(1.32,.385,.144),pow(facing,3.));
        vec3 upper = mix(vec3(.16,.225,.43),vec3(.019,.061,.181),smoothstep(.14,.87,h));
        float softness = smoothstep(.04, .67, (cloud.r + cloud.g) / (1.25 + 2.5 * facing));
        sky_color = mix(upper,haze,exp(-h * 6.3));
        sky_color *= .75 + .32 * softness;
        sky_color += vec3(.12,.094,.184) * min(cloud,.98);
        sky_color += vec3(1.12,.38,.12) * exp(-arc * 7.7);
        disc = vec3(8.7,3.45,1.28);
        disc_size = .012;
    }
    // Floor of the environment cube reflects off glass and wet materials.
    vec3 bounce = period == 2 ? vec3(.078,.073,.113) : vec3(.212,.24,.268);
    sky_color = mix(bounce,sky_color,smoothstep(-.32,.0,ray.y));
    float sun = 1.0 - smoothstep(disc_size - .0016, disc_size + .0016, arc);
    COLOR = sky_color + disc * (sun + .089 * exp(-arc * 36.));
}
