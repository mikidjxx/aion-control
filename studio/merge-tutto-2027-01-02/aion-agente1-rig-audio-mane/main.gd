extends Node3D
# Agente1 v009: RIG corpi (hips/spine/chest/neck, IK 2-ossa gambe+braccia, piedi piantati,
# squash-stretch volume conservato, peso/contatto) + criniera NATURALE a ciocche raggruppate
# con gravita'/clumping (prima: parrucca dritta uniforme) + audio sync procedurale esterno.
# Base sculpt teste/mani + shell-strand v008.
# Benchmark Mecha Cat: soggetti grandi, forme rotonde, colori saturi, acting.
var before := false
var cam: Camera3D
var aion_head: Node3D
var rival_head: Node3D
var aion_jaw: Node3D
var rival_jaw: Node3D
var mane: Node3D
var fur: Node3D
var fingers_a: Array = []
var fingers_r: Array = []
var hand_a: Node3D
var hand_r: Node3D
var ring: MeshInstance3D
var red_light: OmniLight3D
var gold_light: OmniLight3D
# --- RIG corpi v009 ---
var aion_root: Node3D
var rival_root: Node3D
var aion_hips: Node3D
var rival_hips: Node3D
var aion_chest: Node3D
var rival_chest: Node3D
var seg_a: Dictionary = {}   # segmenti IK Aion: thigh/shin/upper/fore x2
var seg_r: Dictionary = {}
var foot_a: Array = []
var foot_r: Array = []
var shadow_a: MeshInstance3D
var shadow_r: MeshInstance3D
var mane_lag := 0.0
var rng := RandomNumberGenerator.new()
const N := 36  # 36 frame nativi 12fps = 3.0s, cue audio su timeline 3s

func mat(c: Color, rough := 0.55, emis := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = 0.0
	m.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX
	if emis > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = emis
	return m

func vmat(rough := 0.6) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = rough
	m.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX
	return m

# Ellissoide scolpito: griglia UV deformata da bump gaussiani direzionali.
# bumps: [Vector3 dir, float amp, float width]; taper: stringe verso +Z (muso)
func sculpt_mesh(radii: Vector3, base: Color, shade: Color, bumps: Array, taper := 0.0, flat_bottom := 0.0) -> ArrayMesh:
	var lon := 44
	var lat := 30
	var pts: Array = []
	for j in range(lat + 1):
		var v := float(j) / lat
		var phi := v * PI
		var row: Array = []
		for i in range(lon + 1):
			var u := float(i) / lon
			var th := u * TAU
			var d := Vector3(sin(phi) * cos(th), cos(phi), sin(phi) * sin(th))
			var p := Vector3(d.x * radii.x, d.y * radii.y, d.z * radii.z)
			if not before:
				for b in bumps:
					var bd: Vector3 = b[0]
					var ang := acos(clampf(d.dot(bd.normalized()), -1.0, 1.0))
					var g := exp(-(ang * ang) / (2.0 * float(b[2]) * float(b[2])))
					p += d * float(b[1]) * g
				if taper > 0.0 and d.z > 0.0:
					var t := d.z * taper
					p.x *= 1.0 - t * 0.55
					p.y = p.y * (1.0 - t * 0.35) - t * radii.y * 0.18
				if flat_bottom > 0.0 and p.y < -radii.y * flat_bottom:
					p.y = -radii.y * flat_bottom + (p.y + radii.y * flat_bottom) * 0.25
			row.append([p, d, u, v])
		pts.append(row)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(lat):
		for i in range(lon):
			var quad = [pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j][i], pts[j + 1][i + 1], pts[j + 1][i]]
			for q in quad:
				var d: Vector3 = q[1]
				var mixv := clampf(0.5 + d.y * 0.55 + d.z * 0.18, 0.0, 1.0)
				var c := shade.lerp(base, mixv)
				if before:
					c = c.lerp(Color(0.45, 0.45, 0.48), 0.45)
				st.set_color(c)
				st.set_uv(Vector2(q[2], q[3]))
				st.add_vertex(q[0])
	st.generate_normals()
	return st.commit()

func add_sculpt(parent: Node3D, radii: Vector3, base: Color, shade: Color, bumps: Array, pos: Vector3, taper := 0.0, flat_bottom := 0.0, rough := 0.6) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = sculpt_mesh(radii, base, shade, bumps, taper, flat_bottom)
	mi.material_override = vmat(rough)
	mi.position = pos
	parent.add_child(mi)
	return mi

# Tubo affusolato lungo punti (dita, braccia): anelli orientati, raggio che cala.
func tube_mesh(points: Array, r0: float, r1: float, base: Color, shade: Color) -> ArrayMesh:
	var sides := 12
	var rings: Array = []
	for k in range(points.size()):
		var t := float(k) / maxf(1.0, points.size() - 1)
		var c: Vector3 = points[k]
		var dir: Vector3
		if k == 0:
			dir = (points[1] - points[0]).normalized()
		elif k == points.size() - 1:
			dir = (points[k] - points[k - 1]).normalized()
		else:
			dir = (points[k + 1] - points[k - 1]).normalized()
		var side := dir.cross(Vector3.UP)
		if side.length() < 0.1:
			side = dir.cross(Vector3.RIGHT)
		side = side.normalized()
		var up := side.cross(dir).normalized()
		var r := lerpf(r0, r1, t)
		if not before:
			r *= 1.0 + 0.16 * sin(t * PI * 3.0)  # nocche / segmenti
		var ring_pts: Array = []
		for s in range(sides + 1):
			var a := float(s) / sides * TAU
			var n := side * cos(a) + up * sin(a)
			ring_pts.append([c + n * r, n, float(s) / sides, t])
		rings.append(ring_pts)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in range(rings.size() - 1):
		for s in range(sides):
			var quad = [rings[k][s], rings[k][s + 1], rings[k + 1][s + 1], rings[k][s], rings[k + 1][s + 1], rings[k + 1][s]]
			for q in quad:
				var n: Vector3 = q[1]
				var c := shade.lerp(base, clampf(0.5 + n.y * 0.6, 0.0, 1.0))
				if before:
					c = c.lerp(Color(0.45, 0.45, 0.48), 0.45)
				st.set_color(c)
				st.set_uv(Vector2(q[2], q[3]))
				st.add_vertex(q[0])
	st.generate_normals()
	return st.commit()

func add_tube(parent: Node3D, points: Array, r0: float, r1: float, base: Color, shade: Color, rough := 0.6) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = tube_mesh(points, r0, r1, base, shade)
	mi.material_override = vmat(rough)
	parent.add_child(mi)
	return mi

