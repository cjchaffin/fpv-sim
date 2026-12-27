shader_type spatial;
render_mode unshaded, fog_disabled, cull_back;
#include "res://daylight.gdshaderinc"

// Per-vertex layer, brightness, tint mix and metal response. The opaque
// glazing is solid wherever the desktop mesh has an intact pane.
varying flat vec4 surface;
varying float sky_light;
varying flat float tag;
const vec3 MATERIAL[13] = vec3[13](
	vec3(1.9,.36,0.),vec3(1.16,.15,0.),vec3(1.,0.,0.),vec3(1.12,.12,0.),
	vec3(4.6,1.,0.),vec3(1.68,.02,.03),vec3(2.05,.72,.36),
	vec3(1.06,.11,.26),vec3(1.41,.21,.02),vec3(1.85,.50,.24),
	vec3(1.45,.55,.47),vec3(1.60,.18,.17),vec3(1.45,.1,.02));

void vertex() {
	place = VERTEX;
	face = NORMAL;
	shade_uv = project_sun(VERTEX+NORMAL*.14);
	int key = int(UV2.x+.5);
	int layer = key == 18 ? 6 : (key > 12 ? 8 : key);
	surface = vec4(float(layer),key == 18 ? vec3(2.5,.82,.08) : MATERIAL[layer]);
	tag = float(key);
	sky_light = UV2.y;
}

void fragment() {
	vec3 n = normalize(face);
	vec3 v = normalize(CAMERA_POSITION_WORLD-place);
	vec3 raw = texture(tiles,vec3(UV,surface.x)).rgb;
	vec3 tex = raw*raw;
	float up = max(n.y,0.);
	float sun = max(0.,dot(n,SUN))*visibility(shade_uv,place.y);
	float sky = .42+.58*smoothstep(.0,.8,sky_light);
	vec2 wall = vec2(place.x+place.z,place.y);
	vec2 age_uv = mix(wall,place.xz,abs(n.y))*.067;
	float stain = texture(tiles,vec3(age_uv,8.)).r;
	float age = clamp(.89+(stain-.36)*1.67,.51,1.27);
	vec3 pigment = mix(tex,vec3(dot(tex,vec3(.25,.63,.12))),surface.z);
	vec3 color = pigment*COLOR.rgb*surface.y*age;
	color *= 1.-.30*(1.-up)*(1.-smoothstep(.0,1.1,place.y));
	vec3 light = COOL*sky*(.81+.28*n.y)+WARM*sun;
	// The hall work lights are fixed. A small warm pool picks out its arcade.
	vec2 hall = abs(place.xz)-vec2(9.,0.);
	float lamp = (1.-smoothstep(0.,7.,abs(hall.x)))*(1.-smoothstep(24.,32.,abs(hall.y)));
	light += vec3(.31,.197,.10)*lamp*(1.-smoothstep(12.,15.,place.y));
	float glint = max(0.,dot(reflect(-v,n),SUN));
	vec3 final_color = color*light + WARM*pow(glint,20.)*sun*surface.w*.28;
	if (tag == 16.) {
		vec3 reflected = reflect(-v,n);
		float grazing = pow(1.-max(0.,dot(n,v)),3.);
		float clarity = smoothstep(-.24,.42,reflected.y);
		vec3 glass = mix(vec3(.045,.096,.122),vec3(.34,.50,.62),clarity);
		final_color = glass*(.73+.60*raw.r)*(.55+.40*sky+.33*grazing);
		final_color += WARM*sun*pow(glint,72.)*.82;
	} else if (tag == 17.) {
		final_color = COLOR.rgb*vec3(3.6,2.52,1.53);
	}
	ALBEDO = finish_color(final_color,place,CAMERA_POSITION_WORLD);
}
