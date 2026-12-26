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
uniform sampler2D ridge_diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D ridge_nor_gl : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D ridge_arm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D sky_floor : filter_linear_mipmap, repeat_disable;
uniform sampler2D contact : filter_linear_mipmap, repeat_disable;
uniform float water = .52;
varying vec2 ground;
varying vec3 slope;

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
    slope=NORMAL;
}

// Response packs ambient occlusion, roughness and specular strength.
void yard(vec2 p, vec2 rot, vec2 st, vec2 aa, float edge,
          out vec3 color, out vec3 detail, out vec3 response, out float foothill){
    vec2 road_uv=st*.246;
    vec2 slab_uv=st*.159;
    vec2 turf_uv=st*.286;
    vec2 age_uv=st*.107+vec2(.28,.56);
    float wide=value(.029*rot+73.);
    float clump=value(.127*p+62.);
    // Suppress subpixel noise before it reaches the sharp road and wet masks.
    float span=max(aa.x,aa.y);
    float mid=mix(value(rot*.72),.5,smoothstep(.34,.95,span));
    float grains=mix(value(p*2.85),.5,smoothstep(.078,.235,span));
    float rough=mix(value(rot*6.),.5,smoothstep(.036,.112,span));
    float irregular=(mid-.5)+.58*(grains-.5)+.31*(rough-.5);
    vec4 weights=texture(grade,p/512.+.5);
    // The 512 m maps clamp at the edge. Finish the service road in the
    // forest opening and release baked contact before it can streak uphill.
    float paved=1.-smoothstep(254.,274.,edge);
    float exposed=smoothstep(245.,256.,edge);
    float tarmac=smoothstep(.20,.79,weights.r+.615*irregular+.31*(clump-.5))*paved;
    float road=smoothstep(.06,.94,weights.b+.29*irregular)*paved;
    float apron=smoothstep(.1,.88,weights.g+.3*irregular)*(1.-road*.92);
    float shadow=weights.a*(1.-exposed);
    float body=mix(texture(contact,p/512.+.5).r,1.,exposed);
    float sky=mix(texture(sky_floor,p/512.+.5).r,1.,exposed);
    float shelter=.36+.64*smoothstep(0.,.68,sky);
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
    vec2 offset=fract(p/joints)-.5;
    vec2 clean_edge=(.5-abs(offset))*joints;
    float chips=smoothstep(.36,.78,.46*mid+.33*grains+.21*rough);
    float gap=.009+.007*chips;
    // Box-filter the cut across the pixel instead of widening it at range.
    vec2 pixel=max(aa,vec2(.016));
    vec2 cut=clamp((gap+.5*pixel-clean_edge)/pixel,vec2(0.),min(vec2(1.),2.*gap/pixel));
    float groove=max(cut.x,cut.y)*apron*(1.-smoothstep(.11,.41,span));
    // Worn shoulders run down to the joint on both sides. Break the highlight
    // in patches and let water collect where the concrete has crumbled.
    vec2 shoulder=(1.-smoothstep(vec2(.018),vec2(.068+.082*chips),clean_edge))
            *apron*(1.-smoothstep(.045,.18,span));
    vec2 bevel=sign(offset)*shoulder*smoothstep(vec2(0.),gap+aa,clean_edge);
    float wear=max(shoulder.x,shoulder.y)*chips;
    // Blend toward the mean slab tint when a pixel straddles two boards.
    vec2 inside=min(vec2(1.),2.*clean_edge/pixel);
    float contrast=min(inside.x,inside.y)*(1.-smoothstep(.29,1.6,span));
    float replacement=mix(.5,hash21(board_id),contrast);
    vec3 paving=stone*mix(.84,1.17,replacement)*vec3(1.09,1.058,1.);
    vec3 asphalt=mix(gravel*vec3(1.24,1.31,1.32),stone*.81,.26);
    asphalt*=mix(1.,.73+.33*mid,road);
    vec3 surface=mix(asphalt,paving,apron);
    float crumbled=clamp((patches*.74+boundary*.55)*(1.-road*.58),0.,1.);
    surface=mix(surface,cracks*vec3(.79,.76,.7),crumbled);
    surface*=mix(vec3(1.),vec3(1.16,1.10,1.03),wear)*(1.-.64*groove);
    surface*=mix(vec3(1.),vec3(.43,.43,.355),shadow);
    float grass_mix=clamp(.60*wide+.36*clump+.34*mid-.11,0.,1.);
    vec3 moss=mix(vec3(.22,.43,.27),vec3(.73,.89,.54),grass_mix);
    vec3 sod=turf*moss+vec3(.01,.015,.007);
    sod=mix(sod,cracks*vec3(.59,.51,.33),.37*patches);
    color=mix(sod,surface,tarmac);
    float streak=clamp(.51*wide+.38*clump+.11*mid,0.,1.);
    color*=.65+.67*streak+.10*irregular;
    color*=mix(.45,1.,body);
    color*=mix(vec3(1.),vec3(.67,.635,.475),boundary);
    float puddle=.52*value(rot*vec2(.26,.12)+.8)+.31*clump+.17*mid+irregular*.09+.074*wear;
    float threshold=1.045-.42*water;
    float wet=smoothstep(threshold-.22,threshold+.02,puddle)*tarmac;
    float film=smoothstep(threshold-.025,threshold+.023,puddle)*tarmac*shelter*body;
    color*=mix(vec3(1.),vec3(.49,.55,.60),wet);
    vec3 normal=mix(tn,mix(mix(gn,sn,apron),cn,crumbled),tarmac);
    // The grade sheet already holds paired tire sweeps in its alpha channel.
    // Reserve the darkest contact marks for dirt around building foundations.
    float polish=road*tarmac*smoothstep(.04,.30,shadow)*(1.-smoothstep(.34,.6,shadow))*body;
    normal.xy*=mix(.74-.17*polish,.03,film);
    detail=vec3(normal.x,max(normal.z,.33),-normal.y);
    detail.xz+=bevel*(.044+.062*chips)*tarmac*(1.-film);
    response=vec3(clamp(1.-.58*shadow-.17*boundary,.23,1.)*shelter*mix(.53,1.,body),
                  mix(.91-.26*wet-.15*polish,.095,film),.36+.21*film);
    float broken_edge=edge+19.*(wide-.5)+7.*(clump-.5);
    foothill=smoothstep(232.,310.,broken_edge)*(1.-weights.r*paved);
}