func cone(parent: Node3D, pos: Vector3, r: float, h: float, c: Color, rot := Vector3.ZERO, emis := 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.0
	cm.bottom_radius = r
	cm.height = h
	cm.radial_segments = 10
	mi.mesh = cm
	mi.material_override = mat(c, 0.35, emis)
	mi.position = pos
	mi.rotation = rot
	parent.add_child(mi)
	return mi

func ball(parent: Node3D, pos: Vector3, r: float, c: Color, emis := 0.0, scl := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = r
	sm.height = r * 2.0
	sm.radial_segments = 24
	sm.rings = 16
	mi.mesh = sm
	mi.material_override = mat(c, 0.25, emis)
	mi.position = pos
	mi.scale = scl
	parent.add_child(mi)
	return mi

# Ciocca strand: cono affusolato curvato, UV.y 0 radice -> 1 punta.
func strand_mesh() -> ArrayMesh:
	var sides := 5
	var segs := 4
	var rings: Array = []
	for k in range(segs + 1):
		var t := float(k) / segs
		var c := Vector3((0.16 if before else 0.30) * t * t, t, 0)
		var r := 0.5 * (1.0 - t * 0.92)
		var row: Array = []
		for s in range(sides + 1):
			var a := float(s) / sides * TAU
			row.append([c + Vector3(cos(a) * r, 0, sin(a) * r), float(s) / sides, t])
		rings.append(row)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in range(segs):
		for s in range(sides):
			var quad = [rings[k][s], rings[k][s + 1], rings[k + 1][s + 1], rings[k][s], rings[k + 1][s + 1], rings[k + 1][s]]
			for q in quad:
				st.set_uv(Vector2(q[1], q[2]))
				st.add_vertex(q[0])
	st.generate_normals()
	return st.commit()

const STRAND_SHADER := """
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform float sway = 0.06;
void vertex() {
	float ph = MODEL_MATRIX[3][0] * 3.1 + MODEL_MATRIX[3][1] * 2.3 + MODEL_MATRIX[3][2] * 1.7;
	VERTEX.x += sin(TIME * 2.6 + ph) * sway * UV.y * UV.y;
	VERTEX.z += cos(TIME * 2.1 + ph * 1.3) * sway * 0.7 * UV.y * UV.y;
}
void fragment() {
	vec3 root = COLOR.rgb * 0.42;
	vec3 tip = COLOR.rgb * 1.35;
	ALBEDO = mix(root, tip, UV.y);
	ROUGHNESS = 0.82;
	SPECULAR = 0.35;
	RIM = 0.35;
	RIM_TINT = 0.6;
}
"""

# Shell-strand: istanze su guscio ellissoidale, orientate lungo normale + pettinate.
func add_strands(parent: Node3D, center: Vector3, radii: Vector3, count: int, len_min: float, len_max: float, thick: float, col_a: Color, col_b: Color, comb: Vector3, mask: Callable) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = strand_mesh()
	# NATURALE: ciocche raggruppate (clump) con direzione/lunghezza/colore per ciocca,
	# gravita' che piega in basso ai lati; PRIMA: uniforme dritto = effetto parrucca.
	var clumps: Array = []
	if not before:
		var ncl := maxi(24, count / 16)
		var ct := 0
		while clumps.size() < ncl and ct < ncl * 60:
			ct += 1
			var cd := Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1))
			if cd.length() > 1.0 or cd.length() < 0.05:
				continue
			cd = cd.normalized()
			if not mask.call(cd):
				continue
			clumps.append({"d": cd, "len": rng.randf_range(0.72, 1.38),
				"col": rng.randf(), "droop": rng.randf_range(0.55, 1.25)})
	var placed: Array = []
	var meta: Array = []
	var tries := 0
	while placed.size() < count and tries < count * 30:
		tries += 1
		var d: Vector3
		var m := {"len": 1.0, "col": -1.0, "droop": 0.0}
		if before:
			d = Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1))
			if d.length() > 1.0 or d.length() < 0.05:
				continue
			d = d.normalized()
			if not mask.call(d):
				continue
		else:
			var cl: Dictionary = clumps[rng.randi() % clumps.size()]
			var cd: Vector3 = cl["d"]
			d = (cd + Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * 0.16).normalized()
			if not mask.call(d):
				continue
			m = cl
		placed.append(d)
		meta.append(m)
	mm.instance_count = placed.size()
	for i in range(placed.size()):
		var d: Vector3 = placed[i]
		var m: Dictionary = meta[i]
		var pos := center + Vector3(d.x * radii.x, d.y * radii.y, d.z * radii.z)
		var n := Vector3(d.x / radii.x, d.y / radii.y, d.z / radii.z).normalized()
		var grav := Vector3(0, -0.48, 0) * float(m["droop"]) * clampf(1.15 - d.y, 0.25, 1.6)
		var dir := (n + comb + grav).normalized()
		var length := rng.randf_range(len_min, len_max) * float(m["len"]) * (1.0 + 0.45 * clampf(d.y, 0.0, 1.0))
		var basis := Basis.looking_at(dir, Vector3.UP) if absf(dir.dot(Vector3.UP)) < 0.95 else Basis.looking_at(dir, Vector3.RIGHT)
		# strand cresce +Y: ruota -Z(looking) su +Y
		basis = basis * Basis(Vector3.RIGHT, -PI / 2.0)
		basis = basis.scaled(Vector3(thick, length, thick))
		mm.set_instance_transform(i, Transform3D(basis, pos))
		mm.set_instance_color(i, col_a.lerp(col_b, rng.randf() if float(m["col"]) < 0.0 else clampf(float(m["col"]) + rng.randf_range(-0.12, 0.12), 0.0, 1.0)))
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	var sh := Shader.new()
	sh.code = STRAND_SHADER
	var sm := ShaderMaterial.new()
	sm.shader = sh
	mmi.material_override = sm
	parent.add_child(mmi)
	return mmi


# --- RIG: segmento unitario +Y orientato tra due giunti (ossa visibili) ---
func make_seg(parent: Node3D, r0: float, r1: float, base: Color, shade: Color, rough := 0.7) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = tube_mesh([Vector3.ZERO, Vector3(0, 0.5, 0.01), Vector3(0, 1, 0)], r0, r1, base, shade)
	mi.material_override = vmat(rough)
	parent.add_child(mi)
	return mi

