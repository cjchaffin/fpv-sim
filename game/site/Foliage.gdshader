shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap;
uniform sampler2D leaves : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D cutout : filter_linear_mipmap, repeat_disable;
uniform float light_level = 1.75;
void vertex(){
    float tips=clamp(VERTEX.y,0.,.5);
    VERTEX.x+=sin(VERTEX.z*.82+TIME*1.36+VERTEX.y*.66)*.036*tips;
}
void fragment(){
    float mask=texture(cutout,UV).r;
    if (mask < .38) {discard;}
    vec3 tex=texture(leaves,UV).rgb;
    ALBEDO=tex*COLOR.rgb*light_level;
    NORMAL=normalize((FRONT_FACING?NORMAL:-NORMAL)*.54+(VIEW_MATRIX*vec4(0.,.92,0.,0.)).xyz);
    ROUGHNESS=.94;
    BACKLIGHT=ALBEDO*.3;
}
