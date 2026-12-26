extends RefCounted
## Small CAD-like mesh builder for the workbench. Local dimensions are millimeters.
## All visible hardware in one assembly is combined per finish before upload.

enum Finish {SATIN, METAL, BRUSHED, CARBON, EDGE, TEXTILE, RUBBER, GLOSS, LENS, LED}
const FONT = preload("res://fonts/BarlowCondensed-Bold.ttf")
const MM := 0.001
const X := Vector3.RIGHT
const Y := Vector3.UP
const Z := Vector3.BACK

class Surface:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var uv := PackedVector2Array()
	var indices := PackedInt32Array()

	func vertex(p: Vector3, normal: Vector3, color: Color, tex: Vector2) -> void:
		vertices.push_back(p * 0.001)
		normals.push_back(normal)
		colors.push_back(color)
		uv.push_back(tex)

	func triangle(a: int, b: int, c: int, reverse: bool) -> void:
		indices.push_back(a)
		indices.push_back(c if reverse else b)
		indices.push_back(b if reverse else c)

	var last: int:
		get: return vertices.size()

static var _finishes := {}
var _surfaces := {}
var _stack: Array[Transform3D] = []
var frame := Transform3D.IDENTITY
var _normal_basis := Basis.IDENTITY

func push(center: Vector3, axes := Basis.IDENTITY) -> void:
	_stack.push_back(frame)
	frame = frame * Transform3D(axes, center)
	_normal_basis = frame.basis.inverse().transposed()

func pop() -> void:
	frame = _stack.pop_back()
	_normal_basis = frame.basis.inverse().transposed()

func _surface(style: int) -> Surface:
	if not _surfaces.has(style):
		_surfaces[style] = Surface.new()
	return _surfaces[style]

static func _texture(style: int) -> ImageTexture:
	var n := 96 if style == Finish.LENS else 48
	var image := Image.create(n, n, false, Image.FORMAT_RGB8)
	for y in n:
		for x in n:
			var c := Color.WHITE
			if style == Finish.LENS:
				# Dark optical center, aperture ring, thin-film violet/teal edge and softbox glints.
				var p := (Vector2(x, y) + Vector2(0.5, 0.5)) / float(n) * 2.0 - Vector2.ONE
				var r := p.length()
				c = Color("07111b").lerp(Color("16567a"), 0.64 * smoothstep(0.31, 0.73, r))
				c = c.lerp(Color("553f89"), smoothstep(0.63, 0.93, r))
				c = c.lerp(Color("09212d"), smoothstep(0.88, 1.0, r))
				c += Color("557a83") * (0.67 * exp(-pow((r - 0.52) * 64.0, 2.0)))
				var glint := (p + Vector2(0.30, 0.37)).rotated(0.45) * Vector2(3.8, 8.0)
				c = c.lerp(Color("b1f4ff"), 0.75 * exp(-glint.length_squared()))
				c += Color("a7dcfa") * (0.66 * exp(-p.distance_squared_to(Vector2(0.32, 0.25)) * 190.0))
			else:
				var w: float
				if style == Finish.CARBON:
					# Projected 2 x 2 twill. Each set of tows changes orientation at the crossing.
					var u := (x + y) % 48
					var v := (x - y + 48) % 48
					var warp := (floori(float(u) / 6.0) + floori(float(v) / 6.0)) % 4 < 2
					var strand := u if warp else v
					w = (0.85 if warp else 0.70) + 0.105 * sin(PI * (float(strand % 6) + 0.5) / 6.0)
					w += 0.025 * float(strand % 2)
				elif style == Finish.EDGE:
					w = [0.60, 0.78, 0.94, 0.82, 0.63, 0.67][y % 6]
				else:
					w = 0.79 + 0.10 * sin(TAU * float(x) / 4.0) + 0.09 * cos(TAU * float(y) / 6.0)
				c = Color(w, w, w)
			image.set_pixel(x, y, c)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)

static func _material(style: int) -> StandardMaterial3D:
	if _finishes.has(style):
		return _finishes[style]
	var m := StandardMaterial3D.new()
	m.resource_name = Finish.keys()[style]
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = [0.58, 0.29, 0.46, 0.59, 0.64, 0.83, 0.70, 0.29, 0.15, 0.27][style]
	m.metallic = [0.05, 0.75, 0.57, 0.13, 0.11, 0.0, 0.0, 0.07, 0.32, 0.08][style]
	if style in [Finish.CARBON, Finish.EDGE, Finish.TEXTILE, Finish.LENS]:
		m.albedo_texture = _texture(style)
		m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if style in [Finish.LENS, Finish.GLOSS]:
		m.clearcoat_enabled = true
		m.clearcoat = 0.52 if style == Finish.LENS else 0.26
		m.clearcoat_roughness = 0.17 if style == Finish.LENS else 0.28
	if style == Finish.LED:
		m.emission_enabled = true
		m.emission = Color("96ee58")
		m.emission_energy_multiplier = 1.6
	_finishes[style] = m
	return m

