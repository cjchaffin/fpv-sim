shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Signed-off access routes stay in metre coordinates. Only their edges
// break up with scale. The last component approximates ground contact.
uniform sampler2D grade : repeat_disable, filter_linear_mipmap;
uniform sampler2D asphalt_diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D asphalt_nor_gl : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D slab_diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D slab_nor_gl : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D meadow_diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D meadow_nor_gl : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D split_diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D split_nor_gl : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D sky_floor : filter_linear_mipmap, repeat_disable;
uniform sampler2D contact : filter_linear_mipmap, repeat_disable;
uniform float water = .52;
varying vec2 ground;

float hash21(vec2 p){
    vec3 t=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    t+=dot(t,t.yzx+33.33);
    return fract((t.x+t.y)*t.z);
}
float value(vec2 p){
    vec2 a=floor(p);
    vec2 f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash21(a),hash21(a+vec2(1.,0.)),f.x),
               mix(hash21(a+vec2(0.,1.)),hash21(a+1.),f.x),f.y);
}

void vertex(){
    ground=VERTEX.xz;
}

void fragment(){
    vec2 p=ground;
    vec2 rot=mat2(vec2(.83205,.5547),vec2(-.5547,.83205))*p;
    vec2 st=vec2(p.x,-p.y);
    vec2 road_uv=st*.246;
    vec2 slab_uv=st*.159;
    vec2 turf_uv=st*.286;
    vec2 age_uv=st*.107+vec2(.28,.56);
    float wide=value(.029*rot+73.);
    float clump=value(.127*p+62.);
    float mid=value(rot*.72);
    float grains=value(p*2.85);
    float rough=value(rot*6.);
    float irregular=(mid-.5)+.58*(grains-.5)+.31*(rough-.5);
    vec4 weights=texture(grade,p/512.+.5);
    float tarmac=smoothstep(.20,.79,weights.r+.615*irregular+.31*(clump-.5));
    float road=smoothstep(.06,.94,weights.b+.29*irregular);
    float apron=smoothstep(.1,.88,weights.g+.3*irregular)*(1.-road*.92);
    float shadow=weights.a;
    float body=texture(contact,p/512.+.5).r;
    float shelter=.36+.64*smoothstep(0.,.68,texture(sky_floor,p/512.+.5).r);
    float patches=smoothstep(.38,.76,clump*.47+wide*.23+mid*.3+.28*shadow);
    float boundary=clamp(4.*tarmac*(1.-tarmac),0.,1.);
    vec3 gravel=texture(asphalt_diff,road_uv).rgb;
    vec3 stone=texture(slab_diff,slab_uv).rgb;
    vec3 turf=texture(meadow_diff,turf_uv).rgb;
    vec3 cracks=texture(split_diff,age_uv).rgb;
    vec3 gn=texture(asphalt_nor_gl,road_uv).rgb*2.-1.;
    vec3 sn=texture(slab_nor_gl,slab_uv).rgb*2.-1.;
    vec3 tn=texture(meadow_nor_gl,turf_uv).rgb*2.-1.;
    vec3 cn=texture(split_nor_gl,age_uv).rgb*2.-1.;

    vec2 joints=vec2(6.05,4.42);
    vec2 board_id=floor(p/joints);
    vec2 distance_to_joint=abs(fract(p/joints)-.5);
    vec2 aa=max(fwidth(p),vec2(.001));
    vec2 clean_edge=(.5-distance_to_joint)*joints;
    vec2 cut=1.-smoothstep(vec2(0.),vec2(.022)+aa*.63,clean_edge);
    float groove=max(cut.x,cut.y)*apron*(1.-smoothstep(.08,.28,max(aa.x,aa.y)));
    float replacement=hash21(board_id);
    vec3 paving=stone*mix(.84,1.17,replacement)*vec3(1.09,1.058,1.);
    vec3 asphalt=mix(gravel*vec3(1.24,1.31,1.32),stone*.81,.26);
    asphalt*=mix(1.,.73+.33*mid,road);
    vec3 surface=mix(asphalt,paving,apron);
    float crumbled=clamp((patches*.74+boundary*.55)*(1.-road*.58),0.,1.);
    surface=mix(surface,cracks*vec3(.79,.76,.7),crumbled);
    surface*=1.-.64*groove;
    surface*=mix(vec3(1.),vec3(.43,.43,.355),shadow);
    float grass_mix=clamp(.60*wide+.36*clump+.34*mid-.11,0.,1.);
    vec3 moss=mix(vec3(.22,.43,.27),vec3(.73,.89,.54),grass_mix);
    vec3 sod=turf*moss+vec3(.01,.015,.007);
    sod=mix(sod,cracks*vec3(.59,.51,.33),.37*patches);
    vec3 color=mix(sod,surface,tarmac);
    float streak=clamp(.51*wide+.38*clump+.11*mid,0.,1.);
    color*=.65+.67*streak+.10*irregular;
    color*=mix(.45,1.,body);
    color*=mix(vec3(1.),vec3(.67,.635,.475),boundary);
    float puddle=.52*value(rot*vec2(.26,.12)+.8)+.31*clump+.17*mid+irregular*.09;
    float threshold=1.045-.42*water;
    float wet=smoothstep(threshold-.22,threshold+.02,puddle)*tarmac;
    float film=smoothstep(threshold-.025,threshold+.023,puddle)*tarmac;
    color*=mix(vec3(1.),vec3(.49,.55,.60),wet);
    vec3 normal=mix(tn,mix(mix(gn,sn,apron),cn,crumbled),tarmac);
    normal.xy*=mix(.74,.03,film);
    NORMAL=normalize((VIEW_MATRIX*vec4(normal.x,max(normal.z,.33),-normal.y,0.)).xyz);
    ALBEDO=clamp(color,vec3(.004),vec3(.94));
    AO=clamp(1.-.58*shadow-.17*boundary,.23,1.)*shelter*mix(.53,1.,body);
    AO_LIGHT_AFFECT=.31;
    ROUGHNESS=mix(.91-.26*wet,.095,film);
    METALLIC=0.;
    SPECULAR=.36+.21*film;
}
