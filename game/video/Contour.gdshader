shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;

// A narrow dark edge behind the highlighted pose. Keep the width in
// screen pixels so changing the length of the trail doesn't fatten it.
void vertex() {
	vec4 view = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	float theta = float(INSTANCE_ID) * TAU / 8.0;
	vec4 clip = PROJECTION_MATRIX * view;
	clip.xy += clip.w * 2.0 * 2.25 / VIEWPORT_SIZE * vec2(cos(theta), sin(theta));
	// Bias towards the far plane instead of inking fine internal details.
	vec4 behind = PROJECTION_MATRIX * (view - vec4(0.0, 0.0, 0.090, 0.0));
	clip.z = behind.z * clip.w / max(behind.w, 0.0001);
	POSITION = clip;
}

void fragment() {
	ALBEDO = vec3(0.005, 0.007, 0.014);
}
