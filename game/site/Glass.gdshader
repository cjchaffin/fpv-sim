shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Closed panes must read differently from open gaps at speed. Years of
// deposits diffuse the reflection. The holes are actual cuts in the mesh.
uniform sampler2D frost : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool night = false;
varying vec3 place;
void vertex(){
    place=VERTEX;
}
void fragment(){
    vec2 st=vec2(place.x*.92+place.z,place.y);
    vec2 uv=UV*.3125;
    float spots=texture(frost,uv*2.13).r;
    float runs=texture(frost,st*vec2(.53,.046)).r;
    float bloom=texture(frost,st*vec2(.076,.11)).r;
    float dirt=1.-smoothstep(.295,.397,.34*spots+.4*runs+.26*bloom);
    vec2 wave=texture(ripples,uv*.18).rg-.5;
    vec3 n=NORMAL;
    vec2 warp=vec2((bloom-.357)*.23,(runs-.36)*.19)+wave*.056;
    NORMAL=normalize(NORMAL+warp.x*vec3(n.z,0.,-n.x)+vec3(0.,warp.y,0.));
    float grazing=pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),3.);
    vec3 glaze=COLOR.rgb*vec3(.154,.247,.31);
    ALBEDO=glaze*(.6+spots)+dirt*vec3(.043,.044,.038);
    ALBEDO+=.023*grazing;
    METALLIC=.32-.21*dirt;
    ROUGHNESS=.106+.48*dirt;
    SPECULAR=.68;
    if (night) {
        // Keep closed, reflective faces distinct from the dark open air.
        vec2 pane = vec2(place.x + place.z, place.y) / vec2(1.64, 4.);
        vec2 gap = abs(fract(pane + .5) - .5);
        vec2 s = fwidth(pane);
        vec2 post = smoothstep(vec2(.012, .032) - s, vec2(.03, .067) + s, gap);
        float glass = mix(post.x * post.y, .87, smoothstep(.15, .72, s.x));
        float low = 1. - smoothstep(0., 24., place.y);
        vec3 bounce = mix(vec3(.003, .058, .12), vec3(.109, .009, .053),
            .5 + .5 * sin((place.x + place.z) * .117));
        ALBEDO = (.28 + .36 * glass) * glaze + .16 * dirt * vec3(.15,.16,.18);
        EMISSION = (.18 + .82 * glass) * (vec3(.006, .011, .04) * (.6 + grazing)
            + bounce * (.14 + .5 * low) * (.67 + bloom));
        ROUGHNESS = .15 + .11 * dirt;
        SPECULAR = .32;
    }
}
