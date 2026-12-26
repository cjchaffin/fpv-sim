shader_type canvas_item;
render_mode unshaded;

// Simulated PAL canvas gets its own slight line softness. Glyph positions
// remain in firmware coordinates, independent of rendered lens projection.
uniform float loss=0.;
void fragment(){
    vec2 p=UV;
    p.y=(floor(p.y*576.)+.5)/576.;
    vec4 c=texture(TEXTURE,p);
    vec4 ghost=texture(TEXTURE,p-vec2(.0016,0.));
    vec4 gleam=texture(TEXTURE,p+vec2(.0011,0.));
    vec4 softer=c*.71+ghost*.18+gleam*.11;
    softer.rgb*=vec3(1.,1.,.94);
    // Keep the glyph cores opaque over moving grain at good reception.
    softer.a*=mix(1.,.97-.34*loss,smoothstep(.06,.15,loss));
    COLOR=softer;
}
