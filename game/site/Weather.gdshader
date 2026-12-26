shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D patina : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D packed_arm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D erosion : filter_linear_mipmap, repeat_enable;
uniform sampler3D sky_field : filter_linear, repeat_disable;
uniform float sky_span = 512.;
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
uniform bool quay = false;
uniform bool sheet_metal = false;
varying vec3 place;
varying vec3 facet;

// A seam narrower than a pixel contributes its covered area. Keep the
// derivative on the unwrapped position so distant lines fade without moire.
float joint(float distance_m, float radius, float pixel) {
    float blur=max(.0003,.65*pixel);
    return (1.-smoothstep(max(0.,radius-blur),radius+blur,distance_m))*min(1.,radius/blur);
}

vec3 apron(vec3 c, vec2 xz, float broad, float mid, float grain, bool plan) {
    // The transverse lanes are centred under the four bridges. A 35 m
    // curve at each junction follows the paint and the actual guided line.
    vec2 p=abs(xz);
    vec2 axis=abs(p-200.);
    float straight=min(axis.x,axis.y);
    float corner=max(abs(length(p-165.)-35.),max(165.-p.x,165.-p.y));
    float road=min(straight,corner);
    vec2 pix=fwidth(xz);
    float px=max(pix.x,pix.y);
    float chip=clamp(.73+3.6*(mid-.36)+.62*(grain-.5),.12,1.);
    float edge=road+.09*(mid-.36)+.18*(broad-.36);
    float paved=1.-smoothstep(9.48-px,9.56+px,edge);
    // Broad slabs are individually toned. Stagger alternate courses.
    vec2 tile_m=vec2(9.75,6.5);
    vec2 slab=xz+vec2(mod(floor(xz.y/tile_m.y),2.)*2.25,0.);
    vec2 cut=abs(mod(slab+tile_m*.5,tile_m)-tile_m*.5);
    vec2 cell=floor(slab/tile_m);
    float tone=fract(52.982*fract(dot(mod(cell,256.),vec2(.06711,.00584))))-.5;
    float seam=max(joint(cut.x,.027,pix.x),joint(cut.y,.027,pix.y));
    float grout=1.-smoothstep(.008,.16,min(cut.x,cut.y));
    vec3 concrete=c*vec3(.99,1.04,1.11)*(1.+.23*tone-.5*seam-.10*grout);
    // A darker resurfaced strip and overlapping pairs of wheel tracks.
    float wear=abs(abs(road-3.75)-1.04)+.10*(broad-.36);
    float tracks=(1.-smoothstep(.08,.58+px,wear))*chip;
    float shoulder=joint(abs(edge-9.18),.26,px);
    vec3 tarmac=mix(c,vec3(.052,.066,.075),.66)*(.96+1.9*(mid-.36)+.48*(grain-.5));
    c=mix(concrete,tarmac*(1.-.28*tracks-.43*shoulder),paved);
    // Herringbone loading exclusions around each abutment. Keep the
    // centre of the fast course uncluttered in both directions.
    float quay_edge=min(p.x,p.y)-44.;
    float rim=joint(abs(quay_edge-.51),.36,px)*smoothstep(16.,18.,road);
    float cadence=joint(abs(mod(p.x+p.y,2.5)-1.25),.63,px);
    c=mix(c,mix(vec3(.038,.04,.05),vec3(.93,.53,.078),cadence),rim*chip);
    // Recessed grates follow the straight shoulders in groups.
    float along=axis.x<axis.y? p.y : p.x;
    float drain=joint(abs(straight-9.20),.204,px)*joint(abs(mod(along,22.)-11.),.72,px);
    float grille=joint(abs(mod(along,.13)-.065),.023,px);
    if (plan) {
        // Give the continuous lane a readable edge in the launch map.
        float border = joint(abs(road-9.15),1.15,px);
        c=mix(c,vec3(.205,.215,.219),.63*paved);
        c=mix(c,vec3(.80,.65,.39),border*.83);
    }
    return mix(c,vec3(.082,.10,.112)*(1.-.84*grille),drain*(1.-smoothstep(.23,.5,px)));
}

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
    vec2 uv_top=place.xz/sky_span+.5;
    float c_sky=texture(sky_field,vec3(sample_at.xz/sky_span+.5,sample_at.y/40.)).r;
    c_sky=mix(c_sky,1.,smoothstep(34.,41.,place.y));
    float low=up*(1.-smoothstep(.15,.34,place.y));
    float coverage=1.-smoothstep(sky_span*.46875,sky_span*.49609375,max(abs(place.x),abs(place.z)));
    float sky=mix(1.,mix(c_sky,texture(sky_floor,uv_top).r,low),coverage);
    float body=mix(1.,texture(contact,uv_top).r,low*coverage);
    float shelter=.36+.64*smoothstep(0.,.68,sky);
    vec3 base=mix(tex,vec3(dot(tex,vec3(.25,.63,.12))),tint_mix);
    vec3 c=base*COLOR.rgb*brightness*stain;
    if (quay && kind==1 && up>.99 && abs(place.y)<.002) {
        c=apron(c,place.xz,broad,mid,orm.r,PROJECTION_MATRIX[3][3] > .5);
    }
    if (quay && sheet_metal && abs(facet.y)<.12) {
        float along=place.x*facet.z-place.z*facet.x;
        float rib=joint(abs(mod(along,.30)-.15),.046,fwidth(along));
        float edge=joint(abs(mod(place.y+.7,4.)-2.),.047,fwidth(place.y));
        c*=1.+.18*rib-.29*edge;
    }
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
    // Keep the orthographic chart legible across a sunlit quay. The
    // perspective scout preview and the flight feed retain all reflections.
    if (quay && PROJECTION_MATRIX[3][3] > .5) {
        SPECULAR=0.;
        METALLIC=0.;
        ROUGHNESS=1.;
    }
}
