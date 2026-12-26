shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Closed panes must read differently from open gaps at speed. Years of
// deposits diffuse the reflection. The holes are actual cuts in the mesh.
uniform sampler2D frost : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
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
}
