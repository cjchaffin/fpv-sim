shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled;
#include "res://daylight.gdshaderinc"
varying float value;

void vertex() {
	place = VERTEX;
	face = NORMAL;
	float lighting = .68+.32*max(0.,dot(NORMAL,SUN));
	value = (.39+.61*UV2.y)*lighting*(UV2.x == 14. ? 1.82 : 1.28);
}

void fragment() {
	vec4 leaf = texture(tiles,vec3(UV,UV2.x));
	if (leaf.a < mix(.42,.29,smoothstep(20.,152.,length(VERTEX)))) {
		discard;
	}
	ALBEDO = finish_color(leaf.rgb*leaf.rgb*COLOR.rgb*value,place,CAMERA_POSITION_WORLD);
}
