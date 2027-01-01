extends Node3D
## Citta' futuristica originale AION Arena (benchmark tratti, niente IP copiata).
## PBR: StandardMaterial3D metallic/roughness/specular/clearcoat, normal+roughness
## procedurali NoiseTexture2D, finestre emissive da texture procedurale.
## Riflessi planari: copia specchiata della citta' sotto il piano piazza
## (scale y=-1 attorno a y=-2.2, materiali duplicati cull-front e tinti) vista
## attraverso una piazza semitrasparente lucida con ripple normale.
## Ponti ad arco, isole volanti con cascate, veicoli-ring con scie emissive,
## banner, alberi caramella/cono, nuvole a grappolo, skyline + mega-torre.
## Ottimizzato per llvmpipe: merge statico per materiale (SurfaceTool),
## MultiMesh per dischi/scie/tratteggi, cache materiali, FXAA al posto di MSAA.
## Render deterministico: animazione funzione pura di t, frame PNG res://frames/.
## Uso: godot --path . -- <n_frames>  (default 90, 720x1280)

const GROUND_Y := -2.2

var cam: Camera3D
var city: Node3D
var fx: Node3D
var mirror_root: Node3D
var rng := RandomNumberGenerator.new()
var counter := 0
var frame := 0
var total := 90
var busy := false
var warmup := 0
var t_start_msec := 0

var bobbers: Array = []
var spinners: Array = []
var banners: Array = []
var vehicles: Array = []
var splashes: Array = []
var waterfall_mats: Array = []
var noise_textures: Array = []
var no_mirror_names: Array = []
var static_batches: Dictionary = {}
var emit_cache: Dictionary = {}
var glass_cache: Dictionary = {}
var contact_xforms: Array = []
var dash_xforms: Array = []
var spoke_xforms: Array = []

var tex_windows: Array = []
var tex_panel: Texture2D
var tex_tiles: Texture2D
var tex_fall: Texture2D
var noise_normal: Texture2D
var noise_rough: Texture2D
var mat_waterfall: StandardMaterial3D
var mat_gold: StandardMaterial3D
var mat_silver: StandardMaterial3D
var mat_slate: StandardMaterial3D
var mat_trunk: StandardMaterial3D
var mat_rock: StandardMaterial3D
var mat_grass: StandardMaterial3D
var mat_cloud: StandardMaterial3D
var mat_mountain: StandardMaterial3D
var mat_snow: StandardMaterial3D
var mat_shadow_disc: StandardMaterial3D
var leaf_mats: Array = []
var cone_mats: Array = []
var sphere_mesh: SphereMesh
var box_mesh: BoxMesh
var disc_mesh: CylinderMesh
var beam_mesh: CylinderMesh

func uniq(prefix: String) -> String:
	counter += 1
	return "%s%d" % [prefix, counter]

