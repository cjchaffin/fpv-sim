shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D patina : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D packed_arm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D erosion : filter_linear_mipmap, repeat_enable;
uniform sampler3D sky_field : filter_linear, repeat_disable;
uniform sampler2D sky_floor : filter_linear_mipmap, repeat_disable;
uniform sampler2D contact : filter_linear_mipmap, repeat_disable;
uniform float tile = 2.0;
uniform float brightness = 1.;
uniform float metal = 0.;
uniform float depth = .65;
uniform float age = .65;
uniform float tint_mix = .0;
uniform int kind = 0; // 0 structures, 1 pavement, 2 dry sandstone
uniform bool night = false;
uniform bool garage_stripes = false;
varying vec3 place;
varying vec3 facet;

void vertex(){
    place=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    facet=NORMAL;
}
void fragment(){
    vec2 st=UV/tile;
    bool stone=!night && kind==2;
    if (stone) {
        // Bend the scan gently across the broad wash. Use the same coordinates
        // for all channels and for the derivative basis below.
        st+=vec2(.13,.105)*sin(st.yx*vec2(2.17,2.59));
    }
    vec3 tex=texture(patina,st).rgb;
    vec3 orm=texture(packed_arm,st).rgb;
    float up=clamp(facet.y,0.,1.);
    vec2 world_uv=vec2(place.x*.71+place.z,place.y+place.z*.72-place.x*.32);
    // This concrete scan has a mean linear channel of 0.36 without sRGB
    // decoding. Stretch its narrower tonal range for runoff and dirt.
    float broad=texture(erosion,world_uv*.052).r;
    vec2 run_uv=vec2(world_uv.x*.27,place.y*.021);
    vec2 fine_uv=vec2(world_uv.x*.89,place.y*.056);
    if (stone) {
        // Sedimentary layers follow a shallow dip across the rock faces.
        float bed=place.y+.022*place.z-.013*place.x;
        run_uv=vec2(world_uv.x*.027,bed*.24);
        fine_uv=vec2(world_uv.x*.072,bed*.83);
    }
    float streak=texture(erosion,run_uv).r;
    float mid=texture(erosion,world_uv*.183).r;
    float desc=texture(erosion,fine_uv).r;
    float stain=clamp(.79+age*((broad-.36)*2.41+(mid-.36)*1.47+((streak-.36)*3.05+(desc-.36)*1.28)*(1.-up)),.28,1.32);
    float foot=clamp((1.33-place.y*.87+(broad-.36)*4.5)*(1.-up),0.,1.);
    float damp=smoothstep(.352,.42,broad*.57+mid*.43)*up*float(kind==1);
    vec3 sample_at=place+facet*.89;
    vec2 uv_top=place.xz/512.+.5;
    float c_sky=texture(sky_field,vec3(sample_at.xz/512.+.5,sample_at.y/40.)).r;
    c_sky=mix(c_sky,1.,smoothstep(34.,41.,place.y));
    float low=up*(1.-smoothstep(.15,.34,place.y));
    float coverage=1.-smoothstep(240.,254.,max(abs(place.x),abs(place.z)));
    float sky=mix(1.,mix(c_sky,texture(sky_floor,uv_top).r,low),coverage);
    float body=mix(1.,texture(contact,uv_top).r,low*coverage);
    float shelter=.36+.64*smoothstep(0.,.68,sky);
    vec3 base=mix(tex,vec3(dot(tex,vec3(.25,.63,.12))),tint_mix);
    vec3 c=base*COLOR.rgb*brightness*stain;
    vec3 footing=vec3(.38,.47,.29);
    if (stone) {
        float beds=clamp(1.88*(streak-.36)+.88*(desc-.36),-.15,.15);
        float wash=clamp(2.*(broad-.36)+.72*(mid-.36),-.15,.15);
        c*=1.+mix(beds,wash,up);
        footing=vec3(.79,.67,.53);
    } else if (!night) {
        // A broken mineral rim above the dark splash zone, strongest on
        // porous walls. Keep route paint and horizontal markings clear.
        float edge=place.y-(.29+1.8*(broad-.36)+.95*(streak-.36)+.55*(desc-.36));
        float wall=(1.-abs(facet.y))*smoothstep(.43,1.,age)*(1.-metal);
        float rim=(1.-smoothstep(.015,.096,abs(edge)))*(1.-smoothstep(.036,.16,fwidth(place.y)));
        float base_wet=1.-smoothstep(-.15,.018,edge);
        c*=mix(vec3(1.),vec3(.73,.81,.86),wall*base_wet);
        c*=mix(vec3(1.),vec3(1.32,1.25,1.14),wall*rim);
    }
    c*=mix(vec3(1.),footing,foot*min(1.,.56+mid));
    c*=mix(vec3(1.),vec3(.53,.59,.62),damp);
    c*=mix(.44,1.,body);
    ALBEDO=clamp(c,vec3(.003),vec3(.94));
    if (garage_stripes && place.x > -140.0 && place.x < -68.0
            && place.z > 13.0 && place.z < 59.0 && place.y < 17.0) {
        // Reflective bands wrap the square posts on all four levels.
        float stripe = 1.0 - smoothstep(.36, .38, abs(mod(place.y, 4.25) - 1.04));
        EMISSION = stripe * .175 * ALBEDO;
    }
    AO=mix(1.,orm.r,.8)*shelter*mix(.4,1.,body);
    AO_LIGHT_AFFECT=.16;
    // Reflections inside the building are broad. Unoccluded sky on the
    // environment cube should never look like a hole in the floor.
    float film=damp*mix(.65,1.,shelter)*body;
    if (!night) {
        // Keep the pores in coarse asphalt diffuse beneath a thin film.
        film*=mix(.57,1.,smoothstep(.44,.92,orm.r));
    }
    ROUGHNESS=mix(clamp(orm.g*.9+.12,.29,1.),.21,film);
    SPECULAR=.48*mix(.37,1.,shelter)*mix(.55,1.,body);
    METALLIC=max(metal,orm.b*.33);
    if (night) {
        // Wet horizontal patches catch the colour of the fixtures. Walls and
        // landing-pad markings retain the contrast of the original material.
        float runoff = texture(erosion, place.xz * vec2(.068, .018)).r;
        float patches = smoothstep(.338, .392, .49 * runoff + .38 * broad + .13 * mid);
        float wet = smoothstep(.88, .99, up) * mix(.32, .95, patches) * body;
        ALBEDO *= mix(vec3(1.), vec3(.39,.48,.62), wet);
        SPECULAR = mix(SPECULAR, .78, wet);
        ROUGHNESS = mix(ROUGHNESS, .105, wet);
    }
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
    float relief_scale=night?depth:depth*(1.-.62*film);
    NORMAL=normalize(NORMAL*max(.24,n.z)+(t*n.x-b*n.y)*relief_scale*scale);
}
