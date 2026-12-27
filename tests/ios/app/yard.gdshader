shader_type spatial;
render_mode unshaded, fog_disabled, cull_back;
#include "res://daylight.gdshaderinc"
uniform sampler2D grade : filter_linear_mipmap, repeat_disable;

void vertex() {
	place = VERTEX;
	face = NORMAL;
	shade_uv = project_sun(VERTEX);
}

void fragment() {
	vec2 p = place.xz;
	vec2 st = vec2(p.x,-p.y);
	float edge = max(abs(p.x),abs(p.y));
	vec4 field = texture(grade,p/512.+.5);
	vec3 road = texture(tiles,vec3(st*.246,0.)).rgb;
	vec3 slab = texture(tiles,vec3(st*.159,1.)).rgb;
	vec3 grass = texture(tiles,vec3(st*.286,2.)).rgb;
	vec3 aggregate = texture(tiles,vec3(st*.051,3.)).rgb;
	float fleck = dot(aggregate,vec3(.33))-.43;
	float paved = smoothstep(.20,.79,field.r+fleck*.77);
	float apron = smoothstep(.10,.88,field.g+fleck*.38);
	vec2 cut = (.5-abs(fract(p/vec2(6.05,4.42))-.5))*vec2(6.05,4.42);
	vec2 px = max(fwidth(p),vec2(.001));
	float seam = (1.-smoothstep(.012,.039+px.x,min(cut.x,cut.y)))*(1.-smoothstep(.055,.45,max(px.x,px.y)));
	vec3 paving = slab*slab*vec3(1.12,1.07,1.)*(1.-.53*seam);
	vec3 tarmac = mix(road*road*vec3(1.25,1.30,1.32),slab*slab*.81,.26);
	vec3 turf = grass*grass*vec3(.56,.76,.43)+vec3(.011,.016,.006);
	vec3 color = mix(turf,mix(tarmac,paving,apron),paved)*clamp(.90+1.42*fleck,.54,1.18);
	float ridge = smoothstep(251.,279.,edge);
	vec3 rock = texture(tiles,vec3(st*.027,4.)).rgb;
	color = mix(color,rock*rock*COLOR.rgb*1.08,ridge);
	vec3 n = normalize(face);
	float sun = mix(visibility(shade_uv,place.y),1.,ridge)*max(0.,dot(n,SUN));
	float ambient = mix(.35+.65*field.b,1.,ridge);
	float contact = mix(.27+.73*field.a,1.,ridge);
	ALBEDO = finish_color(color*contact*(COOL*ambient+WARM*sun),place,CAMERA_POSITION_WORLD);
}
