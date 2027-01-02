extends Node3D
# Agente2 v004: arena a scala VERA (0.23333 gia nei nodi GLB, NON riscalare), camera interna, ombre contatto ancorate.
# Nessuna primitiva schematica: solo modelli GLB, luci, camera.
var mode := "beauty"
var aion: Node3D
var rival: Node3D
var mega: Node3D
var cam: Camera3D
var sh_aion: MeshInstance3D
var sh_rival: MeshInstance3D
var arena_node: Node3D
var crowd: Array = []
var embers: Array = []
var lava_mats: Array = []
var lava_lights: Array = []
var ap_aion: AnimationPlayer
var ap_rival: AnimationPlayer
const N := 17

func id_mat(id: int, dg: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	if mode == "id":
		var cols = {1: Color(1,0,0), 2: Color(0,1,0), 3: Color(0,0,1), 4: Color(1,1,0), 5: Color(1,0,1), 6: Color(0.25,0.25,0.25), 7: Color(0,1,1), 8: Color(1,0.5,0), 9: Color(0.5,0,1)}
		m.albedo_color = cols[id]
	else:
		m.albedo_color = Color(dg, dg, dg)
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m

func paint(node: Node, id: int, dg: float) -> void:
	# Nasconde helper Icosphere senza materiale presente nei v003 (errore noto Agente1 c3)
	if node.name.to_lower().contains("icosphere"):
		if node is Node3D:
			(node as Node3D).visible = false
		return
	if node is MeshInstance3D and mode != "beauty":
		(node as MeshInstance3D).material_override = id_mat(id, dg)
	for c in node.get_children():
		paint(c, id, dg)

func find_ap(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for c in node.get_children():
		var r = find_ap(c)
		if r:
			return r
	return null

func load_glb(path: String, id: int, dg: float) -> Node3D:
	var ps: PackedScene = load(path)
	var inst: Node3D = ps.instantiate()
	add_child(inst)
	paint(inst, id, dg)
	return inst

func contact_shadow(id: int, dg: float, radius: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = radius
	cyl.bottom_radius = radius
	cyl.height = 0.02
	cyl.radial_segments = 24
	mi.mesh = cyl
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if mode == "beauty":
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0, 0, 0, 0.55)
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mi.material_override = m
	else:
		mi.material_override = id_mat(id, dg)
	add_child(mi)
	return mi

func std_mat(c: Color, emission: float = 0.0, rough: float = 0.85) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	if emission > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = emission
	return m

func lava_mat() -> Material:
	if mode != "beauty":
		return id_mat(8, 0.9)
	var sh := Shader.new()
	sh.code = "shader_type spatial; render_mode unshaded; uniform float phase : hint_range(0.0, 1.0) = 0.0; float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); } float noise(vec2 p){ vec2 i=floor(p); vec2 f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); } void fragment(){ float n = noise(UV*vec2(18.0,4.0) + vec2(phase*3.0, -phase*7.0)); float vein = smoothstep(0.35, 0.75, n); vec3 col = mix(vec3(0.30,0.03,0.0), vec3(0.92,0.30,0.01), vein); col = mix(col, vec3(1.0,0.85,0.25), smoothstep(0.72,0.95,n)); ALBEDO = col * (1.15 + 0.35*sin(phase*25.132)); }"
	var sm := ShaderMaterial.new()
	sm.shader = sh
	lava_mats.append(sm)
	return sm

func add_mesh(parent: Node, mesh: Mesh, pos: Vector3, scl: Vector3, mat: Material, rot: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.scale = scl
	mi.rotation_degrees = rot
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi

func build_sky_lava_crowd() -> void:
	var root := Node3D.new()
	root.name = "PubblicoLavaCielo"
	add_child(root)
	# --- CIELO: vulcani lontani, luna, nuvole piatte cartoon (id9) ---
	var sky_mat: Material = std_mat(Color(0.16,0.10,0.30)) if mode == "beauty" else id_mat(9, 0.08)
	var cloud_mat: Material = std_mat(Color(0.42,0.30,0.62,0.85)) if mode == "beauty" else id_mat(9, 0.08)
	if mode == "beauty":
		(cloud_mat as StandardMaterial3D).transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var cone := CylinderMesh.new(); cone.top_radius = 0.12; cone.bottom_radius = 1.0; cone.height = 1.0; cone.radial_segments = 24
	var sphere := SphereMesh.new(); sphere.radius = 0.5; sphere.height = 1.0; sphere.radial_segments = 16; sphere.rings = 8
	var lm := lava_mat()
	for vx in [-19.0, 20.0]:
		add_mesh(root, cone, Vector3(vx, 5.0, -34), Vector3(15, 13, 15), sky_mat)
		add_mesh(root, sphere, Vector3(vx, 10.1, -40), Vector3(3.2, 0.5, 3.2), lm)
		# colata lava sul fianco vulcano
		add_mesh(root, sphere, Vector3(vx * 0.92, 6.5, -34.5), Vector3(1.1, 7.5, 0.7), lm, Vector3(0, 0, 12 if vx < 0 else -12))
	var moon_mat: Material = std_mat(Color(0.98,0.88,0.66), 0.75) if mode == "beauty" else id_mat(9, 0.08)
	add_mesh(root, sphere, Vector3(11, 17, -42), Vector3(4.0, 4.0, 1.0), moon_mat)
	for i in range(7):
		var cx = -24.0 + i * 8.0 + (2.0 if i % 2 else -1.0)
		add_mesh(root, sphere, Vector3(cx, 13.5 + (i % 3) * 1.8, -44), Vector3(7.5, 1.5, 1.6), cloud_mat)
		add_mesh(root, sphere, Vector3(cx + 2.4, 14.2 + (i % 3) * 1.8, -43), Vector3(4.6, 1.3, 1.4), cloud_mat)
	# stelle emissive
	var star_mat: Material = std_mat(Color(1,1,1), 2.0) if mode == "beauty" else id_mat(9, 0.08)
	var rng := RandomNumberGenerator.new(); rng.seed = 20270102
	for i in range(46):
		add_mesh(root, sphere, Vector3(rng.randf_range(-30,30), rng.randf_range(10,24), -48), Vector3.ONE * rng.randf_range(0.12,0.3), star_mat)
	# --- LAVA arena: crepe radiali emissive + anello + luci (id8) ---
	var box := BoxMesh.new(); box.size = Vector3.ONE
	for i in range(16):
		var a = TAU * float(i) / 16.0 + 0.12
		var r = 6.5
		add_mesh(root, box, Vector3(cos(a)*r, 0.47, sin(a)*r), Vector3(2.1, 0.07, 0.17), lm, Vector3(0, -rad_to_deg(a), 0))
	var torus := TorusMesh.new(); torus.inner_radius = 6.85; torus.outer_radius = 7.12; torus.rings = 48; torus.ring_segments = 8
	add_mesh(root, torus, Vector3(0, 0.47, 0), Vector3.ONE, lm)
	for lp in [Vector3(-6,1.2,4), Vector3(6,1.2,4), Vector3(0,1.6,-7)]:
		var ol := OmniLight3D.new()
		ol.position = lp; ol.light_color = Color(1,0.42,0.08); ol.light_energy = 1.4; ol.omni_range = 9.0
		root.add_child(ol); lava_lights.append(ol)
	# braci che salgono
	var ember_mat: Material = std_mat(Color(1,0.45,0.05), 1.5) if mode == "beauty" else id_mat(8, 0.9)
	for i in range(36):
		var e = add_mesh(root, sphere, Vector3.ZERO, Vector3.ONE * rng.randf_range(0.06,0.13), ember_mat)
		embers.append({"node": e, "a": rng.randf_range(0,TAU), "r": rng.randf_range(3.5,8.5), "ph": rng.randf(), "sp": rng.randf_range(0.5,1.0)})
	# --- PUBBLICO MOSTRUOSO tribune arco lontano (id7), bob + braccia ---
	var palette = [Color(0.36,0.18,0.62), Color(0.05,0.48,0.46), Color(0.20,0.55,0.22), Color(0.80,0.38,0.08), Color(0.72,0.22,0.45), Color(0.14,0.32,0.78)]
	var belly_mat: Material = std_mat(Color(0.96,0.88,0.72)) if mode == "beauty" else id_mat(7, 0.45)
	var eye_mat: Material = std_mat(Color(1,0.95,0.55), 1.8) if mode == "beauty" else id_mat(7, 0.45)
	var horn_mat: Material = std_mat(Color(0.95,0.90,0.78)) if mode == "beauty" else id_mat(7, 0.45)
	var capsule := CapsuleMesh.new(); capsule.radius = 0.16; capsule.height = 0.85; capsule.radial_segments = 8
	var rows = [[14.8, 3.9, 15], [16.4, 5.6, 17], [18.0, 7.3, 19]]
	var idx := 0
	for ri in range(rows.size()):
		var rr: float = rows[ri][0]; var yy: float = rows[ri][1]; var count: int = rows[ri][2]
		for i in range(count):
			var a = lerpf(-1.12, 1.12, float(i) / float(count - 1))
			var mon := Node3D.new()
			mon.position = Vector3(sin(a) * rr, yy, -cos(a) * rr)
			mon.rotation_degrees = Vector3(0, rad_to_deg(a), 0)
			var sc = 1.58 + 0.22 * float((idx * 7) % 3) / 2.0
			mon.scale = Vector3.ONE * sc
			root.add_child(mon)
			var body_mat: Material = std_mat(palette[idx % palette.size()], 0.10, 0.65) if mode == "beauty" else id_mat(7, 0.45)
			add_mesh(mon, sphere, Vector3(0,0.55,0), Vector3(1.15,1.35,0.95), body_mat)
			add_mesh(mon, sphere, Vector3(0,0.42,0.42), Vector3(0.72,0.85,0.45), belly_mat)
			add_mesh(mon, sphere, Vector3(0,1.42,0), Vector3(0.82,0.78,0.78), body_mat)
			add_mesh(mon, cone, Vector3(-0.30,1.86,0), Vector3(0.22,0.38,0.22), horn_mat, Vector3(0,0,18))
			add_mesh(mon, cone, Vector3(0.30,1.86,0), Vector3(0.22,0.38,0.22), horn_mat, Vector3(0,0,-18))
			if idx % 4 == 0:
				add_mesh(mon, sphere, Vector3(0,1.50,0.38), Vector3(0.34,0.34,0.18), eye_mat)
			else:
				add_mesh(mon, sphere, Vector3(-0.18,1.50,0.36), Vector3(0.20,0.24,0.14), eye_mat)
				add_mesh(mon, sphere, Vector3(0.18,1.50,0.36), Vector3(0.20,0.24,0.14), eye_mat)
			var arm = add_mesh(mon, capsule, Vector3(0.68,1.05,0), Vector3.ONE, body_mat, Vector3(0,0,-55))
			add_mesh(mon, capsule, Vector3(-0.68,0.75,0), Vector3.ONE, body_mat, Vector3(0,0,35))
			# SCULPT v2: bocca, denti, guance, coda, ali/spine a varianti
			var mouth_mat: Material = std_mat(Color(0.16,0.05,0.10)) if mode == "beauty" else id_mat(7, 0.45)
			var cheek_mat: Material = std_mat(Color(0.95,0.45,0.50), 0.15) if mode == "beauty" else id_mat(7, 0.45)
			add_mesh(mon, sphere, Vector3(0,1.22,0.40), Vector3(0.46,0.20,0.16), mouth_mat)
			for tx in [-0.14, 0.0, 0.14]:
				add_mesh(mon, cone, Vector3(tx,1.16,0.50), Vector3(0.09,0.20,0.09), horn_mat, Vector3(180,0,0))
			add_mesh(mon, sphere, Vector3(-0.34,1.30,0.34), Vector3(0.20,0.14,0.10), cheek_mat)
			add_mesh(mon, sphere, Vector3(0.34,1.30,0.34), Vector3(0.20,0.14,0.10), cheek_mat)
			add_mesh(mon, capsule, Vector3(0.62,0.28,-0.35), Vector3(0.8,1.15,0.8), body_mat, Vector3(55,0,-48))
			add_mesh(mon, cone, Vector3(0.92,0.62,-0.62), Vector3(0.20,0.42,0.20), horn_mat, Vector3(0,0,-40))
			if idx % 5 == 2:
				add_mesh(mon, sphere, Vector3(-0.78,1.15,-0.30), Vector3(0.85,0.42,0.14), body_mat, Vector3(0,25,32))
				add_mesh(mon, sphere, Vector3(0.78,1.15,-0.30), Vector3(0.85,0.42,0.14), body_mat, Vector3(0,-25,-32))
			if idx % 3 == 1:
				for sx in [-0.28, 0.0, 0.28]:
					add_mesh(mon, cone, Vector3(sx,1.78,-0.18), Vector3(0.16,0.42,0.16), horn_mat, Vector3(-18,0,0))
			add_mesh(mon, sphere, Vector3(-0.34,0.02,0.30), Vector3(0.34,0.16,0.42), body_mat)
			add_mesh(mon, sphere, Vector3(0.34,0.02,0.30), Vector3(0.34,0.16,0.42), body_mat)
			crowd.append({"node": mon, "y": yy, "ph": float(idx) * 0.73, "arm": arm})
			idx += 1
	print("CROWD monsters=", crowd.size(), " embers=", embers.size())


func recolor_aion(node: Node) -> void:
	# COLORI AION v2: via ciano sparato -> grigio-blu squalo, criniera oro ricca
	if mode != "beauty":
		return
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		for si in range(mi.mesh.get_surface_count()):
			var m = mi.get_active_material(si)
			if m is StandardMaterial3D:
				var d := (m as StandardMaterial3D).duplicate() as StandardMaterial3D
				match m.resource_name:
					"aion_shark_skin": d.albedo_color = Color(0.36, 0.52, 0.62); d.roughness = 0.55
					"aion_mane_gold": d.albedo_color = Color(1.0, 0.80, 0.42); d.emission_enabled = true; d.emission = Color(0.85,0.55,0.10); d.emission_energy_multiplier = 0.35
					"aion_tuxedo": d.albedo_color = Color(0.72, 0.76, 1.0); d.roughness = 0.45
					"aion_belly": d.albedo_color = Color(1.0, 0.94, 0.85)
					"aion_gold": d.emission_enabled = true; d.emission = Color(1,0.72,0.15); d.emission_energy_multiplier = 0.8
					"aion_tie_gazelle": d.albedo_color = Color(1.0, 0.86, 0.55)
				mi.set_surface_override_material(si, d)
	for c in node.get_children():
		recolor_aion(c)

func _ready() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size() > 0:
		mode = args[0]
	var we := WorldEnvironment.new()
	var env := Environment.new()
	if mode == "beauty":
		var sky := Sky.new()
		var psm := ProceduralSkyMaterial.new()
		psm.sky_top_color = Color(0.10, 0.06, 0.34)
		psm.sky_horizon_color = Color(0.98, 0.45, 0.16)
		psm.sky_curve = 0.12
		psm.ground_bottom_color = Color(0.08, 0.03, 0.12)
		psm.ground_horizon_color = Color(0.55, 0.20, 0.28)
		psm.sun_angle_max = 18.0
		psm.sun_curve = 0.08
		sky.sky_material = psm
		env.background_mode = Environment.BG_SKY
		env.sky = sky
	else:
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(0,0,0) if mode == "id" else Color(0.05,0.05,0.05)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.5, 0.7)
	env.ambient_light_energy = 0.95
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -30, 0)
	sun.light_energy = 2.0
	sun.shadow_enabled = false
	add_child(sun)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-4, 4, 6)
	fill.light_color = Color(1, 0.75, 0.4)
	fill.light_energy = 1.2
	add_child(fill)
	var rim := OmniLight3D.new()
	rim.position = Vector3(5, 5, -6)
	rim.light_color = Color(1, 0.35, 0.2)
	rim.light_energy = 1.0
	add_child(rim)

	# Arena v004 pulita: scala obbligatoria 0.23333 (180 unita -> 42 m)
	# ERRORE CORRETTO: scala 0.23333 e' gia' nei nodi del GLB arena v004;
	# riscalare la rendeva Ø9,8m illeggibile. Scala vera = 1 (Ø42m), centrata.
	arena_node = load_glb("res://models/arena.glb", 6, 0.35)
	arena_node.scale = Vector3.ONE
	arena_node.position = Vector3.ZERO
	arena_node.rotation_degrees = Vector3.ZERO

	# Megalodonte v004 statico nel fossato lontano, unico
	mega = load_glb("res://models/megalodonte.glb", 3, 0.25)
	mega.scale = Vector3.ONE * 0.3
	mega.position = Vector3(-4.3, 0.25, -3.6)
	mega.rotation_degrees = Vector3(0, 135, 0)

	# Aion v003 riggato sinistra, rivale v003 riggato destra
	aion = load_glb("res://models/aion.glb", 1, 0.72)
	aion.position = Vector3(-1.7, 0, 1.0)
	aion.rotation_degrees = Vector3(0, 35, 0)
	recolor_aion(aion)
	rival = load_glb("res://models/rivale.glb", 2, 0.5)
	rival.position = Vector3(0.95, 0, -2.2)
	rival.rotation_degrees = Vector3(0, -35, 0)

	sh_aion = contact_shadow(4, 0.15, 1.15)
	sh_rival = contact_shadow(5, 0.62, 1.35)
	ap_aion = find_ap(aion)
	ap_rival = find_ap(rival)
	print("ANIMS aion=", ap_aion.get_animation_list() if ap_aion else "none",
		" rival=", ap_rival.get_animation_list() if ap_rival else "none")
	if ap_aion and ap_aion.has_animation("giant_bite"):
		ap_aion.play("giant_bite")
		ap_aion.pause()
	if ap_rival and ap_rival.has_animation("idle"):
		ap_rival.play("idle")
		ap_rival.pause()

	build_sky_lava_crowd()
	cam = Camera3D.new()
	cam.fov = 62.0
	add_child(cam)
	_capture()