func set_seg(mi: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var d := b - a
	var len := maxf(d.length(), 0.001)
	var q := Quaternion(Vector3.UP, d / len)
	mi.transform = Transform3D(Basis(q).scaled(Vector3(1, len, 1)), a)

# IK analitica 2 ossa: giunto medio con pole direction (ginocchio avanti, gomito indietro)
func ik_mid(a: Vector3, c: Vector3, l1: float, l2: float, pole: Vector3) -> Vector3:
	var d := clampf(a.distance_to(c), 0.05, (l1 + l2) * 0.999)
	var dir := (c - a).normalized()
	var x := (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
	var h := sqrt(maxf(l1 * l1 - x * x, 0.0))
	var perp := (pole - dir * pole.dot(dir))
	perp = perp.normalized() if perp.length() > 0.01 else Vector3.FORWARD
	return a + dir * x + perp * h

func contact_shadow(parent: Node3D, pos: Vector3, r: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r
	cm.bottom_radius = r
	cm.height = 0.02
	cm.radial_segments = 28
	mi.mesh = cm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.02, 0.01, 0.05, 0.62)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mi.material_override = m
	mi.position = pos
	parent.add_child(mi)
	return mi

func build_hand(parent: Node3D, skin: Color, shade: Color, claw_col: Color, fur_col: Color, with_fur: bool, mirror: float) -> Dictionary:
	var hand := Node3D.new()
	parent.add_child(hand)
	# palmo scolpito: thenar/ipotenar/nocche come bump
	add_sculpt(hand, Vector3(0.30, 0.34, 0.15), skin, shade, [
		[Vector3(-0.55 * mirror, -0.35, 0.75), 0.07, 0.55],
		[Vector3(0.6 * mirror, -0.3, 0.7), 0.05, 0.5],
		[Vector3(0, 0.75, 0.55), 0.045, 0.7],
		[Vector3(0, 0, -0.9), 0.05, 0.8],
	], Vector3.ZERO, 0.0, 0.0, 0.55)
	var fingers: Array = []
	var fx := [-0.21, -0.07, 0.07, 0.21]
	var fl := [0.42, 0.52, 0.48, 0.36]
	for i in range(4):
		var pivot := Node3D.new()
		pivot.position = Vector3(fx[i] * mirror, 0.30, 0.02)
		hand.add_child(pivot)
		var L: float = fl[i]
		var pts = [Vector3.ZERO, Vector3(0, L * 0.38, 0.015), Vector3(0, L * 0.72, 0.05), Vector3(0, L, 0.10)]
		add_tube(pivot, pts, 0.062, 0.038, skin, shade, 0.55)
		ball(pivot, pts[3], 0.040, skin.lightened(0.08))
		cone(pivot, pts[3] + Vector3(0, 0.07, 0.03), 0.030, 0.16, claw_col, Vector3(0.5, 0, 0))
		fingers.append(pivot)
	# pollice opposto
	var thumb := Node3D.new()
	thumb.position = Vector3(-0.27 * mirror, -0.05, 0.08)
	thumb.rotation.z = 0.85 * mirror
	hand.add_child(thumb)
	add_tube(thumb, [Vector3.ZERO, Vector3(0, 0.20, 0.02), Vector3(0, 0.36, 0.06)], 0.070, 0.045, skin, shade, 0.55)
	cone(thumb, Vector3(0, 0.43, 0.09), 0.034, 0.17, claw_col, Vector3(0.5, 0, 0))
	fingers.append(thumb)
	if with_fur and not before:
		add_strands(hand, Vector3(0, 0.02, -0.10), Vector3(0.30, 0.34, 0.13), 260, 0.14, 0.30, 0.045,
			fur_col.darkened(0.25), fur_col.lightened(0.25), Vector3(0, -0.25, -0.5),
			func(d: Vector3) -> bool: return d.z < 0.25)
	return {"hand": hand, "fingers": fingers}

func _ready() -> void:
	rng.seed = 20270102
	before = "--before" in OS.get_cmdline_user_args()
	# ambiente / luci
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.10, 0.05, 0.24)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.36, 0.62)
	env.ambient_light_energy = 0.42
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.22
	env.adjustment_contrast = 1.06
	we.environment = env
	add_child(we)
	var key := DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.82, 0.62)
	key.light_energy = 1.05
	key.rotation_degrees = Vector3(-38, -32, 0)
	key.shadow_enabled = false
	add_child(key)
	var fill := DirectionalLight3D.new()
	fill.light_color = Color(0.45, 0.38, 0.95)
	fill.light_energy = 0.35
	fill.rotation_degrees = Vector3(-15, 55, 0)
	add_child(fill)
	gold_light = OmniLight3D.new()
	gold_light.light_color = Color(1.0, 0.72, 0.25)
	gold_light.position = Vector3(-0.9, 2.5, 1.6)
	gold_light.omni_range = 5.0
	gold_light.light_energy = 0.25
	add_child(gold_light)
	red_light = OmniLight3D.new()
	red_light.light_color = Color(1.0, 0.12, 0.08)
	red_light.position = Vector3(1.05, 2.7, 1.5)
	red_light.omni_range = 4.0
	red_light.light_energy = 0.15
	add_child(red_light)
	# sfondo arena leggero: pavimento + vulcani + anello lava
	var floor_mi := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 7.0
	cyl.bottom_radius = 7.0
	cyl.height = 0.2
	cyl.radial_segments = 40
	floor_mi.mesh = cyl
	floor_mi.material_override = mat(Color(0.16, 0.13, 0.30), 0.9)
	floor_mi.position = Vector3(0, -0.1, -1.5)
	add_child(floor_mi)
	for i in range(3):
		var tor := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 1.6 + i * 1.15
		tm.outer_radius = 1.72 + i * 1.15
		tm.rings = 48
		tm.ring_segments = 8
		tor.mesh = tm
		tor.material_override = mat(Color(0.85, 0.32, 0.04), 0.6, 0.7)
		tor.position = Vector3(0, 0.02, -1.2)
		add_child(tor)
	cone(self, Vector3(-3.4, 1.1, -6.5), 2.2, 3.4, Color(0.22, 0.14, 0.40))
	cone(self, Vector3(3.6, 0.9, -7.0), 2.6, 3.0, Color(0.18, 0.11, 0.36))
	cone(self, Vector3(-3.4, 2.80, -6.5), 0.30, 0.4, Color(0.85, 0.35, 0.06), Vector3.ZERO, 0.9)
	cone(self, Vector3(3.6, 2.40, -7.0), 0.36, 0.4, Color(0.85, 0.35, 0.06), Vector3.ZERO, 0.9)
	for i in range(46):
		var a := rng.randf() * TAU
		var r := rng.randf_range(1.8, 5.5)
		ball(self, Vector3(cos(a) * r, rng.randf_range(0.15, 3.6), -1.5 + sin(a) * r * 0.6), rng.randf_range(0.02, 0.05), Color(1.0, 0.62, 0.18), 2.0)

	# ---------- AION sinistra: testa squalo scolpita + criniera strand ----------
	var aion := Node3D.new()
	aion.position = Vector3(-0.92, 0, 0)
	add_child(aion)
	aion_root = aion
	aion_hips = Node3D.new()
	aion_hips.position = Vector3(0, 1.02, 0)
	aion.add_child(aion_hips)
	aion_chest = Node3D.new()
	aion_chest.position = Vector3(0, 0.42, 0)
	aion_hips.add_child(aion_chest)
	var aion_body := Node3D.new()  # coordinate originali torso/testa, offset -hips-chest
	aion_body.position = Vector3(0, -1.44, 0)
	aion_chest.add_child(aion_body)
	aion = aion_body
	# torso smoking scolpito
	add_sculpt(aion, Vector3(0.62, 0.82, 0.42), Color(0.07, 0.08, 0.16), Color(0.03, 0.03, 0.08), [
		[Vector3(-0.7, 0.55, 0.4), 0.10, 0.6], [Vector3(0.7, 0.55, 0.4), 0.10, 0.6],
		[Vector3(0, 0.1, 0.95), 0.06, 0.7],
	], Vector3(0, 1.08, -0.1), 0.0, 0.55, 0.75)
	add_sculpt(aion, Vector3(0.30, 0.55, 0.10), Color(0.96, 0.93, 0.86), Color(0.72, 0.68, 0.60), [],
		Vector3(0, 1.15, 0.34), 0.25, 0.0, 0.8)  # camicia
	# cravatta oro
	add_tube(aion, [Vector3(0, 1.62, 0.44), Vector3(0, 1.25, 0.48), Vector3(0, 0.92, 0.44)], 0.085, 0.11,
		Color(0.98, 0.72, 0.16), Color(0.62, 0.40, 0.06), 0.4)
	aion_head = Node3D.new()
	aion_head.position = Vector3(0, 2.32, 0.05)
	aion.add_child(aion_head)
	var skin_a := Color(0.30, 0.45, 0.58)      # grigio-blu squalo, via ciano
	var shade_a := Color(0.16, 0.26, 0.38)
	# cranio + muso affusolato in un'unica mesh scolpita
	add_sculpt(aion_head, Vector3(0.52, 0.50, 0.58), skin_a, shade_a, [
		[Vector3(0, 0.15, 1.0), 0.30, 0.62],        # muso
		[Vector3(0, -0.28, 0.92), 0.16, 0.55],      # mento superiore
		[Vector3(-0.62, 0.42, 0.62), 0.10, 0.42],   # arcata sx
		[Vector3(0.62, 0.42, 0.62), 0.10, 0.42],    # arcata dx
		[Vector3(-0.85, -0.15, 0.25), 0.09, 0.5],   # guancia sx
		[Vector3(0.85, -0.15, 0.25), 0.09, 0.5],    # guancia dx
		[Vector3(0, 0.85, -0.25), 0.08, 0.7],       # cupola
		[Vector3(0, 0.28, 1.0), -0.05, 0.30],       # incavo narici
	], Vector3.ZERO, 0.55, 0.0, 0.42)
	# ventre muso chiaro
	add_sculpt(aion_head, Vector3(0.34, 0.26, 0.46), Color(0.88, 0.90, 0.88), Color(0.58, 0.64, 0.66), [],
		Vector3(0, -0.24, 0.30), 0.6, 0.0, 0.5)
	# mascella inferiore pivot (acting ruggito/morso)
	aion_jaw = Node3D.new()
	aion_jaw.position = Vector3(0, -0.30, -0.12)
	aion_head.add_child(aion_jaw)
	add_sculpt(aion_jaw, Vector3(0.36, 0.20, 0.52), skin_a.darkened(0.08), shade_a, [
		[Vector3(0, -0.1, 1.0), 0.14, 0.6], [Vector3(-0.8, 0.1, -0.2), 0.07, 0.5], [Vector3(0.8, 0.1, -0.2), 0.07, 0.5],
	], Vector3(0, -0.06, 0.34), 0.6, 0.0, 0.45)
	# interno bocca + denti (1 oro)
	ball(aion_head, Vector3(0, -0.36, 0.30), 0.24, Color(0.30, 0.04, 0.09), 0.0, Vector3(1.0, 0.5, 1.1))
	for i in range(7):
		var x := -0.27 + i * 0.09
		var gold := i == 5
		cone(aion_head, Vector3(x, -0.40, 0.72 - absf(x) * 0.35), 0.035, 0.17 if not gold else 0.21,
			Color(1.0, 0.76, 0.18) if gold else Color(0.97, 0.95, 0.88), Vector3(PI, 0, 0), 0.5 if gold else 0.0)
	for i in range(5):
		var x := -0.18 + i * 0.09
		cone(aion_jaw, Vector3(x, 0.06, 0.66 - absf(x) * 0.3), 0.030, 0.13, Color(0.97, 0.95, 0.88))
	# occhi ambra grandi recitanti + highlight
	for sx in [-1.0, 1.0]:
		ball(aion_head, Vector3(0.30 * sx, 0.16, 0.43), 0.092, Color(0.98, 0.66, 0.14), 0.35, Vector3(1, 1.15, 0.7))
		ball(aion_head, Vector3(0.30 * sx, 0.16, 0.53), 0.052, Color(0.05, 0.03, 0.03), 0.0, Vector3(1, 1.3, 0.5))
		ball(aion_head, Vector3(0.27 * sx, 0.22, 0.56), 0.028, Color(1, 1, 1), 1.2)
		ball(aion_head, Vector3(0.13 * sx, 0.02, 0.86), 0.030, shade_a.darkened(0.4), 0.0, Vector3(1, 0.7, 0.5))
	# criniera: shell-strand dorata (guscio dietro/lati, mai sulla faccia)
	mane = Node3D.new()
	aion_head.add_child(mane)
	if before:
		# PRIMA: parrucca dritta uniforme (strand corti spessi, pettinati in fuori)
		add_strands(mane, Vector3(0, 0.05, -0.16), Vector3(0.56, 0.58, 0.50), 1100, 0.30, 0.40, 0.085,
			Color(0.85, 0.45, 0.05), Color(0.98, 0.62, 0.10), Vector3(0, 0.25, -0.35),
			func(d: Vector3) -> bool: return d.z < 0.38 and not (d.y < -0.55 and d.z > -0.2))
	else:
		# DOPO: criniera naturale lunga a ciocche, radice scura, gravita', mai sulla faccia
		add_strands(mane, Vector3(0, 0.10, -0.16), Vector3(0.58, 0.66, 0.52), 3400, 0.32, 0.58, 0.060,
			Color(0.48, 0.24, 0.03), Color(1.0, 0.72, 0.18), Vector3(0, -0.30, -0.55),
			func(d: Vector3) -> bool: return d.z < 0.34 and not (d.y < -0.62 and d.z > -0.25))
	# braccio + mano Aion foreground
	var ha := build_hand(aion, skin_a, shade_a, Color(0.98, 0.80, 0.30), Color(0.8, 0.5, 0.1), false, 1.0)
	hand_a = ha["hand"]
	hand_a.position = Vector3(-0.16, 0.88, 1.18)
	hand_a.rotation_degrees = Vector3(-18, 12, -8)
	fingers_a = ha["fingers"]
	# polsino oro
	var cuff := MeshInstance3D.new()
	var cym := CylinderMesh.new()
	cym.top_radius = 0.17
	cym.bottom_radius = 0.19
	cym.height = 0.16
	cym.radial_segments = 20
	cuff.mesh = cym
	cuff.material_override = mat(Color(0.98, 0.74, 0.18), 0.3, 0.25)
	cuff.position = Vector3(-0.62, 0.66, 0.92)
	cuff.rotation_degrees = Vector3(58, 0, 12)
	cuff.visible = false
	aion.add_child(cuff)

	# ---------- RIVALE destra: gorilla scolpito + pelo strand ----------
	var rival := Node3D.new()
	rival.position = Vector3(0.98, 0, -0.15)
	rival.scale = Vector3.ONE * 1.18
	add_child(rival)
	rival_root = rival
	rival_hips = Node3D.new()
	rival_hips.position = Vector3(0, 1.02, 0)
	rival.add_child(rival_hips)
	rival_chest = Node3D.new()
	rival_chest.position = Vector3(0, 0.42, 0)
	rival_hips.add_child(rival_chest)
	var rival_body := Node3D.new()
	rival_body.position = Vector3(0, -1.44, 0)
	rival_chest.add_child(rival_body)
	rival = rival_body
	var fur_c := Color(0.20, 0.16, 0.20)
	var fur_sh := Color(0.08, 0.06, 0.10)
	add_sculpt(rival, Vector3(0.78, 0.88, 0.55), fur_c, fur_sh, [
		[Vector3(-0.75, 0.6, 0.3), 0.14, 0.6], [Vector3(0.75, 0.6, 0.3), 0.14, 0.6],
		[Vector3(0, 0.75, -0.5), 0.16, 0.7],
	], Vector3(0, 1.14, -0.1), 0.0, 0.5, 0.92)
	add_sculpt(rival, Vector3(0.46, 0.62, 0.16), Color(0.33, 0.28, 0.30), Color(0.18, 0.15, 0.18), [
		[Vector3(-0.5, 0.3, 0.8), 0.07, 0.55], [Vector3(0.5, 0.3, 0.8), 0.07, 0.55],
	], Vector3(0, 1.12, 0.40), 0.0, 0.0, 0.8)  # petto
	rival_head = Node3D.new()
	rival_head.position = Vector3(0, 2.42, 0.05)
	rival.add_child(rival_head)
	var face_c := Color(0.34, 0.26, 0.28)
	var face_sh := Color(0.20, 0.15, 0.18)
	add_sculpt(rival_head, Vector3(0.56, 0.54, 0.54), fur_c, fur_sh, [
		[Vector3(0, 0.80, -0.1), 0.14, 0.55],        # cresta sagittale
		[Vector3(-0.85, -0.1, 0.1), 0.10, 0.55],     # guancia sx
		[Vector3(0.85, -0.1, 0.1), 0.10, 0.55],      # guancia dx
		[Vector3(0, 0.30, 0.85), 0.10, 0.65],        # brow ridge
	], Vector3(0, 0.08, -0.08), 0.0, 0.0, 0.92)
	# muso prognato scolpito
	add_sculpt(rival_head, Vector3(0.40, 0.34, 0.36), face_c, face_sh, [
		[Vector3(0, 0.35, 0.85), 0.08, 0.5], [Vector3(-0.6, -0.2, 0.7), 0.06, 0.5], [Vector3(0.6, -0.2, 0.7), 0.06, 0.5],
		[Vector3(0, -0.55, 0.75), 0.07, 0.55],
	], Vector3(0, -0.22, 0.34), 0.35, 0.0, 0.72)
	# brow pesante + naso
	add_sculpt(rival_head, Vector3(0.44, 0.15, 0.20), face_sh, fur_sh, [
		[Vector3(-0.6, 0.2, 0.7), 0.05, 0.5], [Vector3(0.6, 0.2, 0.7), 0.05, 0.5],
	], Vector3(0, 0.24, 0.42), 0.0, 0.0, 0.85)
	add_sculpt(rival_head, Vector3(0.17, 0.11, 0.13), face_c.darkened(0.18), face_sh, [
		[Vector3(-0.7, -0.3, 0.6), 0.035, 0.45], [Vector3(0.7, -0.3, 0.6), 0.035, 0.45],
	], Vector3(0, -0.04, 0.62), 0.0, 0.0, 0.65)
	for sx in [-1.0, 1.0]:
		ball(rival_head, Vector3(0.085 * sx, -0.07, 0.72), 0.035, Color(0.06, 0.04, 0.05), 0.0, Vector3(1, 0.75, 0.5))
	# occhio destro anatomico ROSSO (a sinistra schermo), sinistro mancante cicatrice
	ball(rival_head, Vector3(-0.20, 0.10, 0.52), 0.085, Color(1.0, 0.10, 0.06), 2.6, Vector3(1, 1.1, 0.65))
	ball(rival_head, Vector3(-0.20, 0.10, 0.58), 0.038, Color(0.25, 0.01, 0.01), 0.0, Vector3(1, 1.25, 0.5))
	ball(rival_head, Vector3(-0.23, 0.15, 0.60), 0.022, Color(1, 0.85, 0.8), 1.5)
	# cicatrice occhio sinistro chiuso: slit scura + segno chiaro diagonale
	ball(rival_head, Vector3(0.20, 0.10, 0.52), 0.080, Color(0.16, 0.12, 0.14), 0.0, Vector3(1.15, 0.42, 0.55))
	var scar := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.035, 0.30, 0.03)
	scar.mesh = bm
	scar.material_override = mat(Color(0.78, 0.62, 0.58), 0.8)
	scar.position = Vector3(0.21, 0.13, 0.57)
	scar.rotation_degrees = Vector3(0, 0, 28)
	rival_head.add_child(scar)
	# mascella rivale + zanne
	rival_jaw = Node3D.new()
	rival_jaw.position = Vector3(0, -0.42, -0.05)
	rival_head.add_child(rival_jaw)
	add_sculpt(rival_jaw, Vector3(0.38, 0.20, 0.40), face_c.darkened(0.06), face_sh, [
		[Vector3(0, -0.2, 0.9), 0.08, 0.6],
	], Vector3(0, -0.05, 0.30), 0.35, 0.0, 0.72)
	ball(rival_head, Vector3(0, -0.46, 0.28), 0.22, Color(0.26, 0.04, 0.08), 0.0, Vector3(1.05, 0.45, 1.0))
	for sx in [-1.0, 1.0]:
		cone(rival_jaw, Vector3(0.24 * sx, 0.10, 0.55), 0.045, 0.26, Color(0.96, 0.92, 0.82), Vector3(-0.15, 0, 0.1 * sx))
		cone(rival_head, Vector3(0.13 * sx, -0.42, 0.62), 0.032, 0.14, Color(0.96, 0.92, 0.82), Vector3(PI, 0, 0))
	# pelo strand testa/spalle
	fur = Node3D.new()
	rival_head.add_child(fur)
	if true:
		add_strands(fur, Vector3(0, 0.10, -0.12), Vector3(0.58, 0.58, 0.52), 1700, 0.24, 0.50, 0.068,
			Color(0.10, 0.08, 0.12), Color(0.34, 0.27, 0.30), Vector3(0, -0.45, -0.45),
			func(d: Vector3) -> bool: return d.z < 0.30 and d.y > -0.45)
		add_strands(rival, Vector3(0, 1.55, -0.18), Vector3(0.80, 0.55, 0.52), 700, 0.24, 0.48, 0.052,
			Color(0.10, 0.08, 0.12), Color(0.32, 0.25, 0.28), Vector3(0, -0.6, -0.3),
			func(d: Vector3) -> bool: return d.z < 0.15 and d.y > -0.2)
	# braccio + mano rivale foreground con pelo dorso
	var hr := build_hand(rival, face_c, face_sh, Color(0.85, 0.80, 0.70), fur_c, true, -1.0)
	hand_r = hr["hand"]
	hand_r.position = Vector3(0.30, 0.78, 1.15)
	hand_r.rotation_degrees = Vector3(-20, -14, 10)
	hand_r.scale = Vector3.ONE * 0.98
	fingers_r = hr["fingers"]


	# ---------- RIG corpi: gambe IK piedi piantati + braccia IK + ombre contatto ----------
	hand_a.reparent(aion_root)
	hand_r.reparent(rival_root)
	shadow_a = contact_shadow(self, Vector3(-0.92, 0.035, 0.05), 0.78)
	shadow_r = contact_shadow(self, Vector3(0.98, 0.035, -0.05), 0.95)
	for sx in [-1.0, 1.0]:
		var k := "l" if sx < 0 else "r"
		seg_a["thigh_" + k] = make_seg(aion_root, 0.20, 0.15, Color(0.07, 0.08, 0.16), Color(0.03, 0.03, 0.08), 0.75)
		seg_a["shin_" + k] = make_seg(aion_root, 0.15, 0.11, Color(0.30, 0.45, 0.58), Color(0.16, 0.26, 0.38), 0.5)
		seg_r["thigh_" + k] = make_seg(rival_root, 0.30, 0.22, fur_c, fur_sh, 0.92)
		seg_r["shin_" + k] = make_seg(rival_root, 0.22, 0.16, fur_c, fur_sh, 0.92)
		var fa := Node3D.new(); aion_root.add_child(fa); foot_a.append(fa)
		add_sculpt(fa, Vector3(0.17, 0.10, 0.30), Color(0.10, 0.10, 0.14), Color(0.04, 0.04, 0.07), [], Vector3(0, 0.02, 0.08), 0.4, 0.45, 0.5)
		var fr := Node3D.new(); rival_root.add_child(fr); foot_r.append(fr)
		add_sculpt(fr, Vector3(0.22, 0.12, 0.34), face_c, face_sh, [], Vector3(0, 0.02, 0.08), 0.4, 0.45, 0.8)
		for tx in [-0.11, 0.0, 0.11]:
			cone(fr, Vector3(tx, 0.03, 0.42), 0.035, 0.16, Color(0.85, 0.80, 0.70), Vector3(1.35, 0, 0))
	# braccia IK (segmenti veri spalla-gomito-polso, mani esistenti ai polsi)
	seg_a["upper_l"] = make_seg(aion_root, 0.17, 0.14, Color(0.07, 0.08, 0.16), Color(0.03, 0.03, 0.08), 0.75)
	seg_a["fore_l"] = make_seg(aion_root, 0.14, 0.11, Color(0.07, 0.08, 0.16), Color(0.03, 0.03, 0.08), 0.75)
	seg_a["upper_r"] = make_seg(aion_root, 0.17, 0.14, Color(0.07, 0.08, 0.16), Color(0.03, 0.03, 0.08), 0.75)
	seg_a["fore_r"] = make_seg(aion_root, 0.14, 0.11, Color(0.30, 0.45, 0.58), Color(0.16, 0.26, 0.38), 0.5)
	seg_r["upper_r"] = make_seg(rival_root, 0.26, 0.21, fur_c, fur_sh, 0.92)
	seg_r["fore_r"] = make_seg(rival_root, 0.21, 0.17, fur_c, fur_sh, 0.92)
	seg_r["upper_l"] = make_seg(rival_root, 0.26, 0.21, fur_c, fur_sh, 0.92)
	seg_r["fore_l"] = make_seg(rival_root, 0.21, 0.17, face_c, face_sh, 0.8)
	for d in [seg_a, seg_r]:
		for jn in ["knee_l","knee_r","elbow_l","elbow_r","sh_l","sh_r"]:
			var jb := ball(aion_root if d == seg_a else rival_root, Vector3.ZERO, 0.16, Color(0.16,0.13,0.20))
			d[jn] = jb
	seg_a["knee_l"].scale = Vector3.ONE * 0.95; seg_a["knee_r"].scale = Vector3.ONE * 0.95
	seg_r["knee_l"].scale = Vector3.ONE * 1.35; seg_r["knee_r"].scale = Vector3.ONE * 1.35
	# seconda mano (non foreground) piccola ai polsi liberi
	var ha2 := build_hand(aion_root, Color(0.30, 0.45, 0.58), Color(0.16, 0.26, 0.38), Color(0.98, 0.80, 0.30), Color(0.8, 0.5, 0.1), false, -1.0)
	seg_a["hand2"] = ha2["hand"]
	var hr2 := build_hand(rival_root, face_c, face_sh, Color(0.85, 0.80, 0.70), fur_c, false, 1.0)
	seg_r["hand2"] = hr2["hand"]

	# anello ruggito oro
	ring = MeshInstance3D.new()
	var rm := TorusMesh.new()
	rm.inner_radius = 0.40
	rm.outer_radius = 0.46
	rm.rings = 48
	rm.ring_segments = 10
	ring.mesh = rm
	ring.material_override = mat(Color(1.0, 0.70, 0.16), 0.3, 1.3)
	ring.position = Vector3(-0.92, 2.02, 1.05)
	ring.rotation_degrees = Vector3(78, 0, 0)
	add_child(ring)

	cam = Camera3D.new()
	cam.fov = 46.0
	add_child(cam)
	cam.current = true
	render_frames()

