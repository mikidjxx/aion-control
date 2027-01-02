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
var ap_aion: AnimationPlayer
var ap_rival: AnimationPlayer
const N := 17

func id_mat(id: int, dg: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	if mode == "id":
		var cols = {1: Color(1,0,0), 2: Color(0,1,0), 3: Color(0,0,1), 4: Color(1,1,0), 5: Color(1,0,1), 6: Color(0.25,0.25,0.25)}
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

func _ready() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size() > 0:
		mode = args[0]
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.08, 0.05, 0.16) if mode == "beauty" else (Color(0,0,0) if mode == "id" else Color(0.05,0.05,0.05))
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.5, 0.7)
	env.ambient_light_energy = 1.35
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -30, 0)
	sun.light_energy = 1.6
	sun.shadow_enabled = true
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

	cam = Camera3D.new()
	cam.fov = 50.0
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
	# camera INTERNA all'arena (r<13, sopra piattaforma/fossato), push-in unico
	var cz = lerpf(11.4, 10.5, t)
	cam.position = Vector3(0.1, 2.7, cz)
	cam.look_at(Vector3(0.1, 1.75, -0.8), Vector3.UP)

func _capture() -> void:
	for i in range(N):
		set_t(float(i) / float(N - 1))
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img = get_viewport().get_texture().get_image()
		img.save_png("res://frames/" + mode + "_" + str(i).pad_zeros(3) + ".png")
	get_tree().quit()