func mat(c: Color, rough := 0.5, metal := 0.0, emit := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	m.metallic_specular = 0.65
	if emit > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = emit
	return m

func emit_mat(c: Color, energy: float, alpha := 1.0) -> StandardMaterial3D:
	var key := "%.2f,%.2f,%.2f,%.2f,%.2f" % [c.r, c.g, c.b, energy, alpha]
	if emit_cache.has(key):
		return emit_cache[key]
	var m := mat(Color(c.r, c.g, c.b, alpha), 0.35, 0.0, energy)
	if alpha < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	emit_cache[key] = m
	return m

func glass_mat(c: Color, alpha := 0.45, emit := 0.4) -> StandardMaterial3D:
	var key := "%.2f,%.2f,%.2f,%.2f,%.2f" % [c.r, c.g, c.b, alpha, emit]
	if glass_cache.has(key):
		return glass_cache[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(c.r, c.g, c.b, alpha)
	m.roughness = 0.06
	m.metallic = 0.15
	m.metallic_specular = 1.0
	m.clearcoat_enabled = true
	m.clearcoat = 1.0
	m.clearcoat_roughness = 0.08
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = emit
	glass_cache[key] = m
	return m

func add_mesh(parent: Node3D, mesh: Mesh, material: Material, pos: Vector3,
		rot := Vector3.ZERO, scl := Vector3.ONE, cast := false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = uniq("n")
	mi.mesh = mesh
	mi.material_override = material
	mi.position = pos
	mi.rotation_degrees = rot
	mi.scale = scl
	if not cast:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi

func add_root(parent: Node3D, pos: Vector3) -> Node3D:
	var r := Node3D.new()
	r.name = uniq("r")
	r.position = pos
	parent.add_child(r)
	return r

func ball(parent: Node3D, material: Material, pos: Vector3, scl: Vector3,
		cast := false) -> MeshInstance3D:
	return add_mesh(parent, sphere_mesh, material, pos, Vector3.ZERO, scl, cast)

func torus_mesh(inner: float, outer: float) -> TorusMesh:
	var t := TorusMesh.new()
	t.inner_radius = inner
	t.outer_radius = outer
	t.rings = 36
	t.ring_segments = 8
	return t

func torus(parent: Node3D, inner: float, outer: float, material: Material,
		pos: Vector3, rot := Vector3.ZERO) -> MeshInstance3D:
	return add_mesh(parent, torus_mesh(inner, outer), material, pos, rot)

# merge statico: geometria fissa raggruppata per (parent, materiale, cast)
func add_static(parent: Node3D, mesh: Mesh, material: Material,
		xform: Transform3D, cast := false, no_mirror := false) -> void:
	var key := "%d_%d_%s_%s" % [parent.get_instance_id(),
		material.get_instance_id(), cast, no_mirror]
	if not static_batches.has(key):
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		static_batches[key] = {"parent": parent, "mat": material,
			"tool": tool, "cast": cast, "no_mirror": no_mirror}
	static_batches[key]["tool"].append_from(mesh, 0, xform)

func xform(pos: Vector3, rot_deg := Vector3.ZERO,
		scl := Vector3.ONE) -> Transform3D:
	var rot := Basis.from_euler(Vector3(deg_to_rad(rot_deg.x),
		deg_to_rad(rot_deg.y), deg_to_rad(rot_deg.z)))
	# scala locale per asse (Basis.scaled() scalerebbe in spazio globale)
	var basis := Basis(rot.x * scl.x, rot.y * scl.y, rot.z * scl.z)
	return Transform3D(basis, pos)

func static_ball(parent: Node3D, material: Material, pos: Vector3,
		scl: Vector3, cast := false, no_mirror := false) -> void:
	add_static(parent, sphere_mesh, material, xform(pos, Vector3.ZERO, scl),
		cast, no_mirror)

func static_box(parent: Node3D, material: Material, pos: Vector3,
		rot_deg: Vector3, scl: Vector3, cast := false) -> void:
	add_static(parent, box_mesh, material, xform(pos, rot_deg, scl), cast)

func static_torus(parent: Node3D, inner: float, outer: float,
		material: Material, pos: Vector3, rot_deg := Vector3.ZERO) -> void:
	add_static(parent, torus_mesh(inner, outer), material, xform(pos, rot_deg))

func static_beam(parent: Node3D, p1: Vector3, p2: Vector3, r: float,
		material: Material, cast := false) -> void:
	var dir := p2 - p1
	var d := dir.normalized()
	var basis: Basis
	if d.y < -0.999:
		basis = Basis.from_euler(Vector3(PI, 0, 0))
	elif absf(d.y) > 0.9999:
		basis = Basis.IDENTITY
	else:
		basis = Basis(Quaternion(Vector3.UP, d))
	basis = Basis(basis.x * r, basis.y * dir.length(), basis.z * r)
	add_static(parent, beam_mesh, material,
		Transform3D(basis, (p1 + p2) * 0.5), cast)

func finalize_static() -> void:
	for key in static_batches:
		var b: Dictionary = static_batches[key]
		var mi := MeshInstance3D.new()
		mi.name = uniq("s")
		mi.mesh = b["tool"].commit()
		mi.material_override = b["mat"]
		if not b["cast"]:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b["parent"].add_child(mi)
		if b["no_mirror"] and b["parent"] == city:
			no_mirror_names.append(mi.name)
	static_batches.clear()

func build_mm(parent: Node3D, mesh: Mesh, material: Material,
		xforms: Array) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = xforms.size()
	for i in xforms.size():
		mm.set_instance_transform(i, xforms[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.name = uniq("mm")
	mmi.multimesh = mm
	mmi.material_override = material
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mmi)
	return mmi

func contact_disc(x: float, z: float, r: float) -> void:
	contact_xforms.append(xform(Vector3(x, GROUND_Y + 0.03, z),
		Vector3.ZERO, Vector3(r, 0.03, r)))

func splash_ring(x: float, z: float, r: float, c: Color) -> void:
	var mi := torus(fx, r - 0.07, r + 0.07, emit_mat(c, 1.5),
		Vector3(x, GROUND_Y + 0.07, z))
	splashes.append({"n": mi, "phase": rng.randf() * TAU})
	ball(fx, emit_mat(Color(0.85, 0.97, 1.0), 0.45, 0.30),
		Vector3(x, GROUND_Y + 0.22, z), Vector3(r * 1.15, 0.32, r * 1.15))

func waterfall(parent: Node3D, pos: Vector3, width: float, length: float,
		rot_y: float) -> void:
	var q := QuadMesh.new()
	q.size = Vector2(width, length)
	add_mesh(parent, q, mat_waterfall, pos, Vector3(0, rot_y, 0))

# ---------- texture procedurali ----------

func make_window_tex(seed_v: int, palette: Array) -> Texture2D:
	var r := RandomNumberGenerator.new()
	r.seed = seed_v
	var img := Image.create(256, 256, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.01, 0.015, 0.03, 1))
	for cx in 10:
		for cy in 18:
			if r.randf() > 0.42:
				continue
			var c: Color = palette[r.randi() % palette.size()]
			var b := r.randf_range(0.45, 1.0)
			var col := Color(c.r * b, c.g * b, c.b * b, 1)
			var x0 := cx * 25 + 6
			var y0 := cy * 14 + 3
			var hh := 8 if r.randf() > 0.18 else 20
			for px in range(x0, x0 + 13):
				for py in range(y0, mini(y0 + hh, 255)):
					img.set_pixel(px, py, col)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func make_panel_tex() -> Texture2D:
	var r := RandomNumberGenerator.new()
	r.seed = 77
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var v := 0.94 + r.randf_range(-0.03, 0.03)
			if x % 32 < 2:
				v = 0.72
			if y % 64 < 2:
				v = 0.80
			img.set_pixel(x, y, Color(v, v, v * 1.02, 1))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func make_tile_tex() -> Texture2D:
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var v := 0.88
			if x < 4 or y < 4:
				v = 0.48
			elif x < 7 or y < 7:
				v = 0.68
			img.set_pixel(x, y, Color(v, v, 1.0, 1))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func make_fall_tex() -> Texture2D:
	var r := RandomNumberGenerator.new()
	r.seed = 4242
	var col_b: Array = []
	for x in 64:
		col_b.append(r.randf_range(0.25, 1.0))
	var img := Image.create(64, 256, false, Image.FORMAT_RGBA8)
	for y in 256:
		for x in 64:
			var streak: float = col_b[x] * (0.55 + 0.45 * sin(float(y) * 0.55 + float(x) * 1.7))
			var a := clampf(streak, 0.0, 1.0) * 0.85
			img.set_pixel(x, y, Color(0.75, 0.95, 1.0, a))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func make_noise_tex(as_normal: bool, freq: float, seed_v: int) -> Texture2D:
	var fn := FastNoiseLite.new()
	fn.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	fn.seed = seed_v
	fn.frequency = freq
	fn.fractal_octaves = 4
	var nt := NoiseTexture2D.new()
	nt.width = 256
	nt.height = 256
	nt.seamless = true
	nt.noise = fn
	if as_normal:
		nt.as_normal_map = true
		nt.bump_strength = 5.0
	else:
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 1.0])
		g.colors = PackedColorArray([Color(0.3, 0.3, 0.3), Color(0.95, 0.95, 0.95)])
		nt.color_ramp = g
	noise_textures.append(nt)
	return nt

func with_normal(m: StandardMaterial3D, scale_v: float,
		uv: Vector3) -> StandardMaterial3D:
	m.normal_enabled = true
	m.normal_texture = noise_normal
	m.normal_scale = scale_v
	m.uv1_scale = uv
	return m

func setup_shared() -> void:
	sphere_mesh = SphereMesh.new()
	sphere_mesh.radius = 1.0
	sphere_mesh.height = 2.0
	sphere_mesh.radial_segments = 16
	sphere_mesh.rings = 10
	box_mesh = BoxMesh.new()
	box_mesh.size = Vector3.ONE
	disc_mesh = CylinderMesh.new()
	disc_mesh.top_radius = 1.0
	disc_mesh.bottom_radius = 1.0
	disc_mesh.height = 1.0
	disc_mesh.radial_segments = 20
	beam_mesh = CylinderMesh.new()
	beam_mesh.top_radius = 1.0
	beam_mesh.bottom_radius = 1.0
	beam_mesh.height = 1.0
	beam_mesh.radial_segments = 8

	noise_normal = make_noise_tex(true, 0.055, 1207)
	noise_rough = make_noise_tex(false, 0.04, 7331)
	tex_panel = make_panel_tex()
	tex_tiles = make_tile_tex()
	tex_fall = make_fall_tex()
	tex_windows = [
		make_window_tex(101, [Color(0.45, 0.95, 1.0), Color(1.0, 0.85, 0.45),
			Color(0.7, 0.9, 1.0)]),
		make_window_tex(202, [Color(1.0, 0.75, 0.4), Color(1.0, 0.55, 0.8),
			Color(0.5, 1.0, 0.9)]),
		make_window_tex(303, [Color(0.6, 0.8, 1.0), Color(1.0, 0.95, 0.7),
			Color(0.55, 1.0, 0.65)]),
	]

	mat_gold = mat(Color(1.0, 0.72, 0.28), 0.28, 0.85, 0.22)
	mat_silver = mat(Color(0.82, 0.88, 0.95), 0.24, 0.85, 0.12)
	mat_slate = with_normal(mat(Color(0.16, 0.20, 0.34), 0.42, 0.45),
		0.4, Vector3(2, 2, 1))
	mat_trunk = with_normal(mat(Color(0.42, 0.27, 0.18), 0.85),
		0.7, Vector3(2, 3, 1))
	mat_rock = with_normal(mat(Color(0.38, 0.30, 0.48), 0.95),
		1.0, Vector3(3, 2, 1))
	mat_rock.roughness_texture = noise_rough
	mat_grass = with_normal(mat(Color(0.18, 0.74, 0.34), 0.85),
		0.5, Vector3(4, 4, 1))
	mat_cloud = mat(Color(1, 1, 1), 1.0, 0.0, 0.34)
	mat_mountain = with_normal(mat(Color(0.34, 0.32, 0.62), 0.95),
		0.9, Vector3(4, 3, 1))
	mat_snow = mat(Color(0.95, 0.97, 1.0), 0.7, 0.0, 0.16)
	mat_shadow_disc = StandardMaterial3D.new()
	mat_shadow_disc.albedo_color = Color(0.04, 0.10, 0.32, 0.30)
	mat_shadow_disc.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat_shadow_disc.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat_shadow_disc.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED

	for hue in [0.36, 0.92, 0.08, 0.52, 0.30]:
		leaf_mats.append(with_normal(
			mat(Color.from_hsv(hue, 0.70, 0.78), 0.82), 0.55, Vector3(3, 3, 1)))
	for hue in [0.38, 0.45]:
		cone_mats.append(with_normal(
			mat(Color.from_hsv(hue, 0.74, 0.58), 0.88), 0.7, Vector3(3, 2, 1)))

	mat_waterfall = StandardMaterial3D.new()
	mat_waterfall.resource_name = "waterfall"
	mat_waterfall.albedo_color = Color(0.65, 0.92, 1.0, 0.72)
	mat_waterfall.albedo_texture = tex_fall
	mat_waterfall.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat_waterfall.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	mat_waterfall.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat_waterfall.roughness = 0.15
	mat_waterfall.metallic_specular = 1.0
	mat_waterfall.emission_enabled = true
	mat_waterfall.emission = Color(0.55, 0.9, 1.0)
	mat_waterfall.emission_texture = tex_fall
	mat_waterfall.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	mat_waterfall.emission_energy_multiplier = 1.5
	mat_waterfall.uv1_scale = Vector3(1, 2.5, 1)
	waterfall_mats.append(mat_waterfall)

func tower_mat(c: Color, h: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.albedo_texture = tex_panel
	m.roughness = 0.36
	m.roughness_texture = noise_rough
	m.metallic = 0.28
	m.metallic_specular = 0.8
	m.clearcoat_enabled = true
	m.clearcoat = 0.55
	m.clearcoat_roughness = 0.3
	m.normal_enabled = true
	m.normal_texture = noise_normal
	m.normal_scale = 0.4
	m.emission_enabled = true
	m.emission = Color(1, 1, 1)
	m.emission_texture = tex_windows[rng.randi() % tex_windows.size()]
	m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	m.emission_energy_multiplier = 1.05
	m.uv1_scale = Vector3(3, clampf(h / 2.6, 2.2, 7.0), 1)
	return m

# ---------- costruttori citta' ----------

func quant_hue(h: float) -> float:
	return roundf(fmod(h, 1.0) * 12.0) / 12.0

func tower(x: float, z: float, h: float, hue: float, r: float,
		with_fall: bool) -> void:
	var c := Color.from_hsv(hue, rng.randf_range(0.65, 0.85),
		rng.randf_range(0.68, 0.86))
	var accent := Color.from_hsv(quant_hue(hue + 0.45), 0.88, 1.0)
	var body := CylinderMesh.new()
	body.top_radius = r * 0.92
	body.bottom_radius = r * 1.12
	body.height = h
	body.radial_segments = 24
	add_mesh(city, body, tower_mat(c, h), Vector3(x, GROUND_Y + h / 2.0, z),
		Vector3.ZERO, Vector3.ONE, true)
	var plinth := CylinderMesh.new()
	plinth.top_radius = r * 1.32
	plinth.bottom_radius = r * 1.45
	plinth.height = 0.75
	plinth.radial_segments = 20
	add_static(city, plinth, mat_slate, xform(Vector3(x, GROUND_Y + 0.37, z)),
		true)
	static_torus(city, r * 1.30, r * 1.42, emit_mat(accent, 1.7),
		Vector3(x, GROUND_Y + 0.78, z))
	for fy in [0.60, 0.86]:
		if fy > 0.7 and h < 8.0:
			continue
		var rr := r * lerpf(1.05, 0.95, fy)
		static_torus(city, rr * 1.02, rr * 1.24,
			mat_gold if fy < 0.7 else mat_silver,
			Vector3(x, GROUND_Y + h * fy, z))
		static_torus(city, rr * 1.06, rr * 1.16, emit_mat(accent, 1.9),
			Vector3(x, GROUND_Y + h * fy - 0.14, z))
	var dome_y := GROUND_Y + h + r * 0.30
	var dome_c := Color.from_hsv(quant_hue(hue + 0.08), 0.68, 1.0)
	ball(city, glass_mat(dome_c, 0.5, 0.5), Vector3(x, dome_y, z),
		Vector3(r * 1.04, r * 0.82, r * 1.04))
	ball(city, emit_mat(Color(1.0, 0.82, 0.5), 1.35),
		Vector3(x, dome_y - r * 0.05, z), Vector3(r * 0.52, r * 0.44, r * 0.52))
	static_torus(city, r * 0.98, r * 1.14, mat_silver,
		Vector3(x, GROUND_Y + h + 0.02, z))
	static_beam(city, Vector3(x, dome_y + r * 0.55, z),
		Vector3(x, dome_y + r * 0.55 + 1.25, z), 0.055, mat_silver)
	static_ball(city, emit_mat(accent, 2.4),
		Vector3(x, dome_y + r * 0.55 + 1.38, z), Vector3.ONE * 0.17)
	contact_disc(x, z, r * 1.85)
	if with_fall and absf(x) > 2.0:
		var side := signf(x)
		var fx_x := x - side * r * 1.18
		var flen := h * 0.52
		waterfall(city, Vector3(fx_x, GROUND_Y + h - flen / 2.0 - 0.2, z),
			0.6, flen, -90.0 * side)
		splash_ring(fx_x, z, 0.62, Color(0.5, 0.92, 1.0))

func tree(x: float, z: float, s: float, kind: int) -> void:
	var trunk := CylinderMesh.new()
	trunk.top_radius = 0.13 * s
	trunk.bottom_radius = 0.23 * s
	trunk.height = 1.8 * s
	trunk.radial_segments = 8
	add_static(city, trunk, mat_trunk, xform(Vector3(x, GROUND_Y + 0.9 * s, z)),
		true)
	if kind == 0:
		var lm: Material = leaf_mats[rng.randi() % leaf_mats.size()]
		for i in 3:
			var rr := rng.randf_range(0.62, 0.98) * s
			var pos := Vector3(x + rng.randf_range(-0.5, 0.5) * s,
				GROUND_Y + (2.05 + i * 0.55) * s, z + rng.randf_range(-0.35, 0.35))
			var mi := ball(city, lm, pos, Vector3(rr, rr * 0.88, rr), true)
			bobbers.append({"n": mi, "base": pos, "axis": Vector3.RIGHT,
				"amp": 0.045, "speed": 2.0, "phase": rng.randf() * TAU})
	else:
		var cm: Material = cone_mats[rng.randi() % cone_mats.size()]
		for i in 3:
			var cone := CylinderMesh.new()
			cone.top_radius = 0.08 * s
			cone.bottom_radius = (1.05 - i * 0.28) * s
			cone.height = 1.25 * s
			cone.radial_segments = 14
			add_static(city, cone, cm,
				xform(Vector3(x, GROUND_Y + (1.9 + i * 0.78) * s, z)), true)
		static_ball(city, emit_mat(Color(1.0, 0.8, 0.35), 2.0),
			Vector3(x, GROUND_Y + 4.05 * s, z), Vector3.ONE * 0.14 * s)
	contact_disc(x, z, 1.15 * s)

func bridge(z: float, half_span: float, base_y: float, apex: float,
		hue: float) -> void:
	var accent := Color.from_hsv(hue, 0.88, 1.0)
	var deck_mat := mat(Color.from_hsv(hue, 0.5, 0.82), 0.32, 0.55)
	var segs := 10
	var pts: Array = []
	for i in segs + 1:
		var a := PI * float(i) / float(segs)
		pts.append(Vector3(cos(a) * half_span, base_y + sin(a) * apex, z))
	for i in segs:
		var p1: Vector3 = pts[i]
		var p2: Vector3 = pts[i + 1]
		var ang := rad_to_deg(atan2(p2.y - p1.y, p2.x - p1.x))
		static_box(city, deck_mat, (p1 + p2) * 0.5, Vector3(0, 0, ang),
			Vector3(p1.distance_to(p2) * 1.06, 0.14, 1.15), true)
		for zo in [-0.52, 0.52]:
			static_beam(city, p1 + Vector3(0, 0.55, zo),
				p2 + Vector3(0, 0.55, zo), 0.06, mat_gold)
			if i % 2 == 0:
				static_beam(city, p1 + Vector3(0, 0.05, zo),
					p1 + Vector3(0, 0.55, zo), 0.035, mat_silver)
	for i in segs + 1:
		var p: Vector3 = pts[i]
		static_ball(city, emit_mat(accent, 2.0), p + Vector3(0, 0.62, -0.52),
			Vector3.ONE * 0.11)
		static_ball(city, emit_mat(accent, 2.0), p + Vector3(0, 0.62, 0.52),
			Vector3.ONE * 0.11)
	for fi in [0.25, 0.5, 0.75]:
		var a: float = PI * fi
		var p := Vector3(cos(a) * half_span, base_y + sin(a) * apex, z)
		static_beam(city, p, p + Vector3(0, -0.75, 0), 0.03, mat_slate)
		static_ball(city, emit_mat(Color(1.0, 0.78, 0.4), 2.6),
			p + Vector3(0, -0.95, 0), Vector3.ONE * 0.23)
	for sx in [-1.0, 1.0]:
		var px: float = sx * half_span
		var pil := CylinderMesh.new()
		pil.top_radius = 0.42
		pil.bottom_radius = 0.58
		pil.height = base_y - GROUND_Y + 0.4
		pil.radial_segments = 14
		add_static(city, pil, mat_slate,
			xform(Vector3(px, GROUND_Y + pil.height / 2.0, z)), true)
		static_torus(city, 0.44, 0.58, emit_mat(accent, 1.8),
			Vector3(px, base_y + 0.1, z))
		static_ball(city, emit_mat(accent, 2.2), Vector3(px, base_y + 0.55, z),
			Vector3.ONE * 0.26)
		contact_disc(px, z, 1.1)

func island(x: float, y: float, z: float, s: float, hue: float) -> void:
	var root := add_root(city, Vector3(x, y, z))
	var rock := CylinderMesh.new()
	rock.top_radius = 1.38 * s
	rock.bottom_radius = 0.20 * s
	rock.height = 3.1 * s
	rock.radial_segments = 16
	add_mesh(root, rock, mat_rock, Vector3(0, -1.55 * s, 0),
		Vector3.ZERO, Vector3.ONE, true)
	ball(root, mat_grass, Vector3(0, 0.02 * s, 0),
		Vector3(1.48 * s, 0.5 * s, 1.48 * s), true)
	var trunk := CylinderMesh.new()
	trunk.top_radius = 0.09 * s
	trunk.bottom_radius = 0.15 * s
	trunk.height = 1.0 * s
	trunk.radial_segments = 8
	add_mesh(root, trunk, mat_trunk, Vector3(-0.7 * s, 0.7 * s, 0.3 * s))
	ball(root, leaf_mats[rng.randi() % leaf_mats.size()],
		Vector3(-0.7 * s, 1.55 * s, 0.3 * s), Vector3.ONE * 0.62 * s)
	var hut := CylinderMesh.new()
	hut.top_radius = 0.52 * s
	hut.bottom_radius = 0.58 * s
	hut.height = 0.8 * s
	hut.radial_segments = 14
	add_mesh(root, hut, tower_mat(Color.from_hsv(hue, 0.6, 0.88), 3.0),
		Vector3(0.65 * s, 0.55 * s, -0.25 * s))
	ball(root, glass_mat(Color(0.55, 0.92, 1.0), 0.45, 0.45),
		Vector3(0.65 * s, 1.05 * s, -0.25 * s),
		Vector3(0.58 * s, 0.46 * s, 0.58 * s))
	torus(root, 0.5 * s, 0.66 * s, emit_mat(Color.from_hsv(hue, 0.88, 1.0), 2.2),
		Vector3(0, -3.35 * s, 0))
	var side := signf(x)
	var flen := y - GROUND_Y - 0.3
	waterfall(root, Vector3(-side * 1.35 * s, -flen / 2.0 + 0.15, 0),
		0.92 * s, flen, -90.0 * side)
	splash_ring(x - side * 1.35 * s, z, 0.9 * s, Color(0.5, 0.92, 1.0))
	bobbers.append({"n": root, "base": Vector3(x, y, z), "axis": Vector3.UP,
		"amp": 0.24, "speed": 0.85, "phase": rng.randf() * TAU})

func banner(x: float, z: float, hue: float) -> void:
	var side := signf(x)
	var accent := Color.from_hsv(hue, 0.85, 0.9)
	var pole_h := 3.7
	static_beam(city, Vector3(x, GROUND_Y, z), Vector3(x, GROUND_Y + pole_h, z),
		0.07, mat_silver)
	static_ball(city, emit_mat(accent, 2.2),
		Vector3(x, GROUND_Y + pole_h + 0.16, z), Vector3.ONE * 0.16)
	static_beam(city, Vector3(x, GROUND_Y + pole_h - 0.12, z),
		Vector3(x - side * 1.05, GROUND_Y + pole_h - 0.12, z), 0.045, mat_gold)
	var root := add_root(city,
		Vector3(x - side * 0.55, GROUND_Y + pole_h - 0.14, z))
	var cloth := QuadMesh.new()
	cloth.size = Vector2(0.85, 1.5)
	var cm := mat(accent, 0.75, 0.0, 0.28)
	cm.cull_mode = BaseMaterial3D.CULL_DISABLED
	cm.normal_enabled = true
	cm.normal_texture = noise_normal
	cm.normal_scale = 0.35
	add_mesh(root, cloth, cm, Vector3(0, -0.79, 0))
	var emblem := CylinderMesh.new()
	emblem.top_radius = 0.25
	emblem.bottom_radius = 0.25
	emblem.height = 0.05
	emblem.radial_segments = 20
	add_mesh(root, emblem, emit_mat(Color(1.0, 0.85, 0.4), 1.6),
		Vector3(0, -0.74, 0.04), Vector3(90, 0, 0))
	banners.append({"n": root, "phase": rng.randf() * TAU})
	contact_disc(x, z, 0.55)

func vehicle(center: Vector3, rx: float, rz: float, height: float,
		speed: float, phase: float, dir_sign: float, hue: float) -> void:
	var c := Color.from_hsv(hue, 0.88, 1.0)
	var root := add_root(city, center + Vector3(rx, height, 0))
	torus(root, 0.52, 0.70, emit_mat(c, 2.4), Vector3.ZERO, Vector3(90, 0, 0))
	torus(root, 0.34, 0.42, mat_gold, Vector3.ZERO, Vector3(90, 0, 0))
	ball(root, mat(Color(0.85, 0.9, 0.98), 0.22, 0.8, 0.15), Vector3.ZERO,
		Vector3(0.34, 0.34, 0.52))
	ball(root, glass_mat(Color(0.5, 0.95, 1.0), 0.5, 0.65),
		Vector3(0, 0.16, -0.12), Vector3(0.24, 0.2, 0.3))
	for sx in [-1.0, 1.0]:
		ball(root, emit_mat(c, 1.9), Vector3(sx * 0.62, 0, 0.18),
			Vector3.ONE * 0.13)
	# scia: MultiMesh unshaded con alpha per istanza
	var tm := StandardMaterial3D.new()
	tm.albedo_color = c
	tm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	tm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = sphere_mesh
	mm.instance_count = 8
	for k in 8:
		mm.set_instance_color(k,
			Color(1, 1, 1, 0.85 * (1.0 - float(k) / 9.0)))
		mm.set_instance_transform(k, Transform3D(Basis.IDENTITY, center))
	var mmi := MultiMeshInstance3D.new()
	mmi.name = uniq("trail")
	mmi.multimesh = mm
	mmi.material_override = tm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	city.add_child(mmi)
	vehicles.append({"n": root, "center": center, "rx": rx, "rz": rz,
		"height": height, "speed": speed, "phase": phase, "dir": dir_sign,
		"trail_mm": mmi})

func vehicle_pos(v: Dictionary, t: float) -> Vector3:
	var a: float = v["phase"] + v["dir"] * v["speed"] * t
	var center: Vector3 = v["center"]
	return Vector3(center.x + cos(a) * v["rx"],
		v["height"] + sin(t * 1.7 + v["phase"]) * 0.35,
		center.z + sin(a) * v["rz"])

func cloud(x: float, y: float, z: float, s: float) -> void:
	var root := add_root(city, Vector3(x, y, z))
	for i in 4:
		var rr := rng.randf_range(0.9, 1.6) * s
		static_ball(root, mat_cloud,
			Vector3((float(i) - 1.5) * 1.05 * s, rng.randf_range(-0.2, 0.35) * s,
				rng.randf_range(-0.4, 0.4) * s),
			Vector3(rr, rr * 0.52, rr * 0.8))
	no_mirror_names.append(root.name)
	bobbers.append({"n": root, "base": Vector3(x, y, z), "axis": Vector3.RIGHT,
		"amp": 1.3, "speed": 0.14, "phase": rng.randf() * TAU})

func mountain(x: float, z: float, h: float, r: float) -> void:
	var cone := CylinderMesh.new()
	cone.top_radius = 0.15
	cone.bottom_radius = r
	cone.height = h
	cone.radial_segments = 12
	add_static(city, cone, mat_mountain,
		xform(Vector3(x, GROUND_Y + h / 2.0, z)), false, true)
	var cap := CylinderMesh.new()
	cap.top_radius = 0.15
	cap.bottom_radius = r * 0.30
	cap.height = h * 0.30
	cap.radial_segments = 12
	add_static(city, cap, mat_snow,
		xform(Vector3(x, GROUND_Y + h - cap.height / 2.0, z)), false, true)

func flying_ring(x: float, y: float, z: float, hue: float) -> void:
	var c := Color.from_hsv(quant_hue(hue), 0.88, 1.0)
	var root := add_root(city, Vector3(x, y, z))
	var rr := rng.randf_range(0.55, 1.05)
	torus(root, rr, rr + 0.15, emit_mat(c, 2.1), Vector3.ZERO, Vector3(90, 0, 0))
	torus(root, rr * 0.62, rr * 0.62 + 0.08, mat_silver, Vector3.ZERO,
		Vector3(90, 0, 0))
	ball(root, emit_mat(Color(1, 1, 1), 1.6), Vector3.ZERO, Vector3.ONE * 0.16)
	spinners.append({"n": root, "base_pos": Vector3(x, y, z),
		"base_rot": Vector3(0, rng.randf_range(-18, 18), 0),
		"spin": Vector3(0, 26.0, 42.0), "phase": rng.randf() * TAU})

# ---------- piazza / suolo (non specchiato) ----------

func build_ground() -> void:
	var base := PlaneMesh.new()
	base.size = Vector2(240, 240)
	var bm := StandardMaterial3D.new()
	bm.albedo_color = Color(0.035, 0.11, 0.30)
	bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	add_mesh(fx, base, bm, Vector3(0, -25.0, -30))
	var plaza := PlaneMesh.new()
	plaza.size = Vector2(95, 135)
	var pm := StandardMaterial3D.new()
	pm.albedo_color = Color(0.14, 0.30, 0.74, 0.47)
	pm.albedo_texture = tex_tiles
	pm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pm.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	pm.roughness = 0.07
	pm.roughness_texture = noise_rough
	pm.metallic = 0.08
	pm.metallic_specular = 1.0
	pm.clearcoat_enabled = true
	pm.clearcoat = 1.0
	pm.clearcoat_roughness = 0.06
	pm.normal_enabled = true
	pm.normal_texture = noise_normal
	pm.normal_scale = 0.32
	pm.uv1_scale = Vector3(30, 44, 1)
	add_mesh(fx, plaza, pm, Vector3(0, GROUND_Y, -26))
	for i in 5:
		var rr := 2.1 + i * 1.55
		var c := Color.from_hsv(0.08 + i * 0.13, 0.85, 1.0)
		torus(fx, rr - 0.10, rr + 0.10, emit_mat(c, 1.35),
			Vector3(0, GROUND_Y + 0.06, -8.0))
	torus(fx, 9.9, 10.25, emit_mat(Color(1.0, 0.78, 0.3), 1.5),
		Vector3(0, GROUND_Y + 0.06, -8.0))
	for i in 12:
		var a := TAU * float(i) / 12.0
		spoke_xforms.append(xform(
			Vector3(sin(a) * 6.0, GROUND_Y + 0.045, -8.0 + cos(a) * 6.0),
			Vector3(0, rad_to_deg(a), 0), Vector3(0.11, 0.05, 7.6)))
	for sx in [-1.0, 1.0]:
		add_mesh(fx, box_mesh, emit_mat(Color(0.4, 0.95, 1.0), 1.5),
			Vector3(sx * 3.35, GROUND_Y + 0.05, -18), Vector3.ZERO,
			Vector3(0.18, 0.06, 54))
	for i in 16:
		dash_xforms.append(xform(Vector3(0, GROUND_Y + 0.05, 5.0 - i * 3.1),
			Vector3.ZERO, Vector3(0.30, 0.06, 1.5)))
	for i in 8:
		var c := Color.from_hsv(0.52 + i * 0.055, 0.85, 1.0)
		add_mesh(fx, box_mesh, emit_mat(c, 0.95),
			Vector3(0, GROUND_Y + 0.04, 2.0 - i * 6.2), Vector3.ZERO,
			Vector3(6.6, 0.05, 0.34))
	for cz in [-1.5, -12.5, -23.5]:
		for sx in [-1.0, 1.0]:
			add_mesh(fx, box_mesh, emit_mat(Color(1.0, 0.45, 0.85), 1.45),
				Vector3(sx * 1.05, GROUND_Y + 0.06, cz), Vector3(0, sx * 38, 0),
				Vector3(2.3, 0.06, 0.34))

# ---------- specchio planare ----------

func mirror_material(orig: Material, cache: Dictionary) -> Material:
	var id := orig.get_instance_id()
	if cache.has(id):
		return cache[id]
	var d: StandardMaterial3D = orig.duplicate()
	d.albedo_color = Color(
		lerpf(d.albedo_color.r, 0.30, 0.12) * 0.96,
		lerpf(d.albedo_color.g, 0.50, 0.12) * 0.96,
		lerpf(d.albedo_color.b, 0.95, 0.12) * 0.98,
		d.albedo_color.a)
	if d.emission_enabled:
		d.emission_energy_multiplier *= 0.85
	if d.cull_mode != BaseMaterial3D.CULL_DISABLED:
		d.cull_mode = BaseMaterial3D.CULL_FRONT
	if d.resource_name == "waterfall":
		waterfall_mats.append(d)
	cache[id] = d
	return d

func fix_mirror(node: Node, cache: Dictionary) -> void:
	if node is GeometryInstance3D:
		var gi := node as GeometryInstance3D
		gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if gi.material_override != null:
			gi.material_override = mirror_material(gi.material_override, cache)
	for child in node.get_children():
		fix_mirror(child, cache)

func mirror_of(n: Node3D) -> Node3D:
	return mirror_root.get_node_or_null(NodePath(n.name)) as Node3D

func build_mirror() -> void:
	mirror_root = city.duplicate() as Node3D
	mirror_root.name = "MirrorCity"
	mirror_root.position = Vector3(0, 2.0 * GROUND_Y, 0)
	mirror_root.scale = Vector3(1, -1, 1)
	add_child(mirror_root)
	for nm in no_mirror_names:
		var dead := mirror_root.get_node_or_null(NodePath(nm))
		if dead != null:
			dead.free()
	fix_mirror(mirror_root, {})
	for e in bobbers + spinners + banners:
		e["m"] = mirror_of(e["n"])
	for v in vehicles:
		v["m"] = mirror_of(v["n"])
		v["trail_m"] = mirror_of(v["trail_mm"])

# ---------- scena ----------

func _ready() -> void:
	var t0 := Time.get_ticks_msec()
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		total = int(args[0])
	DirAccess.make_dir_absolute("res://frames")
	# llvmpipe: FXAA invece di MSAA, shadow map 2048 (project.godot intatto)
	ProjectSettings.set_setting(
		"rendering/lights_and_shadows/directional_shadow/size", 2048)
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	rng.seed = 1207
	setup_shared()
	print("STAGE setup_ms=", Time.get_ticks_msec() - t0)

	var we := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var psm := ProceduralSkyMaterial.new()
	psm.sky_top_color = Color(0.08, 0.32, 0.82)
	psm.sky_horizon_color = Color(0.60, 0.82, 1.0)
	psm.sky_curve = 0.09
	psm.ground_bottom_color = Color(0.05, 0.16, 0.42)
	psm.ground_horizon_color = Color(0.52, 0.74, 0.98)
	psm.sun_angle_max = 18.0
	sky.sky_material = psm
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.70, 0.82, 1.0)
	env.ambient_light_energy = 0.28
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.fog_enabled = true
	env.fog_light_color = Color(0.62, 0.80, 1.0)
	env.fog_density = 0.0026
	env.fog_sky_affect = 0.25
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.15
	env.adjustment_contrast = 1.05
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_color = Color(1.0, 0.92, 0.78)
	sun.light_energy = 1.15
	sun.shadow_enabled = true
	sun.shadow_blur = 1.4
	sun.shadow_bias = 0.08
	sun.shadow_normal_bias = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 80.0
	add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-18, 140, 0)
	rim.light_color = Color(0.35, 0.9, 1.0)
	rim.light_energy = 0.65
	add_child(rim)

	cam = Camera3D.new()
	cam.fov = 56.0
	add_child(cam)
	city = Node3D.new()
	city.name = "City"
	add_child(city)
	fx = Node3D.new()
	fx.name = "Fx"
	add_child(fx)
	build_ground()

	for row in 11:
		var z := 0.5 - row * 4.4
		for sx in [-1.0, 1.0]:
			var hero := row == 2
			tower(sx * rng.randf_range(6.0, 8.8), z + rng.randf_range(-0.8, 0.8),
				rng.randf_range(11.0, 13.5) if hero else rng.randf_range(5.5, 12.5),
				rng.randf(), rng.randf_range(1.35, 1.6) if hero
					else rng.randf_range(0.95, 1.5),
				rng.randf() < 0.38)
	for i in 10: # skyline lontano: niente specchio (corpi esclusi)
		var sx := -1.0 if i % 2 == 0 else 1.0
		var before := city.get_child_count()
		tower(sx * rng.randf_range(4.5, 17.0), rng.randf_range(-60, -47),
			rng.randf_range(10.0, 18.0), rng.randf(),
			rng.randf_range(1.2, 1.9), false)
		for ci in range(before, city.get_child_count()):
			no_mirror_names.append(city.get_child(ci).name)
	tower(0.0, -55.0, 21.0, 0.58, 2.6, false)
	static_torus(city, 3.6, 4.05, emit_mat(Color(1.0, 0.5, 0.9), 2.0),
		Vector3(0, GROUND_Y + 15.5, -55.0), Vector3(90, 0, 0))
	for spec in [[-24, -62, 20, 11], [26, -66, 23, 12], [-33, -50, 15, 9],
			[34, -46, 14, 8], [-19, -74, 24, 13], [18, -78, 21, 12]]:
		mountain(spec[0], spec[1], spec[2], spec[3])
	bridge(-13.2, 6.4, GROUND_Y + 3.4, 3.6, 0.92)
	bridge(-26.4, 6.4, GROUND_Y + 4.0, 3.9, 0.52)
	bridge(-39.6, 6.4, GROUND_Y + 3.4, 3.6, 0.08)
	island(-8.2, 7.6, -20.0, 1.1, 0.36)
	island(8.4, 9.2, -30.0, 1.3, 0.85)
	island(-9.2, 10.8, -41.0, 1.5, 0.55)
	island(7.8, 6.4, -11.0, 0.9, 0.12)
	island(-7.4, 12.2, -52.0, 1.6, 0.75)
	for i in 32:
		var sx := -1.0 if i % 2 == 0 else 1.0
		tree(sx * rng.randf_range(4.35, 6.0), rng.randf_range(-44, -1.0),
			rng.randf_range(0.8, 1.4), 1 if i % 3 == 2 else 0)
	for i in 7:
		var z := 0.5 - i * 6.0
		banner(-4.05, z, fmod(0.02 + i * 0.14, 1.0))
		banner(4.05, z - 3.0, fmod(0.55 + i * 0.14, 1.0))
	vehicle(Vector3(0, 0, -14), 6.8, 3.2, 4.6, 0.72, 0.4, 1.0, 0.92)
	vehicle(Vector3(0, 0, -22), 7.6, 3.8, 6.2, 0.58, 2.6, -1.0, 0.52)
	vehicle(Vector3(0, 0, -31), 6.4, 3.0, 5.2, 0.82, 4.4, 1.0, 0.08)
	vehicle(Vector3(0, 0, -38), 8.2, 4.2, 7.6, 0.5, 1.2, -1.0, 0.36)
	vehicle(Vector3(0, 0, -9), 5.6, 2.6, 3.6, 0.9, 5.3, -1.0, 0.62)
	vehicle(Vector3(0, 0, -46), 7.0, 3.4, 8.6, 0.62, 3.4, 1.0, 0.78)
	for i in 7:
		flying_ring(rng.randf_range(-7.5, 7.5), rng.randf_range(4.0, 9.5),
			rng.randf_range(-44, -6), rng.randf())
	for i in 9:
		cloud(rng.randf_range(-22, 22), rng.randf_range(11.0, 16.5),
			rng.randf_range(-68, -30), rng.randf_range(1.1, 2.0))
	print("STAGE build_ms=", Time.get_ticks_msec() - t0)
	finalize_static()
	build_mm(fx, disc_mesh, mat_shadow_disc, contact_xforms)
	build_mm(fx, box_mesh, emit_mat(Color(1.0, 0.82, 0.4), 1.35), dash_xforms)
	build_mm(fx, box_mesh, emit_mat(Color(0.35, 0.85, 1.0), 0.6), spoke_xforms)
	build_mirror()
	print("GODOT_ARENA_CITY_READY frames=", total, " city_nodes=", counter,
		" stage_total_ms=", Time.get_ticks_msec() - t0)