func pose(t: float) -> void:
	# Timeline 3.0s (cue audio sync): 0.0-0.9 anticipazione crouch, 0.9 inhale,
	# 1.35-1.95 RUGGITO picco 1.65, 2.05+2.30 chest-beat rivale, 2.55 stomp, settle.
	var sec := t * 3.0
	var crouch := smoothstep(0.0, 0.85, sec) * (1.0 - smoothstep(1.15, 1.55, sec))
	var roar := smoothstep(1.25, 1.60, sec) * (1.0 - smoothstep(2.0, 2.45, sec))
	var beat := exp(-pow((sec - 2.08) * 6.0, 2.0)) + exp(-pow((sec - 2.34) * 6.0, 2.0))
	var stomp := smoothstep(2.42, 2.58, sec) * (1.0 - smoothstep(2.62, 2.95, sec))
	var grip := smoothstep(1.3, 2.0, sec)
	var rig := 0.0 if before else 1.0  # PRIMA: corpi blob statici, niente rig
	# --- AION rig: hips peso/squash volume conservato, chest lean, testa ---
	var sq := 1.0 - 0.16 * crouch * rig + 0.10 * roar * rig
	aion_hips.position = Vector3(0.10 * roar * rig, 1.02 - 0.20 * crouch * rig + 0.07 * roar * rig + sin(sec * 4.2) * 0.015 * rig, 0.16 * roar * rig)
	aion_hips.scale = Vector3(1.0 / sqrt(sq), sq, 1.0 / sqrt(sq))
	aion_hips.rotation_degrees = Vector3(7.0 * crouch * rig - 5.0 * roar * rig, -8.0 * roar * rig, 3.0 * crouch * rig)
	aion_chest.rotation_degrees = Vector3(10.0 * crouch * rig - 9.0 * roar * rig, 12.0 * roar * rig, -4.0 * roar * rig)
	aion_head.rotation_degrees = Vector3(-8.0 * roar + 6.0 * crouch + sin(sec * 4.2) * 1.6, 10.0 + sin(sec * 2.1) * 3.0, sin(sec * 4.2 + 1.0) * 2.0)
	aion_head.position.y = 2.32 + sin(sec * 4.2) * 0.035 + roar * 0.06
	aion_jaw.rotation_degrees.x = 36.0 * roar + 4.0
	# criniera: secondary motion con lag (molla) dietro la testa
	mane_lag = lerpf(mane_lag, aion_head.rotation_degrees.z + roar * 6.0, 0.35)
	mane.rotation_degrees.z = -mane_lag * 0.85 * rig + sin(sec * 6.3) * 1.8
	mane.rotation_degrees.x = (crouch * 7.0 - roar * 9.0) * rig
	# --- RIVALE rig: recoil ruggito, chest-beat, stomp ---
	var sqr := 1.0 - 0.10 * beat * rig - 0.08 * stomp * rig + 0.05 * roar * rig
	rival_hips.position = Vector3(0.14 * roar * rig, 1.02 - 0.10 * beat * rig - 0.12 * stomp * rig + sin(sec * 4.2 + 2.0) * 0.015 * rig, -0.10 * roar * rig)
	rival_hips.scale = Vector3(1.0 / sqrt(sqr), sqr, 1.0 / sqrt(sqr))
	rival_hips.rotation_degrees = Vector3(-6.0 * roar * rig + 6.0 * beat * rig, 8.0 * roar * rig, -3.0 * stomp * rig)
	rival_chest.rotation_degrees = Vector3(-8.0 * roar * rig + 11.0 * beat * rig, -10.0 * beat * rig, 4.0 * stomp * rig)
	rival_head.rotation_degrees = Vector3(5.0 * roar + sin(sec * 4.2 + 2.0) * 1.4, -12.0 - roar * 5.0, sin(sec * 4.2) * 1.8)
	rival_head.position.y = 2.42 + sin(sec * 4.2 + 2.0) * 0.03 - roar * 0.04
	rival_jaw.rotation_degrees.x = 22.0 * roar + 14.0 * beat + 3.0
	fur.rotation_degrees.z = sin(sec * 6.3 + 1.5) * 1.6
	# --- GAMBE IK: piedi piantati (contatto), ginocchia piegano col crouch ---
	var hip_a := aion_hips.position
	var feet_a := [Vector3(-0.34, 0.06, 0.16), Vector3(0.36, 0.06, -0.10 + 0.30 * stomp * rig)]
	for i in range(2):
		var sx := -1.0 if i == 0 else 1.0
		var k := "l" if i == 0 else "r"
		var hip := hip_a + Vector3(0.30 * sx, -0.08, 0)
		var foot: Vector3 = feet_a[i]
		if i == 1:
			foot.y += sin(clampf((sec - 2.42) / 0.2, 0.0, 1.0) * PI) * 0.22 * rig  # passo stomp Aion
		var knee := ik_mid(hip, foot, 0.58, 0.56, Vector3(0.25 * sx, 0, 1))
		set_seg(seg_a["thigh_" + k], hip, knee)
		seg_a["knee_" + k].position = knee
		set_seg(seg_a["shin_" + k], knee, foot + Vector3(0, 0.05, -0.04))
		foot_a[i].position = foot
		foot_a[i].rotation_degrees.y = 10.0 * sx
	var hip_r := rival_hips.position
	var feet_r := [Vector3(-0.44, 0.06, 0.10), Vector3(0.46, 0.06, -0.08)]
	for i in range(2):
		var sx := -1.0 if i == 0 else 1.0
		var k := "l" if i == 0 else "r"
		var hip := hip_r + Vector3(0.38 * sx, -0.08, 0)
		var foot: Vector3 = feet_r[i]
		if i == 0:
			foot.y += sin(clampf((sec - 2.42) / 0.16, 0.0, 1.0) * PI) * 0.30 * rig  # STOMP rivale 2.55s
			foot.z += 0.18 * stomp * rig
		var knee := ik_mid(hip, foot, 0.58, 0.56, Vector3(0.35 * sx, 0, 1))
		set_seg(seg_r["thigh_" + k], hip, knee)
		seg_r["knee_" + k].position = knee
		set_seg(seg_r["shin_" + k], knee, foot + Vector3(0, 0.05, -0.04))
		foot_r[i].position = foot
		foot_r[i].rotation_degrees.y = 12.0 * sx
	# --- BRACCIA IK: spalle dal chest approssimate, polsi target acting ---
	var sh_a_l := hip_a + Vector3(-0.58, 0.62, 0.05)
	var sh_a_r := hip_a + Vector3(0.58, 0.62, 0.05)
	var wr_a_l := Vector3(-0.86, 0.92 + 0.55 * roar * rig, 0.62)   # mano foreground alza nel ruggito
	var wr_a_r := Vector3(0.66, 0.98 + 0.30 * grip * rig, 0.48)
	set_seg(seg_a["upper_l"], sh_a_l, ik_mid(sh_a_l, wr_a_l, 0.52, 0.50, Vector3(-1, -0.4, -0.4)))
	set_seg(seg_a["fore_l"], ik_mid(sh_a_l, wr_a_l, 0.52, 0.50, Vector3(-1, -0.4, -0.4)), wr_a_l)
	set_seg(seg_a["upper_r"], sh_a_r, ik_mid(sh_a_r, wr_a_r, 0.52, 0.50, Vector3(1, -0.4, -0.4)))
	set_seg(seg_a["fore_r"], ik_mid(sh_a_r, wr_a_r, 0.52, 0.50, Vector3(1, -0.4, -0.4)), wr_a_r)
	hand_a.position = wr_a_l + Vector3(0.02, 0.06, 0.16)
	hand_a.scale = Vector3.ONE * 0.80
	hand_a.rotation_degrees = Vector3(-18 - 22 * roar * rig, 12, -8)
	var h2a: Node3D = seg_a["hand2"]
	h2a.position = wr_a_r + Vector3(0, -0.05, 0.12)
	h2a.rotation_degrees = Vector3(150, -10, 14)
	h2a.scale = Vector3.ONE * 0.68
	var sh_r_l := hip_r + Vector3(-0.72, 0.66, 0.05)
	var sh_r_r := hip_r + Vector3(0.72, 0.66, 0.05)
	var wr_r_r := Vector3(0.90, 0.82 + 0.30 * beat * rig, 0.60)
	var wr_r_l := Vector3(-0.52, 1.22 + 0.38 * beat * rig, 0.55)  # chest-beat verso petto
	set_seg(seg_r["upper_r"], sh_r_r, ik_mid(sh_r_r, wr_r_r, 0.56, 0.54, Vector3(1, -0.4, -0.4)))
	set_seg(seg_r["fore_r"], ik_mid(sh_r_r, wr_r_r, 0.56, 0.54, Vector3(1, -0.4, -0.4)), wr_r_r)
	set_seg(seg_r["upper_l"], sh_r_l, ik_mid(sh_r_l, wr_r_l, 0.56, 0.54, Vector3(-1, -0.4, -0.4)))
	set_seg(seg_r["fore_l"], ik_mid(sh_r_l, wr_r_l, 0.56, 0.54, Vector3(-1, -0.4, -0.4)), wr_r_l)
	hand_r.position = wr_r_r + Vector3(-0.04, 0.0, 0.16)
	hand_r.rotation_degrees = Vector3(-20, -14, 10)
	var h2r: Node3D = seg_r["hand2"]
	h2r.position = wr_r_l + Vector3(0, -0.02, 0.14)
	h2r.rotation_degrees = Vector3(140, 16, -18)
	h2r.scale = Vector3.ONE * 0.85
	seg_a["sh_l"].position = sh_a_l; seg_a["sh_r"].position = sh_a_r
	seg_a["elbow_l"].position = ik_mid(sh_a_l, wr_a_l, 0.52, 0.50, Vector3(-1, -0.4, -0.4))
	seg_a["elbow_r"].position = ik_mid(sh_a_r, wr_a_r, 0.52, 0.50, Vector3(1, -0.4, -0.4))
	seg_r["sh_l"].position = sh_r_l; seg_r["sh_r"].position = sh_r_r
	seg_r["elbow_l"].position = ik_mid(sh_r_l, wr_r_l, 0.56, 0.54, Vector3(-1, -0.4, -0.4))
	seg_r["elbow_r"].position = ik_mid(sh_r_r, wr_r_r, 0.56, 0.54, Vector3(1, -0.4, -0.4))
	# dita grip + luci + anello
	for i in range(fingers_a.size()):
		var f: Node3D = fingers_a[i]
		f.rotation_degrees.x = grip * (52.0 + i * 5.0) + sin(sec * 4.2 + i) * 4.0
	for i in range(fingers_r.size()):
		var f: Node3D = fingers_r[i]
		f.rotation_degrees.x = grip * (58.0 + i * 4.0) + sin(sec * 4.2 + i + 2.0) * 4.0
	ring.scale = Vector3.ONE * (0.30 + roar * 0.72)
	ring.visible = roar > 0.04
	ring.position = Vector3(-0.82, 2.05 + 0.10 * roar, 1.05 + roar * 0.45)
	gold_light.light_energy = 0.25 + roar * 1.1
	red_light.light_energy = 0.15 + roar * 0.9 + beat * 0.35
	# ombre contatto: stringono quando il corpo si alza (peso leggibile)
	var sha := 1.0 + 0.22 * crouch * rig - 0.10 * roar * rig
	shadow_a.scale = Vector3(sha, 1, sha)
	var shr := 1.0 + 0.18 * stomp * rig + 0.10 * beat * rig
	shadow_r.scale = Vector3(shr, 1, shr)
	# camera: push-in unico, inquadra corpi interi rig (gambe visibili)
	var cz := lerpf(8.35, 7.70, smoothstep(0.0, 1.0, t))
	cam.position = Vector3(sin(t * PI) * 0.14, 2.02, cz)
	cam.look_at(Vector3(0.02, 1.68, 0), Vector3.UP)

func render_frames() -> void:
	var peak := "--peak" in OS.get_cmdline_user_args()
	var dir := "res://frames_before" if before else ("res://frames_peak" if peak else "res://frames")
	var count := 1 if (before or peak) else N
	for i in range(count):
		var t := 0.55 if (before or peak) else float(i) / float(N - 1)  # before al picco ruggito 1.65s
		pose(t)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(dir + "/f_" + str(i).pad_zeros(3) + ".png")
	print("DONE before=", before)
	get_tree().quit()
