shader_type canvas_item;
render_mode unshaded;

// The camera pass operates on the scene. The separate firmware canvas and
// simulator HUD are composited later so the lens can never bend a glyph.
uniform sampler2D scene : hint_screen_texture, repeat_disable, filter_linear;
uniform vec2 coverage = vec2(1.0);
uniform float aspect = 1.77778;
uniform float overscan = 1.0;
uniform float interference : hint_range(0.,1.) = 0.;
uniform float distortion : hint_range(0.,.4) = .12;
uniform float frame_id = 0.;
uniform bool hd = true;
uniform bool lens = true;
uniform bool signal = true;

float rand2(vec2 p) {
    vec3 h=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
    h+=dot(h,h.yzx+19.19);
    return fract((h.x+h.y)*h.z);
}
vec3 photograph(vec2 p) {
    return textureLod(scene,clamp(.5+(p-.5)*coverage/overscan,vec2(.0001),vec2(.9999)),0.).rgb;
}
vec3 receiver_sd(vec2 p,vec2 aperture,float loss) {
    // Horizontal chroma bandwidth is lower than luma. Adjacent fields
    // alternate line phase and jitter instead of changing camera direction.
    float f=frame_id;
    float line=floor(aperture.y*576.);
    float timebase=rand2(vec2(line,f));
    float band=abs(fract(aperture.y+.0034*f+.021*sin(f*.07))-.56);
    float crackle=smoothstep(.54,.95,loss)*pow(max(0.,1.-14.*band),2.);
    // Keep scan and fine grain at a strong signal. A single spark drives
    // displacement, burst noise and dropout together, so fade all three.
    float breakup=smoothstep(.06,.15,loss);
    float spark=breakup*step(.991-.13*loss-.14*crackle,rand2(vec2(line+2.,f)));
    float dx=.5/720.;
    p.x+=(timebase-.5)*(.0009+.007*loss+.044*crackle)*mix(.35,1.,breakup)+spark*loss*.012;
    p.y=(floor(p.y*576.)+.50+.26*(mod(f,2.)-.5))/576.;
    vec3 mid=photograph(p);
    vec3 l=photograph(p-vec2(dx*2.,0.));
    vec3 r=photograph(p+vec2(dx*2.,0.));
    vec3 l2=photograph(p-vec2(dx*5.4,0.));
    vec3 r2=photograph(p+vec2(dx*4.2,0.));
    vec3 w=vec3(.299,.587,.114);
    vec3 color=(l2*2.+l*3.+mid*2.+r*2.+r2)*.10;
    float y=dot(mix(mid,(l+r)*.5,.50+.21*loss),w);
    vec3 chroma=(color-dot(color,w))*(.97-.53*loss);
    float grain=rand2(floor(aperture*vec2(627.,576.))+vec2(17.*f,0.))-.5;
    float scan=.016*cos(6.283185*(aperture.y*288.+.5*mod(f,2.)));
    float static_level=.055+.13*loss+.62*loss*loss;
    vec3 picture=vec3(y*(1.+scan))+chroma;
    picture=picture*vec3(1.015,1.,.962)+(timebase-.5)*(.014+.036*loss);
    picture+=grain*(static_level+spark*.27+crackle*.53);
    return mix(picture,vec3(grain+.5),spark*(.06+.86*loss));
}
vec3 receiver_hd(vec2 p,vec2 aperture,float loss) {
    // Packet-sized breakup rather than analog static. A clean HD feed
    // follows the display's resolution at the user's selected frame cap.
    float weak=smoothstep(.20,.89,loss);
    vec2 cell=floor(aperture*vec2(80.,45.));
    float frame=floor(frame_id/3.);
    float lost=step(1.-.56*weak*weak,rand2(vec2(floor(cell.x/4.)+frame,cell.y)));
    float block=rand2(cell+frame);
    vec2 scale=mix(vec2(1280.,720.),vec2(160.,90.),.78*weak+lost*.20);
    vec2 degraded=(floor(p*scale)+.5)/scale;
    vec3 src=photograph(mix(p,degraded,weak));
    if(lost>0.5){
        vec2 slip=vec2((block-.5)*.117,.0222*(step(.38,block)-1.));
        vec3 substitute=photograph(degraded+slip);
        src=mix(src,floor(19.*substitute+.5)/19.,.89);
        src.g+=.055*(block-.45);
    }
    return src;
}
void fragment(){
    vec2 p=(SCREEN_UV-.5)/coverage+.5;
    vec3 color=vec3(.012,.015,.019);
    if(min(p.x,p.y)>=0. && max(p.x,p.y)<=1.){
        vec2 q=(p-.5)*2.;
        vec2 normalized=q/vec2(1.,aspect);
        float rr=dot(normalized,normalized);
        vec2 sample_uv=lens?.5+.5*q*(1.+distortion*(rr-1.)):p;
        if(!signal)color=photograph(sample_uv);
        else if(hd)color=receiver_hd(sample_uv,p,interference);
        else color=receiver_sd(sample_uv,p,interference);
        if(lens){
            float luma=dot(color,vec3(.299,.587,.114));
            float corner=smoothstep(.15,1.62,rr);
            float falloff=1.-corner*(hd?.117:.184);
            color=mix(vec3(luma),color,hd?1.065:1.12);
            color=((color-.38)*(hd?1.055:1.105)+.381)*falloff;
        }
    }
    COLOR=vec4(clamp(color,0.,1.),1.);
}
