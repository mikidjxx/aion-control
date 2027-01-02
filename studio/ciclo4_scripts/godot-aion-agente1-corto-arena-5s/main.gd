extends Node3D
# Agente1: corto 5s cartoon 3D arena vulcano. GLB veri riggati, acting da
# animazioni rig, VFX come oggetti 3D in scena (anelli oro, luci, braci).
# Beat: 0-1s face-off | 1-2.2 ruggito dorato | 2.2-3.6 morso gigante |
#       3.6-5 rivale chest-beat + occhio rosso. Camera: un solo push-in.
var mode := "beauty"
var aion: Node3D
var rival: Node3D
var mega: Node3D
var cam: Camera3D
var ap_aion: AnimationPlayer
var ap_rival: AnimationPlayer
var rings: Array = []
var embers: Array = []
var gold_light: OmniLight3D
var red_light: OmniLight3D
const N := 60
var cur_a := ""
var cur_r := ""

func id_mat(id: int, dg: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	if mode == "id":
		var cols = {1: Color(1,0,0), 2: Color(0,1,0), 3: Color(0,0,1), 6: Color(0.25,0.25,0.25)}
		m.albedo_color = cols[id]
	else:
		m.albedo_color = Color(dg, dg, dg)
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m

func paint(node: Node, id: int, dg: float) -> void:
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

func emis_mat(col: Color, energy: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = energy
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

func _ready() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size() > 0:
		mode = args[0]
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.10, 0.06, 0.20) if mode == "beauty" else Color(0,0,0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.60, 0.55, 0.75)
	env.ambient_light_energy = 1.25
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = mode == "beauty"
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -30, 0)
	sun.light_color = Color(1, 0.85, 0.65)
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	add_child(sun)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-4, 4, 6)
	fill.light_color = Color(1, 0.75, 0.4)
	fill.light_energy = 1.3
	add_child(fill)
	var rim := OmniLight3D.new()
	rim.position = Vector3(5, 5, -6)
	rim.light_color = Color(1, 0.35, 0.2)
	rim.light_energy = 1.1
	add_child(rim)
	gold_light = OmniLight3D.new()
	gold_light.light_color = Color(1, 0.8, 0.25)
	gold_light.light_energy = 0.0
	add_child(gold_light)
	red_light = OmniLight3D.new()
	red_light.light_color = Color(1, 0.1, 0.05)
	red_light.light_energy = 0.0
	add_child(red_light)
	var floor_mi := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 7.5; cyl.bottom_radius = 7.5; cyl.height = 0.25; cyl.radial_segments = 48
	floor_mi.mesh = cyl
	floor_mi.position = Vector3(0, -0.13, -1.0)
	if mode == "beauty":
		var fm := StandardMaterial3D.new()
		fm.albedo_color = Color(0.16, 0.13, 0.22)
		fm.roughness = 0.9
		floor_mi.material_override = fm
	else:
		floor_mi.material_override = id_mat(6, 0.35)
	add_child(floor_mi)
	var lava := MeshInstance3D.new()
	var tor := TorusMesh.new()
	tor.inner_radius = 6.9; tor.outer_radius = 7.5; tor.rings = 48; tor.ring_segments = 8
	lava.mesh = tor
	lava.position = Vector3(0, 0.02, -1.0)
	lava.material_override = emis_mat(Color(1, 0.35, 0.05), 2.2) if mode == "beauty" else id_mat(6, 0.35)
	add_child(lava)
	var arena = load_glb("res://models/arena.glb", 6, 0.35)
	arena.scale = Vector3.ONE * 0.23333
	arena.position = Vector3(0, 0, -8)
	arena.rotation_degrees = Vector3(0, 180, 0)
	mega = load_glb("res://models/megalodonte.glb", 3, 0.25)
	mega.scale = Vector3.ONE * 0.38
	mega.position = Vector3(-0.6, 1.7, -6.0)
	mega.rotation_degrees = Vector3(0, 90, 0)
	aion = load_glb("res://models/aion.glb", 1, 0.72)
	aion.position = Vector3(-1.6, 0, 0.4)
	aion.rotation_degrees = Vector3(0, 35, 0)
	rival = load_glb("res://models/rivale.glb", 2, 0.5)
	rival.position = Vector3(1.15, 0, -1.9)
	rival.rotation_degrees = Vector3(0, -35, 0)
	ap_aion = find_ap(aion)
	ap_rival = find_ap(rival)
	print("ANIMS aion=", ap_aion.get_animation_list() if ap_aion else "none", " rival=", ap_rival.get_animation_list() if ap_rival else "none")
	for i in range(3):
		var r := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 0.42; tm.outer_radius = 0.5; tm.rings = 32; tm.ring_segments = 8
		r.mesh = tm
		r.material_override = emis_mat(Color(1, 0.8, 0.2, 0.85), 3.0)
		r.visible = false
		add_child(r)
		rings.append(r)
	for i in range(22):
		var e := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.045; sm.height = 0.09; sm.radial_segments = 8; sm.rings = 4
		e.mesh = sm
		e.material_override = emis_mat(Color(1, 0.5, 0.1), 2.5)
		e.visible = mode == "beauty"
		add_child(e)
		embers.append(e)
	cam = Camera3D.new()
	cam.fov = 52.0
	add_child(cam)
	_capture()

