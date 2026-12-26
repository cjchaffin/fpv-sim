shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap;
uniform sampler2D leaves : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D cutout : filter_linear_mipmap, repeat_disable;
uniform float light_level = 1.75;
void vertex(){
    // The grass and ivy atlas includes sideways leaves. Anchor low stems
    // by height, and follow the same gust as the neighboring canopies.
    float tips=clamp(VERTEX.y-.04,0.,.50);
    float gust=sin(dot(VERTEX.xz,vec2(.19,.31))+TIME*1.27);
    float flutter=sin(VERTEX.y*4.27-VERTEX.x*1.42+TIME*3.84);
    VERTEX.xz+=vec2(.030,.011)*tips*(gust+.12*flutter);
    COLOR.rgb*=mix(vec3(.91,.94,.96),vec3(1.025,1.015,.985),tips*2.);
}
void fragment(){
    float mask=texture(cutout,UV).r;
    if (mask < .38) {discard;}
    vec3 tex=texture(leaves,UV).rgb;
    ALBEDO=tex*COLOR.rgb*light_level;
    NORMAL=normalize((FRONT_FACING?NORMAL:-NORMAL)*.54+(VIEW_MATRIX*vec4(0.,.92,0.,0.)).xyz);
    ROUGHNESS=.94;
    BACKLIGHT=ALBEDO*vec3(.36,.37,.30);
}