# ---------- animazione deterministica + cattura ----------

func pose(t: float, u: float) -> void:
	cam.position = Vector3(sin(u * PI * 1.5) * 1.8,
		2.7 + sin(t * 1.1) * 0.3 - u * 0.55, 11.0 - u * 7.0)
	cam.look_at(Vector3(sin(u * PI) * 0.8, 1.5, -18), Vector3.UP)
	for e in bobbers:
		var p: Vector3 = e["base"] + e["axis"] * (sin(t * e["speed"]
			+ e["phase"]) * e["amp"])
		e["n"].position = p
		if e.get("m") != null:
			e["m"].position = p
	for e in spinners:
		var p: Vector3 = e["base_pos"] + Vector3(
			sin(t * 0.9 + e["phase"]) * 0.5, sin(t * 1.3 + e["phase"]) * 0.35, 0)
		var r: Vector3 = e["base_rot"] + e["spin"] * t
		e["n"].position = p
		e["n"].rotation_degrees = r
		if e.get("m") != null:
			e["m"].position = p
			e["m"].rotation_degrees = r
	for e in banners:
		var r := Vector3(sin(t * 2.2 + e["phase"]) * 4.0,
			sin(t * 1.7 + e["phase"]) * 15.0, sin(t * 2.6 + e["phase"]) * 5.0)
		e["n"].rotation_degrees = r
		if e.get("m") != null:
			e["m"].rotation_degrees = r
	for v in vehicles:
		var p := vehicle_pos(v, t)
		var vel := vehicle_pos(v, t + 0.05) - p
		var basis := Basis.looking_at(vel.normalized(), Vector3.UP) \
			* Basis(Vector3(0, 0, 1), sin(t * 2.0 + v["phase"]) * 0.35)
		v["n"].transform = Transform3D(basis, p)
		if v.get("m") != null:
			v["m"].transform = Transform3D(basis, p)
		var mm: MultiMesh = v["trail_mm"].multimesh
		var mm_m: MultiMesh = v["trail_m"].multimesh \
			if v.get("trail_m") != null else null
		for k in 8:
			var tp := vehicle_pos(v, t - float(k + 1) * 0.07)
			var xf := Transform3D(
				Basis.IDENTITY.scaled(Vector3.ONE * 0.30 * (1.0 - k * 0.08)),
				tp)
			mm.set_instance_transform(k, xf)
			if mm_m != null:
				mm_m.set_instance_transform(k, xf)
	for s in splashes:
		var sc := 1.0 + 0.18 * sin(t * 3.0 + s["phase"])
		s["n"].scale = Vector3(sc, 1.0, sc)
	for m in waterfall_mats:
		m.uv1_offset = Vector3(0, -t * 0.85, 0)

func noise_ready() -> bool:
	for nt in noise_textures:
		var img: Image = nt.get_image()
		if img == null or img.get_width() == 0:
			return false
	return true

func _process(_delta: float) -> void:
	if busy or frame >= total:
		return
	busy = true
	var u: float = float(frame) / max(1.0, float(total - 1))
	pose(u * 6.0, u)
	await RenderingServer.frame_post_draw
	if warmup < 300 and not noise_ready():
		warmup += 1
		busy = false
		return
	if frame == 0:
		t_start_msec = Time.get_ticks_msec()
		print("GODOT_ARENA_CITY_WARMUP_FRAMES=", warmup)
	var img := get_viewport().get_texture().get_image()
	img.save_png("res://frames/f%04d.png" % frame)
	frame += 1
	busy = false
	if frame >= total:
		print("GODOT_ARENA_CITY_DONE frames=", frame, " render_ms=",
			Time.get_ticks_msec() - t_start_msec)
		get_tree().quit()
