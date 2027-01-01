extends Node3D
## Ambiente scolpito Godot per Ep.8 Pianeta Eco Visiva: canyon di cristallo
## con archi eco concentrici, monoliti sfaccettati, cristalli emissivi,
## piattaforma riflettente, nebbia atmosferica, ombre direzionali.
## Render deterministico: camera dolly+orbit, salva frame PNG in res://frames/.
## Uso: godot --path . -- <n_frames>  (default 90, 720x1280)

var cam: Camera3D
var rings: Array = []
var crystals: Array = []
var frame := 0
var total := 90

func mat(c: Color, rough := 0.55, metal := 0.0, emit := 0.0) -> StandardMaterial3D:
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

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		total = int(args[0])
	DirAccess.make_dir_absolute("res://frames")
	# ambiente: cielo viola profondo, nebbia atmosferica, glow
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.09, 0.05, 0.26)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.45, 0.5, 0.85)
	env.ambient_light_energy = 0.85
	env.fog_enabled = true
	env.fog_light_color = Color(0.35, 0.25, 0.65)
	env.fog_density = 0.007
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = env
	add_child(we)
	# luci: key calda con ombre, rim azzurra, fill rosa
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -38, 0)
	sun.light_color = Color(1.0, 0.88, 0.72)
	sun.light_energy = 1.35
	sun.shadow_enabled = true
	add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-20, 140, 0)
	rim.light_color = Color(0.3, 0.85, 1.0)
	rim.light_energy = 0.9
	add_child(rim)
	var fill := OmniLight3D.new()
	fill.position = Vector3(0, 4, 6)
	fill.light_color = Color(1.0, 0.45, 0.75)
	fill.light_energy = 0.7
	fill.omni_range = 22.0
	add_child(fill)
	cam = Camera3D.new()
	cam.fov = 58.0
	add_child(cam)
	var rng := RandomNumberGenerator.new()
	rng.seed = 808
	# suolo canyon: piano scuro lucido + strisce eco emissive
	var ground := PlaneMesh.new()
	ground.size = Vector2(60, 90)
	add_mesh(ground, mat(Color(0.16, 0.1, 0.38), 0.32, 0.25), Vector3(0, -2.2, -18))
	for i in 9:
		var strip := BoxMesh.new()
		strip.size = Vector3(7.5 - i * 0.55, 0.06, 0.32)
		var c := Color.from_hsv(0.52 + i * 0.045, 0.85, 1.0)
		add_mesh(strip, mat(c, 0.4, 0.0, 1.6), Vector3(0, -2.14, 4.0 - i * 3.4))
	# monoliti sfaccettati ai lati (profondita' reale, parallasse camera)
	for i in 26:
		var side := -1.0 if i % 2 == 0 else 1.0
		var depth := -float(i / 2) * 3.6
		var h := rng.randf_range(3.5, 9.5)
		var prism := PrismMesh.new()
		prism.size = Vector3(rng.randf_range(1.6, 3.2), h, rng.randf_range(1.6, 3.0))
		var hue := 0.72 + rng.randf_range(-0.06, 0.1)
		var c := Color.from_hsv(hue, rng.randf_range(0.45, 0.75), rng.randf_range(0.4, 0.75))
		add_mesh(prism, mat(c, 0.62), Vector3(side * rng.randf_range(5.2, 8.5),
			-2.2 + h / 2.0, depth + rng.randf_range(-1.0, 1.0)),
			Vector3(rng.randf_range(-6, 6), rng.randf_range(0, 180), rng.randf_range(-8, 8)))
	# cristalli emissivi incastonati
	for i in 34:
		var side := -1.0 if i % 2 == 0 else 1.0
		var cry := CylinderMesh.new()
		cry.top_radius = 0.0
		cry.bottom_radius = rng.randf_range(0.22, 0.5)
		cry.height = rng.randf_range(1.0, 2.8)
		cry.radial_segments = 6
		var c := Color.from_hsv(rng.randf_range(0.45, 0.62), 0.8, 1.0)
		var mi := add_mesh(cry, mat(c, 0.25, 0.1, 1.15),
			Vector3(side * rng.randf_range(3.4, 6.4), -2.2 + cry.height / 2.0,
				rng.randf_range(-40, 5)),
			Vector3(rng.randf_range(-16, 16), 0, side * rng.randf_range(6, 22)))
		crystals.append(mi)
	# archi eco concentrici: torus emissivi che pulsano in sequenza
	for i in 7:
		var tor := TorusMesh.new()
		tor.inner_radius = 3.1 + i * 0.12
		tor.outer_radius = 3.45 + i * 0.12
		tor.rings = 48
		tor.ring_segments = 10
		var c := Color.from_hsv(0.5 + i * 0.055, 0.85, 1.0)
		var mi := add_mesh(tor, mat(c, 0.35, 0.0, 1.5),
			Vector3(0, 1.6, -3.0 - i * 5.2), Vector3(90, 0, 0))
		rings.append(mi)
	# pianeta eco sullo sfondo + anello + lune
	var planet := SphereMesh.new()
	planet.radius = 5.2
	planet.height = 10.4
	planet.radial_segments = 48
	planet.rings = 24
	add_mesh(planet, mat(Color(0.35, 0.75, 0.95), 0.5), Vector3(3.5, 8.5, -52))
	var pring := TorusMesh.new()
	pring.inner_radius = 6.4
	pring.outer_radius = 7.6
	pring.rings = 64
	pring.ring_segments = 6
	add_mesh(pring, mat(Color(1.0, 0.62, 0.85), 0.4, 0.0, 0.7),
		Vector3(3.5, 8.5, -52), Vector3(72, 0, -18))
	for i in 3:
		var moon := SphereMesh.new()
		moon.radius = 0.7 + i * 0.35
		moon.height = moon.radius * 2.0
		add_mesh(moon, mat(Color.from_hsv(0.1 + i * 0.16, 0.55, 1.0), 0.6),
			Vector3(-9.0 + i * 4.5, 9.5 - i * 1.6, -46 - i * 3))
	# rocce fluttuanti
	for i in 18:
		var rock := SphereMesh.new()
		rock.radius = rng.randf_range(0.22, 0.55)
		rock.height = rock.radius * 1.6
		rock.radial_segments = 7
		rock.rings = 5
		var mi := add_mesh(rock, mat(Color.from_hsv(0.75, 0.5, rng.randf_range(0.45, 0.8)), 0.7),
			Vector3(rng.randf_range(-7, 7), rng.randf_range(2.5, 8.5), rng.randf_range(-38, 2)),
			Vector3(rng.randf_range(0, 90), rng.randf_range(0, 90), 0))
		crystals.append(mi)
	print("GODOT_ECHO_READY frames=", total)

func _process(_delta: float) -> void:
	var u: float = float(frame) / max(1.0, float(total - 1))
	var t: float = u * 6.0
	# camera: dolly avanti + orbit leggero + bob (una mossa composta dolce)
	cam.position = Vector3(sin(u * PI * 1.4) * 1.7, 2.1 + sin(t * 1.3) * 0.35,
		10.5 - u * 7.5)
	cam.look_at(Vector3(0, 1.5, -14), Vector3.UP)
	for i in rings.size():
		var pulse: float = 1.0 + 0.07 * sin(t * 4.2 - i * 0.9)
		rings[i].scale = Vector3(pulse, pulse, 1.0)
		rings[i].rotation_degrees = Vector3(90, 0, sin(t * 0.9 + i) * 4.0)
	for i in crystals.size():
		crystals[i].position.y += sin(t * 2.2 + i * 1.7) * 0.0035
		crystals[i].rotation_degrees.y += 0.35
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("res://frames/f%04d.png" % frame)
	frame += 1
	if frame >= total:
		print("GODOT_ECHO_DONE frames=", frame)
		get_tree().quit()