func bake(title: String) -> ArrayMesh:
	assert(_stack.is_empty())
	var mesh := ArrayMesh.new()
	mesh.resource_name = title
	for style in _surfaces:
		var s: Surface = _surfaces[style]
		if s.indices.is_empty():
			continue
		var data := []
		data.resize(Mesh.ARRAY_MAX)
		data[Mesh.ARRAY_VERTEX] = s.vertices
		data[Mesh.ARRAY_NORMAL] = s.normals
		data[Mesh.ARRAY_COLOR] = s.colors
		data[Mesh.ARRAY_TEX_UV] = s.uv
		data[Mesh.ARRAY_INDEX] = s.indices
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
		var slot := mesh.get_surface_count() - 1
		mesh.surface_set_material(slot, _material(style))
		mesh.surface_set_name(slot, Finish.keys()[style])
	_surfaces.clear()
	return mesh

func _point(s: Surface, p: Vector3, n: Vector3, c: Color, style: int) -> void:
	var uv := Vector2.ZERO
	if style == Finish.EDGE:
		uv = Vector2(p.x + p.z, p.y) / 2.5
	elif style == Finish.CARBON or style == Finish.TEXTILE:
		if absf(n.y) > 0.62:
			uv = Vector2(p.x, p.z)
		elif absf(n.x) > 0.62:
			uv = Vector2(p.z, p.y)
		else:
			uv = Vector2(p.x, p.y)
		uv /= 14.5 if style == Finish.CARBON else 3.7
	s.vertex(frame * p, (_normal_basis * n).normalized(), c, uv)

func tri(a: Vector3, b: Vector3, c: Vector3, normal: Vector3, ink: Color, style := Finish.SATIN) -> void:
	var s := _surface(style)
	var i := s.last
	_point(s, a, normal, ink, style)
	_point(s, b, normal, ink, style)
	_point(s, c, normal, ink, style)
	s.triangle(i, i + 1, i + 2, (b - a).cross(c - a).dot(normal) > 0.0)

func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, normal: Vector3, ink: Color, style := Finish.SATIN) -> void:
	smooth_quad(a, b, c, d, normal, normal, normal, normal, ink, style)

func smooth_quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, na: Vector3, nb: Vector3, nc: Vector3, nd: Vector3, ink: Color, style: int) -> void:
	var s := _surface(style)
	var i := s.last
	_point(s, a, na, ink, style)
	_point(s, b, nb, ink, style)
	_point(s, c, nc, ink, style)
	_point(s, d, nd, ink, style)
	var reverse := (b - a).cross(c - a).dot(na + nb + nc) > 0.0
	s.triangle(i, i + 1, i + 2, reverse)
	s.triangle(i, i + 2, i + 3, reverse)

# Extrude a simple XZ outline with two bevels and a true perimeter. An arbitrary concave
# profile can be used, provided the bevel is smaller than the narrowest notch.
func plate(points: PackedVector2Array, y: float, height: float, bevel: float,
		ink: Color, style := Finish.CARBON, side_ink := Color("69707b"), side := Finish.EDGE) -> void:
	var k := points.size()
	var area := 0.0
	for i in k:
		area += points[i].cross(points[(i + 1) % k])
	if area < 0.0:
		points = points.duplicate()
		points.reverse()
	var edge := PackedVector3Array()
	var rim := PackedVector3Array()
	var inset := PackedVector3Array()
	bevel = clampf(bevel, 0.0, height * 0.47)
	var rise := Y * height * 0.5
	var wall := rise - Y * bevel
	for i in k:
		var v := points[i]
		var e := (points[(i + 1) % k] - v).normalized()
		edge.push_back(Vector3(e.y, 0, -e.x))
		rim.push_back(Vector3(v.x, y, v.y))
	var top := PackedVector2Array()
	for i in k:
		var off := (edge[i - 1] + edge[i]) * (bevel / maxf(0.35, 1.0 + edge[i - 1].dot(edge[i])))
		var p := rim[i] - off
		inset.push_back(p)
		top.push_back(Vector2(p.x, p.z))
	var ids := Geometry2D.triangulate_polygon(top)
	assert(not ids.is_empty(), "Invalid workbench outline")
	for t in range(0, ids.size(), 3):
		var a := inset[ids[t]]
		var b := inset[ids[t + 1]]
		var c := inset[ids[t + 2]]
		tri(a + rise, b + rise, c + rise, Y, ink, style)
		tri(a - rise, b - rise, c - rise, -Y, ink, style)
	for i in k:
		var j := (i + 1) % k
		quad(rim[i] - wall, rim[j] - wall, rim[j] + wall, rim[i] + wall, edge[i], side_ink, side)
		if bevel > 0.0:
			for sign_y: float in [-1.0, 1.0]:
				var n := (edge[i] + Y * sign_y).normalized()
				quad(rim[i] + sign_y * wall, rim[j] + sign_y * wall,
					inset[j] + sign_y * rise, inset[i] + sign_y * rise, n, ink, style)