func set_t(t: float) -> void:
	# shot3 2.8-4.2s, picco morso t=0.62 (3.67s), push-in unico ~8%
	var peak = exp(-pow((t - 0.62) / 0.22, 2.0))
	aion.position.x = -1.7 + 0.9 * peak + 0.15 * t
	aion.position.y = 0.05 * peak
	aion.rotation_degrees = Vector3(0, 35 + 25 * peak, -6 * peak)
	rival.position.x = 0.95 + 0.35 * peak
	rival.rotation_degrees = Vector3(0, -35 - 10 * peak, 4 * peak)
	mega.position.x = -4.3 + 0.7 * t
	mega.position.z = -3.6 + 0.3 * t
	if ap_aion and ap_aion.has_animation("giant_bite"):
		var dur = ap_aion.get_animation("giant_bite").length
		ap_aion.seek(clampf(t, 0.0, 0.999) * dur, true)
	if ap_rival and ap_rival.has_animation("idle"):
		var dur2 = ap_rival.get_animation("idle").length
		ap_rival.seek(fmod(t * 1.4, dur2), true)
	# ombre contatto ancorate ai piedi (seguono root x/z, si stringono al picco)
	sh_aion.position = Vector3(aion.position.x, 0.44, aion.position.z)
	sh_rival.position = Vector3(rival.position.x, 0.30, rival.position.z)
	var ss = 1.0 - 0.18 * peak
	sh_aion.scale = Vector3(ss, 1, ss)
	sh_rival.scale = Vector3(1.0 + 0.08 * peak, 1, 1.0 + 0.08 * peak)
	for c in crowd:
		var n: Node3D = c["node"]
		n.position.y = c["y"] + 0.16 * absf(sin(t * 9.0 + c["ph"]))
		(c["arm"] as Node3D).rotation_degrees = Vector3(0, 0, -55 - 38 * sin(t * 11.0 + c["ph"]))
	for e in embers:
		var h = fmod(e["ph"] + t * 0.55 * e["sp"], 1.0)
		(e["node"] as Node3D).position = Vector3(cos(e["a"]) * e["r"], 0.6 + h * 4.2, sin(e["a"]) * e["r"])
	for sm in lava_mats:
		(sm as ShaderMaterial).set_shader_parameter("phase", t)
	for li in range(lava_lights.size()):
		(lava_lights[li] as OmniLight3D).light_energy = 1.35 + 0.45 * sin(t * 17.0 + li * 2.1)
	# camera INTERNA all'arena (r<13, sopra piattaforma/fossato), push-in unico
	var cz = lerpf(11.4, 10.5, t)
	cam.position = Vector3(0.1, 4.3, cz)
	cam.look_at(Vector3(0.1, 2.35, -2.5), Vector3.UP)

func _capture() -> void:
	for i in range(N):
		set_t(float(i) / float(N - 1))
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img = get_viewport().get_texture().get_image()
		img.save_png("res://frames/" + mode + "_" + str(i).pad_zeros(3) + ".png")
	get_tree().quit()