void fragment(){
    vec2 p=ground;
    vec2 rot=mat2(vec2(.83205,.5547),vec2(-.5547,.83205))*p;
    vec2 st=vec2(p.x,-p.y);
    vec2 aa=max(fwidth(p),vec2(.001));
    float edge=max(abs(p.x),abs(p.y));
    vec3 color=vec3(0.);
    vec3 detail=vec3(0.);
    vec3 response=vec3(0.);
    float foothill=1.;
    // Warp is bounded to 13 m. Neither visibility branch cuts into a blend.
    if(edge<330.){
        yard(p,rot,st,aa,edge,color,detail,response,foothill);
    }
    if(edge>214.){
        // Four samples on the distant slopes. Turn the broader layer to
        // break the repeat of the 34 m rock and grass scan.
        vec2 uv=st/34.;
        vec3 rock=texture(ridge_diff,uv).rgb;
        vec3 broad=texture(ridge_diff,vec2(rot.x,-rot.y)/97.+vec2(.32,.071)).rgb;
        vec3 orm=texture(ridge_arm,uv).rgb;
        vec2 grain=texture(ridge_nor_gl,uv).xy*2.-1.;
        // The relief appears through the level slab around 255.85 m.
        // Its painted forest tint and slope enter only beyond the overlap.
        vec3 tint=mix(vec3(.19,.29,.20),COLOR.rgb,smoothstep(260.,298.,edge));
        float mottling=clamp(.44+dot(broad,vec3(1.35,1.,.23)),.5,1.23);
        vec3 mineral=mix(rock,vec3(dot(rock,vec3(.25,.63,.12))),.1);
        color=mix(color,mineral*tint*.9*mottling,foothill);
        float rise=sqrt(max(.06,1.-dot(grain,grain)));
        detail=mix(detail,vec3(grain.x*.69,rise,-grain.y*.69),foothill);
        response=mix(response,vec3(mix(1.,orm.r,.8),clamp(orm.g*.9+.12,.29,1.),.48),foothill);
    }
    vec3 up=normalize(mix(vec3(0.,1.,0.),slope,smoothstep(260.,270.,edge)));
    vec3 bump=vec3(detail.x,0.,detail.z);
    vec3 n=up*(detail.y-dot(up,bump))+bump;
    NORMAL=normalize((VIEW_MATRIX*vec4(n,0.)).xyz);
    ALBEDO=clamp(color,vec3(.004),vec3(.94));
    AO=response.x;
    AO_LIGHT_AFFECT=mix(.31,.16,foothill);
    ROUGHNESS=response.y;
    METALLIC=0.;
    SPECULAR=response.z;
}
