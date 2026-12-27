shader_type sky;
uniform sampler2D panorama : filter_linear, repeat_enable;
const vec3 SUN = vec3(-.620405,.374607,.689052);

// Late-sun branch of the Windows sky. Same direction and panoramic horizon.
void sky() {
	vec3 ray = EYEDIR;
	vec2 towards = normalize(SUN.xz);
	float h = max(0.,ray.y);
	float u = atan(dot(ray.xz,vec2(towards.y,-towards.x)),dot(ray.xz,towards)+1.e-7);
	vec2 uv = vec2(.5996+u/TAU,acos(clamp(ray.y,-1.,1.))/PI);
	vec3 cloud = min(textureLod(panorama,uv,0.).rgb,vec3(4.,3.3,2.75));
	float arc = length(ray-SUN);
	vec3 noon = mix(vec3(.73,.89,1.07),vec3(.075,.276,.673),pow(h,.53));
	vec3 c = mix(noon,cloud*vec3(.97,.915,.90),.74);
	c += vec3(.45,.209,.058)*max(0.,dot(ray,SUN))*exp(-h*5.9);
	c += vec3(.44,.27,.08)*exp(-arc*5.6);
	c = mix(vec3(.212,.24,.268),c,smoothstep(-.32,0.,ray.y));
	float sun = 1.-smoothstep(.0049,.0081,arc);
	COLOR = c+vec3(19.,12.,5.6)*(sun+.089*exp(-arc*36.));
}
