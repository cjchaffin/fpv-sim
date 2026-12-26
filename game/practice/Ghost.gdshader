shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;

// Keep the scene depth test. Never write a transparent obstacle into the
// depth buffer, including when a trailing ribbon passes the camera.
uniform float opacity : hint_range(0.0, 1.0) = 1.0;
uniform bool analog = false;

void fragment() {
	float range_fade = smoothstep(0.50, 1.32, length(VERTEX));
	vec3 ink = COLOR.rgb;
	// Keep luminance separation in the narrower analog picture.
	if (analog) {
		ink += vec3(0.05, 0.11, 0.09) * smoothstep(0.12, 0.90, ink.g);
	}
	ALBEDO = ink;
	ALPHA = COLOR.a * opacity * range_fade;
}