func box(p: Vector3, size: Vector3, ink: Color, style := Finish.SATIN, bevel := 0.0) -> void:
	var h := size * 0.5
	if bevel > 0.0:
		var b := minf(bevel, minf(h.x, h.z) * 0.42)
		var cut := minf(1.55 * b, minf(h.x, h.z) * 0.88)
		var u := h.x
		var v := h.z
		push(p)
		plate(PackedVector2Array([Vector2(-u+cut,-v),Vector2(u-cut,-v),Vector2(u,-v+cut),
			Vector2(u,v-cut),Vector2(u-cut,v),Vector2(-u+cut,v),Vector2(-u,v-cut),Vector2(-u,-v+cut)]),
			0, size.y, b, ink, style, ink, style)
		pop()
		return
	var x := X * h.x
	var y := Y * h.y
	var z := Z * h.z
	for f: float in [-1.0, 1.0]:
		var c := p + x * f
		quad(c-y-z, c+y-z, c+y+z, c-y+z, X*f, ink, style)
		c = p + y * f
		quad(c-x-z, c+x-z, c+x+z, c-x+z, Y*f, ink, style)
		c = p + z * f
		quad(c-x-y, c+x-y, c+x+y, c-x+y, Z*f, ink, style)

func rounded(p: Vector3, size: Vector3, radius: float, ink: Color,
		style := Finish.SATIN, bevel := .2) -> void:
	# A rounded rectangle in the local XY plane. The bevel is independent
	# of the corner radius so thin front panels still have generous corners.
	var r := minf(radius, minf(size.x,size.y) * .485)
	var span := Vector2(size.x,size.y)*.5 - Vector2.ONE*r
	var outline := PackedVector2Array()
	for corner in 4:
		var center := span * Vector2(1 if corner in [0,3] else -1, 1 if corner < 2 else -1)
		for j in 5:
			var angle := float(4*corner+j)*PI/8.
			outline.push_back(center + r*Vector2(cos(angle),sin(angle)))
	push(p, Basis(X, PI*.5))
	plate(outline, 0., size.z, minf(r*.61, bevel), ink, style, ink, style)
	pop()

static func perpendicular(axis: Vector3) -> Vector3:
	return axis.cross(Y if absf(axis.y) < .95 else Z).normalized()

# A capped tube, taper or annular sleeve. Positive bore cuts a real open center.
func tube(a: Vector3, b: Vector3, radius: float, ink: Color, style := Finish.SATIN,
		sides := 14, end_radius := -1.0, bore := 0.0, flat := false) -> void:
	var axis := (b - a).normalized()
	var u := perpendicular(axis)
	var v := axis.cross(u)
	var r := radius if end_radius < 0 else end_radius
	var lean := axis * ((radius - r) / a.distance_to(b))
	var p0 := u
	for i in sides:
		var theta := TAU * float(i + 1) / float(sides)
		var p1 := u * cos(theta) + v * sin(theta)
		var s := (p0 + lean).normalized()
		var t := (p1 + lean).normalized()
		if flat:
			s = (s + t).normalized()
			t = s
		var a0 := a + radius * p0
		var a1 := a + radius * p1
		var b0 := b + r * p0
		var b1 := b + r * p1
		smooth_quad(a0, a1, b1, b0, s, t, t, s, ink, style)
		if bore > 0.0:
			var ai := a + bore * p0
			var aj := a + bore * p1
			var bi := b + bore * p0
			var bj := b + bore * p1
			smooth_quad(ai, aj, bj, bi, -p0, -p1, -p1, -p0, ink, style)
			quad(ai, aj, a1, a0, -axis, ink, style)
			quad(bi, bj, b1, b0, axis, ink, style)
		else:
			tri(a, a0, a1, -axis, ink, style)
			tri(b, b0, b1, axis, ink, style)
		p0 = p1