func seek_anim(ap: AnimationPlayer, cur: String, anim_name: String, frac: float) -> String:
	if ap == null or not ap.has_animation(anim_name):
		return cur
	if cur != anim_name:
		ap.play(anim_name)
		ap.pause()
		cur = anim_name
	var dur = ap.get_animation(anim_name).length
	ap.seek(clampf(frac, 0.0, 0.999) * dur, true)
	return cur

func smooth(a: float, b: float, x: float) -> float:
	var t = clampf((x - a) / (b - a), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)

func set_t(sec: float) -> void:
	if sec < 1.0:
		cur_a = seek_anim(ap_aion, cur_a, "idle", fmod(sec, 1.0))
	elif sec < 2.2:
		cur_a = seek_anim(ap_aion, cur_a, "golden_roar", (sec - 1.0) / 1.2)
	elif sec < 3.6:
		cur_a = seek_anim(ap_aion, cur_a, "giant_bite", (sec - 2.2) / 1.4)
	else:
		cur_a = seek_anim(ap_aion, cur_a, "victory", (sec - 3.6) / 1.4)
	if sec < 3.6:
		cur_r = seek_anim(ap_rival, cur_r, "idle", fmod(sec * 0.9, 1.0))
	else:
		cur_r = seek_anim(ap_rival, cur_r, "chest_beat_roar", (sec - 3.6) / 1.4)
	var roar = smooth(1.0, 1.35, sec) * (1.0 - smooth(1.95, 2.2, sec))
	var bite = exp(-pow((sec - 3.05) / 0.34, 2.0))
	var chest = smooth(3.6, 4.0, sec)
	aion.position = Vector3(-1.6 + 0.95 * bite, 0.18 * bite + 0.05 * roar, 0.4 - 0.5 * bite)
	aion.rotation_degrees = Vector3(-8 * roar, 35 + 28 * bite, -6 * bite)
	rival.position = Vector3(1.15 + 0.4 * bite, 0.0, -1.9 - 0.25 * bite)
	rival.rotation_degrees = Vector3(5 * bite, -35 - 12 * bite, 4 * bite)
	mega.position.x = -0.6 + 1.3 * (sec / 5.0)
	mega.position.y = 1.7 + 0.55 * smooth(4.2, 4.8, sec)
	mega.rotation_degrees = Vector3(-18 * smooth(4.2, 4.8, sec), 90, 0)
	var mouth = aion.position + Vector3(0.55, 2.15, -0.2)
	for i in range(rings.size()):
		var ph = fmod(sec * 1.6 + float(i) / 3.0, 1.0)
		var r: MeshInstance3D = rings[i]
		r.visible = mode == "beauty" and roar > 0.03
		r.position = mouth + Vector3(1.5 * ph, 0.25 * ph, -0.7 * ph)
		var s = (0.5 + 2.4 * ph) * maxf(roar, 0.001)
		r.scale = Vector3.ONE * s
		r.rotation_degrees = Vector3(0, 65, 0)
	gold_light.position = mouth + Vector3(0.6, 0.2, 0)
	gold_light.light_energy = 3.2 * roar + 1.4 * bite
	red_light.position = rival.position + Vector3(-0.4, 3.4, 0.8)
	red_light.light_energy = 2.6 * chest * (0.75 + 0.25 * sin(sec * 9.0))
	for i in range(embers.size()):
		var e: MeshInstance3D = embers[i]
		var seed = float(i) * 2.39996
		var ph2 = fmod(sec * 0.22 + float(i) * 0.137, 1.0)
		e.position = Vector3(cos(seed) * (2.5 + 3.5 * fmod(seed, 1.0)), 0.15 + 3.4 * ph2, -1.0 + sin(seed) * 3.2)
	var cz = lerpf(12.0, 10.2, sec / 5.0)
	cam.position = Vector3(0.1, 3.5, cz)
	cam.look_at(Vector3(0.1, 1.7, -0.7), Vector3.UP)

func _capture() -> void:
	for i in range(N):
		set_t(float(i) / 12.0)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img = get_viewport().get_texture().get_image()
		img.save_png("res://frames/" + mode + "_" + str(i).pad_zeros(3) + ".png")
	get_tree().quit()
