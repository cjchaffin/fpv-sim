// Northbank's late-sun orientation, in the map's unmodified metre frame.
// These meshes all have an identity transform. No shadow pass is run in flight.
uniform sampler2DArray tiles : filter_linear_mipmap, repeat_enable;
uniform sampler2D sun_atlas : filter_nearest, repeat_disable;
const vec3 SUN = vec3(-.620405, .374607, .689052);
const vec3 WARM = vec3(1.40,1.075,.748);
const vec3 COOL = vec3(.354,.419,.515);

varying vec3 place;
varying vec3 face;
varying vec2 shade_uv;

vec2 project_sun(vec3 p) {
	float x = dot(p.xz, vec2(.743145,.669131));
	float z = dot(p.xz, vec2(-.669131,.743145));
	return (vec2(x,.927184*p.y-.374607*z)+vec2(384.,160.))/vec2(768.,384.);
}

float visibility(vec2 coord, float y) {
	// Compare before interpolation. Raw height interpolation would bridge gaps.
	vec2 size = vec2(4096.,2048.);
	vec2 pixel = coord*size-.5;
	vec2 f = fract(pixel);
	vec2 uv = (floor(pixel)+.5)/size;
	vec2 d = 1./size;
	vec4 h = vec4(texture(sun_atlas,uv).r, texture(sun_atlas,uv+vec2(d.x,0.)).r,
		texture(sun_atlas,uv+vec2(0.,d.y)).r, texture(sun_atlas,uv+d).r);
	vec4 lit = step(h*h*96.,vec4(y+.19+.012*max(y,0.)));
	return mix(mix(lit.x,lit.y,f.x),mix(lit.z,lit.w,f.x),f.y);
}

vec3 finish_color(vec3 linear, vec3 pos, vec3 eye) {
	float distance_m = length(eye-pos);
	float haze = 1.-exp(-.00105*distance_m);
	float towards = max(0.,dot(normalize(pos-eye),SUN));
	vec3 horizon = vec3(.59,.68,.78)+vec3(.49,.22,.049)*pow(towards,4.);
	vec3 c = mix(linear,horizon,haze);
	return OUTPUT_IS_SRGB ? sqrt(max(c,vec3(0.))) : c;
}
