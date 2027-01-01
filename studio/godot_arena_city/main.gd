extends Node3D
## Citta' futuristica originale AION Arena (benchmark tratti, niente IP copiata):
## torri arrotondate pastello, cupole vetro, alberi caramella, anelli volanti
## emissivi, piazza lucida con strisce colorate, nebbia leggera, ombre.
## Render deterministico: camera tracking+dolly, frame PNG in res://frames/.
## Uso: godot --path . -- <n_frames>  (default 90, 720x1280)

var cam: Camera3D
var rings: Array = []
var trees: Array = []
var frame := 0
var total := 90

func mat(c: Color, rough := 0.5, metal := 0.0, emit := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	if emit > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = emit
	return m

func add_mesh(mesh: Mesh, material: Material, pos: Vector3,
		rot := Vector3.ZERO, scl := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = material
	mi.position = pos
	mi.rotation_degrees = rot
	mi.scale = scl
	add_child(mi)
	return mi

func tower(rng: RandomNumberGenerator, x: float, z: float, h: float, hue: float) -> void:
	var body := CylinderMesh.new()
	body.top_radius = rng.randf_range(0.9, 1.5)
	body.bottom_radius = body.top_radius * 1.18
	body.height = h
	body.radial_segments = 24
	var c := Color.from_hsv(hue, rng.randf_range(0.5, 0.75), rng.randf_range(0.62, 0.88))
	add_mesh(body, mat(c, 0.42, 0.08), Vector3(x, -2.2 + h / 2.0, z))
	# cupola vetro + anello balcone emissivo
	var dome := SphereMesh.new()
	dome.radius = body.top_radius * 1.02
	dome.height = dome.radius * 1.5
	dome.radial_segments = 24
	dome.rings = 12
	add_mesh(dome, mat(Color(0.55, 0.9, 1.0), 0.15, 0.35, 0.35),
		Vector3(x, -2.2 + h, z))
	var ring := TorusMesh.new()
	ring.inner_radius = body.top_radius * 1.25
	ring.outer_radius = body.top_radius * 1.42
	ring.rings = 40
	ring.ring_segments = 8
	var rc := Color.from_hsv(fmod(hue + 0.45, 1.0), 0.85, 1.0)
	add_mesh(ring, mat(rc, 0.35, 0.0, 1.5), Vector3(x, -2.2 + h * 0.72, z),
		Vector3(90, 0, 0))
	# finestre emissive a spirale
	for i in 7:
		var win := BoxMesh.new()
		win.size = Vector3(0.34, 0.22, 0.08)
		var a := i * 0.9
		add_mesh(win, mat(Color(0.45, 0.95, 1.0), 0.3, 0.0, 1.8),
			Vector3(x + sin(a) * body.top_radius, -2.2 + h * (0.18 + i * 0.1),
				z + cos(a) * body.top_radius), Vector3(0, rad_to_deg(a), 0))

func tree(rng: RandomNumberGenerator, x: float, z: float, s: float) -> void:
	var trunk := CylinderMesh.new()
	trunk.top_radius = 0.14 * s
	trunk.bottom_radius = 0.22 * s
	trunk.height = 1.7 * s
	trunk.radial_segments = 10
	add_mesh(trunk, mat(Color(0.45, 0.3, 0.2), 0.8),
		Vector3(x, -2.2 + trunk.height / 2.0, z))
	var hue: float = [0.36, 0.92, 0.08, 0.52][rng.randi() % 4]
	for i in 4:
		var blob := SphereMesh.new()
		blob.radius = rng.randf_range(0.55, 0.95) * s
		blob.height = blob.radius * 1.7
		blob.radial_segments = 18
		blob.rings = 10
		var c := Color.from_hsv(hue + rng.randf_range(-0.03, 0.03),
			rng.randf_range(0.45, 0.7), rng.randf_range(0.75, 1.0))
		var mi := add_mesh(blob, mat(c, 0.75),
			Vector3(x + rng.randf_range(-0.6, 0.6) * s,
				-2.2 + (1.9 + i * 0.42) * s, z + rng.randf_range(-0.4, 0.4)))
		trees.append(mi)

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		total = int(args[0])
	DirAccess.make_dir_absolute("res://frames")
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.25, 0.55, 0.95)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.85, 1.0)
	env.ambient_light_energy = 0.5
	env.fog_enabled = true
	env.fog_light_color = Color(0.72, 0.85, 1.0)
	env.fog_density = 0.004
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_color = Color(1.0, 0.92, 0.78)
	sun.light_energy = 1.05
	sun.shadow_enabled = true
	add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-18, 140, 0)
	rim.light_color = Color(0.35, 0.9, 1.0)
	rim.light_energy = 0.85
	add_child(rim)
	cam = Camera3D.new()
	cam.fov = 56.0
	add_child(cam)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1207
	# piazza lucida pastello + strisce/ring emissivi (riflessi approssimati in 2.5D)
	var ground := PlaneMesh.new()
	ground.size = Vector2(70, 100)
	add_mesh(ground, mat(Color(0.55, 0.65, 0.92), 0.18, 0.3), Vector3(0, -2.2, -20))
	for i in 10:
		var strip := BoxMesh.new()
		strip.size = Vector3(9.0 - i * 0.6, 0.06, 0.4)
		var c := Color.from_hsv(0.52 + i * 0.05, 0.8, 1.0)
		add_mesh(strip, mat(c, 0.35, 0.0, 1.4), Vector3(0, -2.14, 5.0 - i * 3.8))
	for i in 4:
		var plaza := TorusMesh.new()
		plaza.inner_radius = 2.2 + i * 1.5
		plaza.outer_radius = plaza.inner_radius + 0.28
		plaza.rings = 56
		plaza.ring_segments = 6
		var c := Color.from_hsv(0.08 + i * 0.14, 0.75, 1.0)
		add_mesh(plaza, mat(c, 0.4, 0.0, 1.1), Vector3(0, -2.12, -6.0))
	# torri ai lati con profondita' reale + skyline lontano
	for i in 22:
		var side := -1.0 if i % 2 == 0 else 1.0
		tower(rng, side * rng.randf_range(5.4, 9.5), 2.0 - float(i / 2) * 4.2,
			rng.randf_range(5.0, 12.5), rng.randf())
	for i in 10:
		tower(rng, rng.randf_range(-16, 16), rng.randf_range(-58, -44),
			rng.randf_range(10.0, 18.0), rng.randf())
	# alberi caramella lungo la piazza
	for i in 26:
		var side := -1.0 if i % 2 == 0 else 1.0
		tree(rng, side * rng.randf_range(3.8, 6.2), rng.randf_range(-42, 4),
			rng.randf_range(0.8, 1.5))
	# anelli volanti + veicoli-ring emissivi
	for i in 9:
		var tor := TorusMesh.new()
		tor.inner_radius = rng.randf_range(0.5, 1.1)
		tor.outer_radius = tor.inner_radius + 0.14
		tor.rings = 44
		tor.ring_segments = 8
		var c := Color.from_hsv(rng.randf(), 0.85, 1.0)
		var mi := add_mesh(tor, mat(c, 0.3, 0.1, 1.9),
			Vector3(rng.randf_range(-8, 8), rng.randf_range(3.5, 9.5),
				rng.randf_range(-44, -4)), Vector3(90, 0, rng.randf_range(-14, 14)))
		rings.append(mi)
	# nuvole morbide
	for i in 8:
		var cloud := SphereMesh.new()
		cloud.radius = rng.randf_range(1.6, 3.2)
		cloud.height = cloud.radius * 1.1
		cloud.radial_segments = 20
		cloud.rings = 10
		add_mesh(cloud, mat(Color(1, 1, 1), 0.95),
			Vector3(rng.randf_range(-18, 18), rng.randf_range(9, 15),
				rng.randf_range(-60, -30)))
	print("GODOT_ARENA_CITY_READY frames=", total)

func _process(_delta: float) -> void:
	var u: float = float(frame) / max(1.0, float(total - 1))
	var t: float = u * 6.0
	cam.position = Vector3(sin(u * PI * 1.6) * 1.9, 2.0 + sin(t * 1.2) * 0.32,
		10.5 - u * 6.5)
	cam.look_at(Vector3(0, 1.4, -16), Vector3.UP)
	for i in rings.size():
		rings[i].position.x += sin(t * 1.4 + i * 2.1) * 0.02
		rings[i].rotation_degrees.z += 0.7
	for i in trees.size():
		trees[i].position.x += sin(t * 2.0 + i * 1.3) * 0.0022
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("res://frames/f%04d.png" % frame)
	frame += 1
	if frame >= total:
		print("GODOT_ARENA_CITY_DONE frames=", frame)
		get_tree().quit()
