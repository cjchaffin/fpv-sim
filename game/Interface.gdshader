shader_type canvas_item;
render_mode unshaded;
uniform int mode = 0;
uniform bool show_tabs = true;
uniform bool location_view = false;
uniform sampler2D live : hint_screen_texture, filter_linear_mipmap;
uniform sampler2D sunset : source_color, filter_linear_mipmap, repeat_disable;
uniform vec2 logical_size = vec2(1600.,900.);
uniform vec2 pointer;
uniform vec4 panel;
uniform float reveal = 1.0;
uniform float zoom = 1.0;

float rounded(vec2 p, vec2 half_size, float radius) {
    vec2 q = abs(p) - half_size + radius;
    return length(max(q, vec2(0.))) + min(max(q.x,q.y),0.) - radius;
}

vec3 scene(vec2 uv, float lod) {
    if (mode == 2) return textureLod(live,uv,lod).rgb;
    // Carry the selected landscape into the hangar. Dim it behind the
    // frosted panels so white sky and sunlit glass never wash out the type.
    if (location_view) {
        vec3 color = textureLod(live, (uv-.5)/zoom+.5, lod+.75).rgb;
        return color * (mode == 0 ? .66 : .45);
    }
    float ratio = logical_size.x / logical_size.y * 9.0 / 16.0;
    vec2 crop = min(vec2(1.),vec2(ratio,1./ratio));
    return textureLod(sunset,(uv-.5)*crop/zoom+.5,lod).rgb;
}

void fragment(){
    vec2 uv = SCREEN_UV;
    vec2 p = uv * logical_size;
    vec2 local = p - panel.xy - panel.zw*.5;
    float d = rounded(local,panel.zw*.5,34.);
    float bar = rounded(p-vec2(logical_size.x*.5-6.,51.),vec2(406.,33.),33.);
    if (show_tabs) d = min(d,bar);
    float vignette = .52*(1.-smoothstep(0.,.24,uv.y))+.78*smoothstep(.63,1.,uv.y);
    vec3 c = scene(uv,mode==0 ? 0. : 1.45);
    c *= 1.-max(vignette,mode==0 ? .0 : .24);
    c *= 1.-.22*exp(-max(d,0.)*.052);
    vec2 norm = vec2(dFdx(d),dFdy(d));
    if (d<1.) {
        float lip = exp(min(d,0.)*.135);
        vec2 bend = norm * (lip*12.) / logical_size;
        vec3 frosted = scene(uv-bend,4.55-2.*lip);
        float shine = exp(-length(pointer-p)*.004);
        float density = mode==0 ? .51 : .69;
        vec3 glass = mix(frosted,vec3(.092,.068,.058),density);
        glass += vec3(.096,.085,.078)*shine+.04*lip;
        glass += (.16+.36*max(dot(norm,vec2(-.55,-.83)),0.)+.15*shine)*exp(-abs(d+.8)*1.1);
        c=mix(c,glass,(1.-smoothstep(-1.,.75,d))*reveal);
    }
    COLOR=vec4(c,1.);
}
