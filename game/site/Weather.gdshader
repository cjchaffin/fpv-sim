shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D patina : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D packed_arm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D erosion : filter_linear_mipmap, repeat_enable;
uniform float tile = 2.0;
uniform float brightness = 1.;
uniform float metal = 0.;
uniform float depth = .65;
uniform float age = .65;
uniform float tint_mix = .0;
uniform int kind = 0;
varying vec3 place;
varying vec3 facet;

void vertex(){
    place=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    facet=NORMAL;
}
void fragment(){
    vec2 st=UV/tile;
    vec3 tex=texture(patina,st).rgb;
    vec3 orm=texture(packed_arm,st).rgb;
    float up=clamp(facet.y,0.,1.);
    vec2 world_uv=vec2(place.x*.71+place.z,place.y+place.z*.72-place.x*.32);
    float broad=texture(erosion,world_uv*.034).r;
    float streak=texture(erosion,vec2(world_uv.x*.24,place.y*.018)).r;
    float mid=texture(erosion,world_uv*.183).r;
    float stain=clamp(1.+age*((broad-.5)*1.1+(mid-.5)*.71+(streak-.5)*.8*(1.-up)),.31,1.36);
    float foot=clamp((1.-place.y*.82)*(1.-up),0.,1.);
    float damp=smoothstep(.53,.72,broad*.64+mid*.36)*up*float(kind==1);
    vec3 base=mix(tex,vec3(dot(tex,vec3(.25,.63,.12))),tint_mix);
    vec3 c=base*COLOR.rgb*brightness*stain;
    c*=mix(vec3(1.),vec3(.47,.54,.34),foot*(.48+mid));
    c*=mix(vec3(1.),vec3(.53,.59,.62),damp);
    ALBEDO=clamp(c,vec3(.003),vec3(.94));
    AO=mix(1.,orm.r,.8);
    AO_LIGHT_AFFECT=.22;
    ROUGHNESS=mix(clamp(orm.g*.9+.12,.29,1.),.23,damp);
    METALLIC=max(metal,orm.b*.33);
    // Derivative basis accommodates scaled and sloping surfaces without per-tile
    // tangent seams. The offline geometry retains the metre UVs.
    vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
    vec2 du=dFdx(st),dv=dFdy(st);
    vec3 x=cross(dy,NORMAL);
    vec3 y=cross(NORMAL,dx);
    vec3 t=x*du.x+y*dv.x;
    vec3 b=x*du.y+y*dv.y;
    float scale=inversesqrt(max(1e-18,max(dot(t,t),dot(b,b))));
    vec3 n=texture(relief,st).xyz*2.-1.;
    NORMAL=normalize(NORMAL*max(.24,n.z)+(t*n.x-b*n.y)*depth*scale);
}