# Parallel-transport the cross-section along a Bezier. A single continuous shell avoids
# the beads and visible seams of a chain of individual cylinders.
func cable(a: Vector3, b: Vector3, c: Vector3, d: Vector3, radius: float, ink: Color,
		style := Finish.RUBBER, spans := 10, sides := 7) -> void:
	wire_path(PackedVector3Array([a,b,c,d]),radius,ink,style,spans,sides)

# Cubics share the last ring at each join. The two control handles there
# determine a common tangent, so bent cables stay watertight under close-up.
func wire_path(path: PackedVector3Array, radius: float, ink: Color,
		style := Finish.RUBBER, spans := 10, sides := 7) -> void:
	assert(path.size() >= 4 and path.size() % 3 == 1)
	var s := _surface(style)
	var u := perpendicular((path[1] - path[0]).normalized())
	for k in range(0,path.size()-1,3):
		var a := path[k]
		var b := path[k+1]
		var c := path[k+2]
		var d := path[k+3]
		for j in range(0 if k == 0 else 1,spans+1):
			var t := float(j) / float(spans)
			var p := a.bezier_interpolate(b, c, d, t)
			var axis := a.bezier_derivative(b, c, d, t).normalized()
			if j == spans and k+4 < path.size():
				axis = (axis + (path[k+4]-d).normalized()).normalized()
			u = (u - axis * axis.dot(u)).normalized()
			var v := axis.cross(u)
			var first := s.last
			for i in sides:
				var theta := TAU * float(i) / float(sides)
				var n := u * cos(theta) + v * sin(theta)
				_point(s, p + radius * n, n, ink, style)
			if j == 0:
				continue
			for i in sides:
				var l := first + i
				var r := first + (i + 1) % sides
				s.triangle(l - sides, l, r, false)
				s.triangle(l - sides, r, r - sides, false)

# Shallow spherical glass, with the optical texture centered on its own axis.
func lens(p: Vector3, axis: Vector3, radius: float) -> void:
	var s := _surface(Finish.LENS)
	var u := perpendicular(axis)
	var v := axis.cross(u)
	var center := s.last
	var height := radius * .21
	s.vertex(frame * (p + axis * height), (_normal_basis * axis).normalized(), Color.WHITE, Vector2(.5,.5))
	for j in range(1, 7):
		var r := float(j) / 6.0
		var first := s.last
		for i in 32:
			var theta := TAU * float(i) / 32.0
			var offset := r * Vector2(cos(theta), sin(theta))
			var radial := u * offset.x + v * offset.y
			var pos := p + radius * radial + height * (1.0 - r * r) * axis
			var n := (axis + radial * .42).normalized()
			s.vertex(frame * pos, (_normal_basis * n).normalized(), Color.WHITE, (offset + Vector2.ONE) * .5)
		for i in 32:
			var a := first + i
			var b := first + (i + 1) % 32
			if j == 1:
				s.triangle(center, b, a, false)
			else:
				s.triangle(a - 32, b, a, false)
				s.triangle(a - 32, b - 32, b, false)

# Vector outlines baked into the same mesh as the panel. No billboard or per-label nodes.
func print_on(mark: String, p: Vector3, normal: Vector3, up: Vector3,
		width: float, height: float, ink: Color, italic := 0.0) -> void:
	var letters := TextMesh.new()
	letters.font = FONT
	letters.font_size = 42
	letters.curve_step = 1.7
	letters.depth = 0
	letters.text = mark
	var arrays := letters.get_mesh_arrays()
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var bounds := letters.get_aabb()
	var center := bounds.get_center()
	var scale := minf(width / bounds.size.x, height / bounds.size.y)
	var right := up.cross(normal)
	var s := _surface(Finish.SATIN)
	var start := s.last
	for q in points:
		var v := (q - center) * scale
		var pos := p + right * (v.x + v.y * italic) + up * v.y
		_point(s, pos, normal, ink, Finish.SATIN)
	for j in range(0, idx.size(), 3):
		var a := idx[j]
		var b := idx[j + 1]
		var c := idx[j + 2]
		var winding := (points[b] - points[a]).cross(points[c] - points[a]).z
		if absf(winding) > 0.00000001:
			s.triangle(start + a, start + b, start + c, winding > 0.0)
