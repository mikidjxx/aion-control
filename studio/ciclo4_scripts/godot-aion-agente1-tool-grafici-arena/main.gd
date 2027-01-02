extends Node3D
# Agente1 tool grafici v006: arena LEGGIBILE cartoon 3D.
# Novita grafiche: sky shader gradiente tramonto+stelle, floor shader basalto
# a piastre con crepe lava emissive animate, fossato turchese shader onde,
# vulcano backdrop con cratere emissivo e colata, tribune ad arco con
# pubblico colorato istanziato, cristalli emissivi, torce con luce, fog,
# glow, saturation. Personaggi GLB riggati veri, azioni rig, 1 megalodonte.
var aion: Node3D
var rival: Node3D
var mega: Node3D
var cam: Camera3D
var ap_aion: AnimationPlayer
var ap_rival: AnimationPlayer
var rings: Array = []
var embers: Array = []
var crowd: Array = []
var gold_light: OmniLight3D
var red_light: OmniLight3D
var floor_mat: ShaderMaterial
var water_mat: ShaderMaterial
const N := 48
var cur_a := ""
var cur_r := ""

const SKY_SHADER := """
shader_type sky;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
void sky(){
	float h = clamp(EYEDIR.y, -0.15, 1.0);
	vec3 horizon = vec3(0.85, 0.32, 0.12);
	vec3 mid = vec3(0.30, 0.14, 0.48);
	vec3 zenith = vec3(0.04, 0.04, 0.22);
	vec3 col = mix(horizon, mid, smoothstep(-0.05, 0.45, h));
	col = mix(col, zenith, smoothstep(0.35, 0.95, h));
	vec2 sp = EYEDIR.xz / max(EYEDIR.y + 0.25, 0.08) * 14.0;
	float star = step(0.992, hash(floor(sp))) * smoothstep(0.25, 0.7, h);
	col += vec3(star) * (0.6 + 0.4 * sin(TIME * 2.0 + hash(floor(sp)) * 40.0));
	float sun = pow(max(dot(normalize(EYEDIR), normalize(vec3(-0.45, 0.16, -1.0))), 0.0), 90.0);
	col += vec3(1.0, 0.62, 0.25) * sun * 1.6;
	COLOR = col;
}
"""
const FLOOR_SHADER := """
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
uniform float pulse : hint_range(0.0, 1.0) = 0.0;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
void fragment(){
	vec2 p = UV * 26.0;
	vec2 cell = floor(p);
	vec2 f = fract(p);
	float tile = hash(cell);
	vec3 basalt = mix(vec3(0.13,0.12,0.24), vec3(0.22,0.19,0.36), tile);
	float grout = smoothstep(0.0,0.06,f.x)*smoothstep(1.0,0.94,f.x)*smoothstep(0.0,0.06,f.y)*smoothstep(1.0,0.94,f.y);
	basalt *= mix(0.45, 1.0, grout);
	float crack = smoothstep(0.035, 0.0, abs(f.x - 0.5 - 0.3*sin(cell.y*7.0))) * step(0.72, tile);
	float r = length(UV - 0.5) * 2.0;
	float ring = smoothstep(0.035, 0.0, abs(r - 0.62)) + smoothstep(0.02, 0.0, abs(r - 0.30));
	ALBEDO = basalt + vec3(0.85,0.62,0.15) * ring * 0.8;
	ROUGHNESS = 0.82;
	SPECULAR = 0.35;
	EMISSION = vec3(1.0,0.32,0.04) * crack * (1.6 + 1.3*pulse) + vec3(1.0,0.72,0.2)*ring*0.55;
}
"""
const WATER_SHADER := """
shader_type spatial;
render_mode diffuse_lambert;
uniform float t = 0.0;
void fragment(){
	float w = sin(UV.x*90.0 + t*2.6) * sin(UV.y*70.0 - t*2.0);
	vec3 deep = vec3(0.02,0.35,0.45);
	vec3 lite = vec3(0.15,0.85,0.85);
	ALBEDO = mix(deep, lite, 0.35 + 0.3*w);
	ROUGHNESS = 0.15;
	SPECULAR = 0.9;
	EMISSION = lite * smoothstep(0.75, 1.0, w) * 0.7;
}
"""

