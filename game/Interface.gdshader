shader_type canvas_item;
render_mode unshaded;
uniform int mode = 0;
uniform sampler2D live : hint_screen_texture, filter_linear_mipmap;
void fragment(){
    vec2 uv=SCREEN_UV;
    vec3 src=textureLod(live,uv,mode==0?1.2:2.95).rgb;
    float d=distance(uv,vec2(.62,.44));
    float left=1.-smoothstep(.03,.68,uv.x);
    float edge=smoothstep(.27,.92,d);
    float bottom=smoothstep(.62,1.,uv.y);
    float top=1.-smoothstep(.0,.33,uv.y);
    float amount=mode==0?clamp(.09+left*.63+edge*.31+bottom*.68+top*.36,0.,.96):.9;
    vec3 ink=vec3(.029,.046,.052);
    vec3 c=mix((src-vec3(.33))*1.15+vec3(.32,.33,.32),ink,amount);
    if(mode==2)c=mix(src,ink,.74);
    COLOR=vec4(c,1.);
}