func find_ap(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer: return node
	for c in node.get_children():
		var r = find_ap(c)
		if r: return r
	return null

func hide_helpers(node: Node) -> void:
	if node.name.to_lower().contains("icosphere") and node is Node3D:
		(node as Node3D).visible = false
	for c in node.get_children(): hide_helpers(c)

func load_glb(path: String) -> Node3D:
	var inst: Node3D = (load(path) as PackedScene).instantiate()
	add_child(inst)
	hide_helpers(inst)
	return inst

func emis_mat(col: Color, energy: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = energy
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

func std_mat(col: Color, rough: float = 0.85, metal: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = metal
	return m

func add_mesh(mesh: Mesh, mat: Material, pos: Vector3, rot := Vector3.ZERO, scl := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	if mat: mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot
	mi.scale = scl
	add_child(mi)
	return mi

func _ready() -> void:
	# --- cielo shader + ambiente ---
	var we := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sm := ShaderMaterial.new()
	var sh := Shader.new(); sh.code = SKY_SHADER
	sm.shader = sh
	sky.sky_material = sm
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.55
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.12
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.fog_enabled = true
	env.fog_light_color = Color(0.25, 0.15, 0.38)
	env.fog_density = 0.004
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.18
	env.adjustment_contrast = 1.05
	we.environment = env
	add_child(we)
	# --- luci ---
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -32, 0)
	sun.light_color = Color(1, 0.82, 0.6)
	sun.light_energy = 1.9
	sun.shadow_enabled = true
	add_child(sun)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-4, 4, 6); fill.light_color = Color(1, 0.75, 0.45); fill.light_energy = 1.2
	add_child(fill)
	var rim := OmniLight3D.new()
	rim.position = Vector3(5, 5, -6); rim.light_color = Color(0.5, 0.7, 1); rim.light_energy = 1.0
	add_child(rim)
	gold_light = OmniLight3D.new(); gold_light.light_color = Color(1, 0.8, 0.25); gold_light.light_energy = 0
	add_child(gold_light)
	red_light = OmniLight3D.new(); red_light.light_color = Color(1, 0.1, 0.05); red_light.light_energy = 0
	add_child(red_light)
	# --- pavimento shader basalto + anelli oro + crepe lava ---
	var floor_mi := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 7.5; cyl.bottom_radius = 7.9; cyl.height = 0.3; cyl.radial_segments = 64
	floor_mi.mesh = cyl
	floor_mi.position = Vector3(0, -0.16, -1.0)
	floor_mat = ShaderMaterial.new()
	var fsh := Shader.new(); fsh.code = FLOOR_SHADER
	floor_mat.shader = fsh
	floor_mi.material_override = floor_mat
	add_child(floor_mi)
	# --- fossato turchese shader ---
	var water := MeshInstance3D.new()
	var wtor := TorusMesh.new()
	wtor.inner_radius = 7.6; wtor.outer_radius = 9.6; wtor.rings = 64; wtor.ring_segments = 10
	water.mesh = wtor
	water.position = Vector3(0, -0.32, -1.0)
	water.scale = Vector3(1, 0.35, 1)
	water_mat = ShaderMaterial.new()
	var wsh := Shader.new(); wsh.code = WATER_SHADER
	water_mat.shader = wsh
	water.material_override = water_mat
	add_child(water)
	# --- vulcano backdrop + cratere + colata lava ---
	var volc := CylinderMesh.new()
	volc.top_radius = 2.6; volc.bottom_radius = 8.5; volc.height = 8.0; volc.radial_segments = 40
	add_mesh(volc, std_mat(Color(0.16, 0.12, 0.26), 0.95), Vector3(-4.5, 3.4, -24))
	var crater := TorusMesh.new()
	crater.inner_radius = 1.7; crater.outer_radius = 2.7; crater.rings = 40; crater.ring_segments = 10
	add_mesh(crater, emis_mat(Color(0.95, 0.30, 0.03), 1.25), Vector3(-4.5, 7.45, -24))
	var flow := BoxMesh.new(); flow.size = Vector3(0.55, 6.4, 0.3)
	add_mesh(flow, emis_mat(Color(0.95, 0.32, 0.03), 1.1), Vector3(-3.4, 4.3, -18.6), Vector3(24, 0, -7))
	var volc2 := CylinderMesh.new()
	volc2.top_radius = 1.6; volc2.bottom_radius = 5.5; volc2.height = 5.5; volc2.radial_segments = 32
	add_mesh(volc2, std_mat(Color(0.14, 0.11, 0.24), 0.95), Vector3(9.5, 2.2, -22))
	# --- tribune ad arco + pubblico colorato ---
	var trib_mat := std_mat(Color(0.20, 0.15, 0.36), 0.9)
	var trib_gold := std_mat(Color(0.9, 0.66, 0.18), 0.4, 0.6)
	for row in range(3):
		var rr := 11.6 + row * 1.15
		for i in range(17):
			var ang := deg_to_rad(-68.0 + i * 8.5)
			var pos := Vector3(sin(ang) * rr, 0.55 + row * 0.85, -1.0 - cos(ang) * rr)
			var step := BoxMesh.new(); step.size = Vector3(1.85, 0.5, 1.15)
			add_mesh(step, trib_gold if row == 2 else trib_mat, pos, Vector3(0, rad_to_deg(ang), 0))
			if i % 1 == 0:
				var sm2 := SphereMesh.new(); sm2.radius = 0.24; sm2.height = 0.5; sm2.radial_segments = 6; sm2.rings = 4
				var hue := fmod(float(i * 7 + row * 13) * 0.137, 1.0)
				var c := add_mesh(sm2, std_mat(Color.from_hsv(hue, 0.55, 0.92), 0.8), pos + Vector3(0, 0.42, 0))
				crowd.append([c, pos.y + 0.42, float(i + row * 5)])
	# --- cristalli emissivi + torce ---
	for i in range(8):
		var ang2 := deg_to_rad(-75.0 + i * 21.0)
		var cp := Vector3(sin(ang2) * 8.6, 0.55, -1.0 - cos(ang2) * 8.6)
		var prism := PrismMesh.new(); prism.size = Vector3(0.45, 1.5, 0.45)
		add_mesh(prism, emis_mat(Color(0.35, 0.9, 1.0), 1.8), cp, Vector3(6, i * 30, -8))
	for sx in [-6.8, 6.8]:
		var pole := CylinderMesh.new(); pole.top_radius = 0.09; pole.bottom_radius = 0.13; pole.height = 2.6
		add_mesh(pole, std_mat(Color(0.25, 0.18, 0.12), 0.9), Vector3(sx, 1.3, 2.6))
		var flame := SphereMesh.new(); flame.radius = 0.34; flame.height = 0.85; flame.radial_segments = 12; flame.rings = 8
		add_mesh(flame, emis_mat(Color(1, 0.55, 0.1), 3.2), Vector3(sx, 2.95, 2.6))
		var tl := OmniLight3D.new()
		tl.position = Vector3(sx, 3.0, 2.6); tl.light_color = Color(1, 0.6, 0.25); tl.light_energy = 1.1
		add_child(tl)
	# --- arena GLB lontana + megalodonte unico + personaggi riggati ---
	var arena = load_glb("res://models/arena.glb")
	arena.scale = Vector3.ONE * 0.23333
	arena.position = Vector3(0, 0, -10)
	arena.rotation_degrees = Vector3(0, 180, 0)
	arena.visible = false
	mega = load_glb("res://models/megalodonte.glb")
	mega.scale = Vector3.ONE * 0.38
	mega.position = Vector3(-3.4, -0.55, -8.4)
	mega.rotation_degrees = Vector3(0, 90, 0)
	aion = load_glb("res://models/aion.glb")
	aion.position = Vector3(-1.6, 0, 0.4)
	aion.rotation_degrees = Vector3(0, 35, 0)
	rival = load_glb("res://models/rivale.glb")
	rival.position = Vector3(1.15, 0, -1.9)
	rival.rotation_degrees = Vector3(0, -35, 0)
	ap_aion = find_ap(aion)
	ap_rival = find_ap(rival)
	print("ANIMS aion=", ap_aion.get_animation_list() if ap_aion else "none")
	for i in range(3):
		var tm := TorusMesh.new(); tm.inner_radius = 0.42; tm.outer_radius = 0.5; tm.rings = 32; tm.ring_segments = 8
		var r := add_mesh(tm, emis_mat(Color(1, 0.8, 0.2, 0.85), 3.0), Vector3.ZERO)
		r.visible = false
		rings.append(r)
	for i in range(18):
		var sm3 := SphereMesh.new(); sm3.radius = 0.05; sm3.height = 0.1; sm3.radial_segments = 8; sm3.rings = 4
		embers.append(add_mesh(sm3, emis_mat(Color(1, 0.55, 0.12), 2.6), Vector3.ZERO))
	cam = Camera3D.new()
	cam.fov = 52.0
	add_child(cam)
	_capture()

func seek_anim(ap: AnimationPlayer, cur: String, anim_name: String, frac: float) -> String:
	if ap == null or not ap.has_animation(anim_name): return cur
	if cur != anim_name:
		ap.play(anim_name); ap.pause(); cur = anim_name
	ap.seek(clampf(frac, 0.0, 0.999) * ap.get_animation(anim_name).length, true)
	return cur

func smooth(a: float, b: float, x: float) -> float:
	var t = clampf((x - a) / (b - a), 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)

func set_t(sec: float) -> void:
	if sec < 1.0: cur_a = seek_anim(ap_aion, cur_a, "idle", fmod(sec, 1.0))
	elif sec < 2.2: cur_a = seek_anim(ap_aion, cur_a, "golden_roar", (sec - 1.0) / 1.2)
	elif sec < 3.6: cur_a = seek_anim(ap_aion, cur_a, "giant_bite", (sec - 2.2) / 1.4)
	else: cur_a = seek_anim(ap_aion, cur_a, "victory", (sec - 3.6) / 1.4)
	if sec < 3.6: cur_r = seek_anim(ap_rival, cur_r, "idle", fmod(sec * 0.9, 1.0))
	else: cur_r = seek_anim(ap_rival, cur_r, "chest_beat_roar", (sec - 3.6) / 1.4)
	var roar = smooth(1.0, 1.35, sec) * (1.0 - smooth(1.95, 2.2, sec))
	var bite = exp(-pow((sec - 3.05) / 0.34, 2.0))
	var chest = smooth(3.6, 4.0, sec)
	aion.position = Vector3(-1.6 + 0.95 * bite, 0.18 * bite + 0.05 * roar, 0.4 - 0.5 * bite)
	aion.rotation_degrees = Vector3(-8 * roar, 35 + 28 * bite, -6 * bite)
	rival.position = Vector3(1.15 + 0.4 * bite, 0.0, -1.9 - 0.25 * bite)
	rival.rotation_degrees = Vector3(5 * bite, -35 - 12 * bite, 4 * bite)
	mega.position.x = -3.4 + 2.2 * (sec / 5.0)
	mega.position.y = -0.55 + 0.9 * smooth(4.2, 4.8, sec)
	mega.rotation_degrees = Vector3(-16 * smooth(4.2, 4.8, sec), 90, 0)
	var mouth = aion.position + Vector3(0.55, 2.15, -0.2)
	for i in range(rings.size()):
		var ph = fmod(sec * 1.6 + float(i) / 3.0, 1.0)
		var r: MeshInstance3D = rings[i]
		r.visible = roar > 0.03
		r.position = mouth + Vector3(1.5 * ph, 0.25 * ph, -0.7 * ph)
		r.scale = Vector3.ONE * (0.5 + 2.4 * ph) * maxf(roar, 0.001)
		r.rotation_degrees = Vector3(0, 65, 0)
	gold_light.position = mouth + Vector3(0.6, 0.2, 0)
	gold_light.light_energy = 3.2 * roar + 1.4 * bite
	red_light.position = rival.position + Vector3(-0.4, 3.4, 0.8)
	red_light.light_energy = 2.6 * chest * (0.75 + 0.25 * sin(sec * 9.0))
	floor_mat.set_shader_parameter("pulse", maxf(roar, bite))
	water_mat.set_shader_parameter("t", sec)
	for i in range(embers.size()):
		var e: MeshInstance3D = embers[i]
		var seed = float(i) * 2.39996
		var ph2 = fmod(sec * 0.22 + float(i) * 0.137, 1.0)
		e.position = Vector3(cos(seed) * (2.5 + 4.5 * fmod(seed, 1.0)), 0.15 + 3.8 * ph2, -1.0 + sin(seed) * 4.2)
	for entry in crowd:
		var c: MeshInstance3D = entry[0]
		c.position.y = entry[1] + 0.10 * absf(sin(sec * 5.0 + entry[2])) * (0.4 + chest)
	var cz = lerpf(12.4, 10.4, sec / 5.0)
	cam.position = Vector3(0.1, 4.1, cz)
	cam.look_at(Vector3(0.1, 1.55, -0.9), Vector3.UP)

func _capture() -> void:
	for i in range(N):
		set_t(float(i) / 12.0 * 1.25)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var img = get_viewport().get_texture().get_image()
		img.save_png("res://frames/beauty_" + str(i).pad_zeros(3) + ".png")
	get_tree().quit()
